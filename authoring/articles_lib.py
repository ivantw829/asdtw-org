"""文章欄位的共用定義。md2article／build-lists／build-feed／build-og／build-sitemap／check 都從這裡讀，
分類、日期格式、共用區塊與分享圖雜湊只有這一份，不必在各腳本之間手動同步。"""
import hashlib
import html
import json
import math
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "articles.json"
ARTICLES_DIR = ROOT / "articles"
OG_DIR = ROOT / "assets" / "img" / "og"
OG_MANIFEST = ROOT / "authoring" / "og" / "manifest.json"  # 每張文章分享圖「上次產生時的輸入」雜湊
OG_CARD = ROOT / "authoring" / "og" / "article-card.html"
OG_INPUT_FILES = (OG_CARD, ROOT / "assets" / "img" / "brand" / "lockup-dark.svg")
# 譯文分享圖另用一份範本（含「文章」字樣與字體的語系切換），改它不會讓中文原文的分享圖過期
OG_CARD_I18N = ROOT / "authoring" / "og" / "article-card-i18n.html"
OG_INPUT_FILES_I18N = (OG_CARD_I18N, ROOT / "assets" / "img" / "brand" / "lockup-dark.svg")
# 單篇文章的專屬分享圖範本：原文 authoring/og/custom/<slug>.html、譯文 authoring/og/custom/<語系>/<slug>.html，存在時改用它，沒有就用通用範本
OG_CUSTOM_DIR = ROOT / "authoring" / "og" / "custom"
DEFAULT_LOCALE = "zh"
TRANSLATION_LOCALES = ("en", "ja")  # 文章譯文：en/articles/<slug>.html、ja/articles/<slug>.html
TRANSLATION_KEYS = ("title", "summary", "tags", "readingTime", "updated")  # translations.<語系> 可有的欄位

SITE_NAME = "福爾摩沙自閉大公社"
# 分類（列表頁新到舊、可依分類篩選，卡片與文章頁標示分類）。改分類只改這裡，譯名在 i18n.py 的 categories。
CATEGORIES = ("社群公告", "議題觀點", "技術教學", "行動記事")
# 列表頁分類篩選用的英數代號（data-category 與網址 ?category=）；新增分類時要一起加
CATEGORY_KEYS = {"社群公告": "announcements", "議題觀點": "perspectives", "技術教學": "tutorials", "行動記事": "action-reports"}
# 專題不是文章分類（不進 articles.json），只在列表頁的分類篩選多一個選項；內容在 i18n.py 的 topics
TOPICS_KEY = "topics"
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")
# 排程公開時間（臺灣時間，到分鐘）：有這欄的文章必須同時是 draft，由 publish-scheduled.py 在時間到後公開
PUBLISH_AT_RE = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")
TW = timezone(timedelta(hours=8))
# Markdown 的 *斜體*：md2article.py 用 ITALIC_RE 轉成 <i>，check.py 用 STARS_RE 找出沒轉成標籤、直接顯示在頁面上的星號。
# 不成對的星號不能誤認成一對：開頭的 * 前面不能是英文字母或數字（trans*、5*3），後面不能是空白、標點或後括號
# （5 * 3、「得票率*、席次*」）；結尾的 * 前面不能是空白、頓號、全形逗號或分號（「*p < .05，**p < .01」）。
_STAR_OPEN = r"(?![\s*、，。；：！？／）」』》〉】,.;:!?/)\]}])"
_STAR_CLOSE = r"(?<![\s、，；])"
# 旁邊還有星號時，只能剛好是粗體的 **（**見 *書名***、***粗斜體***）
ITALIC_RE = re.compile(rf"(?:(?<![A-Za-z0-9*])|(?<=(?<!\*)\*\*))\*{_STAR_OPEN}([^*]+){_STAR_CLOSE}\*(?:(?!\*)|(?=\*\*(?!\*)))")
# 粗體的 ** 也算，兩邊的數量不必相同，漏打一個的 **粗體* 也找得到
STARS_RE = re.compile(rf"(?:(?<![A-Za-z0-9*])\*+|(?<!\*)\*\*+){_STAR_OPEN}[^*]+{_STAR_CLOSE}\*+")


