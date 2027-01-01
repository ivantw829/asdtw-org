"""帳目公開（data/finances.json → 三語 finances.html）的共用定義：欄位、收支類別、驗證與 HTML 產生。

資料格式與撰寫規則見 authoring/finances.md（給維護者與 Code Agent 的固定格式）。
build-lists.py 呼叫 render_list()／render_summary() 把內容寫進 <!--lists:finance-…--> 標記之間；check.py 呼叫 validate()。

記帳方式（現金收付制）：
  月底現金＝月初現金＋本月收入－現金支付的支出－歸還墊款
  月底墊款（負債）＝月初墊款＋秘書處墊付的支出－歸還墊款
  其他資產（網域、旗幟、旗杆等）是月底的財產清單，以取得成本列示；購入當月照常記一筆支出。
"""
import calendar
import html
import json
import re
from pathlib import Path

import i18n as I

ROOT = Path(__file__).resolve().parent.parent
FINANCES_JSON = ROOT / "data" / "finances.json"
PAGE = "finances.html"

MONTH_RE = re.compile(r"\d{4}-(0[1-9]|1[0-2])")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")

# 收支類別：資料裡一律寫中文，譯名在 i18n.py 的 LOCALES[…]["finance"]["categories"]。改類別要兩處一起改。
INCOME_CATEGORIES = ("贊助", "活動收入", "義賣與周邊", "補助", "其他收入")
EXPENSE_CATEGORIES = ("網站與工具", "活動與行動", "旗幟與設備", "物資與印刷", "交通與住宿", "金流手續費", "其他支出")

MONTH_KEYS = {"month", "published", "opening", "income", "expense", "repayments", "assets", "note", "note_en", "note_ja"}
REQUIRED_MONTH_KEYS = ("month", "published", "opening", "income", "expense", "repayments", "assets")
OPENING_KEYS = {"cash", "advance"}
TEXT_KEYS = ("item", "item_en", "item_ja", "note", "note_en", "note_ja")
ENTRY_KEYS = {
    "income": {"date", "category", "amount", *TEXT_KEYS},
    "expense": {"date", "category", "amount", "advanced", *TEXT_KEYS},
    "repayments": {"date", "amount", "note", "note_en", "note_ja"},
    "assets": {"value", "acquired", *TEXT_KEYS},
}
REQUIRED_ENTRY_KEYS = {
    "income": ("date", "item", "category", "amount"),
    "expense": ("date", "item", "category", "amount"),
    "repayments": ("date", "amount"),
    "assets": ("item", "value"),
}
ITEM_MAX = 40    # 項目名稱字數上限（中文；譯文 ×3），細節寫在 note
NOTE_MAX = 200

e = html.escape


def load() -> list[dict]:
    if not FINANCES_JSON.exists():
        return []
    return json.loads(FINANCES_JSON.read_text(encoding="utf-8"))


def months_sorted(data: list[dict]) -> list[dict]:
    return sorted(data, key=lambda m: m["month"])


def total(entries: list[dict], key: str = "amount") -> int:
    return sum(x[key] for x in entries)


def income(m: dict) -> int:
    return total(m["income"])


def spending(m: dict) -> int:
    """本月花費：所有支出（含秘書處墊付）。"""
    return total(m["expense"])


def advanced(m: dict) -> int:
    return sum(x["amount"] for x in m["expense"] if x.get("advanced"))


def cash_closing(m: dict) -> int:
    return m["opening"]["cash"] + income(m) - (spending(m) - advanced(m)) - total(m["repayments"])


def advance_closing(m: dict) -> int:
    return m["opening"]["advance"] + advanced(m) - total(m["repayments"])


def assets_value(m: dict) -> int:
    return total(m["assets"], "value")


def next_month(ym: str) -> str:
    y, mo = map(int, ym.split("-"))
    return f"{y + (mo == 12)}-{mo % 12 + 1:02d}"


def _valid_date(s, ym: str | None = None) -> bool:
    if not isinstance(s, str) or not DATE_RE.fullmatch(s):
        return False
    y, mo, d = map(int, s.split("-"))
    if not (1 <= mo <= 12 and 1 <= d <= calendar.monthrange(y, mo)[1]):
        return False
    return ym is None or s.startswith(ym + "-")


