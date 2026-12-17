## Why

Ворота baseline ловят смену исхода только на golden set и только для выбранного ролика. PR
[#35](https://github.com/ekolvah/trailer-search/pull/35) golden set не изменил, но на реальных запросах Lampa
сменил 2 выбора из 22 и перестал считать трейлером 2 верных ролика. Это нашли вручную, разовыми скриптами (issue
[#36](https://github.com/ekolvah/trailer-search/issues/36)); следующему изменению логики пришлось бы писать их заново.

Наблюдение воспроизведено на 22 запросах и 178 кандидатах, `73f9dd4` (main) против `6670cc3` (голова PR #35), только
через публичный API:
- сменились 2 выбора: верный на другой верный и чужой фильм на верный;
- нерелевантными стали 4 кандидата: 2 верных, 1 чужой, 1 не размечен; новых релевантных нет;
- на 33 кейсах golden set различий нет ни в выборе, ни в релевантности.

22 запроса мало, и они не копятся: `run.log` сервиса на приставке очищается при каждом старте
(`tools/chroot-start.sh` в lampa-mediacenter: `: > "$log"`).

## What Changes

- Новая команда `python -m scripts.compare_trailers [--base <ref>] [--head <ref>]` прогоняет две
  версии `trailer_search` по всем замороженным пулам, golden set и запросам Lampa, и печатает отчёт в Markdown. По
  умолчанию сравниваются `origin/main` и рабочее дерево.
- Запросы Lampa лежат в датасете `lampa-requests` закрытого проекта Langfuse, сначала 22 запроса. Верный ответ владелец
  ставит там же. В публичный отчёт попадают только числа, ссылка на запрос и номера кандидатов.
- Код выхода: 0 — препятствий нет; 3 — ухудшился размеченный запрос или у неразмеченного сменился выбор; 2 —
  сравнить не удалось.
- Новая проверка CI `trailer-compare`, обязательная для merge, на каждом PR. Осознанное ухудшение пропускает метка PR
  `regression-accepted`.

## Standard approach

- Замороженный набор и ворота на ухудшение: «runs against a fixed set of test cases»
  (https://langfuse.com/resources/engineering/llm-regression-testing).
- Сравнение с базовым прогоном по каждому кейсу: «which test cases improved, which regressed, and by how much»
  (https://docs.braintrust.dev/evaluate/compare-experiments).
- Хранение запросов и разметки: датасет Langfuse, «a collection of inputs and expected outputs»
  (https://langfuse.com/docs/evaluation/experiments/datasets). Схему ответа проверяет он же (там же, «Schema
  Enforcement»). Чтение и запись — REST, https://cloud.langfuse.com/generated/api/openapi.yml.
- Своим остаётся только запуск двух ревизий библиотеки и правила «стало хуже»: эксперименты Langfuse сравнивают
  сохранённые прогоны, а двух ревизий кода не запускают (design.md, решение 11).
- Исходники ревизии без checkout: `git archive <tree-ish> <path>` (https://git-scm.com/docs/git-archive), распаковка
  `tarfile` с `filter="data"` (https://docs.python.org/3/library/tarfile.html).

## Capabilities

### New Capabilities

Нет.

### Modified Capabilities

- `trailer-eval`: добавляются требования к сравнению версий, к набору запросов Lampa и к проверке PR.

## Impact

- Добавляются: `scripts/compare_trailers.py`, `scripts/selection_worker.py`, `scripts/lampa_requests.py`,
  `tests/test_compare_trailers.py`, `tests/test_lampa_requests.py`, `.github/workflows/trailer-compare.yml`.
- Меняются: `scripts/eval_trailers.py` (поля `season`/`series`, неразмеченный кейс), `tests/test_eval_trailers.py`,
  `README.md` (раздел Develop).
- Настройки GitHub: метка `regression-accepted`, ruleset `trailer-compare`, секреты `LANGFUSE_PUBLIC_KEY` и
  `LANGFUSE_SECRET_KEY`.
- Langfuse: датасет `lampa-requests` в уже подключённом пустом проекте; его создаёт агент. Ключ только для чтения
  создаёт владелец.
- Отдельное изменение в lampa-mediacenter: сервис трейлеров сам отправляет каждый новый запрос в датасет.
- `src/trailer_search` и зависимости не меняются.
- PR #35 после обновления от main станет красным: у него 2 ухудшения. Их надо исправить или принять меткой.
