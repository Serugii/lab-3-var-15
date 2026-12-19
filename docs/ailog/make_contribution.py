"""Створює Excel-таблицю внеску (AI_Contribution) і contribution.json для AI Interaction Log."""
import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

HERE = Path(__file__).resolve().parent
OUT = HERE / "Таблиця_внеску_AI_ЛР3.xlsx"

PH = "[ВПИШИ: хеш коміту]"
# (етап, компонент, назва задачі, що зроблено, хто, AI %, доказ, коментар/промт)
ROWS = [
    ("1. ТЗ", "Вимоги до системи", "Опис технічного завдання",
     "Студент сформулював вимоги (введення/CSV, Strategy, GUI з анімацією й автомасштабом, 6 графіків, таблиці, стійкість, pytest+CI, README, коміти). AI оформив їх як розділ 2 звіту.",
     "Спільно", 40, "Промт №1 (пп. 1–8); Промт №3",
     "Зміст вимог — із запиту студента та завдання ЛР; редакція тексту ТЗ — AI."),
    ("2. Методологія", "Вибір методології", "Ітеративно-інкрементна; що змінилося порівняно з ЛР №2",
     "AI запропонував і обґрунтував методологію за проханням студента. Методологію ЛР №2 студент має вписати сам.",
     "Спільно", 70, "Промт №3",
     "Промт №3: «обери доречну, напр. ітеративну/Agile — поясни, що змінилося»."),
    ("3. Проєктування логіки", "Алгоритми", "Блок-схеми трьох методів, таблиця ідентифікаторів",
     "AI склав формули, намалював блок-схеми (зображення) і таблицю ідентифікаторів.",
     "AI", 95, "Промт №3; файли docs/report/img/flow_*.png", "Студент задав вимогу (структура розділу)."),
    ("3. Проєктування логіки", "Математична модель", "Аналітична перевірка точного розв'язку підстановкою",
     "AI виконав підстановку y = ln(1 + x²/2) у y′ = x·e^(−y) і додав автоматичний тест.",
     "AI", 95, "Промт №3; тест test_exact_solution_satisfies_ode_by_substitution",
     "Студент має самостійно перевірити викладки."),
    ("4. Програмна реалізація", "Ядро обчислень", "Solver (Strategy), методи Ейлера, Хойна, РК4, реєстр",
     "AI написав абстрактний клас, три реалізації, реєстр методів і клас задачі.",
     "AI", 95, f"Промт №1; коміт «[AI] Додано абстрактний Solver…» ({PH})",
     "Промт №1: «методи Ейлера, Хойна та РК4 через патерн Strategy…»."),
    ("4. Програмна реалізація", "Введення/виведення", "Парсер виразів, експорт CSV, консольний інтерфейс",
     "AI реалізував безпечний розбір f(x, y), експорт CSV і CLI.",
     "AI", 95, f"Промт №1 (п. 2); коміти «[AI] … розбір виразів», «[AI] … CSV та консольний інтерфейс» ({PH})", ""),
    ("4. Програмна реалізація", "GUI (matplotlib)", "Анімація з k₁…k₄, автомасштаб X/Y, перемикання n та методів",
     "AI написав GUI; сам виявив і виправив розсинхрон перемикачів (див. AI-лог, розд. 6).",
     "AI", 95, f"Промт №1 (п. 3); коміт «[AI] Додано GUI на matplotlib…» ({PH})",
     "Інтерактивне вікно на реальному дисплеї AI не перевіряв (лише бекенд Agg)."),
    ("5. Аналітичне тестування", "Скрипти аналізу", "6 графіків, таблиця похибок/часу, відношення e(h)/e(h/2)",
     "AI написав скрипти make_plots, run_tables, make_results та згенерував результати.",
     "AI", 95, f"Промт №1 (пп. 4–5), Промт №2; коміт «[AI] Додано скрипти…» ({PH})", ""),
    ("5. Аналітичне тестування", "Модульні тести", "pytest (104 тести), тест порядку точності РК4",
     "AI написав тести (у т. ч. «мутанти» РК4) і запустив їх, виправивши дефекти в самих тестах.",
     "AI", 95, f"Промт №1 (п. 7); коміт «[AI] Додано модульні тести…» ({PH})",
     "Тест порядку РК4 — обов'язкова вимога ЛР."),
    ("5. Аналітичне тестування", "Стійкість", "y′ = −20y: скрипт, графік, пояснення",
     "AI реалізував тест, графік (з додатковою панеллю) і академічне пояснення; студент поставив запитання.",
     "AI", 90, "Промт №1 (п. 6), Промт №2", "Пояснення через множник q = 1 + hλ."),
    ("5. Аналітичне тестування", "Перевірка РК4", "Аналіз відношень похибок, перевірка коефіцієнтів",
     "Студент вимагав показати e(h), e(h/2) і виправити помилку, якщо вона є; AI виконав перевірку (помилки не знайдено) і контроль «зламаного» РК4.",
     "AI", 90, "Промт №2; results/order_report.txt", "РК4: відношення 18,60 і 17,61 — помилки в коефіцієнтах немає."),
    ("6. Моделювання взаємодії", "UML", "Діаграма класів (Strategy) і діаграма послідовності",
     "AI створив обидві діаграми (зображення); тричі доопрацьовував розкладку.",
     "AI", 95, "Промт №3; docs/report/img/uml_*.png", ""),
    ("7. Документування", "CI", "GitHub Actions: pytest при push",
     "AI написав workflow; перевірено лише синтаксис YAML, на GitHub він не запускався.",
     "AI", 95, f"Промт №1 (п. 7); коміт «[AI] Додано GitHub Actions workflow…» ({PH})",
     "Фактичний запуск у GitHub студент має підтвердити скриншотом."),
    ("7. Документування", "README, COMMITS.md, results/", "Документація проєкту та готові PNG результатів",
     "AI написав README, план комітів і зібрав папку results/.",
     "AI", 95, f"Промт №1 (п. 8), Промт №2; коміт «[AI] Додано результати запуску…» ({PH})", ""),
    ("7. Документування", "Звіт", "Звіт до ЛР (docx)",
     "AI написав текст і зображення звіту; студент задав структуру й має вписати ПІБ, методологію ЛР №2, посилання на GitHub.",
     "AI", 90, "Промт №3; файл Звіт_ЛР3_ОДУ.docx", "Місця для заповнення виділені жовтим."),
    ("8. AI Interaction Log", "Звіт про використання AI", "AI Interaction Log і ця таблиця",
     "AI склав документ і таблицю за фактами з діалогу; студент поставив завдання й надав зразок.",
     "AI", 90, "Промт №4; файли AI_Interaction_Log_ЛР3.docx, цей файл",
     "Частки — експертна оцінка за діалогом, не точний вимір."),
    ("7. Документування", "Репозиторій", "Публікація в GitHub, коміти з мітками [AI]/[AI+edit]/[manual]",
     "Не виконано на момент складання логу. Виконує студент; мітки мають відповідати тому, що реально зроблено.",
     "Самостійно", None, "[ВПИШИ: посилання на репозиторій]", "Див. COMMITS.md та розд. 5 AI-логу."),
    ("8. AI Interaction Log", "Докази", "Скриншоти діалогу та публічне посилання на чат",
     "Не виконано на момент складання логу. Виконує студент.",
     "Самостійно", None, "[ВПИШИ: скриншоти; посилання на чат]", ""),
]

