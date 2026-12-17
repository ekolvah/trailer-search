"""Trailer selection over a candidate pool, ported from kinozal_scraper
`trailer_strategy.py` (40cd99d) without `FirstResultStrategy`."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Protocol

from trailer_search.text import (
    YEAR_PATTERN,
    has_cyrillic,
    normalize_title,
    title_is_film,
    title_is_series,
    title_season,
    title_tokens,
    title_year_matches,
    title_years,
)

logger = logging.getLogger(__name__)


def _contains_phrase(haystack: str, phrase: str) -> bool:
    """Word-boundary containment of an already normalized phrase."""
    return bool(re.search(rf"\b{re.escape(phrase)}\b", haystack))


def _is_sequel_number(token: str) -> bool:
    """A standalone sequel number, not a four-digit year (years discriminate in
    `title_year_matches` and must not be skipped)."""
    return token.isdigit() and not re.fullmatch(YEAR_PATTERN, token)


def _title_tokens_in(
    film_tokens: list[str], cand_tokens: list[str], boundary: list[bool]
) -> bool:
    """`film_tokens` occur consecutively and in order in `cand_tokens`, allowing one
    interspersed numeric sequel token between title tokens, and end where
    `boundary[end]` is True (`boundary` has one more entry than `cand_tokens`)."""
    if not film_tokens:
        return False

    def aligns(start: int) -> bool:
        fi, ci, skipped = 0, start, False
        while fi < len(film_tokens) and ci < len(cand_tokens):
            if cand_tokens[ci] == film_tokens[fi]:
                fi += 1
                ci += 1
            elif fi > 0 and not skipped and _is_sequel_number(cand_tokens[ci]):
                skipped = True
                ci += 1
            else:
                break
        return fi == len(film_tokens) and boundary[ci]

    return any(aligns(s) for s in range(len(cand_tokens)))


@dataclass
class FilmProfile:
    """What selection knows about a film; `cast`/`director`/`genre`/`description`
    are optional metadata (cast in a candidate description breaks ties). `season`
    asks a series for that season's trailer; `year` is then the first season's year.
    `series` is True for a series, False for a film, None when unknown; a season
    implies True."""

    ru_title: str
    original_title: str
    year: int | None
    cast: list[str] = field(default_factory=list)
    director: str = ""
    genre: str = ""
    description: str = ""
    season: int | None = None
    series: bool | None = None

    def __post_init__(self) -> None:
        if self.season is None:
            return
        if self.season < 1:
            raise ValueError(f"season must be >= 1, got {self.season}")
        if self.series is False:
            raise ValueError(f"season {self.season} contradicts series=False")
        self.series = True


@dataclass
class Candidate:
    """One YouTube search result."""

    video_id: str
    title: str
    channel: str = ""
    description: str = ""
    published_at: str = ""


@dataclass
class TrailerPick:
    """Strategy decision. `video_id=None` means no pick; `title` is the picked
    candidate's title; `reason` attributes the decision."""

    video_id: str | None
    title: str | None
    confidence: float
    reason: str


class TrailerStrategy(Protocol):
    def pick(
        self, film_profile: FilmProfile, candidates: list[Candidate]
    ) -> TrailerPick: ...


