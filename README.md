# trailer-search

Picks a Russian film trailer from YouTube search results.

## Install

```sh
pip install "trailer-search[ytdlp] @ git+https://github.com/ekolvah/trailer-search@v0.3.3"  # x-release-please-version
```

Extras: `ytdlp` for `YtDlpRetriever` (no API key), `youtube-api` for `YoutubeApiRetriever`
(YouTube Data API). The base package has no dependencies and imports neither.

## Use

```python
from trailer_search import FilmProfile, TrailerPick, TrailerRetrievalError, find_trailer
from trailer_search.ytdlp import YtDlpRetriever

pick: TrailerPick = find_trailer(FilmProfile(ru_title, original_title, year),
                                 YtDlpRetriever(socket_timeout=4))
# TrailerPick(video_id: str | None, title: str | None, confidence: float, reason: str)
```

`video_id=None` means no relevant candidate. `TrailerRetrievalError` means no search
query succeeded within the deadline (`YtDlpRetriever(deadline_s=10.0)` by default).
For a series, pass `FilmProfile(..., season=N)` with `year` of the first season: the pick is
season N's trailer, or the best other one with `; season N fallback` ending `reason`.
Pass `series=True` for a series or `series=False` for a film: a film rejects trailers marked
as a series (`сезон`, `сериал`, `series`), a series prefers them; omitted, the type is unknown.

## Develop

```sh
pip install -r requirements.txt -r requirements-dev.txt
python -m pytest                                  # offline suite
python -m pytest -m live tests/test_live_ytdlp.py # live yt-dlp search
python -X utf8 scripts/eval_trailers.py           # golden-set scorecard and baseline
python -m scripts.compare_trailers                # working tree against origin/main
```

### Comparing two versions of the selection

`python -m scripts.compare_trailers [--base REF] [--head REF]` runs both versions over the
same saved candidates and lists every changed pick and every lost candidate. Exit status:
0 nothing got worse, 3 a regression or a change that needs a label, 2 the comparison
failed. The check `trailer-compare` runs it on every PR.

It reads two sets: the public golden set and the owner's Lampa requests, kept in the
private Langfuse dataset `lampa-requests`. The second needs `LANGFUSE_PUBLIC_KEY` and
`LANGFUSE_SECRET_KEY` (a Viewer key is enough; the public key is the `pk-lf-…` value, not
the project id, which GitHub would then mask in the report's links) and, outside the EU cloud,
`LANGFUSE_BASE_URL`; `--golden-only` skips it.

A Lampa request is judged by the owner's `correct` and `trap` when it has them. Otherwise
its `seen` field decides: the videos watched without a complaint, written by the trailer
service of `ekolvah/lampa-mediacenter` (this repository only reads it). `seen` is not
exhaustive: a video outside it is unknown, not wrong. A changed pick of a request without
`correct` gets this verdict:

| Base pick | Head pick | Verdict |
|---|---|---|
| seen | none | regression |
| seen | not seen | needs a label |
| none or not seen | seen | improvement |
| anything else | | listed only |

- **A request needs a label**: open its link from the report in Langfuse, set
  `expectedOutput` to `{"correct": ["<video id>", ...]}`, or to `{"correct": null}` when no
  candidate is a trailer of the film, and re-run the check.
- **A regression is intended**: the owner, and nobody else, sets the PR label
  `regression-accepted`. It accepts exit status 3 only.
- **The repository is public**: a title or video id of a Lampa request never goes into a
  test, an issue or a PR. Use the link of the dataset item.
