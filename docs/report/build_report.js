// Збирає звіт: node docs/report/build_report.js  →  docs/report/Звіт_ЛР3_ОДУ.docx
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType,
  ShadingType, AlignmentType, HeadingLevel, LevelFormat, Footer, PageNumber, BorderStyle,
  VerticalAlign,
} = require("docx");

const HERE = __dirname;
const IMG = (n) => path.join(HERE, "img", n);
const D = JSON.parse(fs.readFileSync(path.join(HERE, "data.json"), "utf8"));

// ------------------------------------------------------------------ форматування чисел (десяткова кома)
const num = (x, d = 2) => x.toFixed(d).replace(".", ",").replace("-", "−");
const SUP = { "-": "⁻", "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹" };
const sci = (x, d = 2) => {
  const [m, e] = x.toExponential(d).split("e");
  return `${m.replace(".", ",")}·10${String(parseInt(e, 10)).split("").map((c) => SUP[c]).join("")}`;
};

// ------------------------------------------------------------------ розмітка рядків:  **жирний**, _{нижній}, ^{верхній}, [ВПИШИ…] (жовте)
const FONT = "Times New Roman";
function runs(text, base = {}) {
  const out = [];
  const re = /(\[ВПИШИ[^\]]*\])|(\*\*[^*]+\*\*)|(_\{[^}]*\})|(\^\{[^}]*\})/g;
  let last = 0, m;
  const push = (t, extra = {}) => t && out.push(new TextRun({ text: t, font: FONT, ...base, ...extra }));
  while ((m = re.exec(text))) {
    push(text.slice(last, m.index));
    const tok = m[0];
    if (m[1]) push(tok, { highlight: "yellow" });
    else if (m[2]) push(tok.slice(2, -2), { bold: true });
    else if (m[3]) push(tok.slice(2, -1), { subScript: true });
    else push(tok.slice(2, -1), { superScript: true });
    last = m.index + tok.length;
  }
  push(text.slice(last));
  return out;
}

const SZ = 24; // 12 pt
const para = (text, o = {}) => new Paragraph({
  children: runs(text, { size: o.size ?? SZ, bold: o.bold, italics: o.italics }),
  alignment: o.align ?? AlignmentType.JUSTIFIED,
  spacing: { before: o.before ?? 0, after: o.after ?? 100, line: o.line ?? 276 },
  indent: o.indent, keepNext: o.keepNext, keepLines: o.keepLines,
});
const h1 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: runs(t, { bold: true, size: 28 }) });
const h2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: runs(t, { bold: true, size: SZ }) });
const formula = (t) => para(t, { align: AlignmentType.CENTER, italics: true, after: 60 });
const bullet = (t) => new Paragraph({
  numbering: { reference: "bul", level: 0 }, children: runs(t, { size: SZ }),
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 50, line: 276 },
});
const numbered = (t, ref = "num1") => new Paragraph({
  numbering: { reference: ref, level: 0 }, children: runs(t, { size: SZ }),
  alignment: AlignmentType.JUSTIFIED, spacing: { after: 50, line: 276 },
});
const caption = (t) => para(t, { align: AlignmentType.CENTER, size: 22, after: 160, before: 40 });
const tcaption = (t) => para(t, { align: AlignmentType.LEFT, size: 22, after: 60, before: 120, keepNext: true });
const code = (lines) => lines.map((l, i) => new Paragraph({
  children: [new TextRun({ text: l || " ", font: "Courier New", size: 19 })],
  shading: { type: ShadingType.CLEAR, fill: "F2F2F2" },
  spacing: { after: 0, line: 240 }, keepLines: true, keepNext: i < lines.length - 1,
  indent: { left: 200, right: 200 },
}));

// ------------------------------------------------------------------ зображення
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
const CM = 37.795; // px на см (96 dpi)
function image(file, widthCm, alt) {
  const { w, h } = pngSize(file);
  const wpx = Math.round(widthCm * CM), hpx = Math.round((widthCm * CM * h) / w);
  return new ImageRun({
    type: "png", data: fs.readFileSync(file), transformation: { width: wpx, height: hpx },
    altText: { title: alt, description: alt, name: alt },
  });
}
const imgPara = (file, widthCm, alt) => new Paragraph({
  children: [image(file, widthCm, alt)], alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 80, after: 0 },
});

