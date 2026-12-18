# trailer-eval Specification

## Purpose
Измерение качества выбора трейлера на замороженном эталонном наборе без сети и квоты, и ворота в CI, которые
не дают изменению выбора пройти незамеченным.

## Requirements

### Requirement: Golden set validation
Loading the golden set SHALL fail with `GoldenSetError` on an empty set, a missing `film`, `correct` or
`candidates` field, a duplicate candidate id, an empty or non-string accept set, an accepted id found neither in
`candidates` nor in `tmdb_videos`, or a `trap` id outside `candidates` or inside the accept set. The evaluation
command SHALL exit non-zero on such an error.

#### Scenario: Accepted id outside both pools
- **WHEN** a case accepts an id present in neither `candidates` nor `tmdb_videos`
- **THEN** loading raises `GoldenSetError`

#### Scenario: Duplicate candidate id
- **WHEN** a case lists the same candidate id twice
- **THEN** loading raises `GoldenSetError`

### Requirement: Outcome scoring
Each case SHALL be classified hit when the pick is in the accept set or when both the reference and the pick are
empty, miss when a reference exists and nothing is picked, and wrong otherwise. The score SHALL be hit +1,
miss 0, wrong −2.

#### Scenario: Empty reference and a pick
- **WHEN** `correct` is null and a video is picked
- **THEN** the outcome is wrong

#### Scenario: Weighted score
- **WHEN** outcomes are 2 hit, 1 miss and 1 wrong
- **THEN** the score is 0

### Requirement: Baseline gate
The test suite SHALL run `find_trailer` over every case's frozen candidate pool and fail, naming each changed
case, when any per-case outcome differs from `tests/fixtures/trailer_baseline.json`. The committed baseline SHALL
hold 29 hit, 2 miss and 1 wrong out of 32. `scripts/eval_trailers.py` without `--record` or `--update-baseline`
SHALL exit non-zero when the baseline comparison reports a mismatch, and zero when it matches.

#### Scenario: Committed baseline matches
- **WHEN** the test suite runs on the committed golden set and baseline
- **THEN** the gate passes and the baseline tallies 29 hit, 2 miss and 1 wrong

#### Scenario: Regressed selection is named
- **WHEN** the retriever used by the gate returns an empty pool for every case
- **THEN** the gate fails and names the cases whose outcome changed

#### Scenario: CLI exit status follows the baseline
- **WHEN** `scripts/eval_trailers.py` runs against a baseline whose outcome for one case differs from the current scorecard
- **THEN** it prints the mismatch and exits non-zero, and against a matching baseline it exits zero

### Requirement: Recording candidate pools
`scripts/eval_trailers.py --record` SHALL rebuild every case's candidate pool through the Data API retriever,
fail before any network call when `API_KEY` is unset, and validate the refreshed set before writing it, leaving
the file unchanged on a validation error.

#### Scenario: Missing API key
- **WHEN** `--record` runs without `API_KEY`
- **THEN** it exits non-zero without contacting YouTube

#### Scenario: Pinned id gone from the refreshed pool
- **WHEN** a refreshed pool no longer contains a case's accepted id and that id is not in the case's `tmdb_videos`
- **THEN** recording fails and the golden file is unchanged

### Requirement: Version comparison
`scripts/compare_trailers.py` SHALL run two versions of `trailer_search` over the same frozen pools of the golden set
and the Lampa request set and print a Markdown report; only reading the Lampa set SHALL use the network. The base
version SHALL default to `origin/main` and the head version to the working tree; each SHALL accept any git ref. The
report SHALL name both compared versions, the number of requests, labelled requests and candidates of each set, every
request whose pick changed, and every candidate that only one version deems relevant. With `--golden-only` the Lampa set SHALL be skipped and the report
SHALL say so.

#### Scenario: Changed pick
- **WHEN** the two versions pick different videos for a golden-set request
- **THEN** the report lists the request with both picks' id, title, confidence and reason

