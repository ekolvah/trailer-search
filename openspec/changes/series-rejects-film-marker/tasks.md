## 0. Delivery start

- [x] 0.1 Run `agent-process start_change series-rejects-film-marker --planner Claude --implementer Claude` (tracking issue 29), then `EnterWorktree` into the path it prints

## 1. RED

- [x] 1.1 Add to `tests/test_strategy.py`: `test_series_rejects_film_trailer` (the scenario pool: the issue #29 title without `возраст`, so only the film marker rejects it, then `9iSjA3KsDLA`), `test_film_keeps_film_marked`, `test_longer_title_not_relevant`, `test_spin_off_title_not_relevant`, `test_tail_word_keeps_candidate` (parametrized over the scenario's nine titles)
- [x] 1.2 Add `test_careless_series` (`@pytest.mark.live`) to `tests/test_live_ytdlp.py`, shaped as `test_ogon_series`, asserting `pick.video_id != "6J33sCZ1Yo0"`
- [x] 1.3 Run `agent-process check_red tests/test_strategy.py::test_series_rejects_film_trailer tests/test_strategy.py::test_longer_title_not_relevant tests/test_strategy.py::test_spin_off_title_not_relevant` and commit RED with these ticks (`test_film_keeps_film_marked` and `test_tail_word_keeps_candidate` already pass: they guard what must not change)

## 2. Film marker for a series

- [x] 2.1 Design 1: add `title_is_film` to `text.py` with `test_title_is_film` in `tests/test_text.py`, parametrized: `Трейлер фильма`, `ТИЗЕР ФИЛЬМА`, `(Фильм, 2026)`, `(2024 Movie)` true; `трейлер мультфильма`, `Quiet Film 2012 Fan Edit`, `b00mdone Films` false. Verify: `python -m pytest tests/test_text.py -q`
- [x] 2.2 Design 2: in `_relevant` return False when `profile.series and title_is_film(candidate.title)`; update the class docstring's relevance item. Verify: `python -m pytest tests/test_strategy.py -q --deselect tests/test_strategy.py::test_longer_title_not_relevant --deselect tests/test_strategy.py::test_spin_off_title_not_relevant` (those two pass after Group 3)
- [x] 2.3 Verify live: `python -m pytest -m live tests/test_live_ytdlp.py::test_careless_series -q -s`
- [x] 2.4 Commit the group with its ticks

## 3. Title boundary

- [x] 3.1 Design 3: add `_WORD_RE` and `title_tokens` to `text.py` (with `normalize_title` built on it, `test_title_tokens` in `tests/test_text.py`); add `_TAIL_RE` from `_EVIDENCE_WORDS` to `strategy.py`; tokenize each candidate once in `_relevant` and make `_title_tokens_in` count an alignment only at a boundary; update the relevance docstrings. Verify: `python -m pytest tests/test_text.py tests/test_strategy.py tests/test_eval_baseline.py -q`
- [x] 3.2 Commit the group with its ticks

## 4. Verify

- [ ] 4.1 Run `/simplify` and commit its edits
- [ ] 4.2 Run `openspec validate --strict --all`
- [ ] 4.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`

## 5. Deliver

- [ ] 5.1 Run `agent-process archive_change series-rejects-film-marker`, then `gh pr create --title "fix: series-rejects-film-marker" --body-file <report>` (report names issue 29 as a plain reference), then `gh pr merge <PR> --auto --squash`
- [ ] 5.2 Run `agent-process wait_for_pr <PR>` and handle review threads per the Delivery procedure

## Scenario → test map

| Scenario | Test |
|---|---|
| Candidate relevance: existing scenarios | unchanged tests in `tests/test_strategy.py` and `tests/test_live_ytdlp.py` |
| Longer title is not relevant | `tests/test_strategy.py::test_longer_title_not_relevant` |
| Spin-off title is not relevant | `tests/test_strategy.py::test_spin_off_title_not_relevant` |
| Tail word after the title keeps a candidate | `tests/test_strategy.py::test_tail_word_keeps_candidate` |
| Film rejects series markers | `tests/test_strategy.py::test_film_rejects_series_markers` |
| Film rejects a season trailer | `tests/test_strategy.py::test_film_rejects_season_trailer` |
| Film's own marker word is not a series marker | `tests/test_strategy.py::test_film_own_marker_word_kept` |
| Series keeps an unmarked trailer | `tests/test_strategy.py::test_series_keeps_unmarked` |
| Series rejects a film trailer | `tests/test_strategy.py::test_series_rejects_film_trailer` |
| Film keeps a film-marked trailer | `tests/test_strategy.py::test_film_keeps_film_marked` |
| Live series trailer for Беспечный | `tests/test_live_ytdlp.py::test_careless_series` |
| Season contradicts a film | `tests/test_strategy.py::test_season_contradicts_film` |
| Unknown type is unchanged | `tests/test_eval_baseline.py::test_committed_baseline_matches` |
| Live series trailer for Огонь | `tests/test_live_ytdlp.py::test_ogon_series` |
| Live film trailer for Хартленд | `tests/test_live_ytdlp.py::test_heartland_film` |