// ------------------------------------------------------------------ таблиці
const CONTENT_W = 9355; // DXA: A4, поля 3 / 1,5 см
const thin = { style: BorderStyle.SINGLE, size: 4, color: "808080" };
const borders = { top: thin, bottom: thin, left: thin, right: thin };
const none = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: none, bottom: none, left: none, right: none };

function cell(text, width, o = {}) {
  return new TableCell({
    width: { size: width, type: WidthType.DXA },
    borders: o.noBorder ? noBorders : borders,
    shading: o.fill ? { type: ShadingType.CLEAR, fill: o.fill, color: "auto" } : undefined,
    margins: { top: 50, bottom: 50, left: 90, right: 90 },
    verticalAlign: o.valign ?? VerticalAlign.CENTER,
    children: o.children ?? [new Paragraph({
      children: runs(String(text), { size: o.size ?? 21, bold: o.bold }),
      alignment: o.align ?? AlignmentType.CENTER, spacing: { after: 0, line: 252 }, keepNext: o.keepNext,
    })],
  });
}
function table(widths, header, rows, o = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const aligns = o.aligns ?? widths.map(() => AlignmentType.CENTER);
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    alignment: AlignmentType.CENTER,
    rows: [
      new TableRow({ tableHeader: true, cantSplit: true,
        children: header.map((t, i) => cell(t, widths[i], { bold: true, fill: "D9E2F3", keepNext: true })) }),
      ...rows.map((r, ri) => new TableRow({ cantSplit: true,
        children: r.map((t, i) => cell(t, widths[i], { align: aligns[i], fill: o.fills?.[ri], keepNext: ri < rows.length - 1 })) })),
    ],
  });
}
const gap = (after = 120) => new Paragraph({ children: [], spacing: { after } });

// ------------------------------------------------------------------ дані
const E = (k, n) => D.errors.find((r) => r.method_key === k && r.n === n);
const O = (k, a) => D.orders.find((r) => r.key === k && r.a === a);
const name = { euler: "Ейлер", heun: "Хойн", rk4: "РК4" };
const rk4o = [O("rk4", 5), O("rk4", 10)];
const speedup = Math.round(E("euler", 20).max_error / E("rk4", 5).max_error);

const C = []; // вміст документа

// ================================================================== ТИТУЛКА
const tp = (t, o = {}) => para(t, { align: AlignmentType.CENTER, ...o });
C.push(
  tp("", { before: 1800 }),
  tp("ЗВІТ", { size: 36, bold: true, after: 120 }),
  tp("про виконання лабораторної роботи № 3", { size: 28, after: 200 }),
  tp("Тема: «Чисельні методи розв'язання задачі Коші для звичайних диференціальних рівнянь»", { size: 26, after: 1500 }),
  para("**Виконав:** [ВПИШИ: ПІБ]", { align: AlignmentType.LEFT, indent: { left: 3800 }, after: 80 }),
  para("**Група:** 2", { align: AlignmentType.LEFT, indent: { left: 3800 }, after: 80 }),
  para("**Варіант:** 15", { align: AlignmentType.LEFT, indent: { left: 3800 }, after: 80 }),
  para("**Задача:** y′ = x·e^{−y}, y(0) = 0, x ∈ [0; 2], точний розв'язок y = ln(1 + x²/2)", { align: AlignmentType.LEFT, indent: { left: 3800 }, after: 80 }),
  tp("", { before: 2400 }),
  tp("2026", { size: 26 }),
  new Paragraph({ children: [], pageBreakBefore: true, spacing: { after: 0 } }),
);

// ================================================================== 1. МЕТА
C.push(h1("1. Мета роботи"));
C.push(para("Розробити програмний продукт, що розв'язує задачу Коші y′ = f(x, y), y(x_{0}) = y_{0} методами Ейлера, модифікованим методом Ейлера (Хойна) та Рунге–Кутта 4-го порядку (РК4); експериментально визначити порядок точності методів і дослідити стійкість явного методу Ейлера."));

