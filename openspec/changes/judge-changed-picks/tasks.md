## 0. Delivery start

- [x] 0.1 Run `agent-process start_change judge-changed-picks --planner Claude --implementer Claude` (tracking issue 44), then `EnterWorktree` into the path it prints

## 1. RED

- [x] 1.1 Write the new tests of the map in `tests/test_compare_trailers.py` and `tests/test_lampa_requests.py`; films and ids are synthetic. `_request` gains a `seen` argument and `_selected` takes `pick: str | None`. `test_unlabelled_change_listed_only` is parametrized over no `seen`, seen → seen and unseen → nothing; `test_seen_video_becomes_pick` over a base pick of nothing and of an unseen video. The existing parametrize of `test_answer_outside_pool_rejected` gains `{"seen": "ours"}`, `{"seen": [1]}` and `{"seen": ["typo"]}`; `test_seen_videos_load` also loads `{"seen": []}` and `{"correct": ["ours"], "seen": ["ours"]}` with `seen` intact
- [x] 1.2 Change `test_unlabelled_change_needs_label` into `test_unlabelled_change_listed_only` per the modified scenario
- [x] 1.3 Run `agent-process check_red` with the node ids of 1.1 and 1.2 and commit RED with these ticks

## 2. Seen videos

- [x] 2.1 Design 1: generalise `eval_trailers._parse_trap` over the field name and a `forbid` id set; `trap` passes its accept-set, `seen` an empty set, so `trap` behaves as before. `lampa_requests._raw_case` accepts `{seen}` and `{correct, trap?, seen?}`, takes `seen` out before `raw.update`, checks it with that function against the `video_id`s of the item's `input.candidates`, and returns it on `LampaRequest.seen`; `compare_trailers.Request` gains `seen: frozenset[str]`. Verify: `python -m pytest tests/test_lampa_requests.py tests/test_eval_trailers.py`
- [x] 2.2 Design 2–3: in `compare_request`, an unlabelled request's changed pick gets its verdict from whether the base and head picks are in `seen`; a labelled request ignores `seen`. Verify: `python -m pytest tests/test_compare_trailers.py`
- [x] 2.3 Commit with the ticks of this group

## 3. Dataset schema and docs

- [x] 3.1 Design 5: show the person the new `expectedOutputSchema` of `lampa-requests` and, on their yes, set it through the Langfuse MCP. Read the dataset back and record in design 5 that the schema holds `seen`
- [x] 3.2 `README.md`, section "Comparing two versions of the selection": the `seen` field, who writes it, and the verdict table of design 3
- [x] 3.3 Commit with the ticks of this group

## 4. Verify

- [x] 4.1 Run `/simplify` without an argument and commit its edits
- [ ] 4.2 Run `openspec validate --strict --all`
- [ ] 4.3 Run the `test` command of `.github/agent-process-quality.json`

## 5. Deliver

- [ ] 5.1 Run `agent-process archive_change judge-changed-picks`, open the PR `fix: judge-changed-picks` with a report naming issue 44 as a plain reference, the scenario map and the principles touched, run `gh pr merge <PR> --auto --squash`, then `agent-process wait_for_pr <PR>` and the review rounds of the skill

## Scenario → test map

| Scenario | Test |
|---|---|
| Accepted candidate lost behind an unchanged outcome | `tests/test_compare_trailers.py::test_lost_accepted_candidate_is_regression` (existing) |
| Hit becomes a wrong pick | `tests/test_compare_trailers.py::test_hit_to_wrong_is_regression` (existing) |
| Trap becomes relevant | `tests/test_compare_trailers.py::test_relevant_trap_is_regression` (existing) |
| Wrong pick becomes a hit | `tests/test_compare_trailers.py::test_wrong_to_hit_is_improvement` (existing) |
| Unlabelled request changes its pick | `tests/test_compare_trailers.py::test_unlabelled_change_listed_only` |
| Seen pick lost | `tests/test_compare_trailers.py::test_seen_pick_lost` |
| Seen pick replaced by an unseen one | `tests/test_compare_trailers.py::test_seen_to_unseen_needs_label` |
| Seen video becomes the pick | `tests/test_compare_trailers.py::test_seen_video_becomes_pick` |
| Owner's label overrides seen videos | `tests/test_compare_trailers.py::test_label_overrides_seen` |
| Unlabelled request loses a candidate | `tests/test_compare_trailers.py::test_unlabelled_lost_candidate_exits_zero` (existing) |
| Items of every page load | `tests/test_lampa_requests.py::test_items_of_every_page_load` (existing) |
| Seen videos load | `tests/test_lampa_requests.py::test_seen_videos_load` |
| Mistyped answer | `tests/test_lampa_requests.py::test_answer_outside_pool_rejected` (existing) |
| Mistyped seen video | `tests/test_lampa_requests.py::test_answer_outside_pool_rejected` (new parameters) |
| Invalid series fields | `tests/test_eval_trailers.py::test_invalid_series_fields_rejected` (existing) |
| Non-string text field | `tests/test_eval_trailers.py::test_non_string_text_rejected` (existing) |
