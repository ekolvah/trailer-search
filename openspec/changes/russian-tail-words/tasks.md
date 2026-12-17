## 1. Correction

- [x] 1.1 RED: two Russian titles in `test_tail_word_keeps_candidate`
- [x] 1.2 Add `официальн` and `русск` to `_TAIL_RE`

## 2. Deliver (tracking issue #29, PR #35)

- [ ] 2.1 Run `agent-process archive_change russian-tail-words` on the PR branch

## Scenario → test map

| Scenario | Test |
|---|---|
| Tail word after the title keeps a candidate | `tests/test_strategy.py::test_tail_word_keeps_candidate` |
| Candidate relevance: other scenarios | unchanged |
