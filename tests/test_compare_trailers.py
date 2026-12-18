"""Comparison of two `trailer_search` versions over synthetic request sets."""

from __future__ import annotations

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.error import HTTPError

import pytest

from scripts import compare_trailers
from scripts.compare_trailers import (
    ComparedSet,
    Request,
    Selection,
    build_report,
    main,
)
from scripts.eval_trailers import GoldenCase
from trailer_search import Candidate, FilmProfile

BASE = ["--base", "HEAD"]
# Every text and id of the Lampa film carries one of these.
MARKERS = ("ZETAFILM", "ZETAORIG", "zetavid", "ZETATITLE", "ZETACHAN", "ZETADESC")


# ── in-memory versions ────────────────────────────────────────────────────────


def _request(
    correct: list[str] | None = None, *, labelled: bool = True, seen: str = ""
) -> Request:
    case = GoldenCase(
        film=FilmProfile("Гнев", "Man on Fire", 2026),
        correct=correct,
        candidates=[Candidate(v, f"title {v}") for v in ("a", "b", "c", "t")],
        note="",
        trap=["t"],
        labelled=labelled,
    )
    return Request(label="Гнев (2026)", case=case, seen=frozenset(seen))


def _selected(pick: str | None, relevant: str) -> Selection:
    return Selection(pick, 0.75, f"reason {pick}", frozenset(relevant))


def _report(request: Request, base: Selection, head: Selection) -> tuple[str, int]:
    return build_report(
        "old123", "new456", [ComparedSet("Golden set", [request], [base], [head])]
    )


def _section(text: str, title: str) -> str:
    """Body of one `## title (n)` section, empty when the report has none."""
    for part in text.split("\n## ")[1:]:
        heading, _, body = part.partition("\n")
        if heading.startswith(title):
            return body
    return ""


def test_changed_pick_listed() -> None:
    text, _ = _report(_request(["a", "b"]), _selected("a", "ab"), _selected("b", "ab"))
    assert "old123" in text and "new456" in text
    assert "1 requests, 1 labelled, 4 candidates" in text
    changed = _section(text, "Changed picks")
    assert "Гнев (2026)" in changed
    for pick in ("a", "b"):
        assert f"`{pick}` title {pick}" in changed
        assert f"reason {pick}" in changed
    assert "0.75" in changed


def test_lost_candidate_listed() -> None:
    text, _ = _report(_request(["a"]), _selected("a", "abc"), _selected("a", "ab"))
    assert not _section(text, "Changed picks")
    lost = _section(text, "Lost candidates")
    assert "Гнев (2026)" in lost and "`c` title c" in lost
    assert not _section(text, "Gained candidates")


def test_lost_accepted_candidate_is_regression() -> None:
    text, code = _report(
        _request(["a", "b"]), _selected("a", "ab"), _selected("a", "a")
    )
    assert code == 3
    assert "`b` title b" in _section(text, "Regressions")
    assert not _section(text, "Improvements")


def test_hit_to_wrong_is_regression() -> None:
    text, code = _report(_request(["a"]), _selected("a", "ab"), _selected("b", "ab"))
    assert code == 3
    assert "hit → wrong" in _section(text, "Regressions")


def test_relevant_trap_is_regression() -> None:
    text, code = _report(_request(["a"]), _selected("a", "a"), _selected("a", "at"))
    assert code == 3
    assert "`t` title t" in _section(text, "Regressions")
    assert "`t` title t" in _section(text, "Gained candidates")


def test_wrong_to_hit_is_improvement() -> None:
    text, code = _report(_request(["a"]), _selected("t", "at"), _selected("a", "a"))
    assert code == 0
    assert "wrong → hit" in _section(text, "Improvements")
    assert not _section(text, "Regressions")


def test_regression_and_improvement_in_both_lists() -> None:
    text, code = _report(
        _request(["a", "b"]), _selected("t", "abt"), _selected("a", "a")
    )
    assert code == 3
    assert "wrong → hit" in _section(text, "Improvements")
    assert "`b` title b" in _section(text, "Regressions")


