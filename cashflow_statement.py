#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генератор отчёта о движении денежных средств (ОДДС / Cash Flow Statement)
прямым и косвенным методом.

Читает CSV из папки ./data и сохраняет HTML-отчёт в ./report.html
Запуск:  python cashflow_statement.py
"""
import csv
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = BASE_DIR / "report.html"


# ---------- Чтение данных ----------
def _read_csv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_pl():
    rows = _read_csv(DATA_DIR / "income_statement.csv")
    return {r["metric"]: float(r["value"]) for r in rows}


def read_bs():
    rows = _read_csv(DATA_DIR / "balance_sheet.csv")
    return {r["line_item"]: {"prev": float(r["2023"]), "curr": float(r["2024"])}
            for r in rows}


def read_extra():
    rows = _read_csv(DATA_DIR / "additional_info.csv")
    return {r["item"]: float(r["value"]) for r in rows}


# ---------- Расчёт ----------
def compute(pl, bs, extra):
    revenue = pl["revenue"]
    cogs = pl["cogs"]
    salaries = pl["salaries"]
    rent = pl["rent"]
    other_opex = pl["other_operating_expenses"]
    depreciation = pl["depreciation"]
    interest = pl["interest_expense"]
    tax = pl["income_tax"]

    gross_profit = revenue - cogs
    ebit = gross_profit - salaries - rent - other_opex - depreciation
    ebt = ebit - interest
    net_income = ebt - tax

    # Изменения оборотного капитала (Δ = конец − начало)
    d_ar = bs["accounts_receivable"]["curr"] - bs["accounts_receivable"]["prev"]
    d_inv = bs["inventory"]["curr"] - bs["inventory"]["prev"]
    d_prepaid = bs["prepaid_expenses"]["curr"] - bs["prepaid_expenses"]["prev"]
    d_ap = bs["accounts_payable"]["curr"] - bs["accounts_payable"]["prev"]
    d_accrued = bs["accrued_liabilities"]["curr"] - bs["accrued_liabilities"]["prev"]
    d_tax = bs["taxes_payable"]["curr"] - bs["taxes_payable"]["prev"]

    # ----- КОСВЕННЫЙ МЕТОД (CFO) -----
    indirect = [
        ("Чистая прибыль", net_income,
         "Итог отчёта о прибылях и убытках. Начинаем с неё."),
        ("Амортизация", depreciation,
         "Неденежный расход: начислена, но деньги не уплачены. Возвращаем обратно."),
        ("Изменение дебиторской задолженности", -d_ar,
         "Рост ДЗ: выручка признана, а деньги от клиентов ещё не поступили. Вычитаем."),
        ("Изменение запасов", -d_inv,
         "Рост запасов: деньги «заморожены» в товаре. Вычитаем."),
        ("Изменение предоплаченных расходов", -d_prepaid,
         "Рост предоплат: заплатили вперёд, расхода в P&L ещё нет. Вычитаем."),
        ("Изменение кредиторской задолженности", d_ap,
         "Рост КЗ: поставщикам ещё не заплатили — деньги остались у нас. Прибавляем."),
        ("Изменение начисленных обязательств", d_accrued,
         "Рост начислений (зарплаты и пр.): начислено, но не выплачено. Прибавляем."),
        ("Изменение задолженности по налогам", d_tax,
         "Рост налоговой задолженности: налог начислен, но ещё не уплачен. Прибавляем."),
    ]
    cfo_indirect = sum(v for _, v, _ in indirect)

    # ----- ПРЯМОЙ МЕТОД (CFO) -----
    cash_from_customers = revenue - d_ar
    cash_to_suppliers = cogs + d_inv - d_ap
    cash_to_employees = salaries - d_accrued
    rent_paid = rent + d_prepaid
    other_paid = other_opex
    interest_paid = interest
    tax_paid = tax - d_tax

    direct = [
        ("Поступления от покупателей", cash_from_customers,
         "Выручка минус прирост ДЗ. Клиенты заплатили меньше, чем мы им отгрузили."),
        ("Платежи поставщикам", -cash_to_suppliers,
         "Себестоимость + прирост запасов − прирост КЗ. Закупки под производство минус неоплаченное."),
        ("Платежи персоналу", -cash_to_employees,
         "Расходы на зарплату − прирост начисленных обязательств. Начислено, но ещё не выплачено."),
        ("Аренда и предоплаченные расходы", -rent_paid,
         "Аренда + прирост предоплаченных расходов (оплатили вперёд)."),
        ("Прочие операционные расходы", -other_paid,
         "Оплата прочих операционных расходов."),
        ("Проценты уплаченные", -interest_paid,
         "Проценты по кредитам, уплаченные деньгами."),
        ("Налог на прибыль уплаченный", -tax_paid,
         "Налог на прибыль − прирост задолженности по налогам."),
    ]
    cfo_direct = sum(v for _, v, _ in direct)

    # ----- ИНВЕСТИЦИОННАЯ ДЕЯТЕЛЬНОСТЬ (CFI) -----
    capex = extra["capex_purchases"]
    asset_sales = extra["asset_sales"]
    cfi_items = [
        ("Приобретение основных средств (CapEx)", -capex,
         "Покупка оборудования, техники, недвижимости."),
        ("Поступления от продажи основных средств", asset_sales,
         "Деньги от продажи активов."),
    ]
    cfi = sum(v for _, v, _ in cfi_items)

    # ----- ФИНАНСОВАЯ ДЕЯТЕЛЬНОСТЬ (CFF) -----
    borrowings = extra["loan_borrowings"]
    repayments = extra["loan_repayments"]
    dividends = extra["dividends_paid"]
    cff_items = [
        ("Получение кредитов", borrowings, "Новые займы и кредиты."),
        ("Погашение кредитов", -repayments, "Возврат основной суммы долга."),
        ("Выплата дивидендов", -dividends, "Дивиденды акционерам."),
    ]
    cff = sum(v for _, v, _ in cff_items)

    net_change = cfo_indirect + cfi + cff
    cash_prev = bs["cash"]["prev"]
    cash_curr = bs["cash"]["curr"]
    cash_change = cash_curr - cash_prev

    reconciles_cfo = abs(cfo_direct - cfo_indirect) < 0.01
    reconciles_cash = abs(net_change - cash_change) < 0.01

    return dict(
        pl=pl, bs=bs, extra=extra,
        gross_profit=gross_profit, ebit=ebit, ebt=ebt, net_income=net_income,
        d_ar=d_ar, d_inv=d_inv, d_prepaid=d_prepaid,
        d_ap=d_ap, d_accrued=d_accrued, d_tax=d_tax,
        indirect=indirect, direct=direct,
        cfi_items=cfi_items, cff_items=cff_items,
        cfo_indirect=cfo_indirect, cfo_direct=cfo_direct,
        cfi=cfi, cff=cff,
        net_change=net_change,
        cash_prev=cash_prev, cash_curr=cash_curr, cash_change=cash_change,
        reconciles_cfo=reconciles_cfo, reconciles_cash=reconciles_cash,
    )


# ---------- Форматирование ----------
def fmt(x):
    if abs(x) < 0.005:
        return "0"
    s = f"{abs(x):,.0f}".replace(",", " ")
    return f"−{s}" if x < 0 else s


# ---------- HTML ----------
CSS = """
* { box-sizing: border-box; }
body { font-family: -apple-system, "Segoe UI", Roboto, sans-serif;
       max-width: 1120px; margin: 40px auto; padding: 0 24px;
       color: #1f2328; line-height: 1.5; background: #fff; }
h1 { font-size: 26px; margin: 0 0 6px; }
.subtitle { color: #57606a; font-size: 14px; margin-bottom: 28px; }
h2 { font-size: 19px; margin: 40px 0 12px; padding-bottom: 6px;
     border-bottom: 2px solid #d0d7de; }
h3 { font-size: 16px; margin: 24px 0 8px; }
table { width: 100%; border-collapse: collapse; margin: 14px 0 20px;
        font-size: 14px; }
th { background: #f6f8fa; text-align: left; padding: 10px 12px;
     border-bottom: 2px solid #d0d7de; font-weight: 600; }
td { padding: 9px 12px; border-bottom: 1px solid #eaeef2;
     vertical-align: top; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums;
                  white-space: nowrap; width: 150px; }
td.item { font-weight: 500; }
td.expl { color: #57606a; font-size: 13px; }
tr.total td { font-weight: 700; background: #f6f8fa;
              border-top: 2px solid #1f2328; }
.badge { display: inline-block; padding: 3px 10px; border-radius: 12px;
         font-size: 12px; font-weight: 600; }
.badge.ok   { background: #dafbe1; color: #1a7f37; }
.badge.fail { background: #ffebe9; color: #cf222e; }
.note { background: #fff8c5; padding: 12px 16px; border-left: 4px solid #d4a72c;
        margin: 16px 0; font-size: 14px; border-radius: 4px; }
.card-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr));
             gap: 12px; margin: 18px 0; }
.kpi { background: #f6f8fa; border: 1px solid #d0d7de; border-radius: 8px;
       padding: 14px 16px; }
.kpi .label { font-size: 12px; color: #57606a; }
.kpi .value { font-size: 21px; font-weight: 700; margin-top: 4px;
              font-variant-numeric: tabular-nums; }
.kpi.primary { background: #ddf4ff; border-color: #54aeff; }
.kpi.positive { background: #dafbe1; border-color: #4ac26b; }
.kpi.negative { background: #ffebe9; border-color: #ff8182; }
footer { margin-top: 48px; padding-top: 16px; border-top: 1px solid #d0d7de;
         color: #57606a; font-size: 12px; }
@media print { body { margin: 0; max-width: none; } h2 { page-break-after: avoid; } }
"""


def table(items, total_label, total_value, total_note):
    rows = "\n".join(
        f'<tr><td class="item">{n}</td><td class="num">{fmt(v)}</td>'
        f'<td class="expl">{e}</td></tr>'
        for n, v, e in items
    )
    return f"""
    <table>
      <thead>
        <tr><th>Статья</th><th class="num">Сумма, тыс. ₽</th><th>Пояснение</th></tr>
      </thead>
      <tbody>
        {rows}
        <tr class="total">
          <td class="item">{total_label}</td>
          <td class="num">{fmt(total_value)}</td>
          <td class="expl">{total_note}</td>
        </tr>
      </tbody>
    </table>"""


def wc_table(d):
    rows = []
    for name, key, sign in [
        ("Дебиторская задолженность", "accounts_receivable", -1),
        ("Запасы", "inventory", -1),
        ("Предоплаченные расходы", "prepaid_expenses", -1),
        ("Кредиторская задолженность", "accounts_payable", +1),
        ("Начисленные обязательства", "accrued_liabilities", +1),
        ("Задолженность по налогам", "taxes_payable", +1),
    ]:
        prev = d["bs"][key]["prev"]
        curr = d["bs"][key]["curr"]
        delta = curr - prev
        impact = sign * delta
        rows.append(
            f'<tr><td class="item">{name}</td>'
            f'<td class="num">{fmt(prev)}</td>'
            f'<td class="num">{fmt(curr)}</td>'
            f'<td class="num">{fmt(delta)}</td>'
            f'<td class="num">{fmt(impact)}</td></tr>'
        )
    return f"""
    <table>
      <thead>
        <tr><th>Статья</th><th class="num">2023</th><th class="num">2024</th>
            <th class="num">Δ</th><th class="num">Влияние на CFO</th></tr>
      </thead>
      <tbody>{''.join(rows)}</tbody>
    </table>"""


def build_html(d):
    ok_cfo = '<span class="badge ok">✓ сходится</span>' if d["reconciles_cfo"] \
             else '<span class="badge fail">✗ расхождение</span>'
    ok_cash = '<span class="badge ok">✓ сходится</span>' if d["reconciles_cash"] \
              else '<span class="badge fail">✗ расхождение</span>'

    kpi_cfo_ind = d["cfo_indirect"]
    kpi_cfo_dir = d["cfo_direct"]
    kpi_cfi = d["cfi"]
    kpi_cff = d["cff"]
    kpi_net = d["net_change"]
    kpi_cash = d["cash_curr"]

    def kpi_class(x):
        if x > 0: return "positive"
        if x < 0: return "negative"
        return ""

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>Отчёт о движении денежных средств — прямой и косвенный метод</title>
<style>{CSS}</style>
</head>
<body>

<h1>Отчёт о движении денежных средств</h1>
<div class="subtitle">
  Демонстрационный расчёт: прямой и косвенный метод · период 2024 г. · валюта — тыс. ₽
</div>

<div class="card-grid">
  <div class="kpi primary">
    <div class="label">CFO (косвенный метод)</div>
    <div class="value">{fmt(kpi_cfo_ind)}</div>
  </div>
  <div class="kpi primary">
    <div class="label">CFO (прямой метод)</div>
    <div class="value">{fmt(kpi_cfo_dir)}</div>
  </div>
  <div class="kpi {kpi_class(kpi_cfi)}">
    <div class="label">CFI (инвестиции)</div>
    <div class="value">{fmt(kpi_cfi)}</div>
  </div>
  <div class="kpi {kpi_class(kpi_cff)}">
    <div class="label">CFF (финансирование)</div>
    <div class="value">{fmt(kpi_cff)}</div>
  </div>
  <div class="kpi {kpi_class(kpi_net)}">
    <div class="label">Чистое изменение денег</div>
    <div class="value">{fmt(kpi_net)}</div>
  </div>
  <div class="kpi">
    <div class="label">Остаток на конец периода</div>
    <div class="value">{fmt(kpi_cash)}</div>
  </div>
</div>

<h2>1. Справочно: отчёт о прибылях и убытках (P&amp;L)</h2>
<table>
  <thead><tr><th>Показатель</th><th class="num">Сумма, тыс. ₽</th></tr></thead>
  <tbody>
    <tr><td class="item">Выручка</td><td class="num">{fmt(d["pl"]["revenue"])}</td></tr>
    <tr><td class="item">Себестоимость</td><td class="num">{fmt(-d["pl"]["cogs"])}</td></tr>
    <tr class="total"><td class="item">Валовая прибыль</td><td class="num">{fmt(d["gross_profit"])}</td></tr>
    <tr><td class="item">Зарплаты</td><td class="num">{fmt(-d["pl"]["salaries"])}</td></tr>
    <tr><td class="item">Аренда</td><td class="num">{fmt(-d["pl"]["rent"])}</td></tr>
    <tr><td class="item">Прочие операционные расходы</td><td class="num">{fmt(-d["pl"]["other_operating_expenses"])}</td></tr>
    <tr><td class="item">Амортизация</td><td class="num">{fmt(-d["pl"]["depreciation"])}</td></tr>
    <tr class="total"><td class="item">EBIT</td><td class="num">{fmt(d["ebit"])}</td></tr>
    <tr><td class="item">Проценты</td><td class="num">{fmt(-d["pl"]["interest_expense"])}</td></tr>
    <tr class="total"><td class="item">Прибыль до налогообложения</td><td class="num">{fmt(d["ebt"])}</td></tr>
    <tr><td class="item">Налог на прибыль</td><td class="num">{fmt(-d["pl"]["income_tax"])}</td></tr>
    <tr class="total"><td class="item">Чистая прибыль</td><td class="num">{fmt(d["net_income"])}</td></tr>
  </tbody>
</table>

<h2>2. Справочно: изменения оборотного капитала</h2>
{wc_table(d)}
<div class="note">
  Положительное «влияние на CFO» = источник денег (деньги остались у нас),
  отрицательное = использование денег (деньги ушли). Знак зависит от типа статьи:
  рост актива (ДЗ, запасы, предоплаты) — минус; рост обязательства (КЗ, начисления, налоги) — плюс.
</div>

<h2>3. Операционная деятельность — косвенный метод</h2>
<p>Начинаем с чистой прибыли и корректируем её на неденежные статьи
и изменения оборотного капитала. Это и есть суть косвенного метода.</p>
{table(d["indirect"], "Чистый денежный поток от операционной деятельности (CFO, косвенный)",
       d["cfo_indirect"],
       "Сумма всех корректировок к чистой прибыли.")}

<h2>4. Операционная деятельность — прямой метод</h2>
<p>Показываем реальные валовые денежные потоки: сколько денег получили от клиентов
и сколько заплатили по каждой статье. Расчёт восстановлен из P&amp;L и изменений
оборотного капитала (см. допущения ниже).</p>
{table(d["direct"], "Чистый денежный поток от операционной деятельности (CFO, прямой)",
       d["cfo_direct"],
       "Сумма всех денежных поступлений и платежей по операционной деятельности.")}

<h2>5. Инвестиционная деятельность (CFI)</h2>
{table(d["cfi_items"], "Чистый денежный поток от инвестиционной деятельности (CFI)",
       d["cfi"], "Движение денег по долгосрочным активам.")}

<h2>6. Финансовая деятельность (CFF)</h2>
{table(d["cff_items"], "Чистый денежный поток от финансовой деятельности (CFF)",
       d["cff"], "Движение денег по капиталу и долгу.")}

<h2>7. Сверка результатов</h2>
<h3>7.1. Прямой vs косвенный метод</h3>
<table>
  <thead><tr><th>Проверка</th><th class="num">Сумма, тыс. ₽</th><th>Статус</th></tr></thead>
  <tbody>
    <tr><td class="item">CFO косвенный</td><td class="num">{fmt(d["cfo_indirect"])}</td><td></td></tr>
    <tr><td class="item">CFO прямой</td><td class="num">{fmt(d["cfo_direct"])}</td><td></td></tr>
    <tr class="total"><td class="item">Расхождение</td>
        <td class="num">{fmt(d["cfo_indirect"] - d["cfo_direct"])}</td>
        <td>{ok_cfo}</td></tr>
  </tbody>
</table>
<p>Оба метода обязаны дать одинаковый CFO — это фундаментальная проверка корректности.</p>

<h3>7.2. Чистое изменение денег vs баланс</h3>
<table>
  <thead><tr><th>Проверка</th><th class="num">Сумма, тыс. ₽</th><th>Статус</th></tr></thead>
  <tbody>
    <tr><td class="item">CFO + CFI + CFF</td><td class="num">{fmt(d["net_change"])}</td><td></td></tr>
    <tr><td class="item">Остаток денег 2023</td><td class="num">{fmt(d["cash_prev"])}</td><td></td></tr>
    <tr><td class="item">Остаток денег 2024</td><td class="num">{fmt(d["cash_curr"])}</td><td></td></tr>
    <tr class="total"><td class="item">Изменение по балансу</td>
        <td class="num">{fmt(d["cash_change"])}</td>
        <td>{ok_cash}</td></tr>
  </tbody>
</table>

<h2>8. Допущения и методика</h2>
<div class="note">
  <b>1.</b> Прямой метод восстановлен из P&amp;L и изменений оборотного капитала:
  в реальной практике он строится по данным кассового учёта (выписки, платёжные поручения).
  Для учебного примера без первичного кассового журнала это стандартный способ
  получить прямой метод и показать, что он сходится с косвенным.<br><br>
  <b>2.</b> Предоплаченные расходы отнесены к аренде/страхованию и оплачиваются деньгами:
  <code>денежная аренда = аренда + Δпредоплаты</code>.<br><br>
  <b>3.</b> Проценты и прочие операционные расходы считаются уплаченными деньгами
  в том же периоде (нет соответствующих статей начислений в балансе).<br><br>
  <b>4.</b> Налог на прибыль уплаченный = налог на прибыль − Δзадолженности по налогам.<br><br>
  <b>5.</b> CapEx, продажи ОС, привлечение/погашение кредитов и дивиденды берутся
  из <code>additional_info.csv</code> (в реальности — из первичных документов и учёта).
</div>

<footer>
  Сгенерировано скриптом <code>cashflow_statement.py</code>.
  Данные — демонстрационные. Отчёт можно открыть в браузере и распечатать (Ctrl+P).
</footer>

</body>
</html>
"""


# ---------- Точка входа ----------
def main():
    if not DATA_DIR.exists():
        raise SystemExit(f"Не найдена папка с данными: {DATA_DIR}")
    pl = read_pl()
    bs = read_bs()
    extra = read_extra()
    data = compute(pl, bs, extra)
    html = build_html(data)
    OUTPUT_FILE.write_text(html, encoding="utf-8")
    print(f"Готово. Отчёт сохранён: {OUTPUT_FILE}")
    print(f"  CFO косвенный: {fmt(data['cfo_indirect'])}")
    print(f"  CFO прямой:    {fmt(data['cfo_direct'])}")
    print(f"  CFI:           {fmt(data['cfi'])}")
    print(f"  CFF:           {fmt(data['cff'])}")
    print(f"  Чистое изм.:   {fmt(data['net_change'])}")
    print(f"  Сверка CFO:    {'OK' if data['reconciles_cfo'] else 'FAIL'}")
    print(f"  Сверка денег:  {'OK' if data['reconciles_cash'] else 'FAIL'}")


if __name__ == "__main__":
    main()