"""The Lampa request set: the active items of the private Langfuse dataset `lampa-requests`."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol

from scripts.eval_trailers import GoldenCase


class HttpGet(Protocol):
    def __call__(self, url: str, headers: Mapping[str, str]) -> bytes: ...


@dataclass(frozen=True)
class LampaRequest:
    item_id: str
    link: str
    raw: dict[str, Any]
    case: GoldenCase


def http_get(url: str, headers: Mapping[str, str]) -> bytes:
    raise NotImplementedError


def load_lampa_requests(env: Mapping[str, str], get: HttpGet) -> list[LampaRequest]:
    raise NotImplementedError
