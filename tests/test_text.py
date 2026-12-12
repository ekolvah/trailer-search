"""Title helpers ported from kinozal_scraper `text_utils` (40cd99d)."""

from __future__ import annotations

import pytest

from trailer_search.text import (
    has_cyrillic,
    normalize_title,
    title_is_film,
    title_tokens,
    title_year_matches,
    title_years,
)


def test_normalize_strips_punctuation_and_lowercases() -> None:
    assert normalize_title("Dune: Part Two!") == "dune part two"


def test_normalize_keeps_cyrillic() -> None:
    assert "волк" in normalize_title("Волк, 2025")


def test_has_cyrillic_true_for_russian() -> None:
    assert has_cyrillic("Волк трейлер")


def test_has_cyrillic_false_for_latin() -> None:
    assert not has_cyrillic("The Wolf trailer")


def test_title_without_year_matches_any_year() -> None:
    assert title_year_matches("Dune Official Trailer", 2021)


def test_title_with_film_year_matches() -> None:
    assert title_year_matches("Dune 2021 Trailer", 2021)


def test_title_with_other_year_does_not_match() -> None:
    assert not title_year_matches("Dune 2024 Trailer", 2021)


def test_title_with_year_before_does_not_match() -> None:
    assert not title_year_matches("Dune 2020 Trailer", 2021)


def test_title_with_film_year_and_other_year_matches() -> None:
    assert title_year_matches("Dune 2021 vs 1984", 2021)


def test_title_years_names_standalone_years() -> None:
    assert title_years("Dune 2021 vs 1984 (4K) 20210") == {2021, 1984}


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Новичок (2025) Трейлер фильма", True),
        ("ТИЗЕР ФИЛЬМА", True),
        ("Беспечный возраст - Русский Трейлер (Фильм, 2026)", True),
        ("Quiet Place (2024 Movie)", True),
        ("Зверополис трейлер мультфильма", False),
        ("Quiet Film 2012 Fan Edit", False),
        ("Careless | Trailer | b00mdone Films", False),
    ],
)
def test_title_is_film(title: str, expected: bool) -> None:
    assert title_is_film(title) is expected


def test_title_tokens() -> None:
    assert title_tokens("Careless | Official Trailer") == [
        ("careless", False),
        ("official", False),
        ("trailer", True),
    ]
