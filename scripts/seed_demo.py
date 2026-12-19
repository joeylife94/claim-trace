"""Idempotent demo corpus seeding script (V1-DEMO).

Runs the real ClaimTrace pipeline — ingest -> claim parse -> claim index —
directly against the configured PostgreSQL database and storage root.

Usage (Docker Compose, recommended):
    make seed-demo

Usage (host virtualenv):
    cd apps/api && uv run python ../../scripts/seed_demo.py

Replacing synthetic demo patents with real KIPRIS public patent PDFs:
    Place your text-based Korean patent PDFs in a directory (e.g. ./kipris_pdfs)
    and run:
        cd apps/api && uv run python ../../scripts/seed_demo.py --pdf-dir ../../kipris_pdfs
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import delete

from claimtrace_api.core.config import Settings, get_settings
from claimtrace_api.db.models import Document
from claimtrace_api.db.session import create_engine, create_session_factory, session_scope
from claimtrace_api.demo.corpus import DEMO_PATENTS, build_demo_pdf
from claimtrace_api.main import build_embedding_provider
from claimtrace_api.parsing.claims.korean_rules import KoreanRuleBasedClaimParser
from claimtrace_api.parsing.pymupdf_parser import PyMuPDFDocumentParser
from claimtrace_api.services.claim_indexing import ClaimIndexingService
from claimtrace_api.services.claim_parsing import ClaimParsingService
from claimtrace_api.services.ingestion import DocumentIngestionService, UploadPayload
from claimtrace_api.storage.local import LocalFileStorage


def _load_payloads(pdf_dir: Path | None) -> list[UploadPayload]:
    if pdf_dir is None:
        return [
            UploadPayload(
                filename=spec.filename,
                content_type="application/pdf",
                data=build_demo_pdf(spec),
            )
            for spec in DEMO_PATENTS
        ]

    if not pdf_dir.is_dir():
        raise SystemExit(f"Error: --pdf-dir is not a directory: {pdf_dir}")

    pdf_files = sorted(path for path in pdf_dir.iterdir() if path.suffix.lower() == ".pdf")
    if not pdf_files:
        raise SystemExit(f"Error: no .pdf files found in {pdf_dir}")

    return [
        UploadPayload(
            filename=path.name,
            content_type="application/pdf",
            data=path.read_bytes(),
        )
        for path in pdf_files
    ]


async def seed_demo(
    *,
    pdf_dir: Path | None = None,
    prune_non_demo: bool = False,
    settings: Settings | None = None,
) -> int:
    active_settings = settings or get_settings()
    active_settings.storage_root.mkdir(parents=True, exist_ok=True)

    payloads = _load_payloads(pdf_dir)
    keep_filenames = {payload.filename for payload in payloads}
    engine = create_engine(active_settings)
    session_factory = create_session_factory(engine)
    storage = LocalFileStorage(active_settings.storage_root)
    doc_parser = PyMuPDFDocumentParser()
    claim_parser = KoreanRuleBasedClaimParser()
    embedding_provider = build_embedding_provider(active_settings)

    print(
        f"[seed-demo] Starting idempotent seed ({len(payloads)} PDFs, "
        f"embedding_provider={active_settings.embedding_provider})"
    )

    try:
        if prune_non_demo:
            async for session in session_scope(session_factory):
                result = await session.execute(
                    delete(Document).where(Document.original_filename.notin_(keep_filenames))
                )
                await session.commit()
                print(f"[seed-demo] Pruned {result.rowcount or 0} non-demo document(s).")
        for payload in payloads:
            async for session in session_scope(session_factory):
                ingestion_service = DocumentIngestionService(
                    session=session,
                    storage=storage,
                    parser=doc_parser,
                    settings=active_settings,
                )
                parsing_service = ClaimParsingService(session=session, parser=claim_parser)
                indexing_service = ClaimIndexingService(
                    session=session, provider=embedding_provider
                )

                ingest_outcome = await ingestion_service.ingest(payload)
                document = ingest_outcome.document
                ingest_state = "created" if ingest_outcome.created else "existing"

                parse_outcome = await parsing_service.parse(document)
                parse_state = "created" if parse_outcome.created else "existing"

                index_outcome = await indexing_service.index(document)
                index_state = "created" if index_outcome.created else "existing"

                print(
                    f"  - {document.original_filename} | id={document.id} | "
                    f"ingest={ingest_state} ({document.page_count}p) | "
                    f"parse={parse_state} ({parse_outcome.result.claim_count} claims) | "
                    f"index={index_state} ({index_outcome.run.indexed_claim_count} indexed)"
                )
    finally:
        await engine.dispose()

    print("[seed-demo] Done.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Idempotently seed ClaimTrace with demo Korean patent PDFs."
    )
    parser.add_argument(
        "--pdf-dir",
        type=Path,
        default=None,
        help=(
            "Optional directory of real KIPRIS text-based PDFs to seed "
            "instead of synthetic samples."
        ),
    )
    parser.add_argument(
        "--prune-non-demo",
        action="store_true",
        help="Remove documents whose filenames are not part of the seeded demo set.",
    )
    args = parser.parse_args(argv)
    return asyncio.run(seed_demo(pdf_dir=args.pdf_dir, prune_non_demo=args.prune_non_demo))


if __name__ == "__main__":
    sys.exit(main())