def publish_at(a: dict):
    """文章的排程公開時間（含臺灣時區的 datetime），沒有排程時回傳 None。"""
    v = a.get("publishAt")
    return datetime.strptime(v, "%Y-%m-%dT%H:%M").replace(tzinfo=TW) if v else None


def is_due(a: dict, now: datetime) -> bool:
    """排程中的草稿是否已到公開時間（只給 publish-scheduled.py 用；列表與訂閱源不讀現在時間，產物才可重現）。"""
    t = publish_at(a)
    return bool(a.get("draft") and t and t <= now)


def domain() -> str:
    return (ROOT / "CNAME").read_text(encoding="utf-8").strip()


def base() -> str:
    return f"https://{domain()}"


def load_articles() -> list[dict]:
    if not DATA.exists():
        return []
    return json.loads(DATA.read_text(encoding="utf-8"))


def save_articles(data: list[dict]) -> None:
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def is_external(a: dict) -> bool:
    """是否為指向其他網站的跨站文章連結（本站不存全文頁）。"""
    return bool(a.get("externalUrl"))


def published(data: list[dict]) -> list[dict]:
    """排除草稿，依日期新到舊（同日依 slug 排序，結果可重現）。"""
    return sorted((a for a in data if not a.get("draft")), key=lambda a: (a["date"], a["slug"]), reverse=True)


def local_published(data: list[dict]) -> list[dict]:
    """排除草稿與跨站連結，僅保留本站有全文的文章。"""
    return [a for a in published(data) if not is_external(a)]


# 太籠統、不足以代表內容相關的標籤：挑「相關文章」時不計分（中文原文的標籤）
RELATED_GENERIC_TAGS = {"行動", "法律"}
RELATED_MAX = 3
RELATED_ACTION_SCORE = 3.0  # 同一場行動（action 相同，例如預告與紀錄）的加分


def related(a: dict, data: list[dict], locale: str = DEFAULT_LOCALE) -> list[dict]:
    """文章頁「相關文章」：回傳同語系有版本的已發布站內文章（localized() 後的欄位），最多 RELATED_MAX 篇，沒有就是空清單。
    a 有 related（slug 陣列）時只列指定的；否則依共同標籤計分（越少文章用的標籤分數越高）、同一場行動加分，
    同分時日期近的在前，再依 slug 排序，結果可重現。計分一律用中文原文的標籤，三語挑出的文章才會一致。"""
    pool = local_published(data)
    by_slug = {x["slug"]: x for x in pool}
    src = by_slug.get(a["slug"])
    if src is None:  # 草稿
        return []
    if "related" in src:
        picks = [by_slug[s] for s in src["related"] if s in by_slug]
    else:
        used = Counter(t for x in pool for t in x["tags"])
        tags = set(src["tags"]) - RELATED_GENERIC_TAGS
        day = date.fromisoformat(src["date"])
        ranked = []
        for x in pool:
            if x is src:
                continue
            score = sum(math.log(len(pool) / used[t]) for t in sorted(tags & set(x["tags"])))
            if src.get("action") and src["action"] == x.get("action"):
                score += RELATED_ACTION_SCORE
            if score > 0:
                ranked.append((-round(score, 6), abs((date.fromisoformat(x["date"]) - day).days), x["slug"]))
        picks = [by_slug[s] for _, _, s in sorted(ranked)]
    return [t for t in (localized(x, locale) for x in picks) if t][:RELATED_MAX]


def fmt_date(iso: str) -> str:
    y, m, d = iso.split("-")
    return f"{y} 年 {int(m)} 月 {int(d)} 日"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def site_name(locale: str = DEFAULT_LOCALE) -> str:
    import i18n
    return i18n.LOCALES[locale]["site_name"]


def authors(a: dict, locale: str = DEFAULT_LOCALE) -> list[tuple[str, bool]]:
    """作者清單 [(名稱, 是否為社群)]。author 可以是字串或字串陣列（共同作者）；沒填即社群名義。
    陣列裡寫中文站名（福爾摩沙自閉大公社）代表社群，依語系換成該語系的站名。"""
    raw = a.get("author") or []
    names = [raw] if isinstance(raw, str) else list(raw)
    if not names:
        return [(site_name(locale), True)]
    return [(site_name(locale), True) if n == site_name() else (n, False) for n in names]


