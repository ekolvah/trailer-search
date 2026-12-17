"""Fixtures shared across test modules."""

from __future__ import annotations

import json
import threading
from collections.abc import Callable, Iterator
from itertools import count
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest


@pytest.fixture
def release() -> Iterator[threading.Event]:
    """Blocks a fake branch; the finalizer frees it even after a failed assert."""
    event = threading.Event()
    yield event
    event.set()


@pytest.fixture
def write(tmp_path: Path) -> Callable[[Any], str]:
    """Writes JSON to a fresh file per call and returns its path."""
    numbers = count()

    def _write(data: Any) -> str:
        path = tmp_path / f"f{next(numbers)}.json"
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return str(path)

    return _write


@pytest.fixture
def langfuse(monkeypatch: pytest.MonkeyPatch) -> Callable[..., Any]:
    """Sets test keys and serves dataset pages through an in-memory HTTP double."""
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "test-public")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "test-secret")
    monkeypatch.delenv("LANGFUSE_BASE_URL", raising=False)

    def _serve(*pages: list[Any]) -> Callable[[str, Any], bytes]:
        def _get(url: str, headers: Any) -> bytes:
            assert headers["Authorization"].startswith("Basic ")
            parts = urlsplit(url)
            if parts.path == "/api/public/projects":
                return json.dumps({"data": [{"id": "proj", "name": "p"}]}).encode()
            assert parts.path == "/api/public/dataset-items"
            query = parse_qs(parts.query)
            assert query["datasetName"] == ["lampa-requests-missing"]
            page = int(query["page"][0])
            meta = {
                "page": page,
                "limit": 100,
                "totalItems": sum(map(len, pages)),
                "totalPages": len(pages),
            }
            data = pages[page - 1] if page <= len(pages) else []
            return json.dumps({"data": data, "meta": meta}).encode()

        return _get

    return _serve
