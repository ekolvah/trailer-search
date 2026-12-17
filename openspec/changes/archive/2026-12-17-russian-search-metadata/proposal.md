## Why

Issue #37: для сериала `Химкинские ведьмы` / 2025 / сезон 2 выбран анонс `_7vOfilOU1g` с `confidence` 0.9 и `reason`
`ru language`, хотя в том же пуле есть русские трейлеры второго сезона.

**Воспроизведение** (live yt-dlp 2026.10.26, 2026-12-17, текущий код): `find_trailer` → `_7vOfilOU1g`, 0.9,
`ru language`. Тот же поиск `Химкинские ведьмы 2 сезон trailer` без языка и с `lang=ru`:

| video_id | title сейчас | title с `lang=ru` |
|---|---|---|
| `1XL4V3Am-Ec` | `Khimki Witches \| Season 2 \| Episodes 1-16 \| Russian Trailer \| 2026 \| …` | `Химкинские ведьмы \| 2 сезон \| 1-16 серия \| Русский трейлер \| 2026 \| …` |
| `l10ru6RiUtY` | `Khimki Witches Season 2 - Trailer 1080p` | `Химкинские ведьмы 2 сезон - Трейлер 1080p` |
| `_7vOfilOU1g` | `Химкинские ведьмы 2 сезон 1–16 серия \| комедия \| СТС \| АНОНС 2026 \| …` | без изменений |

Полные страницы роликов (`yt_dlp --print`) подтверждают: русский заголовок — оригинал, английский — перевод.

**Корневая причина.** yt-dlp без настройки `lang` отправляет YouTube `hl=en`
(`yt_dlp/extractor/youtube/_base.py:691` и `:758`, `'hl': self._preferred_lang or 'en'`), и страница поиска
возвращает русские заголовки в английском переводе, если он есть. Настоящие русские трейлеры теряют в ранжировании
ключ «кириллица», и выигрывает единственный непереведённый ролик с цифрой сезона. Выбор работает верно, но получает
искажённые заголовки.

## What Changes

- yt-dlp retriever запрашивает у YouTube русские метаданные (`lang=ru`).
- В issue #37 выбирается русский трейлер второго сезона, а не анонс (замеры — design.md, Risks).
- Ранжирование, релевантность, уверенность и YouTube Data API retriever не меняются.

## Standard approach

- README yt-dlp 2026.10.26, раздел «EXTRACTOR ARGUMENTS», `youtube`
  (https://github.com/yt-dlp/yt-dlp/blob/2026.10.26/README.md#youtube): "`lang`: Prefer translated metadata (`title`,
  `description` etc) of this language code". Это штатная настройка ровно для этой задачи.

## Capabilities

### New Capabilities

### Modified Capabilities
- `trailer-retrieval`: требование `yt-dlp retriever` добавляет запрос русских метаданных.

## Impact

- Edited: `src/trailer_search/ytdlp.py` (одна опция в `YtDlpRetriever.__init__`).
- Edited: `tests/test_ytdlp.py` (опция в `test_flat_search_bounded_options`), `tests/test_live_ytdlp.py` (live-сценарий).
- Edited (archive): `openspec/specs/trailer-retrieval/spec.md`.
- Added, removed: нет.