def join_names(names: list[str], locale: str = DEFAULT_LOCALE) -> str:
    """「甲、乙」；英文「A and B」「A, B, and C」。"""
    if locale != "en":
        return "、".join(names)
    if len(names) <= 2:
        return " and ".join(names)
    return ", ".join(names[:-1]) + ", and " + names[-1]


def author_name(a: dict, locale: str = DEFAULT_LOCALE) -> str:
    return join_names([n for n, _ in authors(a, locale)], locale)


def author_ld(a: dict, locale: str = DEFAULT_LOCALE):
    """JSON-LD Article.author：一位作者是物件，共同作者是陣列；社群為 Organization，其他為 Person。"""
    import i18n
    org_url = i18n.page_url(base(), locale, "index.html")
    out = [{"@type": "Organization", "name": n, "url": org_url} if is_org else {"@type": "Person", "name": n}
           for n, is_org in authors(a, locale)]
    return out[0] if len(out) == 1 else out


def translations(a: dict) -> dict[str, dict]:
    """文章已有的譯文 {語系: 欄位}（不含中文原文）。"""
    return {k: v for k, v in (a.get("translations") or {}).items() if k in TRANSLATION_LOCALES}


def localized(a: dict, locale: str = DEFAULT_LOCALE) -> dict | None:
    """某語系版本的文章欄位：中文回傳原資料；譯文以 translations.<語系> 覆蓋標題、摘要、標籤、閱讀時間、更新日，
    日期、分類、作者、行動沿用原文。沒有該語系譯文回傳 None。"""
    if locale == DEFAULT_LOCALE:
        return a
    tr = translations(a).get(locale)
    if not tr:
        return None
    out = {k: v for k, v in a.items() if k not in ("translations", "updated")}
    out.update(tr)
    return out


def article_rel(slug: str, locale: str = DEFAULT_LOCALE) -> str:
    """文章頁的相對路徑：articles/<slug>.html、en/articles/<slug>.html…"""
    return f"articles/{slug}.html" if locale == DEFAULT_LOCALE else f"{locale}/articles/{slug}.html"


def article_path(slug: str, locale: str = DEFAULT_LOCALE) -> Path:
    return ROOT / article_rel(slug, locale)


def article_href(slug: str, locale: str = DEFAULT_LOCALE) -> str:
    """文章頁的站內網址（不帶 .html）：/articles/<slug>、/en/articles/<slug>…"""
    import i18n as I  # 延後匯入，避免與 i18n 互相匯入
    return I.url_path(article_rel(slug, locale))


def article_url(slug: str, locale: str = DEFAULT_LOCALE) -> str:
    return f"{base()}{article_href(slug, locale)}"


def og_key(slug: str, locale: str = DEFAULT_LOCALE) -> str:
    """分享圖在 manifest 的鍵，也是 assets/img/og/ 之下不含副檔名的路徑。"""
    return slug if locale == DEFAULT_LOCALE else f"{locale}/{slug}"


def og_file(slug: str, locale: str = DEFAULT_LOCALE) -> Path:
    return OG_DIR / f"{og_key(slug, locale)}.jpg"


def og_url(slug: str, locale: str = DEFAULT_LOCALE) -> str:
    """分享圖網址，後面加上輸入雜湊當版本（?v=…）。Discord 等平台依圖片網址快取預覽圖，
    圖換了網址也跟著換，平台才會重新抓。雜湊由輸入直接算出，不依賴 manifest 是否已更新。"""
    url = f"{base()}/assets/img/og/{og_key(slug, locale)}.jpg"
    a = next((x for x in json.loads(DATA.read_text(encoding="utf-8")) if x.get("slug") == slug), None)
    a = localized(a, locale) if a else None
    return f"{url}?v={og_hash(a, locale)[:8]}" if a else url


def og_alt(title: str, locale: str = DEFAULT_LOCALE) -> str:
    if locale == "en":
        return f"{title} | Article share card from {site_name(locale)}"
    if locale == "ja":
        return f"{title}｜{site_name(locale)}の記事シェアカード"
    return f"{title}｜{SITE_NAME}的文章分享卡"


