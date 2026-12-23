"""Response schemas for the V1-DEMO read-only preset discovery endpoint."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, Field


class DemoDocumentItemResponse(BaseModel):
    """One preloaded demo patent document resolved against the database."""

    key: str
    role: str
    title: str
    summary: str
    filename: str
    document_id: uuid.UUID | None = None
    available: bool


class DemoScenarioResponse(BaseModel):
    """One ready-to-run commercial showcase scenario."""

    id: str
    kind: Literal["grounded", "compare"]
    badge: str
    title: str
    subtitle: str
    query: str | None = None
    target_document_id: uuid.UUID | None = None
    reference_document_id: uuid.UUID | None = None
    target_claim_number: int | None = None
    ready: bool


class DemoPresetsResponse(BaseModel):
    """Public metadata for the read-only commercial showcase."""

    demo_mode: bool
    documents: list[DemoDocumentItemResponse] = Field(default_factory=list)
    scenarios: list[DemoScenarioResponse] = Field(default_factory=list)
