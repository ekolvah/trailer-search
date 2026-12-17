## MODIFIED Requirements

### Requirement: yt-dlp retriever
The yt-dlp retriever SHALL read one flat search results page per query without fetching any video page, keep
at most the first 5 video entries shorter than 240 seconds, and drop entries of unknown duration. It SHALL run
the queries of one film concurrently and pass the caller's `socket_timeout` with bounded retries to yt-dlp. It
SHALL request Russian video metadata from YouTube.

#### Scenario: Long and unknown-duration entries dropped
- **WHEN** a search page returns entries of 117 s, 600 s and unknown duration
- **THEN** only the 117 s entry becomes a candidate

#### Scenario: Flat search with bounded network options
- **WHEN** the retriever is built with `socket_timeout=4` and searches a film
- **THEN** yt-dlp receives flat extraction, no download, socket timeout 4 and retry counts of 0

#### Scenario: Queries run concurrently
- **WHEN** a film has distinct Russian and original titles
- **THEN** the second query starts before the first query returns

#### Scenario: Live Russian trailer for The Beast
- **WHEN** `find_trailer` runs with the yt-dlp retriever against live YouTube for `Зверь` / `The Beast` / 2026
- **THEN** the pick's title contains Cyrillic and the word `Зверь` and the search finished within the deadline
  with no query dropped

#### Scenario: Russian metadata requested
- **WHEN** the retriever searches a film
- **THEN** every yt-dlp search receives the YouTube extractor argument `lang` set to `ru`

#### Scenario: Live Russian titles arrive untranslated
- **WHEN** the yt-dlp retriever searches live YouTube for `Химкинские ведьмы` / 2025 / season 2
- **THEN** at least one of the Russian trailers `1XL4V3Am-Ec` and `l10ru6RiUtY` is a candidate, and each one
  returned has a Cyrillic title
