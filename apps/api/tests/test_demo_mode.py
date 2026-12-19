"""Tests for V1-DEMO read-only sandbox, rate limiting, presets, and seeding."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from claimtrace_api.api.deps import (
    get_claim_comparison_service,
    get_claim_search_service,
    get_grounded_generation_service,
    get_postgres_ready,
)
from claimtrace_api.core.config import Settings
from claimtrace_api.core.errors import ErrorCode
from claimtrace_api.demo.corpus import (
    DEMO_PATENTS,
    REFERENCE_BATTERY_PATENT,
    TARGET_BATTERY_PATENT,
    build_demo_pdf,
)
from claimtrace_api.demo.presets import (
    PRESET_COMPARE_ID,
    PRESET_HALLUCINATION_ID,
    PRESET_HALLUCINATION_QUERY,
    PRESET_QA_ID,
    PRESET_QA_QUERY,
)
from claimtrace_api.demo.rate_limit import SlidingWindowRateLimiter
from claimtrace_api.main import create_app
from tests.pdf_factory import build_text_pdf


def _demo_settings(
    storage_root: Path,
    *,
    demo_mode: bool = True,
    rate_limit: int = 30,
    database_url: str = "postgresql+psycopg://unused:unused@localhost:5432/unused",
) -> Settings:
    return Settings(
        app_name="ClaimTrace API",
        app_version="0.1.0",
        environment="development",
        log_level="WARNING",
        database_url=database_url,
        storage_root=storage_root,
        upload_max_bytes=8 * 1024 * 1024,
        embedding_provider="fake",
        llm_provider="fake",
        demo_mode=demo_mode,
        demo_rate_limit_max_requests=rate_limit,
        demo_rate_limit_window_seconds=60,
    )


def test_demo_mode_blocks_mutating_endpoints_with_403(storage_root: Path) -> None:
    app = create_app(_demo_settings(storage_root, demo_mode=True))
    app.dependency_overrides[get_postgres_ready] = lambda: True
    doc_id = uuid.uuid4()

    with TestClient(app) as client:
        upload = client.post(
            "/api/v1/documents",
            files={"file": ("test.pdf", build_text_pdf(), "application/pdf")},
        )
        parse = client.post(f"/api/v1/documents/{doc_id}/claims/parse")
        index = client.post(f"/api/v1/documents/{doc_id}/claims/index")
        diag_gen = client.post("/api/v1/llm/diagnostics/generate", json={"prompt": "hello"})
        diag_struct = client.post("/api/v1/llm/diagnostics/structured", json={"prompt": "hello"})

    for response in (upload, parse, index, diag_gen, diag_struct):
        assert response.status_code == 403
        body = response.json()
        assert body["error_code"] == ErrorCode.DEMO_MODE_READ_ONLY.value
        assert "PoC" in body["detail"]


def test_rate_limiter_enforces_sliding_window_per_ip() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)
    assert limiter.allow("10.0.0.1", now=100.0) is True
    assert limiter.allow("10.0.0.1", now=105.0) is True
    assert limiter.allow("10.0.0.1", now=110.0) is False
    # Distinct IP is unaffected.
    assert limiter.allow("10.0.0.2", now=110.0) is True
    # Window expiry frees the first slot.
    assert limiter.allow("10.0.0.1", now=161.0) is True


def test_demo_mode_rate_limits_inference_and_search_routes(storage_root: Path) -> None:
    class _EmptySearch:
        async def search(self, **_kwargs: object) -> object:
            raise AssertionError("should be blocked before service call on 3rd request")

    app = create_app(_demo_settings(storage_root, demo_mode=True, rate_limit=2))
    app.dependency_overrides[get_postgres_ready] = lambda: True

    # Stub lightweight dependencies that reject cleanly on 1st/2nd calls or pass
    # through rate limit check first.
    from claimtrace_api.core.errors import AppError

    class _FastStub:
        async def search(self, **_kwargs: object) -> object:
            raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "stub")

        async def compare(self, **_kwargs: object) -> object:
            raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "stub")

        async def answer(self, **_kwargs: object) -> object:
            raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "stub")

    stub = _FastStub()
    app.dependency_overrides[get_claim_search_service] = lambda: stub
    app.dependency_overrides[get_claim_comparison_service] = lambda: stub
    app.dependency_overrides[get_grounded_generation_service] = lambda: stub

    headers_a = {"X-Forwarded-For": "203.0.113.10"}
    headers_b = {"X-Forwarded-For": "203.0.113.20"}

    with TestClient(app) as client:
        r1 = client.post("/api/v1/grounded/answers", json={"query": "테스트"}, headers=headers_a)
        r2 = client.post("/api/v1/search/claims", json={"query": "테스트"}, headers=headers_a)
        r3 = client.post(
            "/api/v1/compare/claims",
            json={
                "target_document_id": str(uuid.uuid4()),
                "target_claim_number": 1,
                "reference_document_id": str(uuid.uuid4()),
            },
            headers=headers_a,
        )
        # Different IP still has full quota.
        r_other = client.post(
            "/api/v1/grounded/answers", json={"query": "테스트"}, headers=headers_b
        )

    assert r1.status_code == 404
    assert r2.status_code == 404
    assert r3.status_code == 429
    assert r3.json()["error_code"] == ErrorCode.RATE_LIMIT_EXCEEDED.value
    assert r_other.status_code == 404


def test_demo_pdf_builder_is_deterministic() -> None:
    for spec in DEMO_PATENTS:
        assert build_demo_pdf(spec) == build_demo_pdf(spec)


@pytest.mark.integration
@pytest.mark.asyncio
async def test_seed_demo_idempotent_and_presets_verified_end_to_end(
    integration_database_url: str,
    storage_root: Path,
    clean_database: None,
) -> None:
    import sys

    repo_root = Path(__file__).resolve().parents[3]
    if str(repo_root) not in sys.path:
        sys.path.insert(0, str(repo_root))

    from scripts.seed_demo import seed_demo

    settings = _demo_settings(
        storage_root,
        demo_mode=True,
        rate_limit=50,
        database_url=integration_database_url,
    )

    # First seed ingests, parses, and indexes all 3 demo patents.
    assert await seed_demo(settings=settings) == 0
    # Second seed must be completely idempotent.
    assert await seed_demo(settings=settings) == 0

    app = create_app(settings)
    with TestClient(app) as client:
        docs_res = client.get("/api/v1/documents")
        assert docs_res.status_code == 200
        docs = docs_res.json()["items"]
        assert len(docs) == len(DEMO_PATENTS)

        presets_res = client.get("/api/v1/demo/presets")
        assert presets_res.status_code == 200
        presets = presets_res.json()
        assert presets["demo_mode"] is True
        scenarios = {item["id"]: item for item in presets["scenarios"]}
        assert scenarios[PRESET_QA_ID]["ready"] is True
        assert scenarios[PRESET_HALLUCINATION_ID]["ready"] is True
        assert scenarios[PRESET_COMPARE_ID]["ready"] is True

        target_id = scenarios[PRESET_QA_ID]["target_document_id"]
        ref_id = scenarios[PRESET_COMPARE_ID]["reference_document_id"]
        assert target_id and ref_id and target_id != ref_id

        # Scenario 1: Grounded Q&A preset verified against live DB SourceLocator text.
        qa_res = client.post(
            "/api/v1/grounded/answers",
            json={"query": PRESET_QA_QUERY, "document_ids": [target_id], "top_k": 6},
        )
        assert qa_res.status_code == 200
        qa = qa_res.json()
        assert qa["insufficient_evidence"] is False
        assert len(qa["statements"]) >= 2
        assert len(qa["evidence"]) >= 2

        pages_res = client.get(f"/api/v1/documents/{target_id}/pages")
        assert pages_res.status_code == 200
        page_text = {p["page_number"]: p["text"] for p in pages_res.json()["items"]}
        for ev in qa["evidence"]:
            assert ev["document_name"] == TARGET_BATTERY_PATENT.filename
            for span in ev["source_spans"]:
                loc = span["locator"]
                expected = page_text[loc["page_number"]][loc["start_char"] : loc["end_char"]]
                assert span["quote"] == expected

        # Scenario 2: Hallucination rejection preset -> explicit insufficient_evidence.
        hal_res = client.post(
            "/api/v1/grounded/answers",
            json={"query": PRESET_HALLUCINATION_QUERY, "document_ids": [target_id], "top_k": 6},
        )
        assert hal_res.status_code == 200
        hal = hal_res.json()
        assert hal["insufficient_evidence"] is True
        assert hal["statements"] == []
        assert hal["evidence"] == []

        # Scenario 3: Cross-patent claim comparison strictly scoped to reference patent.
        cmp_res = client.post(
            "/api/v1/compare/claims",
            json={
                "target_document_id": target_id,
                "target_claim_number": 1,
                "reference_document_id": ref_id,
                "mode": "hybrid",
                "top_k": 5,
            },
        )
        assert cmp_res.status_code == 200
        cmp_body = cmp_res.json()
        assert cmp_body["reference_document_id"] == ref_id
        assert cmp_body["no_correspondence_found"] is False
        assert cmp_body["match_count"] >= 1
        assert all(m["document_id"] == ref_id for m in cmp_body["matches"])

        # Reference document filename sanity check.
        ref_doc = client.get(f"/api/v1/documents/{ref_id}").json()
        assert ref_doc["original_filename"] == REFERENCE_BATTERY_PATENT.filename

    # Non-demo documents are preserved by default and removed only with prune_non_demo=True.
    pilot_app = create_app(
        _demo_settings(storage_root, demo_mode=False, database_url=integration_database_url)
    )
    with TestClient(pilot_app) as pilot_client:
        extra = pilot_client.post(
            "/api/v1/documents",
            files={"file": ("stale-eval-doc.pdf", build_text_pdf(), "application/pdf")},
        )
        assert extra.status_code == 201
        assert len(pilot_client.get("/api/v1/documents").json()["items"]) == len(DEMO_PATENTS) + 1

    assert await seed_demo(settings=settings, prune_non_demo=True) == 0

    with TestClient(app) as client:
        remaining = client.get("/api/v1/documents").json()["items"]
        assert len(remaining) == len(DEMO_PATENTS)
        assert all(doc["original_filename"] != "stale-eval-doc.pdf" for doc in remaining)
