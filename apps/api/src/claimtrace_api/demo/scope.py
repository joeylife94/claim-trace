"""Server-side demo document access boundary (WP1 / V1-DEMO).

When ``DEMO_MODE=true``, the API must enforce document isolation on the backend
rather than relying on UI filtering. Even if a shared database contains
non-demo evaluation or pilot documents (with or without active indexes), every
read, search, comparison, and grounded Q&A endpoint restricts access strictly to
the resolved demo allowlist.

Allowlist resolution is fail-closed:
1. If ``DEMO_ALLOWED_DOCUMENT_IDS`` is explicitly configured, only completed
   documents matching those UUIDs are accessible.
2. Otherwise, only completed documents whose persisted ``sha256`` digest matches
   one of the built-in synthetic demo patents in :mod:`claimtrace_api.demo.corpus`
   are accessible.

This module never deletes or modifies database rows, and never falls back to
arbitrary non-demo documents. When ``DEMO_MODE=false``, all enforcement helpers
are strict no-ops so on-premise pilot behaviour is preserved untouched.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Sequence
from functools import lru_cache

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from claimtrace_api.core.config import Settings
from claimtrace_api.core.errors import AppError, ErrorCode
from claimtrace_api.db.models import Document, DocumentStatus
from claimtrace_api.demo.corpus import DEMO_PATENTS, build_demo_pdf

#: Impossible sentinel UUID used when DEMO_MODE=true has zero allowed documents.
#: Passing this as an explicit scope ensures retrieval queries run with
#: ``scoped = True`` and match zero index runs instead of falling back to an
#: unscoped all-documents sweep.
DEMO_EMPTY_SCOPE_SENTINEL = uuid.UUID(int=0)


@lru_cache(maxsize=1)
def demo_patent_sha256_by_key() -> dict[str, str]:
    """Return the deterministic SHA-256 digest of each built-in demo patent PDF."""
    return {spec.key: hashlib.sha256(build_demo_pdf(spec)).hexdigest() for spec in DEMO_PATENTS}


def _parse_explicit_allowed_ids(raw_ids: Sequence[str]) -> list[uuid.UUID]:
    parsed: list[uuid.UUID] = []
    seen: set[uuid.UUID] = set()
    for raw in raw_ids:
        try:
            doc_id = uuid.UUID(raw.strip())
        except ValueError:
            continue
        if doc_id not in seen:
            seen.add(doc_id)
            parsed.append(doc_id)
    return parsed


async def resolve_demo_documents(session: AsyncSession, settings: Settings) -> list[Document]:
    """Return the completed documents currently authorised for demo showcase access.

    Fail-closed: never falls back to arbitrary non-demo documents.
    """
    if settings.demo_allowed_document_ids:
        explicit_ids = _parse_explicit_allowed_ids(settings.demo_allowed_document_ids)
        if not explicit_ids:
            return []
        rows = await session.execute(
            select(Document)
            .where(
                Document.id.in_(explicit_ids),
                Document.status == DocumentStatus.COMPLETED,
            )
            .order_by(Document.created_at.desc(), Document.id.desc())
        )
        return list(rows.scalars())

    built_in_digests = list(demo_patent_sha256_by_key().values())
    rows = await session.execute(
        select(Document)
        .where(
            Document.sha256.in_(built_in_digests),
            Document.status == DocumentStatus.COMPLETED,
        )
        .order_by(Document.created_at.desc(), Document.id.desc())
    )
    return list(rows.scalars())


async def resolve_demo_allowed_document_ids(
    session: AsyncSession, settings: Settings
) -> frozenset[uuid.UUID]:
    """Return the set of document UUIDs accessible when ``DEMO_MODE=true``."""
    documents = await resolve_demo_documents(session, settings)
    return frozenset(doc.id for doc in documents)


async def enforce_demo_document_access(
    document_id: uuid.UUID,
    *,
    session: AsyncSession,
    settings: Settings,
) -> None:
    """Reject access to non-demo documents with 404 when ``DEMO_MODE=true``.

    Returning 404 ``document_not_found`` matches the response for a nonexistent
    UUID so callers cannot probe or enumerate non-demo document existence.
    """
    if not settings.demo_mode:
        return
    allowed = await resolve_demo_allowed_document_ids(session, settings)
    if document_id not in allowed:
        raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "Document not found.")


async def scope_demo_document_ids(
    requested: Sequence[uuid.UUID] | None,
    *,
    session: AsyncSession,
    settings: Settings,
) -> list[uuid.UUID] | None:
    """Resolve the effective document filter for search / grounded endpoints.

    - ``DEMO_MODE=false``: passes caller filter through untouched.
    - ``DEMO_MODE=true`` with explicit ``requested`` IDs: rejects the request
      with 404 if ANY requested ID is outside the demo allowlist.
    - ``DEMO_MODE=true`` without ``requested`` IDs: scopes retrieval strictly
      to the demo allowlist (or ``[DEMO_EMPTY_SCOPE_SENTINEL]`` if none are
      available, guaranteeing fail-closed zero-result behaviour).
    """
    if not settings.demo_mode:
        return list(requested) if requested else None

    allowed = await resolve_demo_allowed_document_ids(session, settings)
    if requested:
        for document_id in requested:
            if document_id not in allowed:
                raise AppError(ErrorCode.DOCUMENT_NOT_FOUND, "Document not found.")
        return list(requested)

    if not allowed:
        return [DEMO_EMPTY_SCOPE_SENTINEL]
    return sorted(allowed, key=str)
