"""Read-only demo preset discovery endpoint (V1-DEMO)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter
from sqlalchemy import select

from claimtrace_api.api.deps import SessionDep, SettingsDep
from claimtrace_api.db.models import Document, DocumentStatus
from claimtrace_api.demo.corpus import DEMO_PATENTS
from claimtrace_api.demo.presets import DEMO_SCENARIOS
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
        "preloaded sample patent documents and the three one-click showcase "
        "scenarios. Read-only and contains no secrets or prompts."
    ),
)
async def list_demo_presets(session: SessionDep, settings: SettingsDep) -> DemoPresetsResponse:
    filenames = [spec.filename for spec in DEMO_PATENTS]
    rows = await session.execute(
        select(Document)
        .where(
            Document.original_filename.in_(filenames),
            Document.status == DocumentStatus.COMPLETED,
        )
        .order_by(Document.created_at.desc())
    )
    by_filename: dict[str, uuid.UUID] = {}
    for document in rows.scalars():
        by_filename.setdefault(document.original_filename, document.id)

    # Fallback: if an operator replaced the synthetic PDFs with custom KIPRIS
    # documents, resolve the two newest completed documents for compare/QA so
    # the showcase remains operable without code edits.
    if not by_filename:
        fallback_rows = await session.execute(
            select(Document)
            .where(Document.status == DocumentStatus.COMPLETED)
            .order_by(Document.created_at.asc())
            .limit(3)
        )
        fallback_docs = list(fallback_rows.scalars())
    else:
        fallback_docs = []

    doc_id_by_key: dict[str, uuid.UUID | None] = {}
    doc_items: list[DemoDocumentItemResponse] = []
    for index, spec in enumerate(DEMO_PATENTS):
        resolved_id = by_filename.get(spec.filename)
        resolved_filename = spec.filename
        if resolved_id is None and index < len(fallback_docs):
            resolved_id = fallback_docs[index].id
            resolved_filename = fallback_docs[index].original_filename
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
