## 0. Delivery start

- [x] 0.1 Run `agent-process start_change russian-search-metadata --planner Claude --implementer Claude` (tracking issue 37), then `EnterWorktree` into the path it prints

## 1. RED

- [x] 1.1 Extend `test_flat_search_bounded_options` in `tests/test_ytdlp.py`: add `"--extractor-args", "youtube:lang=ru"` to its `parse_options` list and `"extractor_args"` to the expected key set
- [x] 1.2 Add `test_russian_titles_untranslated` (`@pytest.mark.live`) to `tests/test_live_ytdlp.py`: `search_candidates(FilmProfile("Химкинские ведьмы", "Химкинские ведьмы", 2025, season=2, series=True))` returns at least one of `1XL4V3Am-Ec`, `l10ru6RiUtY`, and each one returned has a Cyrillic title
- [x] 1.3 Run `agent-process check_red tests/test_ytdlp.py::test_flat_search_bounded_options` and commit RED with these ticks

## 2. Russian metadata

- [ ] 2.1 Design 1: add `"extractor_args": {"youtube": {"lang": ["ru"]}}` to `self._opts` in `src/trailer_search/ytdlp.py`. Verify: `python -m pytest tests/test_ytdlp.py -q`
- [ ] 2.2 Verify live, all scenarios: `python -m pytest -m live tests/test_live_ytdlp.py -q -s`
- [ ] 2.3 Commit the group with its ticks

## 3. Verify

- [ ] 3.1 Run `/simplify` and commit its edits
- [ ] 3.2 Run `openspec validate --strict --all`
- [ ] 3.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`

## 4. Deliver

- [ ] 4.1 Run `agent-process archive_change russian-search-metadata`, then `gh pr create --title "fix: russian-search-metadata" --body-file <report>` (report names issue 37 as a plain reference), then `gh pr merge <PR> --auto --squash`
- [ ] 4.2 Run `agent-process wait_for_pr <PR>` and handle review threads per the Delivery procedure

## Scenario → test map

| Scenario | Test |
|---|---|
| Long and unknown-duration entries dropped | `tests/test_ytdlp.py::test_drops_long_and_unknown_duration` |
| Flat search with bounded network options | `tests/test_ytdlp.py::test_flat_search_bounded_options` |
| Queries run concurrently | `tests/test_ytdlp.py::test_queries_run_concurrently` |
| Live Russian trailer for The Beast | `tests/test_live_ytdlp.py::test_beast_russian_trailer` |
| Russian metadata requested | `tests/test_ytdlp.py::test_flat_search_bounded_options` |
| Live Russian titles arrive untranslated | `tests/test_live_ytdlp.py::test_russian_titles_untranslated` |
