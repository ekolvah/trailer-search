## 1. Correction

- [x] 1.1 RED: three golden-set requests, two titles in `test_tail_word_keeps_candidate`, one film test
- [x] 1.2 Add `финальн`, `новый` and `фильм` to `_TAIL_RE`

## 2. Deliver (tracking issue 29, PR #35)

- [x] 2.1 Run `agent-process archive_change observed-tail-words` on the PR branch

## Scenario → test map

| Scenario | Test |
|---|---|
| Tail word after the title keeps a candidate | `tests/test_strategy.py::test_tail_word_keeps_candidate` |
| Film word after the title keeps a film candidate | `tests/test_strategy.py::test_film_word_after_the_title_keeps_a_film_candidate` |
| Candidate relevance: other scenarios | unchanged |
