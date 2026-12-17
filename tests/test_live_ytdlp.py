"""Live yt-dlp search on YouTube; excluded from CI by `addopts`, run with `-m live` (design 10)."""

from __future__ import annotations

import logging
import time

import pytest

from trailer_search import FilmProfile, find_trailer
from trailer_search.strategy import HeuristicStrategy
from trailer_search.text import (
    has_cyrillic,
    normalize_title,
    title_is_series,
    title_season,
    title_years,
)
from trailer_search.ytdlp import YtDlpRetriever


@pytest.mark.live
def test_beast_russian_trailer(caplog: pytest.LogCaptureFixture) -> None:
    retriever = YtDlpRetriever(socket_timeout=4)
    started = time.monotonic()
    with caplog.at_level(logging.INFO, logger="trailer_search"):
        pick = find_trailer(FilmProfile("Зверь", "The Beast", 2026), retriever)
    elapsed = time.monotonic() - started
    print(f"pick={pick} elapsed={elapsed:.2f}s")
    assert (
        pick.title is not None and has_cyrillic(pick.title) and "Зверь" in pick.title
    ), pick
    assert elapsed < retriever.deadline_s, elapsed
    warnings = [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]
    assert not warnings, warnings


@pytest.mark.live
def test_gentlemen_season_2() -> None:
    pick = find_trailer(
        FilmProfile("Джентльмены", "The Gentlemen", 2024, season=2),
        YtDlpRetriever(socket_timeout=4),
    )
    print(f"pick={pick}")
    assert pick.title is not None and has_cyrillic(pick.title), pick
    assert title_season(pick.title) == 2, pick
    assert "fallback" not in pick.reason, pick


@pytest.mark.live
def test_ogon_series() -> None:
    pick = find_trailer(
        FilmProfile("Огонь", "Огонь", 2025, series=True),
        YtDlpRetriever(socket_timeout=4),
    )
    print(f"pick={pick}")
    assert pick.title is not None and "Огонь" in pick.title, pick
    assert title_is_series(pick.title), pick


@pytest.mark.live
def test_heartland_film() -> None:
    pick = find_trailer(
        FilmProfile("Хартленд", "Heartland", 2026, series=False),
        YtDlpRetriever(socket_timeout=4),
    )
    print(f"pick={pick}")
    assert pick.title is not None and has_cyrillic(pick.title), pick
    assert not title_is_series(pick.title), pick


@pytest.mark.live
def test_never_give_up_film() -> None:
    pick = find_trailer(
        FilmProfile("Никогда не сдавайся", "Serangan Balik", 2026, series=False),
        YtDlpRetriever(socket_timeout=4),
    )
    print(f"pick={pick}")
    assert pick.video_id != "SVw0YMdQ7es", pick
    if pick.title is not None:
        title = normalize_title(pick.title)
        words = HeuristicStrategy._EVIDENCE_WORDS  # pylint: disable=protected-access
        assert any(w in title for w in words) or title_years(pick.title), pick


@pytest.mark.live
def test_careless_series() -> None:
    pick = find_trailer(
        FilmProfile("Беспечный", "Careless", 2026, series=True),
        YtDlpRetriever(socket_timeout=4),
    )
    print(f"pick={pick}")
    assert pick.video_id != "6J33sCZ1Yo0", pick


@pytest.mark.live
def test_russian_titles_untranslated() -> None:
    candidates = YtDlpRetriever(socket_timeout=4).search_candidates(
        FilmProfile(
            "Химкинские ведьмы", "Химкинские ведьмы", 2025, season=2, series=True
        )
    )
    print(f"candidates={candidates}")
    titles = {
        c.video_id: c.title
        for c in candidates
        if c.video_id in {"1XL4V3Am-Ec", "l10ru6RiUtY"}
    }
    assert titles, candidates
    assert all(has_cyrillic(t) for t in titles.values()), titles
