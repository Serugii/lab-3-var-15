# ЛР №3. Чисельні методи для задачі Коші (Ейлер, Хойн, РК4)

**Варіант 15:** y′ = x·e^(−y), y(0) = 0, x ∈ [0; 2], точний розв'язок y = ln(1 + x²/2).

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)

## Встановлення

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt          # numpy, matplotlib
pip install -r requirements-dev.txt      # + pytest, scipy (scipy лише для перевірки в тестах)
```

## Запуск

| Що | Команда |
|---|---|
| GUI (анімація, перемикання n і методів) | `python -m odelab.gui` (опції: `--n 5\|10\|20`, `--method euler\|heun\|rk4\|all`, `--preset 0\|1`) |
| Консоль + експорт CSV | `python -m odelab.cli --f "x*exp(-y)" --x0 0 --y0 0 --xend 2 --n 10 --method all --csv output/res.csv` |
| Консоль у режимі запитів | `python -m odelab.cli --interactive` |
| 6 графіків (3 розв'язки + 3 похибки) | `python scripts/make_plots.py` → `output/solutions_n*.png`, `errors_n*.png`, `overview.png` |
| Таблиці похибок/часу та e(h)/e(h/2) | `python scripts/run_tables.py` → `output/tables.md`, `error_table.csv` |
| Тест стійкості y′ = −20y | `python scripts/stability_test.py` → `output/stability.png` |
| Фінальні PNG графіків і таблиць у `results/` | `python scripts/make_results.py` |
| GIF анімації для звіту | `python scripts/save_animation.py --method rk4 --n 5 --out output/rk4_n5.gif` |
| Тести | `python -m pytest` |

### GUI
* **Метод** (Ейлер / Хойн / РК4 / «Усі методи») та **n = 5/10/20** перемикаються миттєво — показується повний результат; кнопка **Старт** запускає анімацію з початку.
* Анімація йде по кадрах: для кожного кроку з'являються проміжні точки **k₁…k₄** (для РК4; для Хойна k₁, k₂; для Ейлера k₁) з відрізками нахилу, потім додається точка yᵢ₊₁. **Крок ▶** — покадрово, **Скинути**, повзунок швидкості.
* **Автомасштаб** X та Y: межі щокадру рахуються за min/max усього, що зараз намальовано (nan/inf ігноруються). Для прикладу «y′ = −20y», n = 5 вісь Y росте разом із «вибухом» розв'язку.
* Поля **f(x,y)**, **x₀**, **y(x₀)**, **x кінець**, **y точн.(x)** + «Застосувати» (або Enter) — довільна задача. Без точного розв'язку як еталон малюється власний РК4 з n = 2000.
* **Експорт CSV** зберігає `output/result_n<n>.csv` (x, y_exact, y та |похибка| кожного методу).

Функції вводяться у вигляді `x*exp(-y)`, `-20*y`, `sin(x)-y/2`; доступні `exp sin cos tan sinh cosh tanh atan sqrt log ln log10 abs`, константи `pi`, `e`, степінь `**` або `^`. Вирази розбираються через безпечний AST-парсер (без `eval` довільного коду).

## Архітектура (патерн Strategy)

```mermaid
classDiagram
    class Solver {
        <<abstract>>
        +key: str
        +name: str
        +order: int
        +stages: int
        +step(f, x, y, h, trace) float*
        +solve(f, x0, y0, x_end, n, trace) Solution
    }
    class EulerSolver
    class HeunSolver
    class RK4Solver
    class CauchyProblem {
        +f; x0; y0; x_end; exact
        +solve(solver, n) Solution
        +errors(solution)
    }
    class Solution { +x; +y; +h; +elapsed; +trace }
    Solver <|-- EulerSolver
    Solver <|-- HeunSolver
    Solver <|-- RK4Solver
    CauchyProblem ..> Solver : використовує (Strategy)
    Solver ..> Solution
```

* `odelab/solvers.py` — абстрактний `Solver` (метод `step` + спільний шаблонний `solve`), три реалізації та реєстр (`@register_solver`).
* Решта (CLI, GUI, скрипти, таблиці) працює лише з інтерфейсом `Solver` і реєстром.
* `odelab/problem.py` — `CauchyProblem` (контекст), варіант 15 і тест стійкості.
* `odelab/expression.py`, `io_utils.py`, `autoscale.py`, `animation.py`, `analysis.py`, `plotting.py`, `gui.py`, `cli.py`.

### Як додати новий метод
```python
from odelab import Solver, register_solver

@register_solver
class MidpointSolver(Solver):
    key, name, order, stages = "midpoint", "Середньої точки", 2, 2

    def step(self, f, x, y, h, trace=None):
        return y + h * f(x + h / 2, y + h / 2 * f(x, y))