@pytest.mark.parametrize(
    ("seen", "was", "now"),
    [("", "a", "b"), ("ab", "a", "b"), ("a", "b", None)],
    ids=["no-seen", "seen-to-seen", "unseen-to-nothing"],
)
def test_unlabelled_change_listed_only(seen: str, was: str, now: str | None) -> None:
    text, code = _report(
        _request(labelled=False, seen=seen), _selected(was, "ab"), _selected(now, "ab")
    )
    assert code == 0
    assert "Гнев (2026)" in _section(text, "Changed picks")
    assert not _section(text, "Regressions")
    assert not _section(text, "Needs a label")
    assert not _section(text, "Improvements")


def test_seen_pick_lost() -> None:
    text, code = _report(
        _request(labelled=False, seen="a"), _selected("a", "ab"), _selected(None, "")
    )
    assert code == 3
    assert "Гнев (2026)" in _section(text, "Regressions")


def test_seen_to_unseen_needs_label() -> None:
    text, code = _report(
        _request(labelled=False, seen="a"), _selected("a", "ab"), _selected("b", "ab")
    )
    assert code == 3
    assert "Гнев (2026)" in _section(text, "Needs a label")
    assert not _section(text, "Regressions")


@pytest.mark.parametrize("was", [None, "b"], ids=["from-nothing", "from-unseen"])
def test_seen_video_becomes_pick(was: str | None) -> None:
    text, code = _report(
        _request(labelled=False, seen="a"), _selected(was, "ab"), _selected("a", "ab")
    )
    assert code == 0
    assert "Гнев (2026)" in _section(text, "Improvements")
    assert not _section(text, "Needs a label")


def test_label_overrides_seen() -> None:
    text, code = _report(
        _request(["a"], seen="b"), _selected("a", "ab"), _selected("b", "ab")
    )
    assert code == 3
    assert "hit → wrong" in _section(text, "Regressions")
    assert not _section(text, "Improvements")


def test_unlabelled_lost_candidate_exits_zero() -> None:
    text, code = _report(
        _request(labelled=False), _selected("a", "abt"), _selected("a", "a")
    )
    assert code == 0
    lost = _section(text, "Lost candidates")
    assert "`b` title b" in lost and "`t` title t" in lost
    assert not _section(text, "Needs a label")


# ── the command ───────────────────────────────────────────────────────────────


def _golden() -> dict[str, Any]:
    return {
        "film": {"ru_title": "Гнев", "original_title": "Man on Fire", "year": 2026},
        "correct": ["abc"],
        "candidates": [{"video_id": "abc", "title": "Гнев 2026 русский трейлер"}],
        "note": "",
    }


def _lampa_item(item_id: str = "item-1") -> dict[str, Any]:
    return {
        "id": item_id,
        "status": "ACTIVE",
        "datasetId": "ds",
        "input": {
            "film": {
                "ru_title": "Фильм ZETAFILM",
                "original_title": "ZETAORIG",
                "year": 2026,
                "series": False,
            },
            "candidates": [
                {
                    "video_id": f"zetavid{n}",
                    "title": f"Фильм ZETAFILM 2026 русский трейлер ZETATITLE{n}",
                    "channel": "ZETACHAN",
                    "description": "ZETADESC",
                }
                for n in range(2)
            ],
        },
        "expectedOutput": None,
    }