def _check_text(x: dict, xw: str, errs: list[str]) -> None:
    for k in TEXT_KEYS:
        if k not in x:
            continue
        cap = (ITEM_MAX if k.startswith("item") else NOTE_MAX) * (1 if k in ("item", "note") else 3)
        if not isinstance(x[k], str) or not x[k].strip() or len(x[k]) > cap:
            errs.append(f"{xw}：{k} 必須是非空字串，且不超過 {cap} 字")


def validate(data) -> list[str]:
    """回傳錯誤訊息清單（空清單＝通過）。"""
    errs: list[str] = []
    if not isinstance(data, list):
        return ["最外層必須是陣列（每個元素是一個月）"]
    seen: set[str] = set()
    for i, m in enumerate(data):
        w = m.get("month", f"第 {i + 1} 筆") if isinstance(m, dict) else f"第 {i + 1} 筆"
        if not isinstance(m, dict):
            errs.append(f"{w}：必須是物件")
            continue
        missing = [k for k in REQUIRED_MONTH_KEYS if k not in m]
        if missing:
            errs.append(f"{w}：缺少 {'、'.join(missing)}（沒有資料的清單寫 []）")
        if set(m) - MONTH_KEYS:
            errs.append(f"{w}：未知欄位 {sorted(set(m) - MONTH_KEYS)}")
        if missing:
            continue
        if not isinstance(m["month"], str) or not MONTH_RE.fullmatch(m["month"]):
            errs.append(f"{w}：month 必須是 YYYY-MM")
            continue
        if m["month"] in seen:
            errs.append(f"{w}：月份重複")
        seen.add(m["month"])
        if not _valid_date(m["published"]):
            errs.append(f"{w}：published 必須是有效的 YYYY-MM-DD")
        elif m["published"] < next_month(m["month"]) + "-01":
            errs.append(f"{w}：published 必須在該月結束之後（月結後才公布）")
        op = m["opening"]
        if not isinstance(op, dict) or set(op) != OPENING_KEYS or any(type(v) is not int or v < 0 for v in op.values()):
            errs.append(f'{w}：opening 必須是 {{"cash": 整數, "advance": 整數}}（新臺幣元，不得為負）')
        _check_text(m, w, errs)
        for kind in ("income", "expense", "repayments", "assets"):
            if not isinstance(m[kind], list):
                errs.append(f"{w}：{kind} 必須是陣列（沒有資料時寫 []）")
                continue
            for j, x in enumerate(m[kind]):
                xw = f"{w} {kind}[{j}]"
                if not isinstance(x, dict):
                    errs.append(f"{xw}：必須是物件")
                    continue
                miss = [k for k in REQUIRED_ENTRY_KEYS[kind] if k not in x]
                if miss:
                    errs.append(f"{xw}：缺少 {'、'.join(miss)}")
                if set(x) - ENTRY_KEYS[kind]:
                    errs.append(f"{xw}：未知欄位 {sorted(set(x) - ENTRY_KEYS[kind])}")
                if miss:
                    continue
                _check_text(x, xw, errs)
                if kind == "assets":
                    if type(x["value"]) is not int or x["value"] < 0:
                        errs.append(f"{xw}：value 必須是 0 以上的整數（取得成本，新臺幣元）")
                    if "acquired" in x and not (_valid_date(x["acquired"]) and x["acquired"] < next_month(m["month"]) + "-01"):
                        errs.append(f"{xw}：acquired 必須是 {m['month']} 底以前的有效 YYYY-MM-DD")
                    continue
                if not _valid_date(x["date"], m["month"]):
                    errs.append(f"{xw}：date 必須是 {m['month']} 當月的有效 YYYY-MM-DD")
                if type(x["amount"]) is not int or x["amount"] <= 0:
                    errs.append(f"{xw}：amount 必須是正整數（新臺幣元，不寫正負號）")
                if kind == "income" and x["category"] not in INCOME_CATEGORIES:
                    errs.append(f"{xw}：category 必須是 {'、'.join(INCOME_CATEGORIES)} 之一")
                if kind == "expense":
                    if x["category"] not in EXPENSE_CATEGORIES:
                        errs.append(f"{xw}：category 必須是 {'、'.join(EXPENSE_CATEGORIES)} 之一")
                    if "advanced" in x and x["advanced"] is not True:
                        errs.append(f"{xw}：advanced 只能寫 true（秘書處墊付）；現金支付時省略這個欄位")
            if kind != "assets" and all(isinstance(x, dict) and isinstance(x.get("date"), str) for x in m[kind]):
                if [x["date"] for x in m[kind]] != sorted(x["date"] for x in m[kind]):
                    errs.append(f"{w}：{kind} 要依日期由舊到新排列")
    if errs:
        return errs
    ms = months_sorted(data)
    for m in ms:
        if cash_closing(m) < 0:
            errs.append(f"{m['month']}：月底現金是 {cash_closing(m)}，不得為負（現金不夠付的支出應標 \"advanced\": true）")
        if advance_closing(m) < 0:
            errs.append(f"{m['month']}：歸還墊款超過積欠的墊款（月底墊款 {advance_closing(m)}）")
    for prev, cur in zip(ms, ms[1:]):
        if cur["month"] != next_month(prev["month"]):
            errs.append(f"{prev['month']} 與 {cur['month']} 之間缺少月份（沒有收支的月份也要登錄，清單寫 []）")
            continue
        want = {"cash": cash_closing(prev), "advance": advance_closing(prev)}
        if cur["opening"] != want:
            errs.append(f"{cur['month']}：opening {cur['opening']} 必須等於 {prev['month']} 的月底數字 {want}")
    return errs


