"""Reads the owner's Lampa requests from the private Langfuse dataset.

The repository and its CI logs are public: no error raised here quotes a request.
"""

from __future__ import annotations

import json
from base64 import b64encode
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from scripts.eval_trailers import (
    GoldenCase,
    GoldenSetError,
    _parse_case,
    _parse_pool_ids,
)
from scripts.selection_worker import describe_error

DATASET = "lampa-requests"
DEFAULT_BASE_URL = "https://cloud.langfuse.com"
_PAGE_SIZE = 100
_TIMEOUT_S = 30


class HttpGet(Protocol):
    """Boundary to Langfuse: GET returning the body, raising on any failure."""

    def __call__(self, url: str, headers: Mapping[str, str]) -> bytes: ...


class LampaSetError(GoldenSetError):
    """The Lampa set cannot be read in full; the text holds no request content."""


@dataclass(frozen=True)
class LampaRequest:
    link: str
    # Golden-set entry the case was parsed from, for the versions' processes.
    raw: dict[str, Any]
    case: GoldenCase
    # Videos watched without a complaint; not exhaustive.
    seen: frozenset[str]


def http_get(url: str, headers: Mapping[str, str]) -> bytes:
    request = Request(url, headers=dict(headers))
    try:
        with urlopen(request, timeout=_TIMEOUT_S) as response:
            body: bytes = response.read()
    except HTTPError as exc:
        raise LampaSetError(f"Langfuse answered HTTP {exc.code}") from exc
    return body


def _auth_headers(env: Mapping[str, str]) -> dict[str, str]:
    names = ("LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
    missing = [name for name in names if not env.get(name)]
    if missing:
        raise LampaSetError(f"{' and '.join(missing)} not set")
    token = b64encode(":".join(env[name] for name in names).encode()).decode()
    return {"Authorization": f"Basic {token}"}


def _read_items(
    api: str, headers: Mapping[str, str], get: HttpGet
) -> list[dict[str, Any]]:
    """Every item of every page; a page set that repeats or loses one is an error."""
    items: list[dict[str, Any]] = []
    page = pages = 1
    while page <= pages:
        query = urlencode({"datasetName": DATASET, "page": page, "limit": _PAGE_SIZE})
        body = json.loads(get(f"{api}/dataset-items?{query}", headers))
        items += body["data"]
        total, pages = body["meta"]["totalItems"], body["meta"]["totalPages"]
        page += 1
    distinct = len({item["id"] for item in items})
    if not distinct == len(items) == total:
        raise LampaSetError(
            f"received {len(items)} items, {distinct} distinct, Langfuse reports {total}"
        )
    return items


def _raw_case(item: dict[str, Any]) -> tuple[dict[str, Any], Any]:
    """Golden-set entry of the item and its unchecked `seen`, which the entry leaves out."""
    raw = {key: item["input"][key] for key in ("film", "candidates")}
    answer = item["expectedOutput"]
    if answer is None:
        return raw, []
    if not isinstance(answer, dict) or not (
        answer.keys() == {"seen"}
        or ("correct" in answer and answer.keys() <= {"correct", "trap", "seen"})
    ):
        raise GoldenSetError(
            "'expectedOutput' must be null, {seen} or {correct, trap?, seen?}"
        )
    answer = dict(answer)
    seen = answer.pop("seen", [])
    raw.update(answer)
    # Only a list is checked against the pool, so a mistyped single id would pass.
    if isinstance(raw.get("correct"), str):
        raw["correct"] = [raw["correct"]]
    return raw, seen


def _parse_item(item: dict[str, Any], project_url: str) -> LampaRequest:
    item_id = item["id"]
    try:
        raw, seen_raw = _raw_case(item)
        case = _parse_case(raw, item_id, allow_unlabelled=True)
        pool = {c.video_id for c in case.candidates}
        seen = frozenset(_parse_pool_ids(seen_raw, pool, set(), item_id, "seen"))
        link = f"{project_url}/datasets/{item['datasetId']}/items/{item_id}"
    except Exception as exc:
        raise LampaSetError(f"item {item_id}: {describe_error(exc)}") from None
    return LampaRequest(link=link, raw=raw, case=case, seen=seen)


def load_lampa_requests(env: Mapping[str, str], get: HttpGet) -> list[LampaRequest]:
    """Active items of the dataset; an archived one is out of the comparison."""
    headers = _auth_headers(env)
    base_url = (env.get("LANGFUSE_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    api = f"{base_url}/api/public"
    items = _read_items(api, headers, get)
    active = [item for item in items if item["status"] == "ACTIVE"]
    if not active:
        raise LampaSetError(f"dataset {DATASET} has no active items")
    project = json.loads(get(f"{api}/projects", headers))["data"][0]["id"]
    # Langfuse accepts its project id as the public key, but as a CI secret the id is
    # masked in the log and breaks every item link.
    if env["LANGFUSE_PUBLIC_KEY"] == project:
        raise LampaSetError(
            "LANGFUSE_PUBLIC_KEY holds the project id, not a pk-lf- key"
        )
    return [_parse_item(item, f"{base_url}/project/{project}") for item in active]
