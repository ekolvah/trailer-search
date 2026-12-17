## MODIFIED Requirements

### Requirement: Candidate relevance
A candidate SHALL be relevant only when its title contains the tokens of the Russian title, the original title,
or the original title without its parenthesised suffix, consecutively and in order, allowing one interspersed
standalone sequel number that is not a year, and, when its title names a year, one of the named years is the
film's year or the year after it.
When the profile gives a season, the year condition SHALL instead be that the title names no year earlier than the
film's year.
A candidate's title SHALL also contain, case-insensitively, a trailer word (`трейлер`, `trailer`, `дубляж`),
a teaser word (`тизер`, `teaser`) or a year.
A title occurrence SHALL count only when the title ends after it, a character other than whitespace stands between it and the next word, or
the next word is a tail word: it contains a digit, or begins, case-insensitively, with a trailer or teaser word
listed above, `сезон`, `season`, `сериал`, `series`, `official`, `final`, `официальн`, `русск`,
`финальн`, `новый` or `фильм`.

#### Scenario: No relevant candidate
- **WHEN** no candidate title contains either film title
- **THEN** the pick has `video_id` None, `title` None, `confidence` 0.0 and reason `no title+year match`

#### Scenario: Other year excludes a candidate
- **WHEN** a candidate title contains the film title but none of its named years is the film's year or the year after it
- **THEN** that candidate is not picked

#### Scenario: Film year among several years admits a candidate
- **WHEN** the film year is 2021 and a candidate title is `Dune 2021 vs 1984`
- **THEN** the candidate's year check passes

#### Scenario: Release year admits a candidate
- **WHEN** the film year is 2025, the Russian title is `Коммерсант` and a candidate title is `Коммерсант - Трейлер 2026`
- **THEN** the candidate is picked

#### Scenario: Edition suffix of the original title is ignored
- **WHEN** the original title is `Marvel's Spider-Man 2 (Digital Deluxe Edition)` and a candidate title is `Marvel's Spider-Man 2 Official Trailer`
- **THEN** the candidate is relevant

#### Scenario: Interspersed sequel number
- **WHEN** the Russian title is `Шрэк навсегда` and a candidate title is `Шрэк 4 навсегда трейлер`
- **THEN** the candidate is relevant

#### Scenario: A year is not skipped as a sequel number
- **WHEN** the Russian title is `Шрэк навсегда` and a candidate title is `Шрэк 2010 навсегда трейлер`
- **THEN** the candidate is not relevant

#### Scenario: Season candidate passes despite a later year
- **WHEN** the profile is `Джентльмены` / `The Gentlemen` / 2024 with season 2 and the only candidate is `Джентльмены (2 сезон) - Русский трейлер (Дубляж, 2026) Гай Ричи`
- **THEN** that candidate is picked

#### Scenario: Season keeps rejecting an earlier year
- **WHEN** the profile is `Джентльмены` / `The Gentlemen` / 2024 with season 2 and the only candidate is `The Gentlemen 2019 Official Trailer`
- **THEN** the pick has `video_id` None

#### Scenario: Title phrase without trailer evidence is not relevant
- **WHEN** the profile is the film `Никогда не сдавайся` / `Serangan Balik` / 2026 and the only candidate is `НИКОГДА НЕ СДАВАЙСЯ! #мотивация #верьвсебя #того #фильм`
- **THEN** the pick has `video_id` None

#### Scenario: Trailer evidence beats a Cyrillic phrase match
- **WHEN** the profile is the film `Никогда не сдавайся` / `Serangan Balik` / 2026 and the pool is `НИКОГДА НЕ СДАВАЙСЯ! #мотивация #верьвсебя #того #фильм`, then `Serangan Balik | Trailer Resmi | Netflix`, then `Bande-annonce Serangan Balik (Never Surrender) (2026) VOSTFR`
- **THEN** `Serangan Balik | Trailer Resmi | Netflix` is picked with confidence 0.9

#### Scenario: A named year is trailer evidence
- **WHEN** the profile is the film `Никогда не сдавайся` / `Serangan Balik` / 2026 and the only candidate is `Bande-annonce Serangan Balik (Never Surrender) (2026) VOSTFR`
- **THEN** that candidate is picked

#### Scenario: A teaser word is trailer evidence
- **WHEN** the profile is the film `Никогда не сдавайся` / `Serangan Balik` / 2026 and the only candidate is `Serangan Balik | Teaser`
- **THEN** that candidate is picked

#### Scenario: Live film trailer for Никогда не сдавайся
- **WHEN** `find_trailer` runs with the yt-dlp retriever against live YouTube for the film `Никогда не сдавайся` / `Serangan Balik` / 2026
- **THEN** the pick is not `SVw0YMdQ7es`, and a picked title contains a trailer or teaser word or names a year

#### Scenario: Longer title is not relevant
- **WHEN** the profile is the film `Беспечный` / `Careless` / 2026 and the only candidate is `Беспечный возраст - Русский Трейлер 2026`
- **THEN** the pick has `video_id` None

#### Scenario: Spin-off title is not relevant
- **WHEN** the profile is the series `Избранные` / `The Chosen` / 2019 and the pool is `The Chosen Crucifixion | Official Trailer` then `The Chosen | Official Trailer`
- **THEN** `The Chosen | Official Trailer` is picked with confidence 0.9

#### Scenario: Tail word after the title keeps a candidate
- **WHEN** the profile is the series `Титаны` / `Titans` / 2018 and the only candidate is one of `Titans Season 4 Trailer`, `TITANS S4 | Official Trailer | DC`, `Титаны сериал 2018 - Трейлер`, `Titans Official Trailer`, `Titans Final Trailer`, `Titans Teaser`, `Official Trailer: Titans`, `Titans series trailer`, `Титаны Официальный трейлер (2018)`, `ТИТАНЫ Русский трейлер #1 (2018)`, `ТИТАНЫ Финальный трейлер (2018)`, `ТИТАНЫ новый Трейлер Русский 2018`, `Титаны сезон 4 трейлер`
- **THEN** that candidate is picked

#### Scenario: Film word after the title keeps a film candidate
- **WHEN** the profile is the film `Форсаж 10` / `Fast X` / 2023 and the only candidate is `ФОРСАЖ 10 фильм 2023 - русский трейлер`
- **THEN** that candidate is picked