# ---------------------------------------------------------------- HTML

def fmt_month(ym: str, locale: str) -> str:
    y, mo = ym.split("-")
    if locale == "en":
        return f"{I.MONTHS_EN[int(mo)]} {y}"
    if locale == "ja":
        return f"{y}年{int(mo)}月"
    return f"{y} 年 {int(mo)} 月"


def fmt_day(iso: str, locale: str) -> str:
    _, mo, d = iso.split("-")
    if locale == "en":
        return f"{I.MONTHS_EN[int(mo)][:3]} {int(d)}"
    if locale == "ja":
        return f"{int(mo)}月{int(d)}日"
    return f"{int(mo)} 月 {int(d)} 日"


def fmt_money(n: int, locale: str) -> str:
    sign = "−" if n < 0 else ""
    v = f"{abs(n):,}"
    if locale == "en":
        return f"{sign}NT${v}"
    if locale == "ja":
        return f"{sign}{v}台湾元"
    return f"{sign}{v} 元"


def _text(x: dict, key: str, locale: str) -> tuple[str, bool]:
    """(文字, 是否為中文原文且頁面不是中文)。有該語系譯文（key_en／key_ja）就用譯文。"""
    if locale != "zh" and x.get(f"{key}_{locale}"):
        return x[f"{key}_{locale}"], False
    return x[key], locale != "zh"


def _lang(foreign: bool) -> str:
    return ' lang="zh-Hant-TW"' if foreign else ""


def _desc(x: dict, locale: str, extra: list[str] | None = None) -> str:
    """項目名稱＋灰字補充（類別、付款方式、備註），全部放在同一格。"""
    out = ""
    if "item" in x:
        t, f = _text(x, "item", locale)
        out = f"<span{_lang(f)}>{e(t)}</span>"
    elif "category" not in x and "value" not in x:  # 歸還墊款沒有項目名稱，用固定文字
        out = f'<span>{e(I.LOCALES[locale]["finance"]["repay_item"])}</span>'
    for s in extra or []:
        out += f'<span class="finance-sub muted">{s}</span>'
    if x.get("note"):
        t, f = _text(x, "note", locale)
        out += f'<span class="finance-sub muted"{_lang(f)}>{e(t)}</span>'
    return out


