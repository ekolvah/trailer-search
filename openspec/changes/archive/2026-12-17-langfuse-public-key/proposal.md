## Why

On run 50006014469 the links of the report read `/project/***/`: the secret `LANGFUSE_PUBLIC_KEY` held the project id, which
Langfuse accepts in place of the public key, and GitHub masks a secret's value in the log. The owner cannot open such a link.

## What Changes

- The comparison exits 2 when `LANGFUSE_PUBLIC_KEY` holds the project id.

## Impact

- Edited: `scripts/lampa_requests.py`, `tests/test_compare_trailers.py`, `README.md`, the archived `design.md` of
  `compare-selection-versions`.