wb = Workbook()
ws = wb.active
ws.title = "Внесок"
thin = Side(style="thin", color="000000")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
FONT = "Arial"
green = PatternFill("solid", fgColor="92D050")
yellow = PatternFill("solid", fgColor="FFFF00")

ws["A1"] = "Таблиця внеску в роботу (ЛР №3, варіант 15) — за зразком Example_AI-ILog"
ws["A1"].font = Font(name=FONT, bold=True, size=13)
ws["A2"] = ("Частки — експертна оцінка за фактами діалогу з AI; «Частка студента» = 100 − «Частка AI». "
            "Жовтим виділено поля, які заповнює студент.")
ws["A2"].font = Font(name=FONT, italic=True, size=10)

headers = ["№ п.п", "Етап", "Компонент системи", "Назва задачі", "Що зроблено",
           "Хто розробляв (Самостійно / AI / Спільно)", "Частка AI, %", "Частка студента, %",
           "Доказ (промт / коміт / скриншот)", "Коментар / Промт"]
HR = 4
for c, h in enumerate(headers, 1):
    cell = ws.cell(row=HR, column=c, value=h)
    cell.font = Font(name=FONT, bold=True, size=10)
    cell.fill = green
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = border
ws.row_dimensions[HR].height = 48

first = HR + 1
for i, (stage, comp, task, what, who, ai, proof, note) in enumerate(ROWS):
    r = first + i
    vals = [i + 1, stage, comp, task, what, who, ai, None, proof, note]
    for c, v in enumerate(vals, 1):
        cell = ws.cell(row=r, column=c, value=v)
        cell.font = Font(name=FONT, size=10)
        cell.border = border
        cell.alignment = Alignment(vertical="top", wrap_text=True,
                                   horizontal="center" if c in (1, 6, 7, 8) else "left")
    if ai is not None:
        ws.cell(row=r, column=8, value=f"=100-G{r}")
        ws.cell(row=r, column=7).number_format = "0"
        ws.cell(row=r, column=8).number_format = "0"
    else:
        for c in (7, 8):
            ws.cell(row=r, column=c, value="—")
    if "[ВПИШИ" in proof:
        ws.cell(row=r, column=9).fill = yellow
