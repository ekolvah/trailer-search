## Why

`trailer-compare` on PR #35 (base `cead2cc`, head `6670cc3`) exits 3: two accepted candidates of the private Lampa
set are no longer relevant. In both titles the word right after the film title is `официальный` or `русский`; the
tail words of `series-rejects-film-marker` (design 3) hold `official` but neither Russian word, so the title counts
as a longer one. Reproduced by `tests/test_strategy.py::test_tail_word_keeps_candidate`.

## What Changes

- A word beginning with `официальн` or `русск` is a tail word.

## Standard approach

none found: a correction of this repository's own closed vocabulary, by the rule design 3 records for it (an
observed title and a test).

## Impact

- Edited: `src/trailer_search/strategy.py`, `tests/test_strategy.py`, `openspec/specs/trailer-selection/spec.md`,
  the archived `design.md` of `series-rejects-film-marker`.
