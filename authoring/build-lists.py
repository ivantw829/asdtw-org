#!/usr/bin/env python3
"""把文章列表靜態寫進 HTML（本站內容不依賴 JS）。改寫的區塊：

  [en/|ja/]articles.html  <!--lists:all--> … <!--/lists:all-->                     全部文章，新到舊（卡片標示分類），前面是分類篩選按鈕
                                                                                   （預設 hidden，由 assets/js/article-filter.js 顯示；沒有 JS 時列出全部）
  [en/|ja/]index.html     <!--lists:latest--> … <!--/lists:latest-->               最新三篇
  [en/|ja/]articles/*.html <!--articlenav:start--> … <!--articlenav:end-->         上一篇／下一篇（同語系之間；草稿只有「回到文章列表」）
                          <!--lists:related--> … <!--/lists:related-->            相關文章，最多三篇（同語系之間；沒有相關的或草稿留空）
                          <!--alternates:start--> … <!--alternates:end-->         原文與譯文互指的 hreflang（只有一種語系時留空）
  [en/|ja/]finances.html  <!--lists:finance-summary--> … <!--/lists:finance-summary-->  帳目公開：最新月底的現金、其他資產、負債
                          <!--lists:finance--> … <!--/lists:finance-->             帳目公開：每月一張卡片，新到舊（資料 data/finances.json，
                                                                                   格式見 authoring/finances.md，產生邏輯在 finances_lib.py）

草稿（draft）不會出現在任何列表。英／日文頁面：有該語系譯文的文章連到譯文並顯示譯文標題、摘要、標籤；
沒有譯文的維持原語言並加上 lang="zh-Hant-TW"。
md2article.py 與 pre-commit 會自動執行；會印出被改寫的檔案。
用法：python3 authoring/build-lists.py [--check]   （--check 只檢查是否最新，過期回傳 1）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import articles_lib as L  # noqa: E402
import i18n as I  # noqa: E402
import finances_lib as F  # noqa: E402

ROOT = L.ROOT
e = L.esc


def view(a: dict, locale: str) -> tuple[dict, bool]:
    """(要顯示的欄位, 是否為原文)：有該語系譯文就用譯文，否則用中文原文。"""
    if locale != "zh" and not L.is_external(a):
        tr = L.localized(a, locale)
        if tr:
            return tr, False
    return a, locale != "zh"


def author_html(a: dict, locale: str) -> str:
    names = [e(n) if is_org or locale == "zh" else f'<span lang="zh-Hant-TW">{e(n)}</span>'
             for n, is_org in L.authors(a, locale)]
    return L.join_names(names, locale)


def title_link(a: dict, locale: str) -> str:
    """文章標題連結：站內文章連到 /articles/<slug>；跨站文章另開新視窗並附標示。"""
    a, foreign = view(a, locale)
    lang_attr = ' lang="zh-Hant-TW"' if foreign else ""
    if a.get("externalUrl"):
        href = e(a["externalUrl"])
        suffix = I.fmt_external_html(locale)
        if locale == "zh":
            return f'<a href="{href}" target="_blank" rel="noopener">{e(a["title"])}{suffix}</a>'
        return f'<a href="{href}" target="_blank" rel="noopener"><span lang="zh-Hant-TW">{e(a["title"])}</span>{suffix}</a>'
    href = L.article_href(a["slug"], "zh" if foreign else locale)
    return f'<a href="{href}"{lang_attr}>{e(a["title"])}</a>'


def row(a: dict, locale: str = "zh", with_category: bool = False) -> str:
    """首頁「最新文章」的列表項：與「最近的行動」同樣式（標題連結＋灰字資訊），再加一段摘要。"""
    link = title_link(a, locale)
    a, foreign = view(a, locale)
    info = [
        f'<time datetime="{a["date"]}">{I.fmt_date(a["date"], locale)}</time>',
        author_html(a, locale),
        I.fmt_reading_time(a["readingTime"], locale),
    ]
    if with_category:
        info.append(e(I.LOCALES[locale]["categories"][a["category"]]))
    if a.get("externalSite"):
        info.append(e(a["externalSite"]))
    sep = " · " if locale == "en" else "　"
    lang_attr = ' lang="zh-Hant-TW"' if foreign else ""
    return (
        f'\n        <li>{link}<br>'
        f'<span class="muted">{sep.join(info)}</span>'
        f'\n          <p{lang_attr}>{e(a["summary"])}</p></li>'
    )


def card(a: dict, locale: str = "zh") -> str:
    """文章列表頁的卡片：標題（h2）、灰字資訊（含分類）、摘要、標籤。
    資訊在 DOM 裡排在標題後面（報讀器先聽到標題），畫面上由 CSS 移到標題上方。"""
    link = title_link(a, locale)
    a, foreign = view(a, locale)
    meta_parts = [
        f'<time datetime="{a["date"]}">{I.fmt_date(a["date"], locale)}</time>',
        author_html(a, locale),
        I.fmt_reading_time(a["readingTime"], locale),
        e(I.LOCALES[locale]["categories"][a["category"]]),
    ]
    if a.get("externalSite"):
        meta_parts.append(e(a["externalSite"]))
    info = I.fmt_sep_html(locale).join(f"<span>{x}</span>" for x in meta_parts)
    lang_attr = ' lang="zh-Hant-TW"' if foreign else ""
    tags = ""
    if a.get("tags"):
        tags_label = I.LOCALES[locale]["tags_label"]
        tags = (
            f'\n          <p class="article-card-tags"><span class="visually-hidden">{tags_label}</span>'
            + I.sr_sep_html(locale).join(f'<span class="tag tag-sub"{lang_attr}>{e(t)}</span>' for t in a["tags"])
            + "</p>"
        )
    return (
        f'\n        <li data-category="{L.CATEGORY_KEYS[a["category"]]}">'
        f'\n          <h2>{link}</h2>'
        f'\n          <p class="article-card-meta muted">{info}</p>'
        f'\n          <p{lang_attr}>{e(a["summary"])}</p>{tags}'
        f'\n        </li>'
    )


def topic_card(t: dict, locale: str = "zh") -> str:
    """專題卡片：與文章卡片同樣式，沒有日期與作者，資訊列只寫「專題」。"""
    loc = I.LOCALES[locale]
    tags = I.sr_sep_html(locale).join(f'<span class="tag tag-sub">{e(x)}</span>' for x in t["tags"])
    return (
        f'\n        <li data-category="{L.TOPICS_KEY}">'
        f'\n          <h2><a href="{I.page_href(locale, t["page"])}">{e(t["title"])}</a></h2>'
        f'\n          <p class="article-card-meta muted"><span>{e(loc["topics_label"])}</span></p>'
        f'\n          <p>{e(t["summary"])}</p>'
        f'\n          <p class="article-card-tags"><span class="visually-hidden">{loc["tags_label"]}</span>{tags}</p>'
        f'\n        </li>'
    )


def category_filter(items: list[dict], locale: str = "zh") -> str:
    """分類篩選按鈕（WAI-ARIA 切換按鈕 aria-pressed，與閱讀設定同樣式）。
    預設 hidden：沒有 JS 時不顯示、列表照常列出全部；按鈕只列有文章的分類，按鈕文字含篇數。
    篩選結果以 role="status" 告知報讀器（WCAG 4.1.3）；訊息範本放在 data-* 屬性，JS 不另存介面文字。"""
    f = I.LOCALES[locale]["filter"]
    names = I.LOCALES[locale]["categories"]
    topics = I.LOCALES[locale]["topics"]
    topics_label = I.LOCALES[locale]["topics_label"]
    counts = {c: sum(1 for a in items if a["category"] == c) for c in L.CATEGORIES}
    buttons = [f'<button type="button" data-category="" data-label="{e(f["all"])}" aria-pressed="true">'
               f'{e(f["button"].format(c=f["all"], n=len(items) + len(topics)))}</button>']
    for c in L.CATEGORIES:
        if counts[c]:
            buttons.append(f'<button type="button" data-category="{L.CATEGORY_KEYS[c]}" data-label="{e(names[c])}" '
                           f'aria-pressed="false">{e(f["button"].format(c=names[c], n=counts[c]))}</button>')
    if topics:
        buttons.append(f'<button type="button" data-category="{L.TOPICS_KEY}" data-label="{e(topics_label)}" '
                       f'aria-pressed="false">{e(f["button"].format(c=topics_label, n=len(topics)))}</button>')
    return (
        f'\n      <fieldset class="article-filter" data-article-filter hidden '
        f'data-status="{e(f["status"])}" data-status-all="{e(f["status_all"])}">'
        f'\n        <legend>{e(f["legend"])}</legend>'
        f'\n        <div class="article-filter-buttons">'
        + "".join(f"\n          {b}" for b in buttons)
        + '\n        </div>'
        '\n        <p class="visually-hidden" role="status" aria-live="polite" data-article-filter-status></p>'
        '\n      </fieldset>'
    )


def all_list(items: list[dict], locale: str = "zh") -> str:
    """文章列表頁：分類篩選＋全部已發布文章，依日期新到舊（items 已由 published() 排好），專題卡片排在最後。"""
    if not items:
        return f'\n      <p class="muted">{e(I.LOCALES[locale]["empty_latest"])}</p>\n      '
    return (category_filter(items, locale)
            + '\n      <ul class="cards article-cards">' + "".join(card(a, locale) for a in items)
            + "".join(topic_card(t, locale) for t in I.LOCALES[locale]["topics"]) + "\n      </ul>\n      ")


def latest(items: list[dict], locale: str = "zh") -> str:
    if not items:
        return f'\n      <p class="muted">{e(I.LOCALES[locale]["empty_latest"])}</p>\n      '
    return '\n      <ul class="link-rows article-list">' + "".join(row(a, locale, True) for a in items[:3]) + "\n      </ul>\n      "


def article_nav(a: dict, items: list[dict], locale: str = "zh") -> str:
    """上一篇／下一篇：items 是同語系有版本的已發布文章（新到舊），a 與 items 都是 localized() 後的欄位。"""
    s = I.LOCALES[locale]["article"]
    parts = []
    if not a.get("draft"):
        k = next(i for i, x in enumerate(items) if x["slug"] == a["slug"])
        newer = items[k - 1] if k > 0 else None
        older = items[k + 1] if k + 1 < len(items) else None
        if older:
            parts.append(f'<li class="article-nav-prev"><span class="muted">{s["prev"]}</span>'
                         f'<a href="{L.article_href(older["slug"], locale)}">{e(older["title"])}</a></li>')
        if newer:
            parts.append(f'<li class="article-nav-next"><span class="muted">{s["next"]}</span>'
                         f'<a href="{L.article_href(newer["slug"], locale)}">{e(newer["title"])}</a></li>')
    parts.append(f'<li class="article-nav-all"><a href="{I.page_href(locale, "articles.html")}">{s["all"]}</a></li>')
    return "\n      <ul>\n        " + "\n        ".join(parts) + "\n      </ul>\n    "


def related_section(a: dict, data: list[dict], locale: str = "zh") -> str:
    """文章頁的「相關文章」（挑選規則見 articles_lib.related()）；沒有相關文章時整區留空。"""
    picks = L.related(a, data, locale)
    if not picks:
        return ""
    sep = " · " if locale == "en" else "　"
    # 文章標題與頁首「相關行動」的行動名稱相同時，補一句只給報讀器讀的「（文章）」（同名連結不得連到不同地方）
    action = L.action_title(a["action"], locale) if a.get("action") else None
    label = I.LOCALES[locale]["article"]["label"]
    note = f'<span class="visually-hidden">{f" ({label})" if locale == "en" else f"（{label}）"}</span>'
    rows = "".join(
        f'\n        <li><a href="{L.article_href(x["slug"], locale)}">{e(x["title"])}{note if x["title"] == action else ""}</a>'
        f'<span class="muted"><time datetime="{x["date"]}">{I.fmt_date(x["date"], locale)}</time>'
        f'{sep}{e(I.LOCALES[locale]["categories"][x["category"]])}</span></li>'
        for x in picks
    )
    return ('\n    <section class="article-related" aria-labelledby="related-title">'
            f'\n      <h2 id="related-title">{e(I.LOCALES[locale]["article"]["related"])}</h2>'
            f'\n      <ul class="link-rows">{rows}\n      </ul>'
            '\n    </section>\n    ')


def alternates(a: dict) -> str:
    """原文與譯文互指的 hreflang；只有原文時留空。x-default 指向中文原文。"""
    locs = [c for c in I.LOCALE_ORDER if c == "zh" or c in L.translations(a)]
    if len(locs) < 2 or a.get("draft"):
        return ""
    lines = [f'<link rel="alternate" hreflang="{I.LOCALES[c]["html_lang"]}" href="{L.article_url(a["slug"], c)}">'
             for c in locs]
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{L.article_url(a["slug"])}">')
    return "\n" + "\n".join(lines) + "\n"


replace = L.replace_marked


def render() -> dict[Path, str]:
    """回傳 {檔案: 應有的內容}（只含有列表區塊的檔案）。"""
    data = L.load_articles()
    items = L.published(data)
    out: dict[Path, str] = {}

    for locale in I.LOCALE_ORDER:
        prefix = I.LOCALES[locale]["prefix"].lstrip("/")
        base_dir = ROOT / prefix if prefix else ROOT

        p = base_dir / "articles.html"
        if p.exists():
            rel = p.relative_to(ROOT).as_posix()
            t = p.read_text(encoding="utf-8")
            out[p] = replace(t, "<!--lists:all-->", "<!--/lists:all-->", all_list(items, locale), rel)

        p = base_dir / "index.html"
        if p.exists():
            rel = p.relative_to(ROOT).as_posix()
            t = p.read_text(encoding="utf-8")
            if "<!--lists:latest-->" in t:
                out[p] = replace(t, "<!--lists:latest-->", "<!--/lists:latest-->", latest(items, locale), rel)

    finances = F.load()
    if F.validate(finances):
        raise SystemExit("data/finances.json 格式有誤：\n  " + "\n  ".join(F.validate(finances)))
    for locale in I.LOCALE_ORDER:
        prefix = I.LOCALES[locale]["prefix"].lstrip("/")
        p = (ROOT / prefix if prefix else ROOT) / F.PAGE
        if p.exists():
            rel = p.relative_to(ROOT).as_posix()
            t = replace(p.read_text(encoding="utf-8"), "<!--lists:finance-summary-->", "<!--/lists:finance-summary-->",
                        F.render_summary(finances, locale), rel)
            out[p] = replace(t, "<!--lists:finance-->", "<!--/lists:finance-->", F.render_list(finances, locale), rel)

    local_items = L.local_published(data)
    for loc in I.LOCALE_ORDER:
        loc_items = [x for x in (L.localized(a, loc) for a in local_items) if x]
        for a in data:
            if L.is_external(a) or not L.localized(a, loc):
                continue
            p = L.article_path(a["slug"], loc)
            if p.exists():
                rel = p.relative_to(ROOT).as_posix()
                t = replace(p.read_text(encoding="utf-8"), "<!--articlenav:start-->", "<!--articlenav:end-->",
                            article_nav(L.localized(a, loc), loc_items, loc), rel)
                t = replace(t, "<!--lists:related-->", "<!--/lists:related-->", related_section(a, data, loc), rel)
                out[p] = replace(t, "<!--alternates:start-->", "<!--alternates:end-->", alternates(a), rel)
    return out


def main() -> None:
    check = "--check" in sys.argv
    stale = []
    for p, new in render().items():
        if p.read_text(encoding="utf-8") != new:
            rel = str(p.relative_to(ROOT))
            stale.append(rel)
            if not check:
                p.write_text(new, encoding="utf-8")
                print(rel)
    if check and stale:
        print("文章列表的靜態內容過期：" + "、".join(stale) + "（請執行 python3 authoring/build-lists.py）", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
