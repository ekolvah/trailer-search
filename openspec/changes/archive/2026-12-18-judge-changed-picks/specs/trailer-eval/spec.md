## MODIFIED Requirements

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