// ================================================================== 2. ТЗ
C.push(h1("2. Технічне завдання"));
C.push(para("**Призначення:** чисельне розв'язання задачі Коші на відрізку [x_{0}; x_{к}] з рівномірним кроком h = (x_{к} − x_{0})/n, оцінка похибки відносно точного розв'язку, візуальне порівняння методів.", { keepNext: true }));
C.push(para("**Функціональні вимоги:**", { after: 40, keepNext: true }));
[
  "введення правої частини f(x, y), початкових умов x_{0}, y_{0}, кінця інтервалу та кількості кроків n; експорт результатів у CSV;",
  "три методи (Ейлер, Хойн, РК4) за патерном Strategy: новий метод додається без зміни інтерфейсу; бібліотечні розв'язувачі (scipy) — лише для перевірки в тестах;",
  "графічний інтерфейс (matplotlib): перемикання n = 5/10/20 і методів, анімація побудови розв'язку крок за кроком, для РК4 — проміжні точки k_{1}…k_{4}, автоматичне масштабування осей X та Y за min/max даних;",
  "6 графіків: розв'язки (n = 5, 10, 20: точний + три методи) та похибки |y(x_{i}) − y_{i}|;",
  "таблиця для n = 5, 10, 20 (максимальна похибка, похибка в кінцевій точці, час) і відношення e(h)/e(h/2) для 5 → 10 → 20;",
  "тест стійкості: y′ = −20y, y(0) = 1 на [0; 1] методом Ейлера для n = 5, 10, 20;",
  "модульні тести pytest (включно з тестом порядку точності РК4) та CI (GitHub Actions) із запуском тестів при push.",
].forEach((t) => C.push(numbered(t)));
C.push(para("**Обмеження:** Python ≥ 3.10; бібліотеки numpy, matplotlib; вирази користувача розбираються безпечно (AST-розбір, без виконання довільного коду); точний розв'язок потрібен лише для оцінки похибки (за його відсутності еталоном слугує РК4 з n = 2000).", { before: 60 }));

// ================================================================== 3. МЕТОДОЛОГІЯ
C.push(h1("3. Вибір методології"));
C.push(para("У лабораторній роботі № 2 застосовано [ВПИШИ: назва методології, напр. Waterfall]. Для ЛР № 3 обрано **ітеративно-інкрементну (Agile-орієнтовану) методологію**: коротка ітерація завершується працездатним інкрементом, який одразу перевіряється тестами."));
C.push(para("**Обґрунтування.** Основні результати роботи — порядок збіжності та межа стійкості — є емпіричними й з'являються лише в ході тестування. Помилку в коефіцієнтах РК4 або в кроці (h замість h/2 у k_{2}, k_{3}) потрібно виявити одразу після реалізації методу, а не наприкінці розробки. Архітектура Strategy також розрахована на поступове нарощування методів.", { keepNext: true }));
C.push(tcaption("Таблиця 1 — Що змінилося порівняно з ЛР № 2"));
C.push(table([1900, 3300, 4155], ["Аспект", "ЛР № 2 (послідовна модель)", "ЛР № 3 (ітеративна модель)"], [
  ["Порядок робіт", "Етапи ТЗ → проєкт → код → тести виконуються один раз у фіксованому порядку", "5 коротких ітерацій; кожна дає працюючий інкремент"],
  ["Тестування", "Наприкінці розробки", "З першої ітерації; перевірка порядку точності одразу після методів"],
  ["Зворотний зв'язок", "Після завершення етапу", "На кожному коміті: CI запускає pytest"],
  ["Зміна рішень", "Дорога (повернення до попередніх етапів)", "Дешева: напр., після аналізу додано контроль «зламаного» РК4 та збільшену панель на графіку стійкості"],
  ["Артефакти", "Звіт наприкінці", "Історія комітів з мітками [AI] / [AI+edit] / [manual]"],
], { aligns: [AlignmentType.LEFT, AlignmentType.LEFT, AlignmentType.LEFT] }));
C.push(para("**Ітерації:** І1 — ядро (Solver, три методи) і перевірка збіжності; І2 — розбір виразів, CSV, консольний інтерфейс; І3 — аналіз (таблиці, 6 графіків, стійкість); І4 — GUI з анімацією та автомасштабуванням; І5 — модульні тести, CI, документація.", { before: 100 }));

