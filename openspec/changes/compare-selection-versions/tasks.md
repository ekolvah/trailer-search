## 0. Delivery start

- [x] 0.1 Run `agent-process start_change compare-selection-versions --planner Claude --implementer Claude` (tracking issue 36), then `EnterWorktree` into the path it prints

## 1. RED

- [x] 1.1 Add to `tests/test_eval_trailers.py` `test_invalid_series_fields_rejected`, parametrized over `season` `"2"`, `2.5`, `true`, `0`, `series` `"yes"`, and `season` 2 with `series` false, and `test_non_string_text_rejected`, parametrized over a null `ru_title`, `original_title`, `video_id` and candidate `title`
- [x] 1.2 Add `scripts/compare_trailers.py` and `scripts/lampa_requests.py` stubs whose functions raise `NotImplementedError`, so the modules collect, and `tests/test_compare_trailers.py` and `tests/test_lampa_requests.py` with the tests of the map. `test_lampa_requests.py` passes an in-memory HTTP double that serves dataset pages; `test_lampa_unavailable` calls `main` without `--golden-only` and expects exit 2 and an empty stdout for absent keys, empty keys, an HTTP error, an empty dataset and an item repeated across pages. Golden sets are synthetic, written with the `write` fixture of `tests/conftest.py`, and every comparison test points `GOLDEN_PATH` at one and passes Lampa items through the same double. Report and verdict tests build the per-version results in memory, one with a request that both regresses and improves (in both lists, exit 3). The failure tests point the working-tree `src` constant at a stub `trailer_search` in `tmp_path`, which exports the four names `scripts/eval_trailers.py` imports and whose `find_trailer` raises with the film title in the message, and call `main(["--base", "HEAD"])`. The two privacy tests give every film and candidate field a unique marker and assert that none is in `capsys` output; `test_lampa_failure_has_no_content` is parametrized over an invalid item, a version that raises and an exception with a video id in its text raised while comparing. `test_corrupt_set_exits_two` is parametrized over a missing file, broken JSON and a case without `film`; `test_identical_versions` runs `main(["--base", "HEAD", "--head", "HEAD"])`
- [x] 1.3 Run `agent-process check_red` with the node ids of the map and commit RED with these ticks

## 2. Request set

- [x] 2.1 Design 7: in `scripts/eval_trailers.py` parse and type-check `season`/`series`, type-check the text fields, add `GoldenCase.labelled` and `load_golden_set(..., allow_unlabelled=False)`. Verify: `python -m pytest tests/test_eval_trailers.py tests/test_eval_baseline.py -q`
- [x] 2.2 Design 6–7: implement `scripts/lampa_requests.py`: keys and `LANGFUSE_BASE_URL` (default `https://cloud.langfuse.com`) from the environment, all pages, the total check, the item link (project id from `GET /api/public/projects`), the mapping to cases. Verify: `python -m pytest tests/test_lampa_requests.py -q`
- [ ] 2.3 Through the Langfuse MCP create the dataset `lampa-requests` with an `expectedOutputSchema` for null or `{correct, trap?}`, and upload the 22 requests of `C:\Users\jadow\PycharmProjects\trailer-search-data\requests.json`: `film` and `candidates` to `input`, `correct` and `trap` to `expectedOutput`, `note` to `metadata`, random UUID ids. Verify by reading back: 22 items, 178 candidates, 3 labelled, contents equal to the file, compared by script. Open one item by the link form of design 6, with the person signed in to Langfuse, and correct the form if it fails. Keep the file
- [x] 2.4 Commit the group with its ticks

## 3. Comparison

- [x] 3.1 Design 2–3: add `scripts/selection_worker.py` (picks, per-candidate relevance, the error on failure); 3.2 verifies it
- [x] 3.2 Design 1–2: in `scripts/compare_trailers.py` resolve and extract a ref, run the worker per version and set, map every failure to exit 2, for Lampa without content (design 6); call `_ensure_utf8_stdout` first. Verify: `python -m pytest tests/test_compare_trailers.py -q -k "fails or unknown_ref or corrupt or failure or unavailable"`
- [x] 3.3 Design 4–5 and 10: compare the results, render the Markdown report with exit 0/3. Verify: `python -m pytest tests/test_compare_trailers.py -q`
- [x] 3.4 Reproduce PR #35: `git fetch origin pull/35/head`, then call `main(["--base", "73f9dd4", "--head", "6670cc3"])` from a throwaway script outside the repository that serves the local 22 requests through the HTTP double, so no key is needed. Expect exit 3, 2 changed picks, 4 lost candidates and none gained, 2 regressions, 1 improvement, and no title or video id of the 22 requests in the output; keep it for the PR body
- [x] 3.5 Commit the group with its ticks

## 4. Docs

- [x] 4.1 Add to the Develop section of `README.md` the command and `--golden-only`, the environment variables, how to label a request in Langfuse (open the link, set `expectedOutput`, re-run the check), and the label `regression-accepted`, which only the owner sets; and that a Lampa title never goes into a test, issue or PR, only the item link
- [x] 4.2 Commit the group with its ticks

## 5. Gate

