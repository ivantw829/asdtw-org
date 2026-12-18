#!/usr/bin/env python3
"""依 CNAME、三語公開頁（根目錄、en/、ja/）、articles/*.html、文章譯文（en/articles/、ja/articles/）與事實查核說法專屬頁（[en/|ja/]fact-check/）產生 sitemap.xml（含 hreflang）。pre-commit 會自動執行。
不收錄：404、robots 為 noindex 的頁面（上線前的文章列表、草稿文章）。
文章的 lastmod 用 data/articles.json 的 updated 或 date；其他頁用 git 中「頁面本身內容」最後修改的日期：
比較時去掉 build-shared.py 寫入的共用區塊（閱讀設定、頁首、頁尾），只改共用區塊的 commit 不算，
避免改一次頁尾就讓全站 lastmod 變成同一天（Google 只採信反映實質內容變更的 lastmod）。
相對 HEAD 有未提交的內容修改（工作區或暫存區）時用今天（臺灣時間）：本程式在 commit 前執行，
否則這次 commit 才改的頁面會拿到舊日期。"""
import re
import subprocess
import sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import articles_lib as L  # noqa: E402
import claims_lib as CL  # noqa: E402
import i18n as I  # noqa: E402

ROOT = L.ROOT
base = L.base()
articles = {a["slug"]: a for a in L.load_articles()}

all_html = sorted(ROOT.glob("*.html"))
for code in ("en", "ja"):
    if (ROOT / code).exists():
        all_html += sorted((ROOT / code).glob("*.html"))
all_html += sorted(ROOT.glob("articles/*.html"))
for code in L.TRANSLATION_LOCALES:
    all_html += sorted(ROOT.glob(f"{code}/articles/*.html"))
for code in I.LOCALE_ORDER:  # 外籍移工事實查核每條說法的專屬頁（build-claims.py 的產物）
    all_html += sorted(CL.page_dir(code).glob("*.html"))

pages = [
    p for p in all_html
    if p.name != "404.html" and "noindex" not in L.robots_of(p.read_text(encoding="utf-8"))
]


def rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def article_of(p: Path):
    """文章頁（原文或譯文）→ (localized 欄位, 語系)；不是文章頁回傳 None。"""
    r = rel(p)
    if not I.base_page(r).startswith("articles/") or p.stem not in articles:
        return None
    loc = I.locale_of(r)
    a = L.localized(articles[p.stem], loc)
    return (a, loc) if a else None


# GitHub Actions 的 runner 是 UTC，日期一律以臺灣時間計算，避免跨日錯誤
TODAY = datetime.now(ZoneInfo("Asia/Taipei")).date().isoformat()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


SHARED_RE = re.compile(r"<!--shared:(" + "|".join(L.SHARED_KEYS) + r")-->.*?<!--/shared:\1-->", re.S)


def own_content(html: str) -> str:
    """去掉共用區塊後的頁面內容：只有共用區塊不同的兩個版本視為內容相同。"""
    return SHARED_RE.sub("", html)


def show(rev: str, path: str):
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def lastmod(p: Path) -> str:
    art = article_of(p)
    if art:
        return art[0].get("updated") or art[0]["date"]
    r = rel(p)
    try:
        # 這次 commit 要帶進去的內容修改（工作區或暫存區）→ 今天
        head = show("HEAD", r)
        if head is None or own_content(p.read_text(encoding="utf-8")) != own_content(head):
            return TODAY
        # 由新到舊找第一個改到頁面本身內容的 commit（新增檔案也算）
        for line in git("log", "--format=%H %cs", "--", r).splitlines():
            sha, day = line.split()
            new, old = show(sha, r), show(f"{sha}^", r)
            if new is None or old is None or own_content(new) != own_content(old):
                return day
    except Exception:
        pass
    return TODAY


def loc(p: Path) -> str:
    return I.canonical_url(base, rel(p))


def sort_key(p: Path):
    r = rel(p)
    is_art = I.base_page(r).startswith("articles/")
    loc_idx = I.LOCALE_ORDER.index(I.locale_of(r))
    bp = I.base_page(r)
    return (is_art, loc_idx, bp != "index.html", r) if not is_art else (is_art, 0, False, f"{p.stem}/{loc_idx}")


order = sorted(pages, key=sort_key)
lines = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
]
for p in order:
    r = rel(p)
    lines += ["  <url>", f"    <loc>{loc(p)}</loc>", f"    <lastmod>{lastmod(p)}</lastmod>"]
    if I.is_localized_public(r):
        bp = I.base_page(r)
        for code in I.LOCALE_ORDER:
            hreflang = I.LOCALES[code]["html_lang"]
            href = I.page_url(base, code, bp)
            lines.append(f'    <xhtml:link rel="alternate" hreflang="{hreflang}" href="{href}"/>')
        lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{I.page_url(base, I.DEFAULT_LOCALE, bp)}"/>')
    elif CL.is_claim_page(r):  # 三語的說法 id 相同（check.py 驗證）
        for code in I.LOCALE_ORDER:
            lines.append(f'    <xhtml:link rel="alternate" hreflang="{I.LOCALES[code]["html_lang"]}" href="{base}{I.url_path(CL.page_rel(code, p.stem))}"/>')
        lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{base}{I.url_path(CL.page_rel(I.DEFAULT_LOCALE, p.stem))}"/>')
    elif article_of(p):
        a = articles[p.stem]
        locs = [c for c in I.LOCALE_ORDER if c == I.DEFAULT_LOCALE or c in L.translations(a)]
        if len(locs) > 1:
            for code in locs:
                lines.append(f'    <xhtml:link rel="alternate" hreflang="{I.LOCALES[code]["html_lang"]}" href="{L.article_url(a["slug"], code)}"/>')
            lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{L.article_url(a["slug"])}"/>')
    lines.append("  </url>")
lines.append("</urlset>")
(ROOT / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"sitemap.xml：{len(order)} 頁")