// ================================================================== 4. ПРОЄКТУВАННЯ ЛОГІКИ
C.push(h1("4. Проєктування логіки"));
C.push(h2("4.1. Розрахункові формули"));
C.push(para("Сітка: h = (x_{к} − x_{0})/n, x_{i} = x_{0} + i·h, i = 0…n.", { keepNext: true, after: 60 }));
C.push(para("**Ейлер** (порядок 1):", { after: 20, keepNext: true }));
C.push(formula("y_{i+1} = y_{i} + h·f(x_{i}, y_{i})"));
C.push(para("**Хойн** (порядок 2, предиктор–коректор):", { after: 20, keepNext: true }));
C.push(formula("k_{1} = f(x_{i}, y_{i}),  k_{2} = f(x_{i} + h, y_{i} + h·k_{1}),  y_{i+1} = y_{i} + h·(k_{1} + k_{2})/2"));
C.push(para("**РК4** (порядок 4):", { after: 20, keepNext: true }));
C.push(formula("k_{1} = f(x_{i}, y_{i}),  k_{2} = f(x_{i} + h/2, y_{i} + h·k_{1}/2),"));
C.push(formula("k_{3} = f(x_{i} + h/2, y_{i} + h·k_{2}/2),  k_{4} = f(x_{i} + h, y_{i} + h·k_{3}),"));
C.push(formula("y_{i+1} = y_{i} + h·(k_{1} + 2k_{2} + 2k_{3} + k_{4})/6"));

C.push(h2("4.2. Блок-схеми методів"));
{
  const files = ["flow_euler.png", "flow_heun.png", "flow_rk4.png"];
  const sizes = files.map((f) => pngSize(IMG(f)));
  // єдиний масштаб для всіх схем (щоб шрифт був однаковий); природний розмір: 220 dpi
  const SC = 0.72;
  const wCm = sizes.map((s) => (s.w / 220) * 2.54 * SC);
  const colW = wCm.map((w) => Math.round(w * 567) + 120);
  C.push(new Table({
    width: { size: colW.reduce((x, y) => x + y, 0), type: WidthType.DXA }, columnWidths: colW, alignment: AlignmentType.CENTER,
    rows: [new TableRow({ cantSplit: true, children: files.map((f, i) => cell("", colW[i], {
      noBorder: true, valign: VerticalAlign.TOP,
      children: [new Paragraph({ children: [image(IMG(f), wCm[i], f)], alignment: AlignmentType.CENTER, keepNext: true, spacing: { after: 0 } })],
    })) })],
  }));
  C.push(caption("Рис. 1 — Блок-схеми: а) метод Ейлера; б) метод Хойна; в) метод РК4 (виділений блок — крок методу)"));
}

C.push(h2("4.3. Таблиця ідентифікаторів"));
C.push(tcaption("Таблиця 2 — Ідентифікатори програми"));
C.push(table([1500, 1750, 1300, 4805], ["У коді", "Позначення", "Тип", "Призначення"], [
  ["f", "f(x, y)", "callable", "права частина рівняння"],
  ["x0, y0", "x_{0}, y_{0}", "float", "початкові умови"],
  ["x_end", "x_{к}", "float", "кінець інтервалу"],
  ["n", "n", "int", "кількість кроків"],
  ["h", "h", "float", "крок інтегрування, (x_end − x0)/n"],
  ["xs, ys", "x_{i}, y_{i}", "ndarray", "сітка та чисельний розв'язок"],
  ["k1…k4", "k_{1}…k_{4}", "float", "нахили (стадії) методу; y_pred = y* — предиктор Хойна"],
  ["exact", "y(x)", "callable", "точний розв'язок ln(1 + x²/2)"],
  ["err", "|y(x_{i}) − y_{i}|", "ndarray", "похибка у вузлах сітки"],
  ["e_max, e_end", "e, e_{к}", "float", "максимальна похибка; похибка в кінцевій точці"],
  ["ratio", "e(h)/e(h/2)", "float", "відношення похибок для оцінки порядку"],
  ["q", "q = 1 + hλ", "float", "множник підсилення методу Ейлера"],
  ["order, stages", "p, s", "int", "порядок точності; кількість обчислень f за крок"],
], { aligns: [AlignmentType.LEFT, AlignmentType.CENTER, AlignmentType.CENTER, AlignmentType.LEFT] }));

C.push(h2("4.4. Аналітична перевірка точного розв'язку"));
C.push(para("Рівняння з відокремлюваними змінними: e^{y} dy = x dx ⇒ e^{y} = x²/2 + C; з y(0) = 0 отримуємо C = 1, тобто y = ln(1 + x²/2). Перевіримо підстановкою в y′ = x·e^{−y}:", { keepNext: true }));
C.push(numbered("початкова умова: y(0) = ln 1 = 0 — виконується;", "num2"));
C.push(numbered("ліва частина: y′ = (1 + x²/2)′ / (1 + x²/2) = x / (1 + x²/2);", "num2"));
C.push(numbered("права частина: x·e^{−y} = x·e^{−ln(1 + x²/2)} = x / (1 + x²/2).", "num2"));
C.push(para(`Ліва і права частини збігаються тотожно, тому y = ln(1 + x²/2) — розв'язок задачі Коші. Числовий контроль: y(2) = ln 3 = ${num(D.exact_end, 6)}; еталонний розв'язувач scipy (DOP853) збігається з формулою до 10^{−10} (автоматичний тест).`, { before: 60 }));

