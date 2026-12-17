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

    def candidate(self, video_id: str) -> str:
        for index, cand in enumerate(self.case.candidates):
            if cand.video_id == video_id:
                return f"№{index}" if self.private else f"`{video_id}` {cand.title}"
        raise KeyError(video_id)


@dataclass(frozen=True)
class Selection:
    """What one version made of one request."""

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


@dataclass(frozen=True)
class Version:
    name: str
    src: Path


# ── comparison ────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class Difference:
    """Report lines of one request, per section; an empty list keeps it out."""

    regressions: list[str]
    improvements: list[str]
    needs_label: list[str]
    changed: list[str]
    lost: list[str]
    gained: list[str]


_SECTIONS = (
    ("Regressions", "regressions"),
    ("Improvements", "improvements"),
    ("Needs a label", "needs_label"),
    ("Changed picks", "changed"),
    ("Lost candidates", "lost"),
    ("Gained candidates", "gained"),
)


def _pick_change(request: Request, base: Selection, head: Selection) -> list[str]:
    if base.video_id == head.video_id:
        return []
    if request.private:
        was, now = (
            "no pick" if s.video_id is None else request.candidate(s.video_id)
            for s in (base, head)
        )
        return [f"{was} → {now}"]
    return [
        f"{side}: "
        + ("no pick" if s.video_id is None else f"`{s.video_id}` {s.title}")
        + f", confidence {s.confidence}, {s.reason}"
        for side, s in (("base", base), ("head", head))
    ]


def _verdict(
    request: Request, base: Selection, head: Selection
) -> tuple[list[str], list[str]]:
    """Regressions and improvements of a labelled request."""
    case = request.case
    worse: list[str] = []
    better: list[str] = []
    was, now = (classify(case.correct, s.video_id) for s in (base, head))
    if score([was]) != score([now]):
        (worse if score([now]) < score([was]) else better).append(f"{was} → {now}")
    for kind, ids, on_lost, on_gained in (
        ("accepted", _accept_set(case.correct), worse, better),
        ("trap", set(case.trap), better, worse),
    ):
        for cand in case.candidates:
            if cand.video_id not in ids:
                continue
            text = request.candidate(cand.video_id)
            if cand.video_id in base.relevant - head.relevant:
                on_lost.append(f"{kind} candidate no longer relevant: {text}")
            if cand.video_id in head.relevant - base.relevant:
                on_gained.append(f"{kind} candidate became relevant: {text}")
    return worse, better


def compare_request(request: Request, base: Selection, head: Selection) -> Difference:
    labelled = request.case.labelled
    changed = _pick_change(request, base, head)
    worse, better = _verdict(request, base, head) if labelled else ([], [])
    pool = [c.video_id for c in request.case.candidates]
    lost = base.relevant - head.relevant
    gained = head.relevant - base.relevant
    return Difference(
        regressions=worse,
        improvements=better,
        needs_label=["the pick changed"] if changed and not labelled else [],
        changed=changed,
        lost=[request.candidate(v) for v in pool if v in lost],
        gained=[request.candidate(v) for v in pool if v in gained],
    )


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
    listed = False
    for title, field in _SECTIONS:
        entries = [(r, getattr(d, field)) for r, d in differences if getattr(d, field)]
        if not entries:
            continue
        listed = True
        lines += ["", f"## {title} ({len(entries)})", ""]
        for request, details in entries:
            lines.append(f"- {request.label}")
            lines += [f"  - {detail}" for detail in details]
    if not listed:
        lines += ["", "No differences"]
    failed = any(d.regressions or d.needs_label for _, d in differences)
    return "\n".join(lines), 3 if failed else 0


# ── running the versions ──────────────────────────────────────────────────────


def _git(*args: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, check=False)


def _resolve(ref: str) -> str:
    done = _git("rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}")
    if done.returncode:
        raise ComparisonError(
            f"cannot resolve ref {ref!r}: {done.stderr.decode(errors='replace').strip()}"
        )
    return done.stdout.decode().strip()


def _version(ref: str | None, target: Path) -> Version:
    """The working tree, or the package of `ref` unpacked into `target`."""
    if ref is None:
        return Version(f"working tree (at {_resolve('HEAD')[:7]})", SRC)
    sha = _resolve(ref)
    name = f"{ref} ({sha[:7]})"
    done = _git("archive", "--format=tar", sha, "src/trailer_search")
    if done.returncode:
        raise ComparisonError(
            f"cannot read version {name}: {done.stderr.decode(errors='replace').strip()}"
        )
    with tarfile.open(fileobj=BytesIO(done.stdout)) as archive:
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
    return [Request(r.link, r.case, private=True) for r in loaded]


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