def _table(title: str, month: str, head: tuple[str, str, str], rows: list[str], foot: tuple[str, str] | None,
           locale: str, tid: str) -> str:
    """tid：表格標題的 id。捲動容器以它命名（role="region"），並可用鍵盤聚焦後左右捲動（WCAG 2.1.1）。"""
    s = I.LOCALES[locale]["finance"]
    caption = f'{title}<span class="visually-hidden">{e(s["caption_of"].format(month=month))}</span>'
    foot_html = (f'\n                <tfoot><tr><th scope="row" colspan="2">{foot[0]}</th>'
                 f'<td class="num">{foot[1]}</td></tr></tfoot>') if foot else ""
    return (
        f'\n            <div class="table-wrap finance-table" role="region" aria-labelledby="{tid}" tabindex="0">'
        f'\n              <table>'
        f'\n                <caption id="{tid}">{caption}</caption>'
        f'\n                <thead><tr><th scope="col">{head[0]}</th><th scope="col">{head[1]}</th>'
        f'<th scope="col" class="num">{head[2]}</th></tr></thead>'
        f'\n                <tbody>{"".join(rows)}'
        f'\n                </tbody>{foot_html}'
        f'\n              </table>'
        f'\n            </div>'
    )


def _row(c1: str, c2: str, c3: str, th: bool = False) -> str:
    first = f'<th scope="row">{c1}</th>' if th else f"<td>{c1}</td>"
    return f'\n                  <tr>{first}<td>{c2}</td><td class="num">{c3}</td></tr>'


def _date(iso: str, locale: str) -> str:
    return f'<time datetime="{iso}">{e(fmt_day(iso, locale))}</time>'


def _flow_table(kind: str, m: dict, month: str, locale: str) -> str:
    s = I.LOCALES[locale]["finance"]
    entries = m[kind]
    title = s[kind]
    if not entries:
        return f'\n            <p class="finance-empty"><strong>{title}</strong>{s["colon"]}{e(s["none"])}</p>'
    rows = []
    for x in entries:
        extra = []
        if "category" in x:
            extra.append(e(s["categories"][x["category"]]))
        if x.get("advanced"):
            extra.append(e(s["paid_advance"]))
        rows.append(_row(_date(x["date"], locale), _desc(x, locale, extra),
                         fmt_money(x["amount"], locale)))
    return _table(title, month, (s["col_date"], s["col_item"], s["col_amount"]), rows,
                  (s["subtotal"], fmt_money(total(entries), locale)), locale, f'fin-{m["month"]}-{kind}')


def _balance_table(m: dict, month: str, locale: str) -> str:
    """月底的資產與負債：現金、其他資產（逐項）、秘書處墊款。"""
    s = I.LOCALES[locale]["finance"]
    rows = [_row(s["bs_assets"], e(s["cash"]), fmt_money(cash_closing(m), locale), th=True)]
    for x in m["assets"]:
        extra = [e(s["acquired"].format(date=I.fmt_date(x["acquired"], locale)))] if x.get("acquired") else []
        rows.append(_row(s["bs_assets"], _desc(x, locale, extra), fmt_money(x["value"], locale), th=True))
    rows.append(_row(s["bs_liabilities"], e(s["advance"]), fmt_money(advance_closing(m), locale), th=True))
    return _table(s["balance_sheet"], month, (s["col_kind"], s["col_item"], s["col_amount"]), rows, None, locale,
                  f'fin-{m["month"]}-balance')


