#!/usr/bin/env python3
"""網站品質與無障礙檢查。CI 與 pre-commit 都會執行；任何問題都會列出後以非 0 結束。

檢查：頁面結構與地標、標題層級、跳過連結、外部資源、連結與錨點、導覽／頁尾一致、
meta 一致、sitemap、CSS 色票對比（WCAG 相對亮度）、字級單位、文章（資料、分享圖、列表、訂閱源）。
"""
import html
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "authoring"))
import articles_lib as AL  # noqa: E402
import i18n as I  # noqa: E402
import finances_lib as FL  # noqa: E402
import claims_lib as CL  # noqa: E402
errors: list[str] = []


def err(where: str, msg: str) -> None:
    errors.append(f"{where}: {msg}")


# ---------------------------------------------------------------- HTML 解析
class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict]] = []
        self.headings: list[int] = []
        self.ids: list[str] = []
        self.links: list[dict] = []
        self.metas: dict[str, str] = {}
        self.canonical = ""
        self.alternates: dict[str, str] = {}
        self.title = ""
        self._in_title = False
        self._cur_a: dict | None = None
        self._in_vh = False  # 在 <a> 裡的 .visually-hidden span 中（另開提示）
        self.lang = ""
        self.first_focusable: dict | None = None
        self.ldjson: list[str] = []
        self._in_ld = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "title":
            self._in_title = True
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_ld = True
            self.ldjson.append("")
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.headings.append(int(tag[1]))
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.metas[key] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        if tag == "link" and a.get("rel") == "alternate" and a.get("hreflang"):
            self.alternates[a["hreflang"]] = a.get("href", "")
        if tag == "a":
            self._cur_a = {"attrs": a, "text": "", "hidden": ""}
            if self.first_focusable is None:
                self.first_focusable = a
        if tag == "img" and self._cur_a is not None:  # 連結裡的圖片以 alt 作為連結文字（如頁尾的無障礙標章）
            self._cur_a["text"] += a.get("alt", "")
        if tag == "span" and self._cur_a is not None and "visually-hidden" in a.get("class", "").split():
            self._in_vh = True
        if tag == "button" and self.first_focusable is None:
            self.first_focusable = a

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag == "script":
            self._in_ld = False
        if tag == "span":
            self._in_vh = False
        if tag == "a" and self._cur_a is not None:
            self.links.append(self._cur_a)
            self._cur_a = None

    def handle_data(self, data):
        if self._in_ld:
            self.ldjson[-1] += data
            return
        if self._in_title:
            self.title += data
        if self._cur_a is not None:
            self._cur_a["text"] += data
            if self._in_vh:
                self._cur_a["hidden"] += data


def load(p: Path) -> Page:
    pg = Page()
    pg.feed(p.read_text(encoding="utf-8"))
    return pg


domain = (ROOT / "CNAME").read_text().strip()
html_files = sorted(ROOT.glob("*.html"))
for _code in ("en", "ja"):
    if (ROOT / _code).exists():
        html_files += sorted((ROOT / _code).glob("*.html"))
html_files += sorted(ROOT.glob("articles/*.html"))
for _code in AL.TRANSLATION_LOCALES:
    html_files += sorted(ROOT.glob(f"{_code}/articles/*.html"))
for _loc in I.LOCALE_ORDER:  # 外籍移工事實查核每條說法的專屬頁（build-claims.py 的產物，第 13 節檢查是否最新）
    html_files += sorted(CL.page_dir(_loc).glob("*.html"))
pages = {p.relative_to(ROOT).as_posix(): load(p) for p in html_files}
# 公開頁：404 以外、沒有 noindex 的頁面（未公開的文章列表與草稿文章是 noindex）
public = [n for n in pages if n != "404.html" and "noindex" not in pages[n].metas.get("robots", "")]
nav_public = [n for n in public if I.base_page(n) in I.NAV_PAGES]


