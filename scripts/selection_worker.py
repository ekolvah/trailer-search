#!/usr/bin/env python3
"""Runs one `trailer_search` version over a request set, in a process of its own.

`scripts/compare_trailers.py` starts it with the version's sources in `PYTHONPATH` and
reads one JSON object from stdout: `results`, or `error` with exit status 1.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any


def describe_error(exc: BaseException) -> str:
    """Type and `file:line` only: the text of an exception may quote a request."""
    frame = exc.__traceback__
    while frame is not None and frame.tb_next is not None:
        frame = frame.tb_next
    if frame is None:
        return type(exc).__name__
    name = Path(frame.tb_frame.f_code.co_filename).name
    return f"{type(exc).__name__} at {name}:{frame.tb_lineno}"


def _failure(exc: Exception, index: int | None = None) -> dict[str, Any]:
    return {
        "error": {"index": index, "where": describe_error(exc), "message": str(exc)}
    }


def run(path: str) -> dict[str, Any]:
    try:
        # Must precede `eval_trailers`, which puts the working tree's `src` first in
        # `sys.path`: a package already loaded stays the one from `PYTHONPATH`.
        from trailer_search import find_trailer  # noqa: I001

        from scripts.eval_trailers import FrozenRetriever, load_golden_set

        cases = load_golden_set(path, allow_unlabelled=True)
    except Exception as exc:
        return _failure(exc)
    results = []
    for index, case in enumerate(cases):
        try:
            pick = find_trailer(case.film, FrozenRetriever(case.candidates))
            relevant = [
                c.video_id
                for c in case.candidates
                if find_trailer(case.film, FrozenRetriever([c])).video_id == c.video_id
            ]
        except Exception as exc:
            return _failure(exc, index)
        results.append(
            {
                "video_id": pick.video_id,
                "title": pick.title,
                "confidence": pick.confidence,
                "reason": pick.reason,
                "relevant": relevant,
            }
        )
    return {"results": results}


if __name__ == "__main__":
    outcome = run(sys.argv[1])
    print(json.dumps(outcome, ensure_ascii=False))
    sys.exit(1 if "error" in outcome else 0)
