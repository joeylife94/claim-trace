"""EMBEDDING_PRELOAD: the first search must not be what loads the model."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from claimtrace_api import main
from claimtrace_api.core.config import Settings
from claimtrace_api.core.errors import ErrorCode
from claimtrace_api.indexing.embeddings.base import EmbeddingModelUnavailable, Vector
from claimtrace_api.indexing.embeddings.fake import FakeEmbeddingProvider


class _RecordingProvider(FakeEmbeddingProvider):
    def __init__(self, *, error: Exception | None = None) -> None:
        super().__init__(dimension=384)
        self.threads: list[int] = []
        self._error = error

    def embed_query(self, text: str) -> Vector:
        self.threads.append(threading.get_ident())
        if self._error is not None:
            raise self._error
        return super().embed_query(text)


def _start(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    provider: _RecordingProvider,
    **overrides: bool,
) -> int:
    monkeypatch.setattr(main, "build_embedding_provider", lambda _settings: provider)
    settings = Settings(
        database_url="postgresql+psycopg://unused:unused@localhost:5432/unused",
        storage_root=tmp_path,
        embedding_provider="fake",
        llm_provider="fake",
        **overrides,
    )
    with TestClient(main.create_app(settings)) as client:
        return client.get("/health").status_code


def test_model_is_not_loaded_at_startup_by_default(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("EMBEDDING_PRELOAD", raising=False)
    provider = _RecordingProvider()
    assert _start(monkeypatch, tmp_path, provider) == 200
    assert provider.threads == []


def test_preload_embeds_once_before_serving(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    provider = _RecordingProvider()
    assert _start(monkeypatch, tmp_path, provider, embedding_preload=True) == 200
    assert len(provider.threads) == 1


def test_failed_preload_does_not_stop_the_api(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    provider = _RecordingProvider(
        error=EmbeddingModelUnavailable(
            ErrorCode.EMBEDDING_MODEL_UNAVAILABLE.value, "model missing"
        )
    )
    assert _start(monkeypatch, tmp_path, provider, embedding_preload=True) == 200
    assert len(provider.threads) == 1