def jpeg_size(path: Path) -> tuple[int, int] | None:
    """讀 JPEG 標頭取得 (寬, 高)，不依賴任何套件。"""
    data = path.read_bytes()
    if data[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(data[i + 2:i + 4], "big")
    return None


def seo_checks(name: str, pg: Page) -> None:
    m = pg.metas
    base = f"https://{domain}"
    # 搜尋引擎
    robots = m.get("robots", "")
    if name == "404.html":
        if "noindex" not in robots:
            err(name, '404 必須有 <meta name="robots" content="noindex">')
    elif robots.startswith("noindex"):
        if not (name == "articles.html" or I.base_page(name).startswith("articles/")):
            err(name, "只有文章列表（上線前）與草稿文章可以是 noindex")
    elif not robots.startswith("index,follow"):
        err(name, '缺少 <meta name="robots" content="index,follow,…">')
    desc = m.get("description", "")
    if name != "404.html" and not 50 <= len(desc) <= 160:
        err(name, f"description 長度應為 50～160 字（目前 {len(desc)} 字）")
    # 社群分享
    img = f"{base}/assets/img/og.jpg"
    if I.base_page(name).startswith("articles/"):
        img = AL.og_url(Path(name).stem, I.locale_of(name))  # 文章（原文或譯文）各自的分享圖，第 9 節檢查檔案
    elif CL.is_claim_page(name):
        img = m.get("og:image", "")  # 查核說法專屬頁各自的結果圖，第 13 節檢查網址與檔案
    for key in ("og:image", "twitter:image"):
        if m.get(key) != img:
            err(name, f"{key} 必須是 {img}")
    if m.get("twitter:card") != "summary_large_image":
        err(name, 'twitter:card 必須是 "summary_large_image"')
    if m.get("og:image:width") != "1200" or m.get("og:image:height") != "630":
        err(name, "og:image:width／height 必須是 1200／630")
    if not m.get("og:image:alt") or m.get("og:image:alt") != m.get("twitter:image:alt"):
        err(name, "og:image:alt 與 twitter:image:alt 必須存在且一致")
    # 圖示
    rels = [(a.get("rel"), a.get("href")) for x, a in pg.tags if x == "link" and a.get("rel") in ("icon", "apple-touch-icon")]
    for need in ("icon", "apple-touch-icon"):
        if not any(r == need for r, _ in rels):
            err(name, f"缺少 <link rel=\"{need}\">")
    for _, href in rels:
        if not href or not href.startswith("/") or not (ROOT / href.lstrip("/")).exists():
            err(name, f"圖示檔案不存在：{href}")
    # Web App Manifest（安裝到手機主畫面）：指向該語系的 manifest，第 5 節檢查檔案內容
    mani = [a.get("href") for x, a in pg.tags if x == "link" and a.get("rel") == "manifest"]
    want_mani = I.manifest_href(I.locale_of(name))
    if mani != [want_mani]:
        err(name, f'需要恰好一個 <link rel="manifest" href="{want_mani}">（目前 {mani}）')
    # JSON-LD
    if name == "404.html":
        return
    if not pg.ldjson:
        err(name, "缺少 JSON-LD（<script type=\"application/ld+json\">）")
        return
    for raw in pg.ldjson:
        try:
            data = json.loads(raw)
        except ValueError as e:
            err(name, f"JSON-LD 不是合法 JSON：{e}")
            continue
        nodes = data.get("@graph", [data])
        types = {n.get("@type") for n in nodes}
        if I.base_page(name) == "index.html" and not name.startswith("articles/"):
            if not {"Organization", "WebSite"} <= types:
                err(name, "首頁 JSON-LD 需要 Organization 與 WebSite")
            else:
                ws = next(n for n in nodes if n.get("@type") == "WebSite")
                want_lang = I.LOCALES[I.locale_of(name)]["html_lang"]
                if ws.get("inLanguage") != want_lang:
                    err(name, f"首頁 WebSite.inLanguage 應為 {want_lang!r}（目前 {ws.get('inLanguage')!r}）")
        elif "BreadcrumbList" not in types:
            err(name, "內頁 JSON-LD 需要 BreadcrumbList")
        else:
            crumbs = next(n for n in nodes if n.get("@type") == "BreadcrumbList")
            last = crumbs["itemListElement"][-1]["item"]
            if last != pg.canonical:
                err(name, f"BreadcrumbList 最後一項 {last} 與 canonical 不一致")
        blob = json.dumps(data, ensure_ascii=False)
        for bad in ("捍衛全台學權行動", "ouob@"):
            if bad in blob:
                err(name, f"JSON-LD 不得出現：{bad}")


# ---------------------------------------------------------------- 1. 各頁檢查
for name, pg in pages.items():
    raw = (ROOT / name).read_text(encoding="utf-8")
    tags = pg.tags

    if "捍衛全台學權行動" in raw and not name.endswith("articles/migrant-care-workers-rally.html"):
        err(name, "網站上不得出現「捍衛全台學權行動」（內容守則）")

    def count(t):
        return sum(1 for x, _ in tags if x == t)

    loc = I.locale_of(name)
    linfo = I.LOCALES[loc]
    if pg.lang != linfo["html_lang"]:
        err(name, f'<html lang> 必須是 {linfo["html_lang"]!r}（目前：{pg.lang!r}）')
    if pg.metas.get("og:locale") != linfo["og_locale"]:
        err(name, f'og:locale 必須是 {linfo["og_locale"]!r}（目前：{pg.metas.get("og:locale")!r}）')
    if not pg.title.strip():
        err(name, "缺少 <title>")
    if not pg.metas.get("description"):
        err(name, "缺少 meta description")
    viewport = pg.metas.get("viewport", "")
    if "user-scalable=no" in viewport.replace(" ", "") or "maximum-scale" in viewport:
        err(name, "viewport 不得禁止縮放（user-scalable=no／maximum-scale）")
    if count("h1") != 1:
        err(name, f"必須恰好一個 <h1>（目前 {count('h1')} 個）")
    # 標題不跳級
    prev = 0
    for h in pg.headings:
        if prev and h > prev + 1:
            err(name, f"標題跳級：h{prev} 之後直接 h{h}")
        prev = h
    # 局部語言（WCAG 3.1.2）：中文／日文頁的純英文 eyebrow 標籤要標 lang="en"，報讀器才會用英文發音
    if loc != "en":
        for attrs, text in re.findall(r'<p class="eyebrow"([^>]*)>([^<]*)</p>', raw):
            if re.fullmatch(r"[A-Za-z][A-Za-z ]*", text.strip()) and 'lang="en"' not in attrs:
                err(name, f'英文標籤「{text.strip()}」要加 lang="en"（WCAG 3.1.2 局部語言）')
    if count("main") != 1:
        err(name, "必須恰好一個 <main>")
    for t in ("header", "nav", "footer"):
        if count(t) < 1:
            err(name, f"缺少 <{t}> 地標")
    for t in ("nav",):
        for x, a in tags:
            if x == t and not a.get("aria-label"):
                err(name, "<nav> 需要 aria-label")
    # 跳到主要內容：第一個可聚焦元素
    ff = pg.first_focusable or {}
    if ff.get("href") != "#main" or "skip-link" not in ff.get("class", ""):
        err(name, '第一個可聚焦元素必須是 class="skip-link"、href="#main" 的連結')
    mains = [a for x, a in tags if x == "main"]
    if mains and (mains[0].get("id") != "main" or mains[0].get("tabindex") != "-1"):
        err(name, '<main> 需要 id="main" 與 tabindex="-1"')
    # 禁止事項
    if "{{" in raw or "}}" in raw:
        err(name, "殘留 {{ }} 占位符")
    if re.search(r"\sstyle\s*=", raw) or "<style" in raw:
        err(name, "不得使用 style= 或 <style>，樣式一律放 assets/css/style.css")
    if re.search(r"\son[a-z]+\s*=", raw):
        err(name, "不得使用行內事件屬性（onclick 等）")
    scripts = [a for x, a in tags if x == "script"]
    is_article = name.split("/")[-2:-1] == ["articles"]
    for s in scripts:
        if s.get("type") == "application/ld+json" and "src" not in s:
            continue
        # 唯一例外：文章頁以 defer 載入留言（comments.js → giscus），見隱私說明
        if is_article and s.get("src") == "/assets/js/comments.js" and "defer" in s:
            continue
        # 文章頁頂端的「分享」按鈕，複製本文連結（只寫入讀者的剪貼簿，不連外部、不存資料）
        if is_article and s.get("src") == "/assets/js/share.js" and "defer" in s:
            continue
        # 內嵌頭像框合成器的文章頁（只在本機 Canvas 合成，不連外部、不存資料）
        if is_article and s.get("src") == "/assets/js/avatar-frame.js" and "defer" in s and "data-avatar-frame" in raw:
            continue
        # 內嵌社員證產生器的文章頁（只在本機 Canvas 繪製，不連外部、不存資料）
        if is_article and s.get("src") == "/assets/js/member-card.js" and "defer" in s and "data-member-card" in raw:
            continue
        # 文章列表頁的分類篩選（只在本機操作 DOM，不連外部）
        if name.split("/")[-1] == "articles.html" and s.get("src") == "/assets/js/article-filter.js" and "defer" in s:
            continue
        # 倡議者名錄頁的特質篩選（只在本機操作 DOM，不連外部）
        if name.split("/")[-1] == "directory.html" and s.get("src") == "/assets/js/directory-filter.js" and "defer" in s:
            continue
        # 行動紀錄頁的月曆（只在本機讀時間軸的 <time datetime>，不連外部）
        if name.split("/")[-1] == "actions.html" and s.get("src") == "/assets/js/actions-calendar.js" and "defer" in s:
            continue
        # 外籍移工事實查核專區的主題與判定篩選（只在本機操作 DOM，不連外部）
        if name.split("/")[-1] == "migrant-fact-check.html" and s.get("src") == "/assets/js/fact-check-filter.js" and "defer" in s:
            continue
        # 外籍移工事實查核專區與每條說法的專屬頁：分享專屬連結與下載圖片（只在本機 Canvas 繪圖、分享或複製連結，不連外部、不存資料）
        if (name.split("/")[-1] == "migrant-fact-check.html" or CL.is_claim_page(name)) \
                and s.get("src") in ("/assets/js/fact-check-card.js", "/assets/js/fact-check-share.js") and "defer" in s:
            continue
        if s.get("src") != "/assets/js/prefs.js":
            err(name, f"只允許載入 /assets/js/prefs.js 與 JSON-LD（文章頁另可 defer 載入 /assets/js/comments.js、"
                      f"/assets/js/share.js、/assets/js/avatar-frame.js 與 /assets/js/member-card.js，文章列表頁另可 defer 載入 /assets/js/article-filter.js，"
                      f"名錄頁另可 defer 載入 /assets/js/directory-filter.js，"
                      f"行動紀錄頁另可 defer 載入 /assets/js/actions-calendar.js，"
                      f"移工查核專區另可 defer 載入 /assets/js/fact-check-filter.js、fact-check-card.js 與 fact-check-share.js，每條說法的專屬頁另可 defer 載入後兩者）（發現：{s}）")
    if "data-article-filter" in raw and '<script src="/assets/js/article-filter.js" defer></script>' not in raw:
        err(name, '有分類篩選按鈕，但缺少 <script src="/assets/js/article-filter.js" defer></script>（接在 prefs.js 後）')
    if "data-directory-filter" in raw and '<script src="/assets/js/directory-filter.js" defer></script>' not in raw:
        err(name, '有名錄特質篩選按鈕，但缺少 <script src="/assets/js/directory-filter.js" defer></script>（接在 prefs.js 後）')
    if "data-actions-calendar" in raw and '<script src="/assets/js/actions-calendar.js" defer></script>' not in raw:
        err(name, '有行動月曆，但缺少 <script src="/assets/js/actions-calendar.js" defer></script>（接在 prefs.js 後）')
    if "data-fact-filter" in raw and '<script src="/assets/js/fact-check-filter.js" defer></script>' not in raw:
        err(name, '有查核篩選按鈕，但缺少 <script src="/assets/js/fact-check-filter.js" defer></script>（接在 prefs.js 後）')
    if "data-share-file=" in raw and ('<script src="/assets/js/fact-check-card.js" defer></script>\n'
                                      '<script src="/assets/js/fact-check-share.js" defer></script>') not in raw:
        err(name, '有說法分享按鈕的介面文字（data-share-*），但缺少依序 defer 載入的 /assets/js/fact-check-card.js 與 '
                  '/assets/js/fact-check-share.js（分享程式用繪圖程式畫圖，要接在它後面）')
    if "data-avatar-frame" in raw and (raw.count('<output for="avatar-') != raw.count('aria-live="off" data-avatar-')
                                       or 'aria-describedby="avatar-filename"' not in raw or 'id="avatar-filename"' not in raw):
        err(name, '頭像框合成器：<output> 要加 aria-live="off"（數值由滑桿的 aria-valuetext 播報，避免念兩次），'
                  '檔案欄位要以 aria-describedby="avatar-filename" 連到檔名與錯誤訊息')
    if "data-avatar-frame" in raw and '<script src="/assets/js/avatar-frame.js" defer></script>' not in raw:
        err(name, '有頭像框合成器，但缺少 <script src="/assets/js/avatar-frame.js" defer></script>')
    if "data-member-card" in raw and (raw.count('<output for="card-') != raw.count('aria-live="off" data-card-')
                                      or 'aria-describedby="card-photo-note"' not in raw or 'id="card-photo-note"' not in raw):
        err(name, '社員證產生器：<output> 要加 aria-live="off"（數值由滑桿的 aria-valuetext 播報，避免念兩次），'
                  '檔案欄位要以 aria-describedby="card-photo-note" 連到檔名與錯誤訊息')
    if "data-member-card" in raw and '<script src="/assets/js/member-card.js" defer></script>' not in raw:
        err(name, '有社員證產生器，但缺少 <script src="/assets/js/member-card.js" defer></script>')
    if "<script>" in raw:
        err(name, "不得有行內 <script>")
    for x, a in tags:
        if x == "link" and a.get("rel") == "stylesheet" and a.get("href") != "/assets/css/style.css":
            err(name, f"不得載入外部或額外的 CSS：{a.get('href')}")
        if x in ("img",):
            if not a.get("alt", "").strip():
                err(name, "<img> 必須有非空的 alt（裝飾圖請改用 CSS 背景圖並 aria-hidden）")
            if not (a.get("width") and a.get("height")):
                err(name, "<img> 必須指定 width 與 height（避免版面位移）")
            # 數位部檢測 HM1110103E：alt 不超過 75 個中文字（英文 150 字元），詳細描述放圖片下方的 .figure-desc
            alt_max = 150 if pg.lang == "en" else 75
            if len(a.get("alt", "")) > alt_max:
                err(name, f"<img> 的 alt 超過 {alt_max} 字（{a.get('src')}），請縮短，詳細描述改放圖片下方的 <details class=\"figure-desc\">")
        if x in ("iframe", "video", "audio", "embed", "object"):
            err(name, f"<{x}> 尚未有無障礙規範，請先更新 check.py 與無障礙聲明再加入")
        if x == "button" and a.get("type") != "button":
            err(name, '<button> 必須指定 type="button"')
    # 資料表格：要有標題（<caption>，可用 visually-hidden）與欄標題（WCAG 1.3.1）
    for tbl in re.findall(r"<table\b.*?</table>", raw, re.S):
        cap = re.search(r"<caption[^>]*>(.*?)</caption>", tbl, re.S)
        if not cap or not re.sub(r"<[^>]+>", "", cap.group(1)).strip():
            err(name, "<table> 要有非空的 <caption>（文章原稿在表格上一行寫 [[表格：標題]]，或讓表格緊接在標題之下）")
        if '<th scope="col"' not in tbl:
            err(name, '<table> 要有欄標題 <th scope="col">')
    # 數位部檢測 GN1240401E：連結文字不得直接是網址（說明文字在 .visually-hidden 外，不算另開提示）
    for lk in pg.links:
        shown = (lk["text"][: len(lk["text"]) - len(lk["hidden"])] if lk["hidden"] and lk["text"].endswith(lk["hidden"]) else lk["text"]).strip()
        if re.match(r"(?:https?://|www\.)\S+$", shown):
            err(name, f"連結文字不得直接用網址，請改成描述連結目的的文字：{shown[:80]}")
    # 定位點與快速鍵（網站導覽頁有說明）：U 上方、C 中央、Z 下方，由頁首、頁尾片段檔提供
    keys = sorted(a.get("accesskey", "") for x, a in tags if x == "a" and a.get("accesskey"))
    if name != "404.html" and keys != ["C", "U", "Z"]:
        err(name, f"缺少定位點或快速鍵重複：應有 accesskey U、C、Z 各一（目前 {keys}）")
    # 表格的捲動容器：窄螢幕或放大字級時會左右捲動，必須能用鍵盤聚焦，並有區域名稱（WCAG 2.1.1、4.1.2）
    for wrap in re.findall(r'<div class="table-wrap[^>]*>', raw):
        labelled = re.search(r'aria-labelledby="([^"]+)"', wrap)
        named = re.search(r'aria-label="[^"]+"', wrap) or (labelled and labelled.group(1) in pg.ids)
        if 'role="region"' not in wrap or 'tabindex="0"' not in wrap or not named:
            err(name, f'表格捲動容器要有 role="region"、tabindex="0" 與名稱（aria-label 或指向存在 id 的 aria-labelledby）：{wrap[:90]}')
    # id 不重複
    dup = {i for i in pg.ids if pg.ids.count(i) > 1}
    if dup:
        err(name, f"id 重複：{sorted(dup)}")
    # meta 一致
    if name != "404.html":
        if pg.canonical != pg.metas.get("og:url"):
            err(name, "canonical 與 og:url 不一致")
        expect = I.canonical_url(f"https://{domain}", name)
        if pg.canonical != expect:
            err(name, f"canonical 應為 {expect}（目前 {pg.canonical}）")
        if I.is_localized_public(name):
            bp = I.base_page(name)
            want_alt = {I.LOCALES[c]["html_lang"]: I.page_url(f"https://{domain}", c, bp) for c in I.LOCALE_ORDER}
            want_alt["x-default"] = I.page_url(f"https://{domain}", I.DEFAULT_LOCALE, bp)
            for hl, href in want_alt.items():
                if pg.alternates.get(hl) != href:
                    err(name, f'缺少或不正確的 <link rel="alternate" hreflang="{hl}" href="{href}">')
    if pg.metas.get("og:title") != pg.title.strip() or pg.metas.get("twitter:title") != pg.title.strip():
        err(name, "title、og:title、twitter:title 必須逐字一致")
    d = pg.metas.get("description")
    if d != pg.metas.get("og:description") or d != pg.metas.get("twitter:description"):
        err(name, "description、og:description、twitter:description 必須逐字一致")
    seo_checks(name, pg)
    # 圖表（席次圖等）也用 <figure>，所以逐一比對：有 <img> 的 figure 都要有 figcaption，且 <img> 都在 figure 內
    # 數位部無障礙標章：依標章張貼規定，每頁 <head> 要有這條 meta
    if pg.metas.get("Accessible_website") != "本網站通過AA檢測等級無障礙網頁檢測":
        err(name, '缺少 <meta name="Accessible_website" content="本網站通過AA檢測等級無障礙網頁檢測">（無障礙標章張貼規定）')
    # 例外：頁尾的數位部無障礙標章（<p class="a11y-badge">），尺寸依標章核發辦法固定 88×31
    badges = re.findall(r'<p class="a11y-badge">.*?</p>', raw, re.S)
    for b in badges:
        if 'width="88" height="31"' not in b:
            err(name, '無障礙標章的 <img> 必須是 width="88" height="31"（標章核發辦法的規格，勿更動）')
    figs = re.findall(r"<figure\b.*?</figure>", raw, re.S)
    if (sum(f.count("<img") for f in figs) != raw.count("<img") - sum(b.count("<img") for b in badges)
            or any("<img" in f and "<figcaption" not in f for f in figs)):
        err(name, "每張 <img> 都要放在 <figure> 並附 <figcaption>")
    # 切頁轉場：需要 rel=expect 與 #page-end，否則切換瞬間會閃空白
    if name != "404.html":
        has_expect = any(x == "link" and a.get("rel") == "expect" and a.get("href") == "#page-end" and "blocking" in a for x, a in tags)
        if not has_expect:
            err(name, '缺少 <link rel="expect" href="#page-end" blocking="render">（切頁轉場需要）')
        if "page-end" not in pg.ids:
            err(name, '缺少結尾的 <span id="page-end" hidden></span>（切頁轉場需要）')
    # 連結
    for lk in pg.links:
        a, text = lk["attrs"], lk["text"].strip()
        href = a.get("href", "")
        if not href:
            err(name, "有 <a> 沒有 href")
            continue
        if not text and not a.get("aria-label"):
            err(name, f"連結沒有可讀文字：{href}")
        if re.fullmatch(r"(點(此|我|這裡)|這裡|here|click here|更多|more)", text, re.I):
            err(name, f"連結文字不明確：「{text}」（{href}）")
        if href.startswith(("http://", "https://")):
            if href.startswith("http://"):
                err(name, f"外部連結請用 https：{href}")
            if a.get("target") == "_blank":
                if "noopener" not in a.get("rel", ""):
                    err(name, f"target=_blank 必須加 rel=noopener：{href}")
                marker = linfo["external_marker"]
                if marker not in text:
                    err(name, f"另開新視窗的連結文字須註明「{marker}」：{text}")
                else:
                    # 提示文字放在連結結尾的 .visually-hidden 裡，畫面上由 CSS 顯示成圖示（style.css 的 a[target="_blank"]::after）
                    suffix = I.fmt_external_suffix(loc).strip()
                    if not (text.endswith(suffix) and lk["hidden"].endswith(suffix)):
                        err(name, f'「{suffix}」要放在連結結尾的 <span class="visually-hidden"> 裡（畫面上顯示為圖示）：{text}')
            elif f"//{domain}" not in href:
                err(name, f"外部連結必須 target=_blank rel=noopener：{href}")
        elif href.startswith("mailto:"):
            pass
        else:
            for _info in I.LOCALES.values():
                if _info["external_marker"] in text:
                    err(name, f"站內連結不應標示「{_info['external_marker']}」：{href}")
            if a.get("target") == "_blank":
                err(name, f"站內連結不應另開新視窗：{href}")
            path, _, frag = href.partition("#")
            path = path.partition("?")[0]  # 查詢字串（如文章分類標籤的 ?category=）不影響目標頁面
            if path == "":
                target_name = name
            elif path == "/":
                target_name = "index.html"
            elif path.endswith("/"):
                target_name = path.lstrip("/") + "index.html"
            else:
                target_name = path.lstrip("/")
                if target_name + ".html" in pages:  # 網址不帶 .html：/about → about.html
                    target_name += ".html"
                elif target_name in pages:
                    err(name, f"站內連結不要寫 .html（請用 {I.url_path(target_name)}）：{href}")
            if not path.startswith("/") and path != "":
                err(name, f"站內連結請用 / 開頭的絕對路徑：{href}")
            elif target_name not in pages and not (not frag and (ROOT / target_name).is_file()):
                err(name, f"站內連結指向不存在的頁面：{href}")
            elif frag and frag not in pages[target_name].ids:
                err(name, f"站內錨點不存在：{href}")

# ---------------------------------------------------------------- 2. 共用區塊一致
# 內容是否與 authoring/partials/ 一致由 build-shared.py --check 驗證（見第 9 節末尾）；這裡只驗 aria-current

# 導覽：各語系的公開頁恰好一個 aria-current="page"，且指向自己；文章頁與未公開頁沒有
# 語言切換器：每頁恰好一個 aria-current="true"，hreflang 符合該頁語系，且不標 lang
# （與 <html lang> 相同的 lang 宣告會被數位部 Freego 判為不合規，HM2310200C）
# 局部語言：任何元素的 lang 都不得與該頁 <html lang> 相同
for name in pages:
    loc = I.locale_of(name)
    page_lang = I.LOCALES[loc]["html_lang"]
    cur_lang = [lk for lk in pages[name].links if lk["attrs"].get("aria-current") == "true"]
    if len(cur_lang) != 1 or cur_lang[0]["attrs"].get("hreflang") != page_lang or "lang" in cur_lang[0]["attrs"]:
        err(name, f'語言切換器必須恰好有一個 aria-current="true"，hreflang 為 {page_lang}，且不標 lang')
    raw = (ROOT / name).read_text(encoding="utf-8")
    body = raw[raw.find("<body"):]
    if re.search(rf'\slang="{re.escape(page_lang)}"', body):
        err(name, f'內文的 lang="{page_lang}" 與頁面語言相同，不要重複宣告（Freego HM2310200C）')
    if name in nav_public:
        cur = [lk for lk in pages[name].links if lk["attrs"].get("aria-current") == "page"]
        expect = I.page_href(loc, I.base_page(name))
        if len(cur) != 1 or cur[0]["attrs"].get("href") != expect:
            err(name, f'導覽必須恰好有一個 aria-current="page"，且指向 {expect}')
    else:
        if any(lk["attrs"].get("aria-current") == "page" for lk in pages[name].links):
            err(name, "這一頁不在導覽中，不應有 aria-current=\"page\"")

for loc in I.LOCALE_ORDER:
    prefix = I.LOCALES[loc]["prefix"].lstrip("/")
    idx_name = f"{prefix}/index.html" if prefix else "index.html"
    art_name = f"{prefix}/articles.html" if prefix else "articles.html"
    if idx_name in pages and art_name in pages:
        nav_hrefs = {lk["attrs"].get("href") for lk in pages[idx_name].links if lk["attrs"].get("href", "").startswith("/")}
        art_href = I.page_href(loc, "articles.html")
        if (art_name in public) != (art_href in nav_hrefs):
            err(art_name, f"上線狀態不一致：{art_name} 公開（index）時導覽必須有 {art_href}，未公開（noindex）時導覽不能有")

# ---------------------------------------------------------------- 3. sitemap／robots
sm = ROOT / "sitemap.xml"
if not sm.exists():
    err("sitemap.xml", "不存在，請執行 python3 authoring/build-sitemap.py")
else:
    locs = set(re.findall(r"<loc>(.*?)</loc>", sm.read_text(encoding="utf-8")))
    for name in pages:
        if name == "404.html":
            continue
        u = I.canonical_url(f"https://{domain}", name)
        if name in public and u not in locs:
            err("sitemap.xml", f"缺少 {u}（請執行 python3 authoring/build-sitemap.py）")
        if name not in public and u in locs:
            err("sitemap.xml", f"不應收錄 noindex 頁面 {u}（請執行 python3 authoring/build-sitemap.py）")
    if any("404" in u for u in locs):
        err("sitemap.xml", "不應收錄 404")
robots = (ROOT / "robots.txt").read_text(encoding="utf-8") if (ROOT / "robots.txt").exists() else ""
if f"https://{domain}/sitemap.xml" not in robots:
    err("robots.txt", "Sitemap 網址與 CNAME 不一致")

# ---------------------------------------------------------------- 4. CSS：色票對比與單位
css = (ROOT / "assets/css/style.css").read_text(encoding="utf-8")


def lum(hexc: str) -> float:
    h = hexc.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = map(f, rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a: str, b: str) -> float:
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def tokens(block: str) -> dict[str, str]:
    return dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", block))


sets: dict[str, dict[str, str]] = {}


def block(pattern: str) -> dict[str, str]:
    m = re.search(pattern, css, re.S)
    return tokens(m.group(1)) if m else {}


sets["預設"] = block(r":root\s*\{(.*?)\}")
sets["深色（按鈕）"] = block(r':root\[data-theme="dark"\]\s*\{(.*?)\}')
sets["深色（系統）"] = block(r"prefers-color-scheme: dark\)\s*\{\s*:root:not\(\[data-theme\]\)\s*\{(.*?)\}")
sets["高對比（按鈕）"] = block(r':root\[data-theme="high"\]\s*\{(.*?)\}')
sets["高對比（系統）"] = block(r"prefers-contrast: more\)\s*\{\s*:root:not\(\[data-theme\]\)\s*\{(.*?)\}")

for a_, b_ in (("深色（按鈕）", "深色（系統）"), ("高對比（按鈕）", "高對比（系統）")):
    if sets[a_] != sets[b_]:
        err("style.css", f"兩份色票「{a_}」與「{b_}」不一致，請同步修改")

TEXT_PAIRS = [("text", "bg"), ("text", "surface"), ("text", "surface-2"), ("text", "accent-soft"),
              ("muted", "bg"), ("muted", "surface"), ("muted", "surface-2"),
              ("accent-ink", "bg"), ("accent-ink", "surface"), ("accent-ink", "surface-2"), ("accent-ink", "accent-soft"),
              ("on-accent", "accent"), ("paper", "ink")]
UI_PAIRS = [("border", "bg"), ("border", "surface"), ("border", "surface-2"), ("focus", "bg"), ("focus", "surface")]
NEED = {"bg", "surface", "surface-2", "text", "muted", "line", "border", "accent", "accent-soft", "accent-ink",
        "on-accent", "teal", "ink", "paper", "focus",
        "party-kmt", "party-dpp", "party-ind", "party-npp", "party-tsp", "party-gpt", "party-obs", "party-tf"}
for label, t in sets.items():
    if not NEED <= t.keys():
        err("style.css", f"{label} 色票缺少 token：{sorted(NEED - t.keys())}")
        continue
    for fg, bg in TEXT_PAIRS:
        r = ratio(t[fg], t[bg])
        if r < 7:
            err("style.css", f"{label}：文字 --{fg} 對 --{bg} 對比 {r:.2f}:1，未達 AAA（7:1）")
    for fg, bg in UI_PAIRS:
        r = ratio(t[fg], t[bg])
        if r < 3:
            err("style.css", f"{label}：介面元件 --{fg} 對 --{bg} 對比 {r:.2f}:1，未達 3:1")

# 高對比的元件規則：按鈕版（:root[data-theme="high"] X）每一條都要有系統版（prefers-contrast: more 內的 :root:not([data-theme]) X）
css_nc = re.sub(r"/\*.*?\*/", "", css, flags=re.S)

# 已選取狀態（按下的按鈕、導覽目前頁）：黃色填色或琥珀褐外框，至少一個對底色 ≥ 3:1（WCAG 1.4.11），外框規則不得拿掉
for label, t in sets.items():
    if not NEED <= set(t):
        continue
    for bg in ("bg", "surface", "surface-2"):
        r = max(ratio(t["accent"], t[bg]), ratio(t["accent-ink"], t[bg]))
        if r < 3:
            err("style.css", f"{label}：已選取狀態的 --accent 與 --accent-ink 對 --{bg} 都未達 3:1（最高 {r:.2f}:1）")
for sel in ('button[aria-pressed="true"]', '.nav-list a[aria-current="page"]'):
    if not any("var(--accent-ink)" in body for s_, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css_nc)
               if " ".join(s_.split()) == sel):
        err("style.css", f"已選取狀態要有 --accent-ink 的外框或內框，不能只靠填色：{sel}")