// ================================================================== 5. РЕАЛІЗАЦІЯ
C.push(h1("5. Програмна реалізація"));
C.push(para("Мова Python 3.12, пакет odelab. Модулі: solvers (методи й реєстр), problem (постановка задачі), expression (безпечний розбір f(x, y)), io_utils (CSV), autoscale, animation, analysis, plotting, gui, cli; скрипти make_plots, run_tables, stability_test, make_results."));
C.push(para("**Патерн Strategy.** Абстрактний клас Solver оголошує єдиний абстрактний метод step(f, x, y, h, trace), який обчислює один крок; цикл по сітці solve — спільний «шаблонний» метод. EulerSolver, HeunSolver, RK4Solver лише реалізують step. Клас CauchyProblem (контекст) приймає будь-яку стратегію: problem.solve(solver, n). Реєстр @register_solver надає перелік методів для GUI, CLI, таблиць і графіків, тому новий метод додається без зміни інтерфейсу:", { keepNext: true }));
C.push(...code([
  "@register_solver",
  "class MidpointSolver(Solver):",
  "    key, name, order, stages = \"midpoint\", \"Середньої точки\", 2, 2",
  "    def step(self, f, x, y, h, trace=None):",
  "        return y + h * f(x + h/2, y + h/2 * f(x, y))",
]));
C.push(para("Цю властивість перевіряє тест: метод з'являється в GUI (перемикач методу, анімація стадій) без жодних правок інтерфейсу.", { before: 80 }));
C.push(para("**GUI** (рис. 2): перемикачі методу (в т.ч. «Усі методи») та n = 5/10/20 показують результат миттєво; «Старт» запускає покадрову анімацію: для кожного кроку з'являються проміжні точки k_{1}…k_{4} із відрізками нахилу, потім точка y_{i+1}. Межі осей X та Y щокадру обчислюються за min/max намальованих даних (значення nan/inf ігноруються), тому «вибух» розв'язку в тесті стійкості залишається у видимій зоні. Поля введення (f, x_{0}, y_{0}, x_{к}, точний розв'язок) і кнопка «Експорт CSV» реалізують вимогу введення/експорту."));
C.push(imgPara(IMG("gui_rk4.png"), 12.5, "Інтерфейс програми"));
C.push(caption("Рис. 2 — Інтерфейс: РК4, n = 5, кадр анімації з проміжними точками k_{1}…k_{3} другого кроку"));
C.push(para("**Тести та CI.** 104 тести pytest (табл. 3); workflow .github/workflows/tests.yml запускає pytest при кожному push/pull request на Python 3.10–3.12. Репозиторій: [ВПИШИ: посилання на GitHub]. Код створено за участі AI; розподіл ролей і промти наведено в AI Interaction Log."));

// ================================================================== 6. ТЕСТУВАННЯ
C.push(h1("6. Тестування"));
C.push(h2("6.1. Модульні тести"));
C.push(tcaption("Таблиця 3 — Склад набору тестів (pytest, 104 тести, усі пройдені)"));
C.push(table([2600, 900, 5855], ["Файл", "Тестів", "Що перевіряється"], [
  ["test_solvers", "21", "кроки методів (вручну), замкнені формули для y′ = −y, сітка, валідація, реєстр Strategy"],
  ["test_accuracy", "20", "підстановка точного розв'язку, звірка зі scipy, порядок точності, «зламаний» РК4"],
  ["test_stability", "12", "y′ = −20y: n = 5, 10, 20, поріг h < 0,1, порівняння з РК4"],
  ["test_expression", "17", "розбір виразів, відхилення небезпечного коду"],
  ["test_io_cli", "7", "експорт CSV, консольний інтерфейс"],
  ["test_autoscale_animation", "10", "межі осей, послідовність кадрів"],
  ["test_gui", "14", "перемикання n/методу, кадри k_{1}…k_{4}, автомасштаб, CSV (Agg)"],
  ["test_scripts", "3", "скрипти створюють усі графіки й таблиці"],
], { aligns: [AlignmentType.LEFT, AlignmentType.CENTER, AlignmentType.LEFT] }));

