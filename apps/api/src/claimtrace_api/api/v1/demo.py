"""Read-only demo preset discovery endpoint (V1-DEMO)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter

from claimtrace_api.api.deps import SessionDep, SettingsDep
from claimtrace_api.demo.corpus import DEMO_PATENTS
from claimtrace_api.demo.presets import DEMO_SCENARIOS
from claimtrace_api.demo.scope import demo_patent_sha256_by_key, resolve_demo_documents
from claimtrace_api.schemas.demo import (
    DemoDocumentItemResponse,
    DemoPresetsResponse,
    DemoScenarioResponse,
)

router = APIRouter(prefix="/demo", tags=["demo"])


@router.get(
    "/presets",
    response_model=DemoPresetsResponse,
    summary="List preloaded demo documents and showcase scenarios",
    description=(
        "Returns the active demo_mode flag along with the database IDs of any "
        "authorised demo patent documents and the three one-click showcase "
        "scenarios. Fail-closed: never falls back to non-demo documents."
    ),
)
async def list_demo_presets(session: SessionDep, settings: SettingsDep) -> DemoPresetsResponse:
    authorised_docs = await resolve_demo_documents(session, settings)
    expected_sha_by_key = demo_patent_sha256_by_key()
    by_sha256 = {doc.sha256: doc for doc in authorised_docs}

    # Explicit operator allowlist (custom KIPRIS PDFs) maps unmatched docs in
    # deterministic order without duplicating any already-matched document.
    explicit_queue = (
        [doc for doc in authorised_docs if doc.sha256 not in set(expected_sha_by_key.values())]
        if settings.demo_allowed_document_ids
        else []
    )
    explicit_iter = iter(explicit_queue)

    doc_id_by_key: dict[str, uuid.UUID | None] = {}
    doc_items: list[DemoDocumentItemResponse] = []
    for spec in DEMO_PATENTS:
        matched_doc = by_sha256.get(expected_sha_by_key[spec.key])
        if matched_doc is None:
            matched_doc = next(explicit_iter, None)

        resolved_id = matched_doc.id if matched_doc is not None else None
        resolved_filename = (
            matched_doc.original_filename if matched_doc is not None else spec.filename
        )
        doc_id_by_key[spec.key] = resolved_id
        doc_items.append(
            DemoDocumentItemResponse(
                key=spec.key,
                role=spec.role,
                title=spec.title,
                summary=spec.summary,
                filename=resolved_filename,
                document_id=resolved_id,
                available=resolved_id is not None,
            )
        )

    scenario_items: list[DemoScenarioResponse] = []
    for scenario in DEMO_SCENARIOS:
        target_id = (
            doc_id_by_key.get(scenario.target_document_key)
            if scenario.target_document_key
            else None
        )
        reference_id = (
            doc_id_by_key.get(scenario.reference_document_key)
            if scenario.reference_document_key
            else None
        )
        if scenario.kind == "compare":
            ready = target_id is not None and reference_id is not None and target_id != reference_id
            kind: str = "compare"
        else:
            ready = target_id is not None
            kind = "grounded"
        scenario_items.append(
            DemoScenarioResponse(
                id=scenario.id,
                kind=kind,  # type: ignore[arg-type]
                badge=scenario.badge,
                title=scenario.title,
                subtitle=scenario.subtitle,
                query=scenario.query,
                target_document_id=target_id,
                reference_document_id=reference_id,
                target_claim_number=scenario.target_claim_number,
                ready=ready,
            )
        )

    return DemoPresetsResponse(
        demo_mode=settings.demo_mode,
        documents=doc_items,
        scenarios=scenario_items,
    )