hc_button = set(re.findall(r':root\[data-theme="high"\] ([^,{]+?)\s*[,{]', css_nc))
hc_system = set()
for m in re.finditer(r"@media \(prefers-contrast: more\)\s*\{(.*?)\n\}", css_nc, re.S):
    hc_system |= set(re.findall(r":root:not\(\[data-theme\]\) ([^,{]+?)\s*[,{]", m.group(1)))
for sel in sorted(hc_button - hc_system):
    err("style.css", f"高對比元件規則只有按鈕版、缺少系統版（prefers-contrast: more）：{sel}")
if '.nav-list a[aria-current="page"]:focus-visible' not in hc_button:
    err("style.css", "高對比的導覽目前頁有白色內框，必須另有 :focus-visible 規則換回焦點框")

for needle, why in (("@view-transition { navigation: auto; }", "切頁轉場"), ("nav-pill", "導覽膠囊滑動"),
                    ("@media (prefers-reduced-motion: reduce) {\n  @view-transition { navigation: none; }", "減少動態時關閉轉場")):
    if needle not in css:
        err("style.css", f"缺少{why}規則：{needle}")

# 顏色一律走頂端的色票 token（對比才驗證得到）。直接寫死顏色只允許在不承載資訊的裝飾與「本身就是顏色」的色票：
# 頭像框色票（.swatch-*）、彩虹徽章與 404 橫幅（aria-hidden 裝飾，用品牌素材的原色）、頁首標誌的光圈動畫
HARD_OK = re.compile(r"\.swatch-|\.badge-pride|\.err-banner|\.err-code")
for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", re.sub(r"/\*.*?\*/", "", css, flags=re.S)):
    sel = " ".join(sel.split())
    hard = [d.strip() for d in body.split(";")
            if re.search(r"#[0-9a-fA-F]{3,8}\b|\b(rgb|hsl)a?\(", d) and not d.strip().startswith("--")]
    if hard and not HARD_OK.search(sel) and sel not in ("from", "to"):
        err("style.css", f"顏色請用色票 token（var(--…)），不要寫死：{sel} {{ {hard[0][:60]} }}")