```
Після імпорту цього класу метод автоматично з'являється в GUI, CLI, таблицях і графіках; жоден інтерфейс не змінюється (є тест `test_new_solver_appears_in_gui_without_gui_changes`).

## Аналітична перевірка точного розв'язку
y = ln(1 + x²/2) ⇒ y′ = (x)/(1 + x²/2), e^(−y) = 1/(1 + x²/2) ⇒ x·e^(−y) = x/(1 + x²/2) = y′, y(0) = ln 1 = 0 ✓. (Також перевіряється тестом `test_exact_solution_satisfies_ode_by_substitution`.)

## Результати (варіант 15)

| Метод | n | h | Макс. похибка | Похибка в кінці | Час, мкс |
|---|---:|---:|---:|---:|---:|
| Ейлер | 5 | 0.4 | 1.176e-01 | 5.041e-02 | 7.4 |
| Ейлер | 10 | 0.2 | 5.400e-02 | 2.445e-02 | 10.6 |
| Ейлер | 20 | 0.1 | 2.611e-02 | 1.198e-02 | 16.6 |
| Хойн | 5 | 0.4 | 3.636e-03 | 1.628e-03 | 10.3 |
| Хойн | 10 | 0.2 | 7.150e-04 | 7.150e-04 | 15.7 |
| Хойн | 20 | 0.1 | 2.109e-04 | 2.109e-04 | 26.5 |
| РК4 | 5 | 0.4 | 5.002e-05 | 2.805e-05 | 15.0 |
| РК4 | 10 | 0.2 | 2.689e-06 | 1.380e-06 | 25.8 |
| РК4 | 20 | 0.1 | 1.527e-07 | 7.610e-08 | 45.3 |

Час — медіана 300 запусків (залежить від комп'ютера; наведені значення з тестового запуску).

### Порядок точності e(h)/e(h/2)

| Метод | n | за макс. похибкою | у кінцевій точці | Теорія |
|---|---|---:|---:|---:|
| Ейлер | 5→10 | 2.18 | 2.06 | 2 |
| Ейлер | 10→20 | 2.07 | 2.04 | 2 |
| Хойн | 5→10 | 5.09 | 2.28 | 4 |
| Хойн | 10→20 | 3.39 | 3.39 | 4 |
| РК4 | 5→10 | 18.60 | 20.32 | 16 |
| РК4 | 10→20 | 17.61 | 18.14 | 16 |

Ейлер і РК4 близькі до 2 і 16. У Хойна на грубій сітці відношення «гуляє» (5.09 і 3.39): похибка Хойна змінює знак усередині відрізка (на графіку похибки видно провал), тому максимум зсувається, і асимптотичний режим ще не настав. Це не помилка коду: на дрібніших сітках відношення збігаються до теорії (за максимальною похибкою, n → 2n):

| n → 2n | 20→40 | 40→80 | 80→160 | 160→320 |
|---|---:|---:|---:|---:|
| Ейлер | 2.04 | 2.02 | 2.01 | 2.01 |
| Хойн | 3.74 | 3.88 | 3.94 | 3.97 |
| РК4 | 16.75 | 16.37 | 16.19 | 16.09 |

Тести: `test_rk4_order_of_accuracy_on_lab_grid` (14 < ratio < 20 на сітці ЛР), `test_rk4_order_tightly_converges_to_16` та «тести-мутанти» — РК4 із h замість h/2 у k₂, k₃ або з хибними вагами тест порядку відхиляє.

### Чи правильні коефіцієнти РК4?
Відношення 18.6 та 17.6 перевищує 16 на 10–16 %, але це передасимптотичний ефект (похибка e = C·h⁴ + D·h⁵ + …, а h = 0.4…0.1 ще не мале), а не помилка. Підтвердження: (1) крок збігається з незалежною реалізацією за таблицею Бутчера (різниця ≤ 2·10⁻¹⁶) і виконуються умови порядку Σb = 1, Σbc = ½, Σbc² = ⅓, Σbc³ = ¼; (2) замкнена формула для y′ = −y; (3) відношення монотонно прямує до 16 (16.09 при 160→320); (4) РК4 із навмисними помилками дає 1.9 (h замість h/2) та 4.1 (хибні ваги) — тест їх відхиляє. Звіт: `results/order_report.txt`.

## Стійкість: y′ = −20y, y(0) = 1, [0; 1], метод Ейлера
Для Ейлера yᵢ₊₁ = (1 + λh)·yᵢ, λ = −20; стійкість при |1 + λh| < 1, тобто h < 0.1.

| n | h | 1 + λh | поведінка | yᵢ |
|---|---|---:|---|---|
| 5 | 0.2 | −3 | |y| зростає в 3 рази за крок, знак чергується («вибух») | 1, −3, 9, −27, 81, −243 |
| 10 | 0.1 | −1 | межа стійкості: коливання ±1 без загасання | 1, −1, 1, −1, … |
| 20 | 0.05 | 0 | стійко, без коливань: після першого кроку 0 | 1, 0, 0, … |

Зауваження: при n = 20 множник дорівнює рівно 0, тобто розв'язок «правильний» за стійкістю й знаком, але грубий (точний e^(−20x) загасає плавно). Монотонне загасання з множником ∈ (0,1) починається з n > 20 (наприклад, n = 40: множник 0.5, `python scripts/stability_test.py --ns 5 10 20 40`). Графік: `output/stability.png`.

## Тести та CI
`python -m pytest` — 100+ тестів: вирази (включно з відхиленням небезпечного коду), кроки методів, замкнені формули для y′ = −y, звірка зі **scipy** (DOP853; лише в тестах), порядок точності, стійкість, CSV/CLI, автомасштаб, кадри анімації, GUI на бекенді Agg, смоук-тести скриптів.

CI: `.github/workflows/tests.yml` запускає `pytest` на кожен `push`/`pull_request` (Python 3.10–3.12).

## Структура
```
odelab/       пакет (solvers, problem, expression, io_utils, autoscale, animation, analysis, plotting, gui, cli)
scripts/      make_plots, run_tables, stability_test, save_animation
tests/        pytest
output/       згенеровані графіки, таблиці, CSV, GIF
docs/ailog/   AI Interaction Log (docx) і таблиця внеску (xlsx) + генератори
docs/report/  звіт (docx), генератор зображень make_assets.py та build_report.js
results/      фінальні PNG графіків і таблиць, order_report.txt
COMMITS.md    план комітів з мітками [AI] / [AI+edit] / [manual]
```
