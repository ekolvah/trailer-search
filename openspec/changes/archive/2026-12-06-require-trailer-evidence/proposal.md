## Why

Issue #19: для фильма `Никогда не сдавайся` / `Serangan Balik` / 2026 (`series=0`) выбирается мотивационный шорт
`SVw0YMdQ7es` «НИКОГДА НЕ СДАВАЙСЯ! #мотивация #верьвсебя #того #фильм» с `confidence` 0.9 и `reason` `ru language`.

**Воспроизведение** (live yt-dlp, 2026-12-06, `HeuristicStrategy` из `main` 33e63a5): пул из 10 кандидатов, релевантны
три:

| video_id | title | rank key |
|---|---|---|
| `SVw0YMdQ7es` | `НИКОГДА НЕ СДАВАЙСЯ! #мотивация #верьвсебя #того #фильм` | `(0, 1, 0, 0, 0)` |
| `CALwAlglPIc` | `Serangan Balik \| Trailer Resmi \| Netflix` | `(0, 0, 0, 0, 1)` |
| `RQFIAM_W5F0` | `Bande-annonce Serangan Balik (Never Surrender) (2026) VOSTFR` | `(0, 0, 0, 0, 0)` |

`find_trailer` → `TrailerPick('SVw0YMdQ7es', …, 0.9, 'ru language')`.

**Корневая причина.** Релевантность (`HeuristicStrategy._relevant`) — это только вхождение токенов названия и
проверка года, а заголовок без года проверку года проходит всегда. Название фильма — распространённая фраза, поэтому
под неё подходит любой ролик с этой фразой. Дальше ключ ранжирования «кириллица» стоит выше «trailer signal», и
кириллический ролик без единого признака трейлера обгоняет официальный трейлер. Совпадение по одной лишь фразе не
доказывает, что ролик — трейлер этого фильма.

## What Changes

- Кандидат релевантен, только если его заголовок, кроме названия, несёт признак трейлера: слово трейлера или тизера
  либо год. Без признака кандидат отбрасывается до ранжирования.
- В issue #19 это даёт `CALwAlglPIc` (`Serangan Balik | Trailer Resmi | Netflix`); пул из одного шорта даёт
  `video_id` None — пустой ответ вместо неверного ролика.
- Ранжирование, уверенность, reason и retrieval не меняются.

## Standard approach

- TMDB `/movie/{id}/videos` (https://developer.themoviedb.org/reference/movie-videos) отличает трейлер от прочих
  роликов полем `type` (`Trailer`, `Teaser`, `Clip`, `Featurette`, …); у поиска YouTube такого поля нет, ближайший
  доступный признак — слово «trailer/teaser» в заголовке, на что уже опирается ключ `trailer signal`.
- YouTube Data API `search.list` (https://developers.google.com/youtube/v3/docs/search/list) фильтрует длительность
  только корзинами (`videoDuration=short` — меньше четырёх минут), признака Shorts нет. Наблюдение из воспроизведения:
  шорт длится 151 с, официальный трейлер `o0d1IA85D9o` — 144 с, так что длительность их не разделяет.

## Capabilities

### New Capabilities

### Modified Capabilities
- `trailer-selection`: требование `Candidate relevance` добавляет условие признака трейлера в заголовке.

## Impact

- Edited: `src/trailer_search/strategy.py` (`_relevant`, докстринг `HeuristicStrategy`).
- Edited: `src/trailer_search/text.py` (новый `title_years`, его использует `title_year_matches`).
- Edited: `tests/test_strategy.py` (сценарии issue #19), `tests/test_live_ytdlp.py` (live-сценарий).
- Edited (archive): `openspec/specs/trailer-selection/spec.md`.
- Golden set и baseline не меняются (design.md — Risks).
- Edited: `tests/test_text.py` (`title_years`).