last = first + len(ROWS) - 1

s = last + 2
labels = [("Середня частка AI за виконаними етапами, %", f"=AVERAGE(G{first}:G{last})"),
          ("Середня частка студента за виконаними етапами, %", f"=AVERAGE(H{first}:H{last})"),
          ("Кількість етапів із оцінкою / усього рядків", f'=COUNT(G{first}:G{last})&" / "&ROWS(G{first}:G{last})')]
for k, (lab, f) in enumerate(labels):
    ws.cell(row=s + k, column=5, value=lab).font = Font(name=FONT, bold=True, size=10)
    ws.cell(row=s + k, column=5).alignment = Alignment(horizontal="right")
    c = ws.cell(row=s + k, column=7, value=f)
    c.font = Font(name=FONT, bold=True, size=10)
    c.alignment = Alignment(horizontal="center")
    if k < 2:
        c.number_format = "0.0"
ws.cell(row=s + 3, column=5,
        value="Два останні рядки таблиці не мають часток: на момент складання вони не виконані й не враховані в середніх."
        ).font = Font(name=FONT, italic=True, size=9)
ws.cell(row=s + 3, column=5).alignment = Alignment(horizontal="right")

for col, w in zip("ABCDEFGHIJ", [6, 22, 24, 34, 58, 16, 11, 13, 40, 40]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = ws.cell(row=first, column=1)
ws.sheet_view.zoomScale = 90
ws.page_setup.orientation = "landscape"
ws.page_setup.fitToWidth = 1
ws.page_setup.fitToHeight = 0
ws.sheet_properties.pageSetUpPr.fitToPage = True

# ---------------- аркуш з поясненнями
nt = wb.create_sheet("Пояснення")
lines = [
    ("Як оцінено частки", True),
    ("• Частка AI — частка роботи, яку фактично виконав AI (код, тести, діаграми, тексти) за цим діалогом.", False),
    ("• Постановка вимог, надання завдання/зразка і запитання до AI без реалізації оцінено в 5–10 %.", False),
    ("• Рядки, де студент сформулював зміст (ТЗ), оцінено вище (60 %), бо зміст вимог належить студенту.", False),
    ("• Це експертна оцінка, а не точний вимір. Студент має змінити цифри, якщо реально виконував більше "
     "(перевірку, запуск, правки коду, власні тексти). Не завищуйте частку студента: AI-лог звіряють з історією комітів.", False),
    ("", False),
    ("Що ще не виконано (не входить до середніх)", True),
    ("• Публікація репозиторію на GitHub, коміти з мітками [AI]/[AI+edit]/[manual], запуск CI.", False),
    ("• Скриншоти діалогу та публічне посилання на чат.", False),
    ("", False),
    ("Обмеження перевірки", True),
    ("• GUI перевірено лише на неінтерактивному бекенді Agg (скриншоти кадрів); у реальному вікні AI його не запускав.", False),
    ("• Workflow GitHub Actions перевірено лише як YAML; фактичний запуск на GitHub не проводився.", False),
]
for i, (t, b) in enumerate(lines, 1):
    c = nt.cell(row=i, column=1, value=t)
    c.font = Font(name=FONT, bold=b, size=11 if b else 10)
    c.alignment = Alignment(wrap_text=True, vertical="top")
nt.column_dimensions["A"].width = 130

wb.save(OUT)

rows_json = [dict(n=i + 1, stage=r[0], comp=r[1], task=r[2], who=r[4], ai=r[5]) for i, r in enumerate(ROWS)]
nums = [r["ai"] for r in rows_json if r["ai"] is not None]
json.dump(dict(rows=rows_json, avg_ai=sum(nums) / len(nums), n_rated=len(nums), n_all=len(rows_json)),
          open(HERE / "contribution.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("saved", OUT, "avg AI =", round(sum(nums) / len(nums), 1))
