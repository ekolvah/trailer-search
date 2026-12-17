#!/usr/bin/env python3
"""Compares two versions of `trailer_search` over the same frozen candidate pools."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from scripts.eval_trailers import GOLDEN_PATH, GoldenCase
from scripts.lampa_requests import HttpGet, http_get

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"

__all__ = ["GOLDEN_PATH"]


@dataclass(frozen=True)
class Request:
    label: str
    case: GoldenCase
    private: bool = False


@dataclass(frozen=True)
class Selection:
    video_id: str | None
    title: str | None
    confidence: float
    reason: str
    relevant: frozenset[str]


@dataclass(frozen=True)
class ComparedSet:
    name: str
    requests: list[Request]
    base: list[Selection]
    head: list[Selection]


def compare_request(request: Request, base: Selection, head: Selection) -> object:
    raise NotImplementedError


def build_report(
    base: str, head: str, sets: list[ComparedSet], *, golden_only: bool = False
) -> tuple[str, int]:
    raise NotImplementedError


def main(argv: list[str] | None = None, *, get: HttpGet = http_get) -> int:
    raise NotImplementedError