#### Scenario: Candidate relevant to one version only
- **WHEN** the pick of a golden-set request is unchanged and one version no longer deems another candidate relevant
- **THEN** the report lists that candidate as lost, with its request, id and title

#### Scenario: Identical versions
- **WHEN** a version is compared with itself
- **THEN** the report states that there are no differences and the command exits 0

#### Scenario: Golden set only
- **WHEN** the command runs with `--golden-only` and without Langfuse keys
- **THEN** it compares the golden set, and the report states that the Lampa requests were not checked

### Requirement: Lampa request privacy
The command SHALL print nothing from which a Lampa request can be identified: no film title, candidate title, video id,
pick reason or exception message, on stdout or stderr, on success or failure. A Lampa request SHALL be reported by the link
to its dataset item, and a candidate by its index in the item's `candidates`.

#### Scenario: Lampa differences reported without content
- **WHEN** a Lampa request changes its pick and loses a candidate
- **THEN** the report links the item and gives the candidate indexes, and neither stream holds any text or id of its film
  or candidates

#### Scenario: Lampa failure reported without content
- **WHEN** a Lampa item is invalid, or a version or the comparison itself raises on it with its content in the message
- **THEN** the command exits 2, stderr names the item id, the exception type and its location, and neither stream holds any
  text or id of its film or candidates

### Requirement: Comparison verdict
For a labelled request the comparison SHALL report as a regression a lower outcome score, an accepted candidate that
stops being relevant, or a trap candidate that becomes relevant, and as an improvement the opposite of each. For an
unlabelled request whose pick changed the comparison SHALL use its `seen` videos: a seen pick replaced by no pick SHALL be
a regression, a seen pick replaced by a video not in `seen` SHALL need a label, a pick not in `seen` or no pick replaced
by a seen video SHALL be an improvement, and any other change SHALL be listed only. Regressions, improvements and requests needing
a label SHALL be listed separately and counted per request; a request with both a regression and an improvement SHALL
appear in both lists. The command SHALL exit 3 when there is a regression or a request needing a label, and 0 otherwise.

#### Scenario: Accepted candidate lost behind an unchanged outcome
- **WHEN** both versions score a hit and the head version no longer deems one accepted candidate relevant
- **THEN** the report lists a regression and the command exits 3

#### Scenario: Hit becomes a wrong pick
- **WHEN** the base version picks an accepted video, the head version picks another one, and no candidate's relevance
  changes
- **THEN** the report lists a regression and the command exits 3

#### Scenario: Trap becomes relevant
- **WHEN** the pick is unchanged and only the head version deems a trap candidate relevant
- **THEN** the report lists a regression and the command exits 3

#### Scenario: Wrong pick becomes a hit
- **WHEN** the base version picks a trap and the head version picks an accepted video
- **THEN** the report lists an improvement and no regression, and the command exits 0

#### Scenario: Unlabelled request changes its pick
- **WHEN** only an unlabelled request changes its pick, and either both picks are seen videos or neither is
- **THEN** the report lists the changed pick, lists no regression and no request needing a label, and the command exits 0

#### Scenario: Seen pick lost
- **WHEN** an unlabelled request's base version picks a seen video and the head version picks nothing
- **THEN** the report lists a regression and the command exits 3

#### Scenario: Seen pick replaced by an unseen one
- **WHEN** an unlabelled request's base version picks a seen video and the head version picks a video not in `seen`
- **THEN** the report lists the request as needing a label and the command exits 3

#### Scenario: Seen video becomes the pick
- **WHEN** an unlabelled request's base version picks nothing or an unseen video and the head version picks a seen one
- **THEN** the report lists an improvement and the command exits 0

#### Scenario: Owner's label overrides seen videos
- **WHEN** a request has `correct` and `seen`, and the head version replaces an accepted pick with a seen video outside
  `correct`
- **THEN** the report lists a regression and the command exits 3

#### Scenario: Unlabelled request loses a candidate
- **WHEN** an unlabelled request keeps its pick and only another candidate's relevance changes
- **THEN** the report lists the candidate and the command exits 0