C.push(h2("6.2. Похибка та час виконання"));
C.push(tcaption("Таблиця 4 — Похибки та час для n = 5, 10, 20 (варіант 15)"));
{
  const rows = [];
  for (const k of ["euler", "heun", "rk4"]) for (const n of [5, 10, 20]) {
    const r = E(k, n);
    rows.push([name[k], String(n), num(r.h, 3), sci(r.max_error, 3), sci(r.end_error, 3), num(r.time_us, 1)]);
  }
  C.push(table([1500, 800, 1000, 2000, 2200, 1855], ["Метод", "n", "h", "Макс. похибка", "Похибка в кінці", "Час, мкс"], rows));
}
C.push(para(`Час — медіана 300 запусків (залежить від комп'ютера). Похибка РК4 на 3–5 порядків менша, ніж в Ейлера при тому самому n; РК4 з n = 5 (${sci(E("rk4", 5).max_error, 1)}) точніший за Ейлера з n = 20 (${sci(E("euler", 20).max_error, 1)}): відношення похибок ≈ ${speedup} за порівнянного часу (${num(E("rk4", 5).time_us, 1)} і ${num(E("euler", 20).time_us, 1)} мкс). Витрати часу зростають приблизно пропорційно числу обчислень f на крок (1, 2, 4) і кількості кроків.`, { before: 80 }));

C.push(h2("6.3. Графіки розв'язків і похибок"));
{
  const colW = [4678, 4677];
  const rows = [5, 10, 20].map((n) => new TableRow({ cantSplit: true, children: ["solutions", "errors"].map((k, i) => cell("", colW[i], {
    noBorder: true, valign: VerticalAlign.TOP,
    children: [new Paragraph({ children: [image(IMG(`${k}_n${n}.png`), 7.5, `${k} n=${n}`)], alignment: AlignmentType.CENTER, spacing: { after: 0 } })],
  })) }));
  C.push(new Table({ width: { size: CONTENT_W, type: WidthType.DXA }, columnWidths: colW, alignment: AlignmentType.CENTER, rows }));
  C.push(caption("Рис. 3 — Розв'язки (ліворуч) та похибка |y(x_{i}) − y_{i}| (праворуч, логарифмічна шкала) для n = 5, 10, 20 (за рядками)"));
}
C.push(para("При n = 5 розв'язок Ейлера помітно відстає від точного, а криві Хойна й РК4 практично зливаються з ним. На графіках похибки (x_{0} не показано, бо похибка там дорівнює 0) криві методів розділені на порядки, а похибка Хойна має «провал» — це зміна знака похибки всередині відрізка, що впливає на оцінку порядку (п. 6.4)."));

C.push(h2("6.4. Порядок точності"));
C.push(para("Для методу порядку p глобальна похибка e(h) ≈ C·h^{p}, тому e(h)/e(h/2) → 2^{p}. Кроки n = 5 → 10 → 20 відповідають послідовному діленню h навпіл (e = max|y(x_{i}) − y_{i}|).", { keepNext: true }));
C.push(tcaption("Таблиця 5 — Відношення похибок e(h)/e(h/2)"));
{
  const rows = D.orders.map((r) => [r.name, `${r.a} → ${r.b}`, `${num(2 / r.a, 1)} → ${num(2 / r.b, 2)}`, sci(r.ea, 4), sci(r.eb, 4), num(r.r, 2), String(r.th), `${r.r / r.th - 1 >= 0 ? "+" : "−"}${Math.abs(Math.round((r.r / r.th - 1) * 100))} %`]);
  C.push(table([950, 950, 1300, 1450, 1450, 1300, 800, 1155], ["Метод", "n", "h", "e(h)", "e(h/2)", "e(h)/e(h/2)", "2^{p}", "Відхил."], rows));
}
C.push(para("Ейлер (≈ 2,1) і РК4 (17,6–18,6) відповідають теорії; значення Хойна «гуляють» (5,09 і 3,39). На дрібніших сітках усі відношення збігаються до 2^{p} (табл. 6), отже відхилення на сітках лабораторної — передасимптотичний ефект: похибка містить доданок вищого порядку C·h^{p+1}, а в Хойна ще й максимум похибки зсувається внаслідок зміни її знака.", { before: 80 }));
C.push(tcaption("Таблиця 6 — Збіжність відношення e(h)/e(h/2) до 2^{p} на дрібніших сітках"));
C.push(table([1600, 1500, 1500, 1500, 1500, 1755], ["Метод", "20 → 40", "40 → 80", "80 → 160", "160 → 320", "Теорія 2^{p}"],
  [["euler", 2], ["heun", 4], ["rk4", 16]].map(([k, th]) => [name[k], ...D.fine[k].map((v) => num(v, 2)), String(th)])));

