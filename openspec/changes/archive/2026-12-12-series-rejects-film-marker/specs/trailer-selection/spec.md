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
listed above, `сезон`, `season`, `сериал`, `series`, `official` or `final`.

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
- **WHEN** the profile is the series `Титаны` / `Titans` / 2018 and the only candidate is one of `Titans Season 4 Trailer`, `TITANS S4 | Official Trailer | DC`, `Титаны сериал 2018 - Трейлер`, `Titans Official Trailer`, `Titans Final Trailer`, `Titans Teaser`, `Official Trailer: Titans`, `Titans series trailer`, `Титаны сезон 4 трейлер`
- **THEN** that candidate is picked

### Requirement: Film or series
`FilmProfile` SHALL accept an optional `series`, defaulting to None: True for a series, False for a film, None when
the type is unknown. A profile with a season SHALL count as a series, and a profile with a season and `series` False
SHALL raise `ValueError` at construction.
A title has a series marker when, case-insensitively, it names a season in a form listed under `Candidate ranking`,
contains a word beginning with `сериал`, or contains the word `series`.
For a film, a candidate whose title has a series marker SHALL NOT be relevant, unless the film's Russian or original
title has a series marker itself. A title has a film marker when, case-insensitively, it contains a word
beginning with `фильм` or the word `movie`. For a series, a candidate whose title has a film marker SHALL NOT be
relevant, and a candidate without a marker SHALL stay relevant.
When the type is unknown, selection SHALL be unchanged.

#### Scenario: Film rejects series markers
- **WHEN** the profile is the film `Огонь` / `Fire` / 2025 and the only candidate is one of `Огонь 2 сезон трейлер`, `Огонь (2026) — сериал НТВ`, `Огонь — трейлер сериала`, `Fire | Russian Trailer | All About the Series`
- **THEN** the pick has `video_id` None

#### Scenario: Film rejects a season trailer
- **WHEN** the profile is the film `Хартленд` / `Heartland` / 2026 and the pool is `Хартленд, 20-й сезон | Официальный трейлер` then `Хартленд (2026) | Официальный трейлер | Нетфликс`
- **THEN** the second candidate is picked with confidence 0.9

#### Scenario: Film's own marker word is not a series marker
- **WHEN** the profile is the film `Лемони Сникет: 33 несчастья` / `A Series of Unfortunate Events` / 2004 with the only candidate `A Series of Unfortunate Events Official Trailer`, or the film `Сериальная мамочка` / empty original title / 1994 with the only candidate `Сериальная мамочка — трейлер`
- **THEN** that candidate is picked

#### Scenario: Series keeps an unmarked trailer
- **WHEN** the profile is the series `Мосгаз. Дело №12: Южный порт` / empty original title / 2025 and the only candidate is `Мосгаз. Дело №12: Южный порт | Официальный трейлер`
- **THEN** that candidate is picked with confidence 0.9

#### Scenario: Series rejects a film trailer
- **WHEN** the profile is the series `Беспечный` / `Careless` / 2026 and the pool is `Беспечный - Русский Трейлер (Фильм, 2026)` then `Careless | Official Trailer | Channel 4`
- **THEN** `Careless | Official Trailer | Channel 4` is picked

#### Scenario: Film keeps a film-marked trailer
- **WHEN** the profile is the film `Новичок` / `Novocaine` / 2025 and the only candidate is `Новичок (2025) Трейлер фильма`
- **THEN** that candidate is picked with confidence 0.9

#### Scenario: Live series trailer for Беспечный
- **WHEN** `find_trailer` runs with the yt-dlp retriever against live YouTube for the series `Беспечный` / `Careless` / 2026
- **THEN** the pick is not `6J33sCZ1Yo0`

#### Scenario: Season contradicts a film
- **WHEN** a `FilmProfile` is built with season 2 and `series` False
- **THEN** `ValueError` is raised

#### Scenario: Unknown type is unchanged
- **WHEN** the committed golden set, none of whose profiles gives a type, is evaluated against its frozen pools
- **THEN** every selection matches the committed baseline

#### Scenario: Live series trailer for Огонь
- **WHEN** `find_trailer` runs with the yt-dlp retriever against live YouTube for the series `Огонь` / `Огонь` / 2025
- **THEN** the pick's title contains `Огонь` and has a series marker

#### Scenario: Live film trailer for Хартленд
- **WHEN** `find_trailer` runs with the yt-dlp retriever against live YouTube for the film `Хартленд` / `Heartland` / 2026
- **THEN** the pick's title contains Cyrillic and has no series marker