- [ ] 5.1 Design 8: add `.github/workflows/trailer-compare.yml` — `pull_request` types `opened, synchronize, reopened, labeled, unlabeled`, `permissions: contents: read`, job `trailer-compare`; checkout with `fetch-depth: 2` and `persist-credentials: false`; the two Langfuse secrets only in the comparison step's `env`; `--golden-only` with a `::warning::` for a fork or `github.actor` `dependabot[bot]`; with the label only exit status 3 becomes a `::warning::`
- [ ] 5.2 Create the label: `gh label create regression-accepted --description "Accepted trailer-compare regression; set by the owner only"`
- [ ] 5.3 Commit the group with its ticks
- [ ] 5.4 Ask the person to create an API key in the Langfuse project settings with Permissions: Viewer, not the default Full access, and to save it as the repository secrets `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`; the agent never sees the values. Wait for the answer before group 7
- [ ] 5.5 Check in the Langfuse documentation or with its support whether the Hobby access window hides dataset items older than 30 days, and record the answer in design 6. When it does or stays unknown, tell the person and keep the local copy

## 6. Verify

- [ ] 6.1 Run `/simplify` and commit its edits
- [ ] 6.2 Run `openspec validate --strict --all`
- [ ] 6.3 Run `pre-commit run --hook-stage manual --all-files --show-diff-on-failure`

## 7. Deliver

- [ ] 7.1 Run `agent-process archive_change compare-selection-versions`, then `gh pr create --title "test: compare-selection-versions" --body-file <report>` (report names issue 36 as a plain reference and carries the output of 3.4), then `gh pr merge <PR> --auto --squash`
- [ ] 7.2 Run `agent-process wait_for_pr <PR>` and handle review threads per the Delivery procedure. Read the log of this PR's `trailer-compare` run: it compared 33 golden and at least 22 Lampa requests and found no differences; open one item by the link form the report builds
- [ ] 7.3 Before asking for the approval, observe the gate on two throwaway draft PRs into this PR's branch, which also delete `agent-review.yml` and `agent-process.yml` to save paid reviews: one that makes a labelled request worse fails, then passes with a warning once the agent labels it (allowed on these drafts only); one that renames the dataset in `scripts/lampa_requests.py` fails with the label set. In the first the changed logic also moves a Lampa pick: search the raw logs of every run for each title and video id of the 22 requests, expecting none. `--golden-only` is observed on the next Dependabot PR. Close both unmerged and record the run ids in this PR
- [ ] 7.4 After the merge the person adds the ruleset `trailer-compare`: the default branch, required status check `trailer-compare`, integration 15368, as in the ruleset `pr-title`. Verify: `gh api repos/ekolvah/trailer-search/rules/branches/main` lists the context

## Scenario → test map

| Scenario | Test |
|---|---|
| Changed pick | `tests/test_compare_trailers.py::test_changed_pick_listed` |
| Candidate relevant to one version only | `tests/test_compare_trailers.py::test_lost_candidate_listed` |
| Identical versions | `tests/test_compare_trailers.py::test_identical_versions` |
| Golden set only | `tests/test_compare_trailers.py::test_golden_only_says_so` |
| Lampa differences reported without content | `tests/test_compare_trailers.py::test_lampa_report_has_no_content` |
| Lampa failure reported without content | `tests/test_compare_trailers.py::test_lampa_failure_has_no_content` |
| Accepted candidate lost behind an unchanged outcome | `tests/test_compare_trailers.py::test_lost_accepted_candidate_is_regression` |
| Hit becomes a wrong pick | `tests/test_compare_trailers.py::test_hit_to_wrong_is_regression` |
| Trap becomes relevant | `tests/test_compare_trailers.py::test_relevant_trap_is_regression` |
| Wrong pick becomes a hit | `tests/test_compare_trailers.py::test_wrong_to_hit_is_improvement` |
| Unlabelled request changes its pick | `tests/test_compare_trailers.py::test_unlabelled_change_needs_label` |
| Unlabelled request loses a candidate | `tests/test_compare_trailers.py::test_unlabelled_lost_candidate_exits_zero` |
| Unknown ref | `tests/test_compare_trailers.py::test_unknown_ref_exits_two` |
| Corrupt request set | `tests/test_compare_trailers.py::test_corrupt_set_exits_two` |
| Lampa set unavailable | `tests/test_compare_trailers.py::test_lampa_unavailable` |
| Version fails to run | `tests/test_compare_trailers.py::test_version_that_fails_exits_two` |
| Items of every page load | `tests/test_lampa_requests.py::test_items_of_every_page_load` |
| Mistyped answer | `tests/test_lampa_requests.py::test_answer_outside_pool_rejected` |
| Invalid series fields | `tests/test_eval_trailers.py::test_invalid_series_fields_rejected` |
| Non-string text field | `tests/test_eval_trailers.py::test_non_string_text_rejected` |
| Regression without the label | n/a: GitHub Actions behaviour, observed in 7.3 |
| Accepted regression | n/a: GitHub Actions behaviour, observed in 7.3 |
| Failed comparison with the label | n/a: GitHub Actions behaviour, observed in 7.3 |
| Pull request without secrets | n/a: GitHub Actions behaviour, observed on the next Dependabot PR (7.3) |