C.push(para(`**Критичний аналіз РК4.** Тест test_rk4_order_of_accuracy_on_lab_grid вимагає 14 < e(h)/e(h/2) < 20; отримано ${num(rk4o[0].r, 2)} і ${num(rk4o[1].r, 2)}, тобто тест пройдено. Відхилення від 16 на 10–16 % не є помилкою коду, що підтверджують чотири перевірки: (1) крок збігається з незалежною реалізацією за таблицею Бутчера (різниця ≤ 2·10^{−16}), а умови порядку Σb = 1, Σbc = 1/2, Σbc² = 1/3, Σbc³ = 1/4 виконуються; (2) для y′ = −y результат збігається з (1 − h + h²/2 − h³/6 + h⁴/24)^{n}; (3) відношення монотонно прямує до 16 (${num(D.fine.rk4[3], 2)} при 160 → 320); (4) РК4 з типовими помилками дає зовсім інші значення (табл. 7), тож тест такі помилки виявляє.`, { before: 100 }));
C.push(tcaption("Таблиця 7 — Контроль чутливості тесту: e(h)/e(h/2) для РК4 з навмисними помилками (очікується 16)"));
C.push(table([5000, 2177, 2178], ["Реалізація", "5 → 10", "10 → 20"], [
  ["Коректний РК4", num(rk4o[0].r, 2), num(rk4o[1].r, 2)],
  ...D.control.map((c) => [c.name, num(c.r[0], 2), num(c.r[1], 2)]),
], { aligns: [AlignmentType.LEFT, AlignmentType.CENTER, AlignmentType.CENTER] }));

C.push(h2("6.5. Стійкість: y′ = −20y, y(0) = 1, x ∈ [0; 1]"));
C.push(tcaption("Таблиця 8 — Метод Ейлера для λ = −20"));
{
  const beh = (q) => Math.abs(q) > 1 ? "|q| > 1: зростання зі зміною знака" : (Math.abs(q) === 1 ? "|q| = 1: коливання без загасання" : "|q| < 1: загасання, без коливань");
  C.push(table([600, 750, 800, 1000, 2900, 3305], ["n", "h", "hλ", "q = 1 + hλ", "Поведінка", "y_{0} … y_{5}"],
    D.stab.map((s) => [String(s.n), num(s.h, 2), num(-20 * s.h, 0), num(s.q, 0), beh(s.q), s.y.map((v) => num(v, 0)).join("; ")])));
}
C.push(imgPara(IMG("stability.png"), 16.0, "Тест стійкості"));
C.push(caption("Рис. 4 — Метод Ейлера для y′ = −20y: усі n (ліворуч) та збільшений фрагмент для n = 10, 20 (праворуч)"));
C.push(para("**Пояснення.** Для лінійного рівняння y′ = λy метод Ейлера дає y_{i+1} = y_{i} + hλ·y_{i} = (1 + hλ)·y_{i}, тож y_{i} = q^{i}·y_{0}, де q = 1 + hλ — множник підсилення. Чисельний розв'язок є обмеженим і згасає, якщо |q| < 1, тобто −1 < 1 − 20h < 1, звідки h < 2/|λ| = 0,1 (n > 10). Точний розв'язок e^{−20x} згасає за будь-якого кроку, тому нестійкість породжується самою схемою (метод умовно стійкий), а не задачею; вона не пов'язана з порядком точності.", { before: 80 }));
C.push(bullet("**n = 5** (h = 0,2, hλ = −4, q = −3): |q| > 1, умову стійкості порушено. y_{i} = (−3)^{i}: амплітуда зростає втричі за крок, знак чергується (1, −3, 9, −27, 81, −243) — розв'язок «вибухає»."));
C.push(bullet("**n = 10** (h = 0,1, hλ = −2, q = −1): |q| = 1 — межа області стійкості. y_{i} = (−1)^{i}: коливання між ±1 без загасання, тоді як точний розв'язок уже при x = 0,2 менший за 0,02."));
C.push(bullet("**n = 20** (h = 0,05, hλ = −1, q = 0): |q| < 1, умову виконано; розв'язок стійкий і без паразитних коливань (q ≥ 0). Але q = 0 — нижня межа: y_{1} = 0 і далі розв'язок нульовий, тож «коректність» означає стійкість і якісно правильну поведінку, а не точність початкової ділянки. Плавне геометричне згасання з q ∈ (0; 1) настає при n > 20 (напр., n = 40: q = 0,5)."));

