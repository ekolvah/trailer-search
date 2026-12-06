## 0. Delivery start

- [x] 0.1 Run `agent-process start_change require-trailer-evidence --planner Claude --implementer Claude` (tracking issue 19), then `EnterWorktree` into the path it prints

## 1. RED

- [ ] 1.1 Add to `tests/test_strategy.py`: `test_phrase_without_trailer_evidence_not_relevant`, `test_trailer_evidence_beats_cyrillic_phrase`, `test_named_year_is_trailer_evidence`, `test_teaser_word_is_trailer_evidence` with the titles of the delta scenarios
- [ ] 1.2 Add `test_never_give_up_film` (`@pytest.mark.live`) to `tests/test_live_ytdlp.py`
- [ ] 1.3 Run `agent-process check_red tests/test_strategy.py::test_phrase_without_trailer_evidence_not_relevant tests/test_strategy.py::test_trailer_evidence_beats_cyrillic_phrase` and commit RED with these ticks (`test_named_year_is_trailer_evidence` and `test_teaser_word_is_trailer_evidence` already pass: they guard the year and teaser branches)

## 2. Trailer evidence in relevance

- [ ] 2.1 Design 2: add `title_years` to `text.py` with a unit test in `tests/test_text.py`, and make `title_year_matches` use it. Verify: `python -m pytest tests/test_text.py -q`
- [ ] 2.2 Design 1–2: in `_relevant` reject a matched candidate whose normalized title (`" ".join(cand_tokens)`) contains no `_TRAILER_WORDS`/`_TEASER_WORDS` word as a substring and whose title has no `title_years`; leave `_trailer_signal` unchanged; update the class docstring's relevance item. Verify: `python -m pytest tests/test_strategy.py -q`
- [ ] 2.3 Verify live: `python -m pytest -m live tests/test_live_ytdlp.py::test_never_give_up_film -q -s`
- [ ] 2.4 Commit the group with its ticks

## 3. Verify

- [ ] 3.1 Run `/simplify` and commit its edits
- [ ] 3.2 Run `openspec validate --strict --all`
- [ ] 3.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`

## 4. Deliver

- [ ] 4.1 Run `agent-process archive_change require-trailer-evidence`, then `gh pr create --title "fix: require-trailer-evidence" --body-file <report>` (report names issue 19 as a plain reference), then `gh pr merge <PR> --auto --squash`
- [ ] 4.2 Run `agent-process wait_for_pr <PR>` and handle review threads per the Delivery procedure

## Scenario → test map

| Scenario | Test |
|---|---|
| No relevant candidate | `tests/test_strategy.py::test_no_relevant_candidate` |
| Other year excludes a candidate | `tests/test_strategy.py::test_other_year_excluded` |
| Film year among several years admits a candidate | `tests/test_text.py::test_title_with_film_year_and_other_year_matches` |
| Release year admits a candidate | `tests/test_strategy.py::test_release_year_admitted` |
| Edition suffix of the original title is ignored | `tests/test_strategy.py::test_edition_suffix_ignored` |
| Interspersed sequel number | `tests/test_strategy.py::test_sequel_number_skipped` |
| A year is not skipped as a sequel number | `tests/test_strategy.py::test_year_not_skipped` |
| Season candidate passes despite a later year | `tests/test_strategy.py::test_season_candidate_passes_later_year` |
| Season keeps rejecting an earlier year | `tests/test_strategy.py::test_season_rejects_earlier_year` |
| Title phrase without trailer evidence is not relevant | `tests/test_strategy.py::test_phrase_without_trailer_evidence_not_relevant` |
| Trailer evidence beats a Cyrillic phrase match | `tests/test_strategy.py::test_trailer_evidence_beats_cyrillic_phrase` |
| A named year is trailer evidence | `tests/test_strategy.py::test_named_year_is_trailer_evidence` |
| A teaser word is trailer evidence | `tests/test_strategy.py::test_teaser_word_is_trailer_evidence` |
| Live film trailer for Никогда не сдавайся | `tests/test_live_ytdlp.py::test_never_give_up_film` |
