"""Tests for V1-DEMO read-only sandbox, data isolation, rate limiting, presets, and seeding."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import cast

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from claimtrace_api.api.deps import (
    get_claim_comparison_service,
    get_claim_search_service,
    get_grounded_generation_service,
    get_postgres_ready,
    get_session,
)
from claimtrace_api.core.config import Settings
from claimtrace_api.core.errors import AppError, ErrorCode
from claimtrace_api.demo.corpus import (
    DEMO_PATENTS,
    REFERENCE_BATTERY_PATENT,
    TARGET_BATTERY_PATENT,
    DemoPatentSpec,
    build_demo_pdf,
)
from claimtrace_api.demo.presets import (
    PRESET_COMPARE_ID,
    PRESET_HALLUCINATION_ID,
    PRESET_HALLUCINATION_QUERY,
    PRESET_QA_ID,
    PRESET_QA_QUERY,
)
from claimtrace_api.demo.rate_limit import SlidingWindowRateLimiter, client_ip_from_request
from claimtrace_api.demo.seeder import seed_demo
from claimtrace_api.main import create_app
from tests.conftest import StubSession
from tests.pdf_factory import build_text_pdf


def _demo_settings(
    storage_root: Path,
    *,
    demo_mode: bool = True,
    rate_limit: int = 30,
    database_url: str = "postgresql+psycopg://unused:unused@localhost:5432/unused",
    demo_allowed_document_ids: list[str] | None = None,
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
        demo_allowed_document_ids=demo_allowed_document_ids or [],
    )


def test_demo_mode_blocks_mutating_and_enterprise_endpoints_with_403(storage_root: Path) -> None:
    app = create_app(_demo_settings(storage_root, demo_mode=True))
    app.dependency_overrides[get_postgres_ready] = lambda: True
    doc_id = uuid.uuid4()
    case_id = uuid.uuid4()
    run_id = uuid.uuid4()

    with TestClient(app) as client:
        responses = [
            client.post(
                "/api/v1/documents",
                files={"file": ("test.pdf", build_text_pdf(), "application/pdf")},
            ),
            client.post(f"/api/v1/documents/{doc_id}/retry"),
            client.post(f"/api/v1/documents/{doc_id}/claims/parse"),
            client.post(f"/api/v1/documents/{doc_id}/claims/index"),
            client.post(f"/api/v1/documents/{doc_id}/claims/1/elements/decompose"),
            client.post(f"/api/v1/documents/{doc_id}/descriptions/derive"),
            client.post(f"/api/v1/documents/{doc_id}/descriptions/index"),
            client.post(
                f"/api/v1/element-decomposition-runs/{run_id}/reviews",
                json={"status": "accepted"},
            ),
            client.get(f"/api/v1/element-decomposition-runs/{run_id}/reviews"),
            client.post("/api/v1/cases", json={"title": "blocked"}),
            client.get("/api/v1/cases"),
            client.get(f"/api/v1/cases/{case_id}"),
            client.put(f"/api/v1/cases/{case_id}/documents/{doc_id}"),
            client.delete(f"/api/v1/cases/{case_id}/documents/{doc_id}"),
            client.post(f"/api/v1/cases/{case_id}/grounded-results", json={"query": "q"}),
            client.get(f"/api/v1/cases/{case_id}/grounded-results"),
            client.get(f"/api/v1/cases/{case_id}/grounded-results/{run_id}"),
            client.post("/api/v1/llm/diagnostics/generate", json={"prompt": "hello"}),
            client.post("/api/v1/llm/diagnostics/structured", json={"prompt": "hello"}),
        ]

    for response in responses:
        assert response.status_code == 403, (
            f"expected 403, got {response.status_code}: {response.url}"
        )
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


def test_rate_limiter_evicts_expired_distinct_ip_buckets() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=5, window_seconds=10)
    for idx in range(1200):
        assert limiter.allow(f"198.51.100.{idx}", now=100.0) is True
    # Once the window elapses, one request triggers eviction of expired keys.
    assert limiter.allow("198.51.100.9999", now=120.0) is True
    assert len(limiter._buckets) == 1


def test_client_ip_extracts_rightmost_untrusted_hop_and_ignores_public_spoofing() -> None:
    from types import SimpleNamespace

    def _req(peer: str, headers: dict[str, str]) -> SimpleNamespace:
        return SimpleNamespace(client=SimpleNamespace(host=peer), headers=headers)

    # Behind a trusted private proxy, spoofed leftmost XFF cannot bypass rightmost real IP.
    assert (
        client_ip_from_request(
            _req("172.18.0.5", {"x-forwarded-for": "1.2.3.4, 203.0.113.99"})  # type: ignore[arg-type]
        )
        == "203.0.113.99"
    )
    # Direct public peer cannot spoof X-Forwarded-For at all.
    assert (
        client_ip_from_request(
            _req("198.51.100.7", {"x-forwarded-for": "1.2.3.4"})  # type: ignore[arg-type]
        )
        == "198.51.100.7"
    )
    # Tailnet client (100.64.0.0/10) behind Docker bridge is NOT trusted as a proxy
    # by default, so spoofed leading public IPs cannot hijack the client bucket key.
    assert (
        client_ip_from_request(
            _req("172.19.0.3", {"x-forwarded-for": "203.0.113.44, 100.64.0.10"})  # type: ignore[arg-type]
        )
        == "100.64.0.10"
    )
    # Malformed / non-IP rightmost hop is never accepted as a bucket key.
    assert (
        client_ip_from_request(
            _req("172.19.0.3", {"x-forwarded-for": "203.0.113.44, arbitrary-fixture"})  # type: ignore[arg-type]
        )
        == "172.19.0.3"
    )
    assert (
        client_ip_from_request(
            _req("172.19.0.3", {"x-real-ip": "arbitrary-fixture"})  # type: ignore[arg-type]
        )
        == "172.19.0.3"
    )
    # Custom trusted_proxy_cidrs restricts trust strictly to configured CIDRs.
    assert (
        client_ip_from_request(
            _req("172.19.0.3", {"x-forwarded-for": "198.51.100.10"}),  # type: ignore[arg-type]
            trusted_proxy_cidrs=["127.0.0.1/32"],
        )
        == "172.19.0.3"
    )


def test_demo_mode_redacts_internal_llm_base_url(storage_root: Path) -> None:
    app = create_app(_demo_settings(storage_root, demo_mode=True))
    with TestClient(app) as client:
        response = client.get("/api/v1/llm/status")
    assert response.status_code == 200
    body = response.json()
    assert body["base_url"] is None
    assert body["diagnostics_enabled"] is False


def test_demo_mode_rate_limits_inference_and_search_routes(storage_root: Path) -> None:
    app = create_app(_demo_settings(storage_root, demo_mode=True, rate_limit=2))
    app.dependency_overrides[get_postgres_ready] = lambda: True

    stub_session = StubSession()

    async def _override_session() -> object:
        yield cast(AsyncSession, stub_session)

    class _FastStub:
        async def search(self, **_kwargs: object) -> object:
            raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "stub")

        async def compare(self, **_kwargs: object) -> object:
            raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "stub")

        async def answer(self, **_kwargs: object) -> object:
            raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "stub")

    stub = _FastStub()
    app.dependency_overrides[get_session] = _override_session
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
        assert docs_res.json()["total"] == len(DEMO_PATENTS)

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


@pytest.mark.integration
@pytest.mark.asyncio
async def test_demo_mode_enforces_backend_isolation_even_with_indexed_non_demo_documents(
    integration_database_url: str,
    storage_root: Path,
    clean_database: None,
) -> None:
    """WP1 P0 regression: non-demo docs WITH active indexes remain preserved in DB
    yet completely inaccessible across every DEMO_MODE=true read/search/compare/QA path.
    """
    secret_token = "CONFIDENTIAL_QUANTUM_ALLOY_9917"
    non_demo_pdf = build_demo_pdf(
        DemoPatentSpec(
            key="non_demo_secret",
            filename="confidential-pilot-doc.pdf",
            title="비공개 파일럿 기밀 특허",
            role="pilot",
            summary="non-demo confidential pilot document",
            pages=(
                f"""【발명의 명칭】