// ================================================================== 7. UML
C.push(h1("7. UML-моделювання"));
C.push(imgPara(IMG("uml_class.png"), 13.5, "Діаграма класів"));
C.push(caption("Рис. 5 — Діаграма класів (патерн Strategy)"));
C.push(para("Solver — абстрактна стратегія; EulerSolver, HeunSolver, RK4Solver — конкретні стратегії; CauchyProblem — контекст, що делегує розв'язання обраній стратегії; SolverRegistry зберігає доступні методи; SolverApp (GUI) працює лише з інтерфейсом Solver і реєстром; Solution містить сітку, значення, час і стадії Stage (k_{j}) для анімації."));
C.push(imgPara(IMG("uml_sequence.png"), 15.0, "Діаграма послідовності"));
C.push(caption("Рис. 6 — Діаграма послідовності: вибір методу/n, розв'язання (РК4) і побудова кадру"));
C.push(para("Після вибору методу GUI викликає problem.solve(solver, n, trace=True); CauchyProblem делегує розрахунок Solver.solve, де для кожного кроку step обчислює k_{1}…k_{4} через f(x, y) і записує їх у trace. Отримана Solution повертається в GUI, який будує послідовність кадрів і малює кожен кадр з автомасштабуванням осей."));

// ================================================================== 8. ВИСНОВКИ
C.push(h1("8. Висновки"));
[
  "Розроблено програму для розв'язання задачі Коші методами Ейлера, Хойна та РК4 з архітектурою Strategy: новий метод додається підкласом із декоратором реєстрації без змін інтерфейсу.",
  `Аналітично й числово підтверджено, що y = ln(1 + x²/2) — розв'язок варіанта 15. На сітці n = 20 максимальна похибка становить ${sci(E("euler", 20).max_error, 1)} (Ейлер), ${sci(E("heun", 20).max_error, 1)} (Хойн) і ${sci(E("rk4", 20).max_error, 1)} (РК4).`,
  `Порядок точності підтверджено: e(h)/e(h/2) для Ейлера ≈ ${num(O("euler", 10).r, 2)}, для РК4 ≈ ${num(rk4o[0].r, 1)} і ${num(rk4o[1].r, 1)} (теорія 2 і 16); для Хойна на грубих сітках ${num(O("heun", 5).r, 2)} і ${num(O("heun", 10).r, 2)}, а на сітках до n = 320 — ${num(D.fine.heun[3], 2)} (теорія 4). Тест порядку виявляє навмисно зламаний РК4.`,
  "Метод Ейлера для y′ = −20y умовно стійкий: при h < 0,1 розв'язок згасає. При n = 5 (q = −3) він «вибухає», при n = 10 (q = −1) коливається з постійною амплітудою, при n = 20 (q = 0) стійкий і без коливань.",
  "Вищий порядок точності суттєво зменшує похибку за помірного зростання часу, але не замінює умови стійкості; для жорстких задач потрібні неявні методи.",
  "Автоматизація (104 тести pytest, CI на GitHub Actions) та ітеративна методологія дозволили виявляти розбіжності з теорією одразу після реалізації кожного методу.",
].forEach((t) => C.push(numbered(t, "num3")));

// ------------------------------------------------------------------ документ
const doc = new Document({
  creator: "ЛР №3", title: "Звіт до лабораторної роботи №3",
  styles: {
    default: { document: { run: { font: FONT, size: SZ } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: 28, bold: true }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run: { font: FONT, size: SZ, bold: true }, paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 567, hanging: 283 } } } }] },
      ...["num1", "num2", "num3"].map((reference) => ({ reference, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1)", alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 567, hanging: 340 } } } }] })),
    ],
  },
  sections: [{
    properties: {
      titlePage: true,
      page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1701, right: 850 } },
    },
    footers: {
      first: new Footer({ children: [new Paragraph({ children: [] })] }),
      default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 22 })] })] }),
    },
    children: C,
  }],
});

Packer.toBuffer(doc).then((buf) => {
  const out = path.join(HERE, "Звіт_ЛР3_ОДУ.docx");
  fs.writeFileSync(out, buf);
  console.log("written", out, buf.length);
});