for m in re.finditer(r"font-size:\s*([^;]+);", css):
    if "px" in m.group(1):
        err("style.css", f"font-size 不得使用 px（會無法隨使用者設定縮放）：{m.group(0)}")
# 逐條規則檢查：只有 main:focus（tabindex="-1" 的程式聚焦目標，不是可操作元件）可以移除焦點框
for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css_nc):
    sel = " ".join(sel.split())
    if re.search(r"outline(-style)?:\s*(none|0)\s*(;|!|$)", body.strip()) and sel != "main:focus":
        err("style.css", f"不得移除焦點框（WCAG 2.4.7）：{sel}")
    if re.search(r"user-select:\s*none", body):
        err("style.css", f"不得禁止選取文字：{sel}")

# ---------------------------------------------------------------- 5. 分享圖與圖示檔案
og = ROOT / "assets/img/og.jpg"
if not og.exists():
    err("assets/img/og.jpg", "不存在，請執行 python3 authoring/build-og.py")
else:
    size = jpeg_size(og)
    if size != (1200, 630):
        err("assets/img/og.jpg", f"尺寸必須是 1200×630（目前 {size}）")
    if og.stat().st_size > 300 * 1024:
        err("assets/img/og.jpg", "檔案超過 300KB，請壓縮")
for f in ("assets/img/favicon.svg", "assets/img/apple-touch-icon.png", "assets/img/icon-192.png", "favicon.ico"):
    if not (ROOT / f).exists():
        err(f, "不存在（網站圖示來自品牌識別交件，請從交件包的 04_網站圖示 複製）")