비공개 파일럿 기밀 장치

【기술분야】
본 발명은 {secret_token} 핵심 합금 모듈에 관한 내부 기밀 파일럿 자료이다.

【발명의 설명】
상기 {secret_token} 모듈은 777도 환경에서 동작하는 사내 전용 시제품이다.

【청구범위】
【청구항 1】
{secret_token} 핵심 합금 모듈을 포함하는 비공개 파일럿 기밀 장치.

【청구항 2】
제1항에 있어서, 상기 {secret_token} 핵심 합금 모듈은 777도에서 동작하는 비공개 파일럿 기밀 장치.
""",
            ),
        )
    )
    spoofed_same_name_pdf = build_demo_pdf(
        DemoPatentSpec(
            key="spoofed_same_name",
            filename=TARGET_BATTERY_PATENT.filename,
            title="동일 파일명 위장 비데모 문서",
            role="spoof",
            summary="spoofed filename non-demo doc",
            pages=(
                """【발명의 명칭】
동일 파일명 위장 문서

【청구범위】
【청구항 1】
SECRET_SPOOF_TOKEN 위장 청구항을 포함하는 비인가 장치.
""",
            ),
        )
    )

    pilot_settings = _demo_settings(
        storage_root,
        demo_mode=False,
        rate_limit=100,
        database_url=integration_database_url,
    )
    demo_settings = _demo_settings(
        storage_root,
        demo_mode=True,
        rate_limit=100,
        database_url=integration_database_url,
    )

    # 1. Seed the 3 authentic demo patents.
    assert await seed_demo(settings=demo_settings) == 0

    # 2. In DEMO_MODE=false, ingest, parse, AND actively index BOTH a non-demo
    #    confidential document and a same-filename spoofed document.
    pilot_app = create_app(pilot_settings)
    with TestClient(pilot_app) as pilot_client:
        upload_secret = pilot_client.post(
            "/api/v1/documents",
            files={"file": ("confidential-pilot-doc.pdf", non_demo_pdf, "application/pdf")},
        )
        assert upload_secret.status_code == 201
        secret_id = upload_secret.json()["id"]

        assert pilot_client.post(f"/api/v1/documents/{secret_id}/claims/parse").status_code == 201
        assert pilot_client.post(f"/api/v1/documents/{secret_id}/claims/index").status_code == 201
        desc_idx = pilot_client.post(f"/api/v1/documents/{secret_id}/descriptions/index")
        assert desc_idx.status_code in {200, 201}
        assert desc_idx.json()["indexed_segment_count"] >= 1

        # Spoofed document with the exact filename of TARGET_BATTERY_PATENT but different SHA-256.
        upload_spoof = pilot_client.post(
            "/api/v1/documents",
            files={
                "file": (
                    TARGET_BATTERY_PATENT.filename,
                    spoofed_same_name_pdf,
                    "application/pdf",
                )
            },
        )
        assert upload_spoof.status_code == 201
        spoof_id = upload_spoof.json()["id"]
        assert pilot_client.post(f"/api/v1/documents/{spoof_id}/claims/parse").status_code == 201
        assert pilot_client.post(f"/api/v1/documents/{spoof_id}/claims/index").status_code == 201

        # Re-running seed_demo must be strictly non-destructive: all 5 docs remain in DB.
        assert await seed_demo(settings=demo_settings) == 0
        pilot_docs = pilot_client.get("/api/v1/documents?limit=50").json()
        assert pilot_docs["total"] == len(DEMO_PATENTS) + 2

        # Sanity check: in DEMO_MODE=false, the indexed secret doc IS searchable
        # in both claim search AND description search.
        pilot_search = pilot_client.post(
            "/api/v1/search/claims",
            json={"query": secret_token, "mode": "lexical", "top_k": 5},
        )
        assert pilot_search.status_code == 200
        assert any(r["document_id"] == secret_id for r in pilot_search.json()["results"])

        pilot_desc_search = pilot_client.post(
            "/api/v1/search/descriptions",
            json={"query": secret_token, "mode": "lexical", "top_k": 5},
        )
        assert pilot_desc_search.status_code == 200
        assert any(r["document_id"] == secret_id for r in pilot_desc_search.json()["results"])

    # 3. Now verify DEMO_MODE=true enforces strict backend isolation across ALL paths.
    demo_app = create_app(demo_settings)
    with TestClient(demo_app) as demo_client:
        # Document listing exposes ONLY the 3 SHA-256 verified demo patents.
        listed = demo_client.get("/api/v1/documents?limit=50")
        assert listed.status_code == 200
        listed_body = listed.json()
        assert listed_body["total"] == len(DEMO_PATENTS)
        demo_ids = {item["id"] for item in listed_body["items"]}
        assert len(demo_ids) == len(DEMO_PATENTS)
        assert secret_id not in demo_ids
        assert spoof_id not in demo_ids

        allowed_target_id = next(iter(demo_ids))

        # Direct UUID access to non-demo or spoofed document returns 404 everywhere.
        for blocked_id in (secret_id, spoof_id):
            assert demo_client.get(f"/api/v1/documents/{blocked_id}").status_code == 404
            assert demo_client.get(f"/api/v1/documents/{blocked_id}/pages").status_code == 404
            assert demo_client.get(f"/api/v1/documents/{blocked_id}/claims").status_code == 404
            assert demo_client.get(f"/api/v1/documents/{blocked_id}/claims/1").status_code == 404
            assert (
                demo_client.get(f"/api/v1/documents/{blocked_id}/claims/index").status_code == 404
            )
            assert (
                demo_client.post(
                    "/api/v1/search/claims",
                    json={"query": secret_token, "document_ids": [blocked_id], "top_k": 5},
                ).status_code
                == 404
            )
            assert (
                demo_client.post(
                    "/api/v1/search/descriptions",
                    json={"query": secret_token, "document_ids": [blocked_id], "top_k": 5},
                ).status_code
                == 404
            )
            assert (
                demo_client.post(
                    "/api/v1/grounded/answers",
                    json={"query": secret_token, "document_ids": [blocked_id], "top_k": 5},
                ).status_code
                == 404
            )
            # Mixed request containing one valid demo ID + one disallowed ID must reject with 404.
            assert (
                demo_client.post(
                    "/api/v1/grounded/answers",
                    json={
                        "query": secret_token,
                        "document_ids": [allowed_target_id, blocked_id],
                        "top_k": 5,
                    },
                ).status_code
                == 404
            )
            assert (
                demo_client.post(
                    "/api/v1/compare/claims",
                    json={
                        "target_document_id": allowed_target_id,
                        "target_claim_number": 1,
                        "reference_document_id": blocked_id,
                    },
                ).status_code
                == 404
            )
            assert (
                demo_client.post(
                    "/api/v1/compare/claims",
                    json={
                        "target_document_id": blocked_id,
                        "target_claim_number": 1,
                        "reference_document_id": allowed_target_id,
                    },
                ).status_code
                == 404
            )

        # Unscoped all-document search (lexical, dense, hybrid) & grounded Q&A must
        # search ONLY the 3 demo index runs and never return secret_id or spoof_id.
        for mode in ("lexical", "dense", "hybrid"):
            all_search = demo_client.post(
                "/api/v1/search/claims",
                json={"query": secret_token, "mode": mode, "top_k": 20},
            )
            assert all_search.status_code == 200
            search_body = all_search.json()
            assert search_body["searched_index_run_count"] == len(DEMO_PATENTS)
            assert all(r["document_id"] in demo_ids for r in search_body["results"])
            assert secret_token not in all_search.text
            assert "SECRET_SPOOF_TOKEN" not in all_search.text

        desc_search = demo_client.post(
            "/api/v1/search/descriptions",
            json={"query": secret_token, "mode": "hybrid", "top_k": 20},
        )
        assert desc_search.status_code == 200
        assert all(r["document_id"] in demo_ids for r in desc_search.json()["results"])
        assert secret_token not in desc_search.text

        all_grounded = demo_client.post(
            "/api/v1/grounded/answers",
            json={"query": secret_token, "mode": "lexical", "top_k": 6},
        )
        assert all_grounded.status_code == 200
        grounded_body = all_grounded.json()
        assert grounded_body["retrieval"]["searched_index_run_count"] == len(DEMO_PATENTS)
        assert all(ev["document_id"] in demo_ids for ev in grounded_body["evidence"])
        assert secret_token not in all_grounded.text

    # 4. Data preservation proof: switching back to DEMO_MODE=false still sees all 5 docs intact.
    with TestClient(pilot_app) as pilot_client:
        final_docs = pilot_client.get("/api/v1/documents?limit=50").json()
        assert final_docs["total"] == len(DEMO_PATENTS) + 2
        final_ids = {item["id"] for item in final_docs["items"]}
        assert secret_id in final_ids
        assert spoof_id in final_ids
