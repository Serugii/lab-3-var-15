# Готовий список комітів

Мітки за вимогами ЛР: `[AI]` — код згенеровано AI без змін; `[AI+edit]` — AI згенерував, ви реально доопрацювали; `[manual]` — написано самостійно.

> Весь код у цьому архіві згенерував AI, тому чесна мітка для нього — `[AI]`. Змінюйте її на `[AI+edit]` лише для комітів, де ви справді щось правили (змінили код, тести, пояснення). Комітів `[manual]` має бути стільки, скільки ви зробили самі (ТЗ, методологія, UML, звіт, аналіз), — вони нижче позначені як ваші власні файли.

| № | Повідомлення коміту | Файли |
|---|---|---|
| 1 | `[manual] Додано ТЗ та вибір методології` | ваші `docs/TZ.md`, `docs/methodology.md` |
| 2 | `[AI] Додано безпечний розбір виразів f(x, y)` | `odelab/expression.py` |
| 3 | `[AI] Додано абстрактний Solver, методи Ейлера, Хойна, РК4 (Strategy) та CauchyProblem` | `odelab/solvers.py`, `odelab/problem.py`, `odelab/__init__.py` |
| 4 | `[AI] Додано експорт CSV та консольний інтерфейс` | `odelab/io_utils.py`, `odelab/cli.py` |
| 5 | `[AI] Додано автомасштабування осей і логіку кадрів анімації` | `odelab/autoscale.py`, `odelab/animation.py` |
| 6 | `[AI] Додано GUI на matplotlib: перемикання n/методів, анімація з k1..k4` | `odelab/gui.py` |
| 7 | `[AI] Додано аналіз похибок, порядку точності та модуль графіків` | `odelab/analysis.py`, `odelab/plotting.py` |
| 8 | `[AI] Додано скрипти: 6 графіків, таблиці, тест стійкості, GIF` | `scripts/` |
| 9 | `[AI] Додано модульні тести pytest, включно з тестом порядку РК4` | `tests/`, `pyproject.toml`, `requirements*.txt` |
| 10 | `[AI] Додано GitHub Actions workflow для запуску тестів` | `.github/workflows/tests.yml`, `.gitignore` |
| 11 | `[AI] Додано результати запуску (графіки, таблиці, CSV, GIF)` | `output/` |
| 12 | `[AI+edit] README: додано мої висновки до результатів` | `README.md` (після вашого редагування) |
| 13 | `[AI] Додано UML-діаграми класів і послідовності` | `docs/report/img/uml_*.png` (діаграми створив AI; `[manual]` — лише якщо намалюєте власні) |
| 14 | `[manual] Порівняльний аналіз результатів і висновки до звіту` | `docs/report/` (`[manual]` — лише якщо ви писали самі; текст звіту від AI — `[AI]`/`[AI+edit]`) |
| 15 | `[AI+edit] Додано AI Interaction Log і таблицю внеску` | `docs/ailog/` (мітка `[AI+edit]` — після того, як ви заповните поля й скоригуєте цифри) |

## Команди
```bash
git init && git add docs/TZ.md docs/methodology.md
git commit -m "[manual] Додано ТЗ та вибір методології"
git add odelab/expression.py && git commit -m "[AI] Додано безпечний розбір виразів f(x, y)"
git add odelab/solvers.py odelab/problem.py odelab/__init__.py
git commit -m "[AI] Додано абстрактний Solver, методи Ейлера, Хойна, РК4 (Strategy) та CauchyProblem"
git add odelab/io_utils.py odelab/cli.py
git commit -m "[AI] Додано експорт CSV та консольний інтерфейс"
git add odelab/autoscale.py odelab/animation.py
git commit -m "[AI] Додано автомасштабування осей і логіку кадрів анімації"
git add odelab/gui.py
git commit -m "[AI] Додано GUI на matplotlib: перемикання n/методів, анімація з k1..k4"
git add odelab/analysis.py odelab/plotting.py
git commit -m "[AI] Додано аналіз похибок, порядку точності та модуль графіків"
git add scripts && git commit -m "[AI] Додано скрипти: 6 графіків, таблиці, тест стійкості, GIF"
git add tests pyproject.toml requirements.txt requirements-dev.txt
git commit -m "[AI] Додано модульні тести pytest, включно з тестом порядку РК4"
git add .github .gitignore && git commit -m "[AI] Додано GitHub Actions workflow для запуску тестів"
git add output && git commit -m "[AI] Додано результати запуску (графіки, таблиці, CSV, GIF)"
git add README.md COMMITS.md && git commit -m "[AI+edit] README: додано мої висновки до результатів"
```
