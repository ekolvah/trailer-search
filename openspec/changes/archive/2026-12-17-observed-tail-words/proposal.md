## Why

A live YouTube search on 2026-12-17 over 83 public titles (`<title> <year>` with `новый трейлер`, `HD трейлер`,
`дублированный трейлер`, `финальный трейлер`) returned right trailers that PR #35 rejects and `main` keeps:
`WW2ILkB50ws`, `lQvVPb0VB0g` (`финальный`), `oMfmNGELbVY` (`новый`), `t2g6OPDMU2s` (`фильм`). The word right after the
film title is outside the tail words, so the title counts as a longer one. With these requests in the golden set
`trailer-compare` exits 3 with three regressions.

## What Changes

- A word beginning with `финальн`, `новый` or `фильм` is a tail word. A series still rejects a film-marked title.
- The golden set gains the three requests, so the gate covers these titles.

## Standard approach

none found: a correction of this repository's own closed vocabulary, by the rule design 3 of
`series-rejects-film-marker` records for it (an observed title and a test).

## Impact

- Edited: `src/trailer_search/strategy.py`, `tests/test_strategy.py`, `tests/test_eval_baseline.py`,
  `tests/test_eval_trailers.py`, `tests/fixtures/trailer_golden.json`, `tests/fixtures/trailer_baseline.json`,
  `openspec/specs/trailer-selection/spec.md`, the archived `design.md` of `series-rejects-film-marker`.