def page_title(title: str, locale: str = DEFAULT_LOCALE) -> str:
    """<title>：文章標題＋站名（英文用半形直線，與英文版其他頁面一致）。"""
    sep = " | " if locale == "en" else "｜"
    return f"{title}{sep}{site_name(locale)}"


PARTIALS_DIR = ROOT / "authoring" / "partials"
SHARED_KEYS = ("prefs", "header", "footer")  # 閱讀設定、頁首、頁尾；唯一來源是 authoring/partials/<lang>/<key>.html


def partial(key: str, locale: str = "zh") -> str:
    """片段檔內容（不含標記、不含 aria-current）。"""
    p = PARTIALS_DIR / locale / f"{key}.html"
    if not p.exists():
        raise SystemExit(f"找不到共用區塊的片段檔：{p.relative_to(ROOT)}")
    return p.read_text(encoding="utf-8").strip("\n")


def wrap_shared(key: str, inner: str) -> str:
    return f"<!--shared:{key}-->\n{inner}\n<!--/shared:{key}-->"


def shared_blocks(rel: str = "articles/placeholder.html") -> dict[str, str]:
    """閱讀設定、頁首、頁尾（連同 <!--shared:…--> 標記、沒有 aria-current）。文章頁產生時用這份，
    之後由 build-shared.py 跟其他頁面一起維護。"""
    import i18n
    loc = i18n.locale_of(rel)
    blocks = {}
    for k in SHARED_KEYS:
        inner = partial(k, loc)
        if k == "prefs":
            inner = inner.replace("<!--lang-links-->", i18n.render_lang_switch(rel))
        blocks[k] = wrap_shared(k, inner)
    return blocks


def replace_marked(text: str, start: str, end: str, inner: str, where: str) -> str:
    """把 start 與 end 標記之間的內容換成 inner；找不到標記就結束程式並說明是哪個檔案。"""
    pat = re.compile(re.escape(start) + r".*?" + re.escape(end), re.S)
    if not pat.search(text):
        raise SystemExit(f"{where} 找不到標記 {start} … {end}")
    return pat.sub(lambda _: start + inner + end, text, count=1)


def action_title(anchor: str, locale: str = DEFAULT_LOCALE) -> str | None:
    """[en/|ja/]actions.html 中某筆行動的標題（<li id> 內的 <h3>；三語的 id 相同）。"""
    src = (ROOT / ("actions.html" if locale == DEFAULT_LOCALE else f"{locale}/actions.html")).read_text(encoding="utf-8")
    m = re.search(rf'<li id="{re.escape(anchor)}">.*?<h3>(.*?)</h3>', src, re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else None


def og_custom(slug: str, locale: str = DEFAULT_LOCALE) -> Path | None:
    """這篇文章在該語系的專屬分享圖範本，沒有就回傳 None（譯文不會沿用原文的範本）。"""
    p = (OG_CUSTOM_DIR if locale == DEFAULT_LOCALE else OG_CUSTOM_DIR / locale) / f"{slug}.html"
    return p if p.exists() else None


def og_hash(a: dict, locale: str = DEFAULT_LOCALE) -> str:
    """分享圖的輸入雜湊。a 是 localized() 之後的欄位。中文原文的算法維持不變（不讓既有分享圖過期）。"""
    key = {"title": a["title"], "category": a["category"]}
    files = OG_INPUT_FILES
    if locale != DEFAULT_LOCALE:
        key["locale"] = locale
        files = OG_INPUT_FILES_I18N
    custom = og_custom(a["slug"], locale)
    if custom:
        files = (custom, OG_INPUT_FILES[1])
    h = hashlib.sha256(json.dumps(key, ensure_ascii=False, sort_keys=True).encode())
    for f in files:
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def load_manifest() -> dict[str, str]:
    return json.loads(OG_MANIFEST.read_text(encoding="utf-8")) if OG_MANIFEST.exists() else {}


def save_manifest(m: dict[str, str]) -> None:
    OG_MANIFEST.write_text(json.dumps(dict(sorted(m.items())), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def robots_of(text: str) -> str:
    m = re.search(r'<meta name="robots" content="([^"]*)"', text)
    return m.group(1) if m else ""
