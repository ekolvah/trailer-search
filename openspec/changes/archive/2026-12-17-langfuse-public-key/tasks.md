## 0. Delivery start

- [x] 0.1 Correction on the branch of PR 38, tracking issue 36; no start of its own

## 1. Correction

- [x] 1.1 RED: `agent-process check_red tests/test_compare_trailers.py::test_project_id_as_public_key_exits_two`
- [x] 1.2 Reject the project id in `scripts/lampa_requests.py`; `python -m pytest tests -q`
- [x] 1.3 Run `agent-process archive_change langfuse-public-key`

## Scenario → test map

- Project id as the public key → `test_project_id_as_public_key_exits_two`