### Requirement: Comparison failure
The comparison SHALL exit 2, name the failed stage on stderr and print no report when a ref cannot be resolved, a request
set is missing or corrupt, the Lampa set cannot be read in full, a version fails to run, or the command itself fails.

#### Scenario: Unknown ref
- **WHEN** `--base` names a ref that does not exist
- **THEN** the command exits 2, names the ref and prints no report

#### Scenario: Corrupt request set
- **WHEN** a request set is missing, is not valid JSON or breaks the set format
- **THEN** the command exits 2 and prints no report

#### Scenario: Lampa set unavailable
- **WHEN** the Langfuse keys are absent or empty, a request to Langfuse fails, the dataset is empty, or the received items do not
  match the total Langfuse reports
- **THEN** the command exits 2 and prints no report

#### Scenario: Project id as the public key
- **WHEN** `LANGFUSE_PUBLIC_KEY` holds the id of the Langfuse project
- **THEN** the command exits 2, names the variable and prints no report

#### Scenario: Version fails to run
- **WHEN** one version raises while handling a request
- **THEN** the command exits 2 and names the version that failed, even when the other version runs without one

### Requirement: Lampa request set
The Lampa request set SHALL be the active items of the Langfuse dataset `lampa-requests`. An item's `input` SHALL hold
`film` and `candidates` in the golden-set format, where `film` may also carry `season` and `series`; its `expectedOutput`
SHALL be null for an unlabelled request, or hold `correct` with optional `trap` and `seen`, or hold `seen` alone. `seen`
SHALL be a list of ids of videos watched without a complaint, possibly empty; it is not exhaustive. Every accepted, trap and
seen id SHALL be among the item's candidates. Unlabelled requests SHALL be accepted only in the Lampa set. In both sets an
invalid `season` or `series` and a non-string text field of a film or candidate SHALL fail with `GoldenSetError`.

#### Scenario: Items of every page load
- **WHEN** the dataset spans two pages with a labelled, an unlabelled, a "no trailer" and an archived item
- **THEN** the first three load, and only the second is unlabelled

#### Scenario: Seen videos load
- **WHEN** an item's `expectedOutput` holds only `seen` with two candidate ids
- **THEN** the request loads unlabelled with those two seen videos

#### Scenario: Mistyped answer
- **WHEN** an item's `correct` is an id that is not among its candidates
- **THEN** loading raises `GoldenSetError`

#### Scenario: Mistyped seen video
- **WHEN** an item's `seen` is not a list of strings, or holds an id that is not among its candidates
- **THEN** loading raises `GoldenSetError`

#### Scenario: Invalid series fields
- **WHEN** a film has a non-integer `season`, a non-boolean `series`, or `season` 2 with `series` false
- **THEN** loading raises `GoldenSetError`

#### Scenario: Non-string text field
- **WHEN** a film title or a candidate title is null
- **THEN** loading raises `GoldenSetError`

### Requirement: Pull request gate
The check `trailer-compare` SHALL run on every pull request, compare the merge result with its base over the golden
set and the Lampa request set, and fail on every non-zero exit status, except that status 3 SHALL pass with a warning
when the pull request carries the label `regression-accepted`. On a pull
request that GitHub gives no secrets, from a fork or run by Dependabot, it SHALL compare the golden set only and warn that
the Lampa requests were not checked.

#### Scenario: Regression without the label
- **WHEN** a pull request makes a labelled request worse and has no label
- **THEN** the check fails

#### Scenario: Accepted regression
- **WHEN** that pull request gets the label `regression-accepted`
- **THEN** the check runs again and passes with a warning

#### Scenario: Failed comparison with the label
- **WHEN** the comparison exits 2 on a pull request with the label `regression-accepted`
- **THEN** the check fails

#### Scenario: Pull request without secrets
- **WHEN** Dependabot or a fork opens a pull request
- **THEN** the check compares the golden set and warns that the Lampa requests were not checked
