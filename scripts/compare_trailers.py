#!/usr/bin/env python3
"""Compares two versions of `trailer_search` over the same frozen candidate pools.

Run from the repository root:

    python -m scripts.compare_trailers                # origin/main vs the working tree
    python -m scripts.compare_trailers --base v0.3.0 --head v0.3.1 --golden-only

Exit status: 0 nothing got worse, 3 a regression or a request that needs a label,
2 the comparison itself failed. Lampa requests are private and CI logs are public, so
about them only the dataset item and candidate indexes are printed.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from scripts.eval_trailers import (
    GOLDEN_PATH,
    GoldenCase,
    _accept_set,
    _ensure_utf8_stdout,
    classify,
    load_golden_set,
    score,
)
from scripts.lampa_requests import (
    HttpGet,
    LampaSetError,
    http_get,
    load_lampa_requests,
)
from scripts.selection_worker import describe_error

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"


class ComparisonError(Exception):
    """A stage failed; the text names it and holds no Lampa request content."""


@dataclass(frozen=True)
class Request:
    label: str
    case: GoldenCase
    private: bool = False
    # Videos watched without a complaint; they judge an unlabelled request.
    seen: frozenset[str] = frozenset()

    def candidate(self, video_id: str) -> str:
        for index, cand in enumerate(self.case.candidates):
            if cand.video_id == video_id:
                return f"№{index}" if self.private else f"`{video_id}` {cand.title}"
        raise KeyError(video_id)


@dataclass(frozen=True)
class Selection:
    """What one version made of one request."""

    video_id: str | None
    confidence: float
    reason: str
    relevant: frozenset[str]


@dataclass(frozen=True)
class ComparedSet:
    name: str
    requests: list[Request]
    base: list[Selection]
    head: list[Selection]


@dataclass(frozen=True)
class Version:
    name: str
    src: Path


# ── comparison ────────────────────────────────────────────────────────────────


# Report sections in display order, each with the lines of one request.
Difference = dict[str, list[str]]


def _pick_change(request: Request, base: Selection, head: Selection) -> list[str]:
    if base.video_id == head.video_id:
        return []
    was, now = (
        "no pick" if s.video_id is None else request.candidate(s.video_id)
        for s in (base, head)
    )
    if request.private:
        return [f"{was} → {now}"]
    return [
        f"base: {was}, confidence {base.confidence}, {base.reason}",
        f"head: {now}, confidence {head.confidence}, {head.reason}",
    ]


def _verdict(
    request: Request,
    picks: tuple[str | None, str | None],
    lost: list[str],
    gained: list[str],
) -> tuple[list[str], list[str]]:
    """Regressions and improvements of a labelled request."""
    case = request.case
    worse: list[str] = []
    better: list[str] = []
    was, now = (classify(case.correct, video_id) for video_id in picks)
    if score([was]) != score([now]):
        (worse if score([now]) < score([was]) else better).append(f"{was} → {now}")
    for kind, ids, on_lost, on_gained in (
        ("accepted", _accept_set(case.correct), worse, better),
        ("trap", set(case.trap), better, worse),
    ):
        for moved, change, out in (
            (lost, "no longer relevant", on_lost),
            (gained, "became relevant", on_gained),
        ):
            out += [
                f"{kind} candidate {change}: {request.candidate(v)}"
                for v in moved
                if v in ids
            ]
    return worse, better


def _seen_verdict(
    seen: frozenset[str], picks: tuple[str | None, str | None]
) -> Difference:
    """Verdict of an unlabelled request whose pick changed, by its seen videos."""
    was, now = (
        "no pick" if v is None else "seen" if v in seen else "unseen" for v in picks
    )
    change = [f"{was} → {now}"]
    if was == "seen" and now != "seen":
        return (
            {"Regressions": change} if now == "no pick" else {"Needs a label": change}
        )
    if now == "seen" and was != "seen":
        return {"Improvements": change}
    return {}


def compare_request(request: Request, base: Selection, head: Selection) -> Difference:
    labelled = request.case.labelled
    changed = _pick_change(request, base, head)
    pool = [c.video_id for c in request.case.candidates]
    lost = [v for v in pool if v in base.relevant - head.relevant]
    gained = [v for v in pool if v in head.relevant - base.relevant]
    picks = (base.video_id, head.video_id)
    worse, better = _verdict(request, picks, lost, gained) if labelled else ([], [])
    seen = {} if labelled or not changed else _seen_verdict(request.seen, picks)
    return {
        "Regressions": worse + seen.get("Regressions", []),
        "Improvements": better + seen.get("Improvements", []),
        "Needs a label": seen.get("Needs a label", []),
        "Changed picks": changed,
        "Lost candidates": [request.candidate(v) for v in lost],
        "Gained candidates": [request.candidate(v) for v in gained],
    }


def _compare_set(compared: ComparedSet) -> list[tuple[Request, Difference]]:
    out = []
    for request, base, head in zip(
        compared.requests, compared.base, compared.head, strict=True
    ):
        try:
            out.append((request, compare_request(request, base, head)))
        except Exception as exc:
            raise ComparisonError(
                f"comparing {request.label}: {describe_error(exc)}"
            ) from None
    return out


def build_report(
    base: str, head: str, sets: list[ComparedSet], *, golden_only: bool = False
) -> tuple[str, int]:
    """Markdown report and exit status, 0 or 3."""
    lines = ["# Trailer selection comparison", "", f"- Base: {base}", f"- Head: {head}"]
    for compared in sets:
        cases = [r.case for r in compared.requests]
        lines.append(
            f"- {compared.name}: {len(cases)} requests, "
            f"{sum(c.labelled for c in cases)} labelled, "
            f"{sum(len(c.candidates) for c in cases)} candidates"
        )
    if golden_only:
        lines.append("- Lampa requests were not checked (`--golden-only`)")
    differences = [pair for compared in sets for pair in _compare_set(compared)]
    sections: dict[str, list[tuple[str, list[str]]]] = {}
    for request, difference in differences:
        for title, details in difference.items():
            entries = sections.setdefault(title, [])
            if details:
                entries.append((request.label, details))
    for title, entries in sections.items():
        if entries:
            lines += ["", f"## {title} ({len(entries)})", ""]
        for label, details in entries:
            lines += [f"- {label}", *(f"  - {detail}" for detail in details)]
    if not any(sections.values()):
        lines += ["", "No differences"]
    failed = sections.get("Regressions") or sections.get("Needs a label")
    return "\n".join(lines), 3 if failed else 0


# ── running the versions ──────────────────────────────────────────────────────


def _git(failure: str, *args: str) -> bytes:
    done = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=False)
    if done.returncode:
        stderr = done.stderr.decode(errors="replace").strip()
        raise ComparisonError(f"{failure}: {stderr}")
    return done.stdout


def _resolve(ref: str) -> str:
    args = ("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")
    return _git(f"cannot resolve ref {ref!r}", *args).decode().strip()


def _version(ref: str | None, target: Path) -> Version:
    """The working tree, or the package of `ref` unpacked into `target`."""
    if ref is None:
        return Version(f"working tree (at {_resolve('HEAD')[:7]})", SRC)
    sha = _resolve(ref)
    name = f"{ref} ({sha[:7]})"
    args = ("archive", "--format=tar", sha, "src/trailer_search")
    packed = _git(f"cannot read version {name}", *args)
    with tarfile.open(fileobj=BytesIO(packed)) as archive:
        archive.extractall(target, filter="data")
    return Version(name, target / "src")


def _run_version(
    version: Version, path: Path, requests: list[Request]
) -> list[Selection]:
    done = subprocess.run(
        [sys.executable, "-m", "scripts.selection_worker", str(path)],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(version.src), "PYTHONUTF8": "1"},
        capture_output=True,
        check=False,
    )
    stage = f"version {version.name} failed"
    try:
        answer: dict[str, Any] = json.loads(done.stdout)
    except ValueError:
        raise ComparisonError(
            f"{stage}: exit status {done.returncode} without a result"
        ) from None
    if "error" in answer:
        error = answer["error"]
        on = "" if error["index"] is None else f" on {requests[error['index']].label}"
        private = any(r.private for r in requests)
        text = "" if private else f": {error['message']}"
        raise ComparisonError(f"{stage}{on}: {error['where']}{text}")
    return [
        Selection(**{**row, "relevant": frozenset(row["relevant"])})
        for row in answer["results"]
    ]


# ── the command ───────────────────────────────────────────────────────────────


def _golden_requests() -> list[Request]:
    try:
        cases = load_golden_set(GOLDEN_PATH)
    except (OSError, ValueError) as exc:
        raise ComparisonError(f"golden set: {exc}") from None
    return [Request(f"{c.film.ru_title} ({c.film.year})", c) for c in cases]


def _lampa_requests(get: HttpGet, path: Path) -> list[Request]:
    """Reads the dataset once and leaves it in `path` for both versions."""
    try:
        loaded = load_lampa_requests(os.environ, get)
    except LampaSetError as exc:
        raise ComparisonError(f"Lampa set: {exc}") from None
    except Exception as exc:
        raise ComparisonError(f"Lampa set: {describe_error(exc)}") from None
    path.write_text(json.dumps([r.raw for r in loaded]), encoding="utf-8")
    return [Request(r.link, r.case, private=True, seen=r.seen) for r in loaded]


def _compare(
    base_ref: str, head_ref: str | None, get: HttpGet | None
) -> tuple[str, int]:
    """Without `get` only the golden set is compared."""
    with TemporaryDirectory() as tmp:
        base = _version(base_ref, Path(tmp) / "base")
        head = _version(head_ref, Path(tmp) / "head")
        inputs = [("Golden set", Path(GOLDEN_PATH), _golden_requests())]
        if get is not None:
            lampa = Path(tmp) / "lampa.json"
            inputs.append(("Lampa requests", lampa, _lampa_requests(get, lampa)))
        sets = [
            ComparedSet(
                name,
                requests,
                _run_version(base, path, requests),
                _run_version(head, path, requests),
            )
            for name, path, requests in inputs
        ]
        return build_report(base.name, head.name, sets, golden_only=get is None)


def main(argv: list[str] | None = None, *, get: HttpGet = http_get) -> int:
    _ensure_utf8_stdout()
    parser = argparse.ArgumentParser(
        prog="python -m scripts.compare_trailers",
        description="Compare two versions of the trailer selection.",
    )
    parser.add_argument("--base", default="origin/main", help="git ref of the base")
    parser.add_argument("--head", help="git ref of the head (default: working tree)")
    parser.add_argument(
        "--golden-only", action="store_true", help="skip the private Lampa set"
    )
    args = parser.parse_args(argv)
    try:
        text, status = _compare(args.base, args.head, None if args.golden_only else get)
    except ComparisonError as exc:
        print(f"comparison failed: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"comparison failed: {describe_error(exc)}", file=sys.stderr)
        return 2
    print(text)
    return status


if __name__ == "__main__":
    sys.exit(main())