@pytest.fixture(autouse=True)
def golden(write: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(compare_trailers, "GOLDEN_PATH", Path(write([_golden()])))


@pytest.fixture
def working_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Callable[[str], None]:
    """Points the working tree at a copy of the package with another `find_trailer`."""

    def _patch(body: str) -> None:
        src = tmp_path / "src"
        package = src / "trailer_search"
        shutil.copytree(compare_trailers.SRC / "trailer_search", package)
        with (package / "__init__.py").open("a", encoding="utf-8") as init:
            init.write("\n_real = find_trailer\n\n")
            init.write(f"def find_trailer(profile, retriever):\n{body}")
        monkeypatch.setattr(compare_trailers, "SRC", src)

    return _patch


def _assert_private(captured: Any) -> None:
    for marker in MARKERS:
        assert marker not in captured.out
        assert marker not in captured.err


def test_identical_versions(langfuse: Any, capsys: pytest.CaptureFixture[str]) -> None:
    get = langfuse([_lampa_item()])
    assert main(["--base", "HEAD", "--head", "HEAD"], get=get) == 0
    captured = capsys.readouterr()
    assert "No differences" in captured.out
    assert "1 requests, 0 labelled, 2 candidates" in captured.out
    _assert_private(captured)


def test_golden_only_says_so(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    assert main([*BASE, "--golden-only"]) == 0
    out = capsys.readouterr().out
    assert "Lampa requests were not checked" in out
    assert "1 requests, 1 labelled, 1 candidates" in out


def test_lampa_report_has_no_content(
    langfuse: Any,
    working_tree: Callable[[str], None],
    capsys: pytest.CaptureFixture[str],
) -> None:
    working_tree(
        "    pool = [c for c in retriever.search_candidates(profile)"
        ' if c.video_id != "zetavid0"]\n'
        "    return HeuristicStrategy().pick(profile, pool)\n"
    )
    item = {**_lampa_item(), "expectedOutput": {"seen": ["zetavid0"]}}
    assert main(BASE, get=langfuse([item])) == 3
    captured = capsys.readouterr()
    link = "https://cloud.langfuse.com/project/proj/datasets/ds/items/item-1"
    needs_label = _section(captured.out, "Needs a label")
    assert link in needs_label and "seen → unseen" in needs_label
    changed = _section(captured.out, "Changed picks")
    assert link in changed and "№0 → №1" in changed
    lost = _section(captured.out, "Lost candidates")
    assert link in lost and "№0" in lost
    _assert_private(captured)


@pytest.mark.parametrize("failure", ["item", "version", "comparison"])
def test_lampa_failure_has_no_content(
    failure: str,
    langfuse: Any,
    request: pytest.FixtureRequest,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    item = _lampa_item("item-7")
    if failure == "item":
        item["expectedOutput"] = {"correct": "zetavid9"}
    elif failure == "version":
        request.getfixturevalue("working_tree")(
            '    if "ZETAFILM" in profile.ru_title:\n'
            "        raise RuntimeError(profile.ru_title)\n"
            "    return _real(profile, retriever)\n"
        )
    else:
        real = compare_trailers.compare_request

        def broken(subject: Request, base: Selection, head: Selection) -> Any:
            if subject.private:
                raise KeyError(subject.case.candidates[0].video_id)
            return real(subject, base, head)

        monkeypatch.setattr(compare_trailers, "compare_request", broken)
    assert main(BASE, get=langfuse([item])) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "item-7" in captured.err
    errors = {
        "item": "GoldenSetError",
        "version": "RuntimeError",
        "comparison": "KeyError",
    }
    assert errors[failure] in captured.err
    assert ".py:" in captured.err
    _assert_private(captured)


def test_unknown_ref_exits_two(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--base", "no-such-ref", "--golden-only"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "no-such-ref" in captured.err


@pytest.mark.parametrize("corruption", ["missing", "broken", "format"])
def test_corrupt_set_exits_two(
    corruption: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    path = tmp_path / "corrupt.json"
    if corruption != "missing":
        text = "[{" if corruption == "broken" else '[{"correct": null}]'
        path.write_text(text, encoding="utf-8")
    monkeypatch.setattr(compare_trailers, "GOLDEN_PATH", path)
    assert main([*BASE, "--golden-only"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "golden set" in captured.err


@pytest.mark.parametrize("cause", ["absent", "empty", "http", "no-items", "repeated"])
def test_lampa_unavailable(
    cause: str,
    langfuse: Any,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def unauthorized(url: str, headers: Any) -> bytes:
        raise HTTPError(url, 401, "Unauthorized", headers, None)

    pages: dict[str, list[Any]] = {
        "no-items": [],
        "repeated": [[_lampa_item()], [_lampa_item()]],
    }
    get = langfuse(*pages.get(cause, [[_lampa_item()]]))
    if cause == "absent":
        monkeypatch.delenv("LANGFUSE_SECRET_KEY")
    elif cause == "empty":
        monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "")
    elif cause == "http":
        get = unauthorized
    assert main(BASE, get=get) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "Lampa" in captured.err


def test_project_id_as_public_key_exits_two(
    langfuse: Any, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    get = langfuse([_lampa_item()])
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "proj")
    assert main(BASE, get=get) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "LANGFUSE_PUBLIC_KEY" in captured.err


def test_version_that_fails_exits_two(
    working_tree: Callable[[str], None], capsys: pytest.CaptureFixture[str]
) -> None:
    working_tree("    raise RuntimeError(profile.ru_title)\n")
    assert main([*BASE, "--golden-only"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "working tree" in captured.err
    assert "RuntimeError" in captured.err and "Гнев" in captured.err