class HeuristicStrategy:
    """Deterministic language-aware selection.

    1. **relevance**: the candidate title contains `ru_title` or `original_title`
       (or `original_title` without its parenthesized edition suffix) tokens in order,
       allowing one numeric sequel token and ending at a boundary (the title's end,
       punctuation, or a tail word), and its year matches a truthy profile year
       (with a season: names no year earlier than the profile year), and it carries
       trailer evidence: a trailer or teaser word, or a year; a film rejects a
       series-marked title unless its own title is marked, a series rejects a
       film-marked title.
    2. **ranking** by `(season_hit, is_ru, series_hit, cast_hits, trailer_signal)`, descending
       and stable; a pick that misses the requested season gets a `season N fallback`
       reason suffix and a WARNING.

    A unique top rank is a confident pick (0.9); equal top ranks give the first in
    order with 0.3 and an `ambiguous` reason; no relevant candidate gives no pick."""

    _MAX_CAST = 2
    _TRAILER_WORDS = ("трейлер", "trailer", "дубляж")
    _TEASER_WORDS = ("тизер", "teaser")
    _EVIDENCE_WORDS = _TRAILER_WORDS + _TEASER_WORDS
    # A word that may follow the film title without making it a longer title (design 3).
    _TAIL_RE = re.compile(
        r"\d|^(?:"
        + "|".join(
            _EVIDENCE_WORDS
            + (
                "сезон",
                "season",
                "сериал",
                "series",
                "official",
                "final",
                "официальн",
                "русск",
                "финальн",
                "новый",
                "фильм",
            )
        )
        + ")"
    )

    def pick(
        self, film_profile: FilmProfile, candidates: list[Candidate]
    ) -> TrailerPick:
        film_titles = self._film_titles(film_profile)
        # A film whose own title carries a marker keeps marked candidates (design 4).
        reject_series = film_profile.series is False and not any(
            title_is_series(t)
            for t in (film_profile.ru_title, film_profile.original_title)
        )
        relevant = [
            c
            for c in candidates
            if self._relevant(film_profile, film_titles, reject_series, c)
        ]
        if not relevant:
            return TrailerPick(None, None, 0.0, "no title+year match")
        cast = [
            n
            for n in (normalize_title(x) for x in film_profile.cast[: self._MAX_CAST])
            if n
        ]
        season = film_profile.season
        series = bool(film_profile.series)
        keys = [self._rank(c, cast, season, series) for c in relevant]
        best_key = max(keys)  # first of the top rank, as a stable descending sort
        best = relevant[keys.index(best_key)]
        tied = keys.count(best_key)
        season_hit, is_ru, _series_hit, cast_hits, _trailer = best_key
        if tied > 1:
            confidence = 0.3
            reason = f"ambiguous: {tied} candidates share top rank"
        else:
            confidence = 0.9
            reason = (
                "cast tie-break"
                if cast_hits
                else ("ru language" if is_ru else "sole match")
            )
        if season is not None and not season_hit:
            logger.warning(
                "no season %d trailer for %r; falling back to %r",
                season,
                film_profile.ru_title,
                best.title,
            )
            reason += f"; season {season} fallback"
        return TrailerPick(best.video_id, best.title, confidence, reason)

    @staticmethod
    def _film_titles(profile: FilmProfile) -> list[list[str]]:
        """Title token variants. The edition-less `original_title` variant is an equal
        alternative, not a fallback; only `original_title` is trimmed at `(` because a
        Russian parenthesis may qualify a part or season."""
        titles = [
            profile.ru_title,
            profile.original_title,
            profile.original_title.split("(")[0],
        ]
        return [normalize_title(t).split() for t in titles]

    def _relevant(
        self,
        profile: FilmProfile,
        film_titles: list[list[str]],
        reject_series: bool,
        candidate: Candidate,
    ) -> bool:
        """Title-and-year match against the `_film_titles` variants at a title
        boundary, with trailer
        evidence (a trailer or teaser word, or a year); with `reject_series`, a
        series-marked title is not relevant, and for a series a film-marked one."""
        pairs = title_tokens(candidate.title)
        cand_tokens = [t for t, _ in pairs]
        # A title ending before token i is complete unless a non-tail word follows it.
        boundary = [not spaced or bool(self._TAIL_RE.search(t)) for t, spaced in pairs]
        boundary.append(True)
        if not any(_title_tokens_in(t, cand_tokens, boundary) for t in film_titles):
            return False
        if reject_series and title_is_series(candidate.title):
            return False
        if profile.series and title_is_film(candidate.title):
            return False
        normalized = " ".join(cand_tokens)
        if not any(w in normalized for w in self._EVIDENCE_WORDS) and not title_years(
            candidate.title
        ):
            return False
        return not profile.year or title_year_matches(
            candidate.title, profile.year, at_least=profile.season is not None
        )

    def _rank(
        self, candidate: Candidate, cast: list[str], season: int | None, series: bool
    ) -> tuple[int, int, int, int, int]:
        description = normalize_title(candidate.description)
        cast_hits = sum(1 for name in cast if _contains_phrase(description, name))
        # An unmarked title counts as season 1 (design 4).
        season_hit = (
            season is not None and (title_season(candidate.title) or 1) == season
        )
        return (
            int(season_hit),
            int(has_cyrillic(candidate.title)),
            int(series and title_is_series(candidate.title)),
            cast_hits,
            self._trailer_signal(candidate),
        )

    def _trailer_signal(self, candidate: Candidate) -> int:
        """Trailer/dub words +1 each, teaser words −1 each."""
        title = normalize_title(candidate.title)
        return sum(w in title for w in self._TRAILER_WORDS) - sum(
            w in title for w in self._TEASER_WORDS
        )