def card(m: dict, locale: str) -> str:
    s = I.LOCALES[locale]["finance"]
    month = fmt_month(m["month"], locale)
    totals = [
        (s["month_income"], fmt_money(income(m), locale)),
        (s["month_spending"], fmt_money(spending(m), locale)),
        (s["cash"], fmt_money(cash_closing(m), locale)),
        (s["advance"], fmt_money(advance_closing(m), locale)),
    ]
    dl = "".join(f"\n            <div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in totals)
    note = ""
    if m.get("note"):
        t, foreign = _text(m, "note", locale)
        note = f'\n          <p class="finance-month-note"{_lang(foreign)}>{e(t)}</p>'
    opening = s["opening_line"].format(cash=fmt_money(m["opening"]["cash"], locale),
                                       advance=fmt_money(m["opening"]["advance"], locale))
    parts = [_flow_table("income", m, month, locale), _flow_table("expense", m, month, locale)]
    if m["repayments"]:
        parts.append(_flow_table("repayments", m, month, locale))
    parts.append(_balance_table(m, month, locale))
    return (
        f'\n        <li id="finance-{m["month"]}">'
        f'\n          <h2>{month}</h2>'
        f'\n          <p class="finance-card-meta muted">{s["published"]}'
        f'<time datetime="{m["published"]}">{I.fmt_date(m["published"], locale)}</time></p>'
        f'\n          <dl class="finance-totals">{dl}'
        f'\n          </dl>{note}'
        f'\n          <details class="finance-details">'
        f'\n            <summary>{s["details"]}<span class="visually-hidden">{e(s["caption_of"].format(month=month))}</span></summary>'
        f'\n            <p class="muted">{e(opening)}</p>'
        + "".join(parts)
        + '\n          </details>'
        '\n        </li>'
    )


def year_card(year: str, ms: list[dict], locale: str) -> str:
    """全年結算：該年 12 月的帳目公布後才產生，數字由各月資料加總。ms 是該年各月（由舊到新）。"""
    s = I.LOCALES[locale]["finance"]
    inc, exp = sum(map(income, ms)), sum(map(spending, ms))
    totals = [(s["year_income"], inc), (s["year_spending"], exp), (s["year_net"], inc - exp)]
    dl = "".join(f"\n            <div><dt>{k}</dt><dd>{fmt_money(v, locale)}</dd></div>" for k, v in totals)
    num = '<td class="num">{}</td>'
    rows = "".join(
        f'\n                  <tr><th scope="row">{fmt_month(m["month"], locale)}</th>'
        f'{num.format(fmt_money(income(m), locale))}{num.format(fmt_money(spending(m), locale))}</tr>' for m in ms)
    tid = f"fin-{year}-months"
    published = ms[-1]["published"]
    return (
        f'\n        <li id="finance-{year}">'
        f'\n          <h2>{s["year_title"].format(year=year)}</h2>'
        f'\n          <p class="finance-card-meta muted">{s["published"]}'
        f'<time datetime="{published}">{I.fmt_date(published, locale)}</time></p>'
        f'\n          <dl class="finance-totals">{dl}'
        f'\n          </dl>'
        f'\n            <div class="table-wrap finance-table" role="region" aria-labelledby="{tid}" tabindex="0">'
        f'\n              <table>'
        f'\n                <caption id="{tid}">{s["year_months"]}<span class="visually-hidden">'
        f'{e(s["year_caption_of"].format(year=year))}</span></caption>'
        f'\n                <thead><tr><th scope="col">{s["col_month"]}</th><th scope="col" class="num">{s["income"]}</th>'
        f'<th scope="col" class="num">{s["expense"]}</th></tr></thead>'
        f'\n                <tbody>{rows}'
        f'\n                </tbody>'
        f'\n                <tfoot><tr><th scope="row">{s["year_total"]}</th>'
        f'{num.format(fmt_money(inc, locale))}{num.format(fmt_money(exp, locale))}</tr></tfoot>'
        f'\n              </table>'
        f'\n            </div>'
        '\n        </li>'
    )


def render_list(data: list[dict], locale: str) -> str:
    s = I.LOCALES[locale]["finance"]
    if not data:
        return f'\n      <p class="muted">{e(s["empty"])}</p>\n      '
    ms = months_sorted(data)
    out = ""
    for m in reversed(ms):
        if m["month"].endswith("-12"):  # 全年結算排在該年 12 月的前面
            year = m["month"][:4]
            out += year_card(year, [x for x in ms if x["month"].startswith(year + "-")], locale)
        out += card(m, locale)
    return f'\n      <ul class="cards finance-cards">{out}\n      </ul>\n      '


def render_summary(data: list[dict], locale: str) -> str:
    """頁首的目前狀況：最新一個月月底的現金、其他資產、負債。沒有資料時留空。"""
    s = I.LOCALES[locale]["finance"]
    if not data:
        return "\n      "
    last = months_sorted(data)[-1]
    stats = [
        (fmt_money(cash_closing(last), locale), s["cash"]),
        (fmt_money(assets_value(last), locale), s["other_assets"]),
        (fmt_money(advance_closing(last), locale), s["advance"]),
    ]
    y, mo = map(int, last["month"].split("-"))
    month_end = f"{last['month']}-{calendar.monthrange(y, mo)[1]:02d}"
    items = "".join(f'\n        <li><span class="stat-num">{n}</span><span class="stat-label">{label}</span></li>'
                    for n, label in stats)
    return (f'\n      <p class="finance-asof muted">{e(s["as_of"].format(date=I.fmt_date(month_end, locale)))}</p>'
            f'\n      <ul class="stat-cards finance-summary">{items}\n      </ul>\n      ')