# Web App Manifest：三語各一份（/manifest.webmanifest、/en/…、/ja/…），只放站名、配色與 app 圖示（app-icon-*.png，彩虹馬卡龍版，只用在這裡）；
# 不搭配 service worker（不在訪客裝置快取內容，隱私說明不必改）
_theme = re.search(r'<meta name="theme-color" content="([^"]+)">', (ROOT / "index.html").read_text(encoding="utf-8"))
for code, info in I.LOCALES.items():
    rel_m = I.manifest_href(code).lstrip("/")
    try:
        mf = json.loads((ROOT / rel_m).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        err(rel_m, f"不存在或不是合法 JSON：{e}")
        continue
    home = info["prefix"] + "/"
    want = {"id": home, "start_url": home, "scope": "/", "display": "standalone",
            "name": info["site_name"], "lang": info["html_lang"],
            "theme_color": _theme and _theme.group(1),
            "background_color": "#3a3a3c"}  # 啟動畫面：與主畫面圖示（app-icon-*.png）的炭灰底一致
    for key, val in want.items():
        if mf.get(key) != val:
            err(rel_m, f"{key} 應為 {val!r}（目前 {mf.get(key)!r}）")
    if not mf.get("short_name") or not mf.get("description"):
        err(rel_m, "缺少 short_name 或 description")
    got = set()
    for ic in mf.get("icons", []):
        src = ic.get("src", "")
        fp = ROOT / src.lstrip("/")
        if not src.startswith("/") or not fp.is_file():
            err(rel_m, f"圖示檔案不存在：{src}")
            continue
        head = fp.read_bytes()[:24]
        if head[:8] != b"\x89PNG\r\n\x1a\n" or ic.get("type") != "image/png":
            err(rel_m, f"圖示必須是 PNG：{src}")
            continue
        w, h = int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")
        if ic.get("sizes") != f"{w}x{h}" or w != h:
            err(rel_m, f"{src} 的 sizes 應為實際尺寸 {w}x{h}（目前 {ic.get('sizes')!r}）")
        got.add((w, ic.get("purpose", "any")))
    for need in ((192, "any"), (512, "any"), (512, "maskable")):
        if need not in got:
            err(rel_m, f"缺少 {need[0]}×{need[0]}、purpose {need[1]!r} 的圖示（Android 安裝條件）")

# 文章圖片：只收 webp／svg，單檔 ≤300KB（md2article.py 轉檔時會壓，直接放進來的檔案在這裡把關），寬度 ≤2000
for f in sorted((ROOT / "assets/img/articles").rglob("*")):
    if not f.is_file() or f.name.startswith("."):
        continue
    rel_img = f.relative_to(ROOT).as_posix()
    if f.suffix.lower() not in (".webp", ".svg"):
        err(rel_img, "文章圖片請轉成 webp（示意圖可用 svg）")
    elif f.stat().st_size > 300 * 1024:
        err(rel_img, f"文章圖片 {f.stat().st_size // 1024}KB，超過 300KB，請縮小或提高壓縮（手機載入負擔）")
for name, pg in pages.items():
    for x, a in pg.tags:
        if x == "img" and a.get("width", "").isdigit() and int(a["width"]) > 2000:
            err(name, f"<img> 寬度 {a['width']} 超過 2000 像素，請縮小原圖：{a.get('src')}")

# ---------------------------------------------------------------- 6. 首頁主視覺 SVG
HERO_PALETTES = {
    "light": {"#3A3A3C", "#E8695A", "#F2C230", "#FFF6EC"},
    "dark": {"#E8695A", "#F2C230", "#FFF6EC"},
    "high": {"#FFFFFF", "#FFFF00"},
}
for v, allowed in HERO_PALETTES.items():
    f = ROOT / "assets/img" / f"hero-{v}.svg"
    if not f.exists():
        err(f.name, "不存在（首頁主視覺需要 light／dark／high 三個版本）")
        continue
    svg = f.read_text(encoding="utf-8")
    if f.stat().st_size > 50 * 1024:
        err(f.name, "超過 50KB")
    if 'viewBox="0 0 600 800"' not in svg:
        err(f.name, 'viewBox 必須是 "0 0 600 800"')
    if re.search(r"<(text|image|script|style|filter|linearGradient|radialGradient)\b|href=", svg):
        err(f.name, "不得含 <text>、<image>、<script>、<style>、濾鏡、漸層、外部連結")
    if re.search(r"<svg[^>]*\s(width|height)=", svg):
        err(f.name, "最外層 <svg> 不得寫死 width／height，請只用 viewBox")
    used = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", svg)}
    if not used <= allowed:
        err(f.name, f"使用了色票以外的顏色：{sorted(used - allowed)}")
    for m in re.finditer(r'stroke-width="(\d+(?:\.\d+)?)"', svg):
        if float(m.group(1)) < 8:
            err(f.name, f"描邊 {m.group(1)} 小於 8，縮小後會消失")
if "hero-art" in css and not all(f"hero-{v}.svg" in css for v in HERO_PALETTES):
    err("style.css", "hero-art 必須同時引用 light／dark／high 三個版本")

# ---------------------------------------------------------------- 7. 品牌素材（橫式標誌、彩虹馬卡龍徽章、分享圖來源）
BRAND_ASSETS = {
    "assets/img/brand/lockup-dark.svg": {"#E8695A", "#3A3A3C"},
    "assets/img/brand/lockup-light.svg": {"#FFF6EC"},
    "assets/img/brand/lockup-rainbow.svg": None,   # 彩虹馬卡龍多色，不限制顏色，但不得有其他禁用元素
    "assets/img/brand/lockup-rainbow-clear.svg": None,
    "assets/img/brand/banner-coral.svg": {"#E8695A", "#EE8576", "#FFF6EC"},
    "assets/img/brand/banner-dark.svg": {"#3A3A3C", "#4A4A4D", "#FFF6EC"},
    "assets/img/brand/banner-rainbow.svg": None,   # 404 橫幅滑過時淡入的彩虹馬卡龍版
    "assets/img/frames/ring.svg": None,            # 頭像框 A：開口彩虹環（彩虹馬卡龍＋雙性人圓點）
    "assets/img/frames/strip.svg": None,           # 頭像框 C：只有字帶（彩虹馬卡龍）
    "assets/img/frames/band.svg": None,            # 頭像框 B：彩虹環加字帶（文字皆已轉路徑）
    "assets/img/frames/solid/ring-sky.svg": None,
    "assets/img/frames/solid/ring-cream.svg": None,
    "assets/img/frames/solid/ring-charcoal.svg": None,
    "assets/img/frames/solid/ring-coral.svg": None,
    "assets/img/frames/solid/ring-ivory.svg": None,
    "assets/img/frames/solid/ring-pink.svg": None,
    "assets/img/frames/solid/ring-mint.svg": None,
    "assets/img/frames/solid/ring-lavender.svg": None,
    "assets/img/frames/solid/band-sky.svg": None,
    "assets/img/frames/solid/band-cream.svg": None,
    "assets/img/frames/solid/band-charcoal.svg": None,
    "assets/img/frames/solid/band-coral.svg": None,
    "assets/img/frames/solid/band-ivory.svg": None,
    "assets/img/frames/solid/band-pink.svg": None,
    "assets/img/frames/solid/band-mint.svg": None,
    "assets/img/frames/solid/band-lavender.svg": None,
    "assets/img/frames/solid/strip-sky.svg": None,
    "assets/img/frames/solid/strip-cream.svg": None,
    "assets/img/frames/solid/strip-charcoal.svg": None,
    "assets/img/frames/solid/strip-coral.svg": None,
    "assets/img/frames/solid/strip-ivory.svg": None,
    "assets/img/frames/solid/strip-pink.svg": None,
    "assets/img/frames/solid/strip-mint.svg": None,
    "assets/img/frames/solid/strip-lavender.svg": None,
    "authoring/og/banner-coral.svg": {"#E8695A", "#EE8576", "#FFF6EC"},
}
for rel, allowed in BRAND_ASSETS.items():
    f = ROOT / rel
    if not f.exists():
        err(rel, "不存在（品牌素材來自品牌識別交件）")
        continue
    svg = f.read_text(encoding="utf-8")
    if f.stat().st_size > 60 * 1024:
        err(rel, "超過 60KB")
    if re.search(r"<(text|image|script|style|filter|linearGradient|radialGradient|mask|pattern)\b|href=", svg):
        err(rel, "不得含 <text>、<image>、<script>、<style>、濾鏡、漸層、遮色片、外部連結（文字必須已轉成路徑）")
    if allowed is not None:
        used = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", svg)}
        if not used <= allowed:
            err(rel, f"使用了色票以外的顏色：{sorted(used - allowed)}")
for needle in ("lockup-dark.svg", "lockup-light.svg", "lockup-rainbow.svg", "lockup-rainbow-clear.svg",
               "banner-coral.svg", "banner-dark.svg", "banner-rainbow.svg"):
    if needle not in css:
        err("style.css", f"必須引用品牌素材 {needle}")
# 彩虹馬卡龍只能出現在炭灰底的徽章內
if "lockup-rainbow.svg" in css and not re.search(r"\.badge-pride\s*\{[^}]*#3a3a3c[^}]*lockup-rainbow\.svg", css, re.I):
    err("style.css", "lockup-rainbow.svg 只能用在炭灰底（#3a3a3c）的 .badge-pride 內")
if "banner-rainbow.svg" in css and not re.search(r"\.err-banner::after\s*\{[^}]*#3a3a3c[^}]*banner-rainbow\.svg", css, re.I):
    err("style.css", "banner-rainbow.svg 只能用在 404 橫幅（.err-banner::after，炭灰底）")
for name, pg in pages.items():
    for x, a in pg.tags:
        cls = a.get("class", "").split()
        deco = next((c for c in ("brand-lockup", "badge-pride", "err-banner") if c in cls), None)
        if deco and a.get("aria-hidden") != "true":
            err(name, f'裝飾元素 .{deco} 必須有 aria-hidden="true"')

# ---------------------------------------------------------------- 8. 說明性圖片（身分組示意圖）
ROLE_MOCK_SLUGS = (
    "notifications",
    "neurodiversity",
    "mental-health",
    "gender-identity",
    "sexual-orientation",
    "romantic-orientation",
)
# 性別認同、性取向、浪漫傾向附多元性別旗幟圖示，色票不限於品牌七色
ROLE_FLAG_SLUGS = ("gender-identity", "sexual-orientation", "romantic-orientation")
ROLE_MOCK_FILES = tuple(
    f"{slug}{suffix}.svg"
    for slug in ROLE_MOCK_SLUGS
    for suffix in ("", "-en", "-ja")
)
for mock_name in ROLE_MOCK_FILES:
    mock = ROOT / "assets/img/roles" / mock_name
    if not mock.exists():
        err(f"assets/img/roles/{mock_name}", "不存在（關於頁的身分組示意圖，各區三語各一）")
        continue
    svg = mock.read_text(encoding="utf-8")
    if mock.stat().st_size > 60 * 1024:
        err(mock_name, "超過 60KB")
    if re.search(r"<(image|script|style|filter|linearGradient|radialGradient|mask|pattern|foreignObject)\b|href=", svg):
        err(mock_name, "不得含 <image>、<script>、<style>、濾鏡、漸層、外部連結")
    if "<title" not in svg or "<desc" not in svg:
        err(mock_name, "需要 <title> 與 <desc>")
    if not any(mock_name.startswith(f"{s}.") or mock_name.startswith(f"{s}-") for s in ROLE_FLAG_SLUGS):
        used = {c.upper() for c in re.findall(r"#[0-9A-Fa-f]{6}\b", svg)}
        allowed = {"#232325", "#3A3A3C", "#4A4A4D", "#CFC8BC", "#E8695A", "#F2C230", "#FFF6EC"}
        if not used <= allowed:
            err(mock_name, f"使用了色票以外的顏色：{sorted(used - allowed)}")
    # 隱私：示意圖不得出現政黨名稱
    for bad in ("共產黨", "民進黨", "國民黨", "民眾黨", "時代力量", "綠黨", "社會民主黨", "親民黨", "新黨", "基進", "歐巴桑聯盟", "前進陣線", "青年黨"):
        if bad in svg:
            err(mock_name, f"示意圖不得出現政黨名稱：{bad}")

# ---------------------------------------------------------------- 9. 文章（data/articles.json ⇄ articles/*.html）
articles = AL.load_articles()
by_slug = {a.get("slug"): a for a in articles}
if len(by_slug) != len(articles):
    err("data/articles.json", "slug 重複")
local_slugs = {slug for slug, a in by_slug.items() if not AL.is_external(a)}
external_slugs = {slug for slug, a in by_slug.items() if AL.is_external(a)}
files = {Path(n).stem for n in pages if n.startswith("articles/")}
for slug in sorted(files - local_slugs):
    if slug in external_slugs:
        err(f"articles/{slug}.html", "跨站文章（externalUrl）不應有站內文章頁")
    else:
        err(f"articles/{slug}.html", "沒有登錄在 data/articles.json（請用 authoring/md2article.py 產生）")
for _code in AL.TRANSLATION_LOCALES:
    for n in sorted(n for n in pages if n.startswith(f"{_code}/articles/")):
        s = Path(n).stem
        if s not in local_slugs or _code not in AL.translations(by_slug[s]):
            err(n, f"沒有登錄在 data/articles.json 的 translations.{_code}（請用 authoring/md2article.py 產生）")
for slug in sorted(local_slugs - files):
    err("data/articles.json", f"{slug} 找不到 articles/{slug}.html")
known_actions = set(pages["actions.html"].ids) if "actions.html" in pages else set()
manifest = AL.load_manifest()


def check_article_page(slug: str, a: dict, loc: str, orig: dict) -> None:
    """文章頁（原文或譯文）與 data/articles.json 一致、分享圖存在且最新。a 是 localized() 之後的欄位。"""
    name = AL.article_rel(slug, loc)
    if name not in pages:
        return
    pg = pages[name]
    raw = (ROOT / name).read_text(encoding="utf-8")
    full = AL.page_title(a["title"], loc)
    cat_name = I.LOCALES[loc]["categories"].get(a.get("category"), "")
    if pg.title.strip() != full:
        err(name, f"<title> 必須是「{full}」（與 data/articles.json 一致）")
    if pg.metas.get("description") != a["summary"]:
        err(name, "description 必須與 data/articles.json 的 summary 逐字一致")
    if pg.metas.get("og:type") != "article":
        err(name, 'og:type 必須是 "article"')
    if pg.metas.get("article:published_time") != a["date"]:
        err(name, "article:published_time 必須與 date 一致")
    if pg.metas.get("og:image:alt") != AL.og_alt(a["title"], loc):
        err(name, f"og:image:alt 必須是「{AL.og_alt(a['title'], loc)}」")
    if f'data-slug="{slug}"' not in raw:
        err(name, f'缺少 <article data-slug="{slug}">')
    is_noindex = "noindex" in pg.metas.get("robots", "")
    if bool(a.get("draft")) != is_noindex:
        err(name, "draft 與 robots 不一致：草稿必須 noindex，正式文章必須 index")
    # 分類標籤連到列表頁並預先篩選該分類（?category=<CATEGORY_KEYS>）
    cat_key = AL.CATEGORY_KEYS.get(a.get("category"), "")
    cat_href = f'{I.page_href(loc, "articles.html")}?category={cat_key}'
    if f'<a class="tag" href="{cat_href}">{html.escape(cat_name)}</a>' not in raw:
        err(name, f"分類標籤必須是連到 {cat_href} 的「{cat_name}」（請用 authoring/md2article.py 重新產生）")
    if "<!--lists:related-->" not in raw:
        err(name, "缺少相關文章的標記（<!--lists:related--><!--/lists:related-->，接在 </article> 後）")
    if "<!--articlenav:start-->" not in raw:
        err(name, "缺少上一篇／下一篇的 articlenav 標記")
    if '<script src="/assets/js/comments.js" defer></script>' not in raw:
        err(name, '缺少留言程式 <script src="/assets/js/comments.js" defer></script>（接在 prefs.js 後）')
    if '<script src="/assets/js/share.js" defer></script>' not in raw:
        err(name, '缺少複製連結程式 <script src="/assets/js/share.js" defer></script>（接在 comments.js 後）')
    if f'<div class="article-head">\n{I.share_html(loc)}\n' not in raw:
        err(name, "文章頂端的分享按鈕必須緊接在 <div class=\"article-head\"> 後，且與 i18n.py 的 share_html() 一致")
    if f'data-comments data-term="{slug}"' not in raw or "data-comments-mount" not in raw:
        err(name, f'缺少留言區 <section class="comments" … data-comments data-term="{slug}">（含 data-comments-mount）')
    # 留言區的提醒、後備連結（giscus 載入不了時仍可到 GitHub Discussions）與載入失敗訊息：文字來自 i18n.py
    _cerr = html.escape(I.LOCALES[loc]["article"]["comments_error"], quote=True)
    if (f'<p class="muted">{I.comments_note_html(loc)}</p>' not in raw
            or f'<p class="comments-status" role="status" data-comments-status data-error="{_cerr}"></p>' not in raw):
        err(name, "留言區的提醒與載入失敗訊息與 authoring/article-template.html、i18n.py 不一致（comments_note、comments_error）")
    if "<!--alternates:start-->" not in raw:
        err(name, "缺少 hreflang 的 alternates 標記（<!--alternates:start--><!--alternates:end-->，接在 canonical 後）")
    locs = [c for c in I.LOCALE_ORDER if c == AL.DEFAULT_LOCALE or c in AL.translations(orig)]
    if len(locs) > 1 and not a.get("draft"):
        want_alt = {I.LOCALES[c]["html_lang"]: AL.article_url(slug, c) for c in locs}
        want_alt["x-default"] = AL.article_url(slug)
        if pg.alternates != want_alt:
            err(name, f"hreflang 應為 {want_alt}（請執行 python3 authoring/build-lists.py）")
    elif pg.alternates:
        err(name, "只有一種語系的文章不應有 hreflang")
    if loc != AL.DEFAULT_LOCALE and f'href="{AL.article_href(slug)}"' not in raw:
        err(name, "譯文必須連回中文原文")
    try:
        graph = json.loads(pg.ldjson[0]).get("@graph", []) if pg.ldjson else []
        art = next(n for n in graph if n.get("@type") == "Article")
    except (ValueError, StopIteration):
        err(name, "JSON-LD 需要 @graph 內的 Article")
    else:
        want = {"headline": a["title"], "datePublished": a["date"], "dateModified": a.get("updated") or a["date"],
                "articleSection": cat_name, "inLanguage": I.LOCALES[loc]["html_lang"]}
        for k, v in want.items():
            if art.get(k) != v:
                err(name, f"JSON-LD Article.{k} 應為 {v!r}（目前 {art.get(k)!r}）")
        if art.get("author") != AL.author_ld(a, loc):
            err(name, f"JSON-LD Article.author 應為 {AL.author_ld(a, loc)!r}")
    if AL.esc(AL.author_name(a, loc)) not in raw:
        err(name, "頁面沒有顯示作者")
    # 分享圖
    og_file = AL.og_file(slug, loc)
    key = AL.og_key(slug, loc)
    if not og_file.exists():
        err(name, f"缺少分享圖 {og_file.relative_to(ROOT)}（請執行 python3 authoring/build-og.py {key}）")
    else:
        if jpeg_size(og_file) != (1200, 630):
            err(str(og_file.relative_to(ROOT)), "尺寸必須是 1200×630")
        if og_file.stat().st_size > 300 * 1024:
            err(str(og_file.relative_to(ROOT)), "檔案超過 300KB")
        if manifest.get(key) != AL.og_hash(a, loc):
            err(str(og_file.relative_to(ROOT)), f"分享圖過期（標題、分類或卡片範本改過；請執行 python3 authoring/build-og.py {key}）")


for slug, a in by_slug.items():
    where = f"data/articles.json（{slug}）"
    for k in ("title", "date", "category", "tags", "summary", "readingTime"):
        if not a.get(k):
            err(where, f"缺少 {k}")
    if not a.get("title") or not a.get("date") or not a.get("summary"):
        continue
    if not AL.SLUG_RE.fullmatch(str(slug)):
        err(where, "slug 只能是小寫英文、數字與連字號")
    for k in ("date", "updated"):
        if a.get(k) and not AL.DATE_RE.fullmatch(a[k]):
            err(where, f"{k} 格式必須是 YYYY-MM-DD")
    if a.get("updated") and a["updated"] < a["date"]:
        err(where, "updated 不能早於 date")
    if a.get("publishAt") is not None:
        if not AL.PUBLISH_AT_RE.fullmatch(str(a["publishAt"])):
            err(where, "publishAt 格式必須是 YYYY-MM-DDTHH:MM（臺灣時間）")
        elif a["publishAt"][:10] != a["date"]:
            err(where, "publishAt 的日期必須與 date 相同")
        if not a.get("draft"):
            err(where, "有 publishAt 的文章必須是 draft: true（公開時由 publish-scheduled.py 一起移除）")
    if a.get("category") not in AL.CATEGORIES:
        err(where, f"category 必須是：{'、'.join(AL.CATEGORIES)}")
    if not 1 <= len(a.get("tags", [])) <= 3:
        err(where, "tags 必須是 1～3 個")
    if not 50 <= len(a["summary"]) <= 160:
        err(where, f"summary 應為 50～160 字（目前 {len(a['summary'])} 字）")
    if a.get("action") and a["action"] not in known_actions:
        err(where, f"action「{a['action']}」不是 actions.html 的錨點")
    if "related" in a:
        rel = a["related"]
        if not (isinstance(rel, list) and len(rel) <= AL.RELATED_MAX and len(set(map(str, rel))) == len(rel)
                and all(r in local_slugs and r != slug for r in rel)):
            err(where, f"related 必須是最多 {AL.RELATED_MAX} 個、不重複的其他站內文章 slug（空陣列表示不顯示相關文章）")
    au = a.get("author")
    if au is not None and not (isinstance(au, str) and au.strip() or isinstance(au, list) and len(au) >= 2
                               and all(isinstance(x, str) and x.strip() for x in au) and len(set(au)) == len(au)):
        err(where, "author 必須是非空字串，或至少兩位、不重複的作者陣列（共同作者）")
    if a.get("externalUrl") and not str(a["externalUrl"]).startswith("https://"):
        err(where, "externalUrl 必須以 https:// 開頭")
    extra = set(a) - {"slug", "title", "date", "category", "tags", "summary", "readingTime", "author", "updated", "draft", "publishAt", "action", "externalUrl", "externalSite", "translations", "related"}
    if extra:
        err(where, f"未知欄位：{sorted(extra)}")
    if AL.is_external(a):
        if a.get("translations"):
            err(where, "跨站文章不能有 translations")
        continue
    trs = a.get("translations") or {}
    if not isinstance(trs, dict) or set(trs) - set(AL.TRANSLATION_LOCALES):
        err(where, f"translations 只能有 {'、'.join(AL.TRANSLATION_LOCALES)}")
        trs = {}
    for loc, tr in trs.items():
        w = f"{where}.translations.{loc}"
        for k in ("title", "summary", "tags", "readingTime"):
            if not tr.get(k):
                err(w, f"缺少 {k}")
        if set(tr) - set(AL.TRANSLATION_KEYS):
            err(w, f"未知欄位：{sorted(set(tr) - set(AL.TRANSLATION_KEYS))}（日期、分類、作者、行動沿用原文）")
        if len(tr.get("tags", [])) != len(a.get("tags", [])):
            err(w, "標籤數量要與原文相同")
        if tr.get("summary") and not 50 <= len(tr["summary"]) <= 160:
            err(w, f"summary 應為 50～160 字元（目前 {len(tr['summary'])}）")
        if tr.get("updated") and (not AL.DATE_RE.fullmatch(tr["updated"]) or tr["updated"] < a["date"]):
            err(w, "updated 必須是 YYYY-MM-DD，且不早於原文的 date")
        if AL.article_rel(slug, loc) not in pages:
            err(w, f"找不到 {AL.article_rel(slug, loc)}")
    for loc in (AL.DEFAULT_LOCALE, *trs):
        if loc != AL.DEFAULT_LOCALE and not all(trs[loc].get(k) for k in ("title", "summary", "tags", "readingTime")):
            continue
        check_article_page(slug, AL.localized(a, loc), loc, a)
og_keys = {AL.og_key(s, c) for s in local_slugs for c in (AL.DEFAULT_LOCALE, *AL.translations(by_slug[s]))}
for f in sorted(x for x in AL.OG_DIR.rglob("*") if x.is_file()) if AL.OG_DIR.exists() else []:
    if f.suffix != ".jpg" or f.relative_to(AL.OG_DIR).with_suffix("").as_posix() not in og_keys:
        err(str(f.relative_to(ROOT)), "沒有對應的文章（請執行 python3 authoring/build-og.py --articles 清除）")
for script, what in (("build-shared.py", "共用區塊"), ("build-lists.py", "文章列表"), ("build-feed.py", "訂閱源")):
    r = subprocess.run([sys.executable, str(ROOT / "authoring" / script), "--check"], capture_output=True, text=True)
    if r.returncode:
        err(script, (r.stderr.strip() or f"{what}過期") + "")

# 分類篩選、名錄篩選、查核篩選與分享圖、行動月曆、頭像框合成、社員證與複製連結程式不得連外、不得存資料（隱私說明沒有揭露）
for _rel_js, _what_js in (
    ("assets/js/article-filter.js", "分類篩選程式"),
    ("assets/js/directory-filter.js", "名錄篩選程式"),
    ("assets/js/fact-check-filter.js", "查核篩選程式"),
    ("assets/js/fact-check-card.js", "查核分享圖繪圖程式"),
    ("assets/js/fact-check-share.js", "查核分享程式"),
    ("assets/js/actions-calendar.js", "行動月曆程式"),
    ("assets/js/avatar-frame.js", "頭像框合成程式"),
    ("assets/js/member-card.js", "社員證產生程式"),
    ("assets/js/share.js", "複製連結程式"),
):
    _fjs = ROOT / _rel_js
    if _fjs.exists() and re.search(r"https?://|fetch\(|XMLHttpRequest|localStorage|sessionStorage|document\.cookie", _fjs.read_text(encoding="utf-8")):
        err(_rel_js, f"{_what_js}不得連到外部、發出請求或儲存資料")

# 外籍移工事實查核專區：每條說法是 <article class="claim-card" id data-topic data-verdict>，判定標籤的 class 與 data-verdict 一致，
# 主題與判定只能用固定代號（篩選按鈕與說明表依此產生），三語的條目 id 與各條的主題、判定必須相同
FACT_TOPICS = ("insurance", "pregnancy", "shelter", "absconding", "wages", "fund", "rights")
FACT_VERDICTS = ("false", "partly", "misleading", "mostly", "unverified", "opinion")
_fact_sets = {}
for loc in I.LOCALE_ORDER:
    _fname = I.LOCALES[loc]["prefix"].lstrip("/")
    _fname = f"{_fname}/migrant-fact-check.html" if _fname else "migrant-fact-check.html"
    _fp = ROOT / _fname
    if not _fp.exists():
        err(_fname, "找不到外籍移工事實查核專區")
        continue
    _fraw = _fp.read_text(encoding="utf-8")
    _cards = {}
    for _m in re.finditer(r'<article class="claim-card"([^>]*)>(.*?)</article>', _fraw, re.S):
        _attrs, _body = _m.group(1), _m.group(2)
        _id = re.search(r'\bid="([a-z0-9-]+)"', _attrs)
        _tp = re.search(r'data-topic="([^"]*)"', _attrs)
        _vd = re.search(r'data-verdict="([^"]*)"', _attrs)
        if not (_id and _tp and _vd):
            err(_fname, f"說法卡片缺少 id、data-topic 或 data-verdict：{_attrs.strip()[:80]}")
            continue
        _cid = _id.group(1)
        if _tp.group(1) not in FACT_TOPICS:
            err(_fname, f"#{_cid} 的主題不在固定清單 {FACT_TOPICS}：{_tp.group(1)}")
        if _vd.group(1) not in FACT_VERDICTS:
            err(_fname, f"#{_cid} 的判定不在固定清單 {FACT_VERDICTS}：{_vd.group(1)}")
        _badge = re.findall(r'<p class="verdict verdict-([a-z]+)">', _body)
        if _badge != [_vd.group(1)]:
            err(_fname, f"#{_cid} 的判定標籤（{_badge}）要恰好一個，且與 data-verdict（{_vd.group(1)}）一致")
        if f'aria-labelledby="{_cid}-t"' not in _attrs or f'id="{_cid}-t"' not in _body:
            err(_fname, f"#{_cid} 要以 aria-labelledby 指向自己的標題（id=\"{_cid}-t\"）")
        # 專屬頁的短標題（<title>，問句）與連到專屬頁的連結：沒有連結的話，專屬頁只剩 sitemap 找得到
        _tt = re.search(r'data-verdict="[^"]*" data-title="([^"]+)" aria-labelledby=', _attrs)
        if not _tt or not _tt.group(1).endswith(("？", "?")):
            err(_fname, f'#{_cid} 缺少短標題：在 data-verdict 後面加 data-title="……？"（問句，專屬頁的 <title> 用）')
        elif len(html.unescape(_tt.group(1))) > CL.SHORT_TITLE_MAX[loc]:
            err(_fname, f"#{_cid} 的 data-title 太長（{len(html.unescape(_tt.group(1)))} 字，上限 {CL.SHORT_TITLE_MAX[loc]}）")
        _href = I.url_path(CL.page_rel(loc, _cid))
        if f'<p class="claim-permalink"><a class="link-standalone" href="{_href}">' not in _body:
            err(_fname, f'#{_cid} 缺少連到專屬頁的連結（</details> 後面的 <p class="claim-permalink">，href="{_href}"）')
        _cards[_cid] = (_tp.group(1), _vd.group(1))
    if not _cards:
        err(_fname, "外籍移工事實查核專區沒有任何說法卡片")
    for _t in FACT_TOPICS:
        if f'data-filter-topic="{_t}"' not in _fraw:
            err(_fname, f"篩選按鈕缺少主題 {_t}")
    # 分享與下載圖片按鈕（fact-check-share.js）的介面文字放在 [data-fact-main] 上，三語都要有
    _fmain = re.search(r"<div class=\"fact-main\" data-fact-main[^>]*>", _fraw)
    for _a in ("data-share", "data-share-download", "data-share-copied", "data-share-saved", "data-share-fail", "data-share-file",
               "data-share-base", "data-share-more", "data-share-kicker", "data-share-save-fail", "data-share-sr"):
        if not _fmain or not re.search(rf'\s{_a}="[^"]+"', _fmain.group(0)):
            err(_fname, f"[data-fact-main] 缺少分享按鈕的介面文字 {_a}")
    _fact_sets[loc] = _cards
if len(_fact_sets) > 1:
    _base_loc = I.LOCALE_ORDER[0]
    for loc, _cards in _fact_sets.items():
        if loc != _base_loc and _base_loc in _fact_sets and _cards != _fact_sets[_base_loc]:
            _diff = sorted(set(_cards.items()) ^ set(_fact_sets[_base_loc].items()))
            err(f"{loc}/migrant-fact-check.html", f"與原文的說法 id、主題或判定不一致（三語要同步）：{_diff[:6]}")

# 每條說法的專屬頁（build-claims.py 產物）與連結預覽圖（build-og.py --claims 產物，CI 沒有 Chrome，要一併提交）
_r = subprocess.run([sys.executable, str(ROOT / "authoring" / "build-claims.py"), "--check"], capture_output=True, text=True)
if _r.returncode:
    err("fact-check/", _r.stderr.strip() or "事實查核專屬頁不是最新，請執行 python3 authoring/build-claims.py")
_cmanifest = CL.load_manifest()
_ckeys = set()
for _loc, _cs in CL.all_claims().items():
    _base_attr = CL.attr(_cs[0]["main_attrs"], "data-share-base") if _cs else ""
    if _cs and _base_attr != I.url_path(CL.page_rel(_loc, "x"))[:-1]:
        err(CL.hub_rel(_loc), f"data-share-base 必須是 {I.url_path(CL.page_rel(_loc, 'x'))[:-1]}（目前 {_base_attr}）")
    for _c in _cs:
        _key, _img = CL.og_key(_c), CL.img_path(_loc, _c["id"])
        _ckeys.add(_key)
        _rel = _img.relative_to(ROOT).as_posix()
        if not _img.exists():
            err(_rel, "缺少說法專屬頁的預覽圖，請執行 python3 authoring/build-og.py --claims")
            continue
        if jpeg_size(_img) != (1200, 630):
            err(_rel, f"尺寸必須是 1200×630（目前 {jpeg_size(_img)}）")
        if _img.stat().st_size > 300_000:
            err(_rel, "檔案超過 300KB")
        if _cmanifest.get(_key) != CL.og_hash(_c):
            err(_rel, "預覽圖已過期（說法、判定、事實或繪圖程式有變更），請執行 python3 authoring/build-og.py --claims")
        _page = pages.get(CL.page_rel(_loc, _c["id"]))
        if _page and _page.metas.get("og:image") != CL.og_url(_c):
            err(CL.page_rel(_loc, _c["id"]), f"og:image 必須是 {CL.og_url(_c)}")
for _f in sorted(CL.IMG_DIR.rglob("*")) if CL.IMG_DIR.exists() else []:
    if _f.is_file():
        _rel = _f.relative_to(CL.IMG_DIR).with_suffix("").as_posix()
        if _f.suffix != ".jpg" or (_rel if "/" in _rel else f"{AL.DEFAULT_LOCALE}/{_rel}") not in _ckeys:
            err(_f.relative_to(ROOT).as_posix(), "沒有對應的說法，請執行 python3 authoring/build-og.py --claims 清理")
for _k in sorted(set(_cmanifest) - _ckeys):
    err(CL.MANIFEST.relative_to(ROOT).as_posix(), f"有已不存在的說法 {_k}，請執行 python3 authoring/build-og.py --claims")

# 留言程式只能連到 giscus（隱私說明只揭露 giscus 與 GitHub）
_cjs = ROOT / "assets" / "js" / "comments.js"
if not _cjs.exists():
    err("assets/js/comments.js", "找不到留言程式")
else:
    # 隱私說明寫的是「捲動到留言區附近才連線」：不得改回開啟文章頁就載入
    if "IntersectionObserver" not in _cjs.read_text(encoding="utf-8"):
        err("assets/js/comments.js", "留言必須延後到讀者接近留言區才載入（IntersectionObserver）；要改這個行為，先改三語隱私說明與 README")
    _hosts = set(re.findall(r"https?://([^/\"'\s]+)", _cjs.read_text(encoding="utf-8")))
    if _hosts - {"giscus.app"}:
        err("assets/js/comments.js", f"留言程式只能連到 giscus.app（發現：{sorted(_hosts - {'giscus.app'})}）；新增第三方前要先改隱私說明")


# ---------------------------------------------------------------- 10. 社員數（build-members.py 寫入的靜態文字）
for loc in I.LOCALE_ORDER:
    prefix = I.LOCALES[loc]["prefix"].lstrip("/")
    for base_name, keys in (("index.html", ("count",)), ("about.html", ("count", "date"))):
        name = f"{prefix}/{base_name}" if prefix else base_name
        p = ROOT / name
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        for k in keys:
            if not re.search(rf"<!--members:{k}-->[^<]+<!--/members:{k}-->", text):
                err(name, f"缺少或清空了 <!--members:{k}--> 標記（社員數由 authoring/build-members.py 寫入）")

# ---------------------------------------------------------------- 11. 帳目公開（data/finances.json → 三語 finances.html）
# 格式見 authoring/finances.md；頁面內容是否最新由上方 build-lists.py --check 驗證
try:
    _fin = FL.load()
except json.JSONDecodeError as _ex:
    err("data/finances.json", f"不是合法的 JSON：{_ex}")
else:
    for _msg in FL.validate(_fin):
        err("data/finances.json", _msg)
for loc in I.LOCALE_ORDER:
    prefix = I.LOCALES[loc]["prefix"].lstrip("/")
    name = f"{prefix}/{FL.PAGE}" if prefix else FL.PAGE
    p = ROOT / name
    text = p.read_text(encoding="utf-8") if p.exists() else ""
    for k in ("finance-summary", "finance"):
        if f"<!--lists:{k}-->" not in text:
            err(name, f"缺少 <!--lists:{k}--> 標記（帳目由 authoring/build-lists.py 寫入）")

# ---------------------------------------------------------------- 12. 無障礙：名稱、參照與標籤結構
# 這一節用自己的解析器，補第 1 節沒有涵蓋、但可以靜態檢查的 WCAG 2.1 AA 項目。
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
IDREF_ATTRS = ("aria-labelledby", "aria-describedby", "aria-controls")
# 文字連在一起讀的標籤；遇到其他標籤（含 <br>、<sup>）就算換一段，不同段落或儲存格的星號才不會配成一對
INLINE = {"a", "abbr", "b", "bdi", "cite", "code", "del", "em", "i", "ins", "kbd", "mark", "q", "s", "small", "span",
          "strong", "time", "u", "wbr"}


class A11y(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack: list[str] = []
        self.problems: list[str] = []
        self.ids: set[str] = set()
        self.refs: list[tuple[str, str]] = []      # (屬性, 目標 id)
        self.inputs: list[dict] = []
        self.label_for: set[str] = set()
        self.links: list[tuple[str, str]] = []     # (可存取名稱, href)
        self.summaries: list[str] = []
        self.empties: list[str] = []               # 空的清單與欄標題（附行號）
        self.stars: list[tuple[int, str]] = []     # 直接顯示在頁面上的 Markdown 星號：(行號, 文字)
        self._text: list[tuple[int, str]] = []     # 目前這一段的可見文字：(行號, 文字)
        self._lists: list[list[int]] = []          # 開著的 <ol>／<ul>：[行號, 直屬的 <li> 數]
        self._th: tuple[int, list[str]] | None = None  # 開著的 <th scope="col">：(行號, 文字)
        self._a: dict | None = None
        self._summary: str | None = None
        self._svg = 0

    def handle_starttag(self, tag, attrs):
        names = [k for k, _ in attrs]
        for k in {k for k in names if names.count(k) > 1}:
            self.problems.append(f"<{tag}> 的屬性 {k} 重複")
        a = dict(attrs)
        if tag == "svg":
            self._svg += 1
        if tag not in INLINE:
            self._end_text()
        if tag not in VOID:
            self.stack.append(tag)
        if a.get("id"):
            self.ids.add(a["id"])
        for k in IDREF_ATTRS:
            self.refs += [(k, t) for t in a.get(k, "").split()]
        if tag == "label" and a.get("for"):
            self.refs.append(("label for", a["for"]))
            self.label_for.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type") != "hidden":
            a["_in_label"] = "label" in self.stack
            self.inputs.append(a)
        if tag == "a":
            self._a = {"href": a.get("href", ""), "text": a.get("aria-label", ""), "labelled": bool(a.get("aria-label"))}
        if tag == "summary":
            self._summary = ""
        if tag in ("ol", "ul"):
            self._lists.append([self.getpos()[0], 0])
        if tag == "li" and self._lists:
            self._lists[-1][1] += 1
        if tag == "th" and a.get("scope") == "col":
            self._th = (self.getpos()[0], [])

    def handle_startendtag(self, tag, attrs):  # <path … />：SVG 的自我結束標籤
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in VOID:
            return
        if tag not in INLINE:
            self._end_text()
        if not self.stack or self.stack[-1] != tag:
            where = f"（目前開著的是 <{self.stack[-1]}>）" if self.stack else ""
            self.problems.append(f"</{tag}> 沒有對應的開始標籤，或中間有標籤沒關{where}")
            if tag in self.stack:  # 回到對應的層級，避免後面連環報錯
                del self.stack[len(self.stack) - 1 - self.stack[::-1].index(tag):]
        else:
            self.stack.pop()
        if tag == "svg":
            self._svg -= 1
        if tag == "a" and self._a is not None:
            self.links.append((" ".join(self._a["text"].split()), self._a["href"]))
            self._a = None
        if tag == "summary" and self._summary is not None:
            self.summaries.append(" ".join(self._summary.split()))
            self._summary = None
        if tag in ("ol", "ul") and self._lists:
            line, items = self._lists.pop()
            if not items:
                self.empties.append(f"第 {line} 行的 <{tag}> 是空的（沒有 <li>）：報讀器讀不出清單，也不知道有幾項；"
                                    "項目要寫成 <li>，用不到的空清單請刪掉")
        if tag == "th" and self._th is not None:
            line, text = self._th
            self._th = None
            if not "".join(text).strip():
                self.empties.append(f'第 {line} 行的 <th scope="col"> 是空的：報讀器念到這一欄時沒有標題可念，'
                                    "請寫上簡短的欄標題（左上角那格也要，例如「項目」「日期」）")

    def handle_data(self, data):
        if self._a is not None and not self._a["labelled"]:
            self._a["text"] += data
        if self._summary is not None:
            self._summary += data
        if self._th is not None:
            self._th[1].append(data)
        if "code" in self.stack:  # 程式碼裡的星號是內容；留一個佔位字元，才看得出星號包住整段程式碼
            data = "\ufffc"
        if not {"pre", "script", "style"}.intersection(self.stack):
            self._text.append((self.getpos()[0], data))

    def _end_text(self):
        """一段可見文字結束：找出裡面成對的星號，並換算成它在 HTML 的行號。"""
        text = "".join(t for _, t in self._text)
        for m in AL.STARS_RE.finditer(text):
            at = m.start()
            for line, t in self._text:
                if at < len(t):
                    break
                at -= len(t)
            self.stars.append((line + t.count("\n", 0, at), " ".join(m.group(0).split())))
        self._text = []


def _dest(name: str, href: str) -> str:
    """把連結目的正規化，讓 #x、/about#x、https://網域/about#x 比得出是不是同一個地方。"""
    href = href.replace(f"https://{domain}", "")
    if href.startswith("#"):
        loc = I.locale_of(name)
        base = I.base_page(name)
        self_path = AL.article_href(base[len("articles/"):-len(".html")], loc) if base.startswith("articles/") \
            else I.page_href(loc, base)
        href = (self_path if name != "404.html" else "/404") + href
    return href.rstrip("/") or "/"


_titles: dict[str, list[str]] = {}
for name in pages:
    _titles.setdefault(pages[name].title.strip(), []).append(name)
    raw = (ROOT / name).read_text(encoding="utf-8")
    pa = A11y()
    pa.feed(raw)
    for msg in pa.problems[:5]:
        err(name, f"HTML 結構錯誤（WCAG 4.1.1）：{msg}")
    if pa.stack and not pa.problems:
        err(name, f"HTML 結構錯誤（WCAG 4.1.1）：有標籤沒有關閉 {pa.stack[-3:]}")
    # 清單與欄標題要有內容（WCAG 1.3.1）；參考資料的項目不能寫成以「- 」開頭的段落，看起來像清單，報讀器卻讀不出來
    for msg in pa.empties:
        err(name, msg)
    # 原稿的 Markdown 星號沒有轉成標籤：讀者會直接看到，報讀器也會念出來
    for line, text in pa.stars:
        err(name, f"第 {line} 行直接顯示 Markdown 的星號「{text[:60]}」：斜體要寫成 <i>（中文、日文頁的英文片段寫成 "
                  '<i lang="en">），粗體寫成 <strong>；真的要顯示星號時改用全形「＊」或放進 <code>')
    fake_items = len(re.findall(r'<p class="sources-note">\s*-\s', raw))
    if fake_items:
        err(name, f'參考資料有 {fake_items} 項寫成以「- 」開頭的 <p class="sources-note">，不是真正的清單：'
                  "項目請寫成 <ul>／<ol> 裡的 <li>，分組名稱寫成 <h3>（文章原稿寫「- 項目」與「### 分組名稱」）")
    for attr, target in pa.refs:
        if target not in pa.ids:
            err(name, f'{attr}="{target}" 指向的 id 不存在（報讀器會讀不到名稱或說明）')
    for a in pa.inputs:
        named = (a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or a["_in_label"]
                 or a.get("id") in pa.label_for)
        if not named:
            err(name, f'表單控制項沒有名稱：請加 <label for="…">（{a.get("id") or a.get("name") or a.get("type")}）')
    # 同一頁文字相同的連結必須到同一個地方；不同目的要讓名稱不同（WCAG 2.4.4），
    # 可在連結裡加 <span class="visually-hidden">補充</span>，文章原稿寫成 [文字](網址 "補充")
    seen: dict[str, str] = {}
    for text, href in pa.links:
        if not text or not href:
            continue
        d = _dest(name, href)
        if seen.setdefault(text, d) not in (d, ""):
            err(name, f"連結文字相同但目的不同：「{text[:40]}」連到 {seen[text]} 與 {d}，"
                      '請讓文字不同（可加 <span class="visually-hidden">補充</span>）')
            seen[text] = ""  # 同一組只報一次
    # 同一頁的 <summary> 名稱不得重複：報讀器列出按鈕時分不出是哪一個（WCAG 2.4.6）
    for text in sorted({t for t in pa.summaries if pa.summaries.count(t) > 1}):
        err(name, f"有 {pa.summaries.count(text)} 個 <summary> 都叫「{text[:40]}」，"
                  '請加 <span class="visually-hidden">補充</span> 讓名稱不同')
for title, names in _titles.items():
    if len(names) > 1:
        err(names[0], f"<title> 與其他頁面重複（WCAG 2.4.2）：{names[1:]}")

# ---------------------------------------------------------------- 結果
if errors:
    print(f"✗ 發現 {len(errors)} 個問題：", file=sys.stderr)
    for e in errors:
        print("  - " + e, file=sys.stderr)
    sys.exit(1)
print(f"✓ 檢查通過（{len(pages)} 頁，其中 {len(files)} 篇文章；5 組色票）")
