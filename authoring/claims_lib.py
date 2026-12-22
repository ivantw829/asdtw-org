"""外籍移工事實查核：每條說法的專屬頁（fact-check/<id>.html）與連結預覽圖共用的資料與產生邏輯。

唯一來源是三語 migrant-fact-check.html 裡手寫的說法卡片（<article class="claim-card" id data-topic data-verdict data-title>）。
data-title 是專屬頁 <title> 用的短標題（問句，後面接判定）；分享標題（og:title）相同；頁面 h1 與預覽圖仍用完整的說法。
由這裡讀出每張卡片，給 build-claims.py 產生專屬頁、build-og.py --claims 產生預覽圖、check.py 驗證、build-sitemap.py 收錄。

  專屬頁   fact-check/<id>.html、en/fact-check/<id>.html、ja/fact-check/<id>.html（網址 /fact-check/<id>）
  預覽圖   assets/img/fact-check/<id>.jpg、assets/img/fact-check/<語系>/<id>.jpg（1200×630，og:image）
  雜湊     data/fact-check-og.json：每張預覽圖「上次產生時的輸入」，用來判斷是否過期
"""
import hashlib
import html
import json
import re
import textwrap
from pathlib import Path

import articles_lib as L
import i18n as I

ROOT = L.ROOT
HUB = "migrant-fact-check.html"
PAGE_DIR = "fact-check"
IMG_DIR = ROOT / "assets" / "img" / "fact-check"
MANIFEST = ROOT / "data" / "fact-check-og.json"
OG_TEMPLATE = ROOT / "authoring" / "og" / "claim-card.html"
RENDERER = ROOT / "assets" / "js" / "fact-check-card.js"

# 專屬頁的介面文字（其他文字取自專區頁本身：說法、判定、事實、主題名稱、麵包屑、分享按鈕的 data-share-*）
TEXT = {
    "zh": {
        "title": "{short}{verdict}｜{site}",
        "related": "同主題的其他說法",
        "related_item": "{link}（{verdict}）",
        "lead": "收錄於〈{hub}〉。",
        "desc_more": "完整說明與資料來源見外籍移工事實查核專區。",
        "desc_topic": "主題：{topic}。",
        "topic": "看「{topic}」的其他說法",
        "legend": "判定標示怎麼看",
        "back": "回到外籍移工事實查核專區",
        "nav": "延伸閱讀",
        "alt": "查核結果圖：{claim}，{verdict_prefix}{verdict}",
    },
    "en": {
        "title": "{short} {verdict} | {site}",
        "related": "Other claims on this topic",
        "related_item": "{link} ({verdict})",
        "lead": "From our {hub}.",
        "desc_more": "Full explanation and sources in our Migrant Worker Fact-Check Hub.",
        "desc_topic": "Topic: {topic}.",
        "topic": "More claims about “{topic}”",
        "legend": "How to read the ratings",
        "back": "Back to the Migrant Worker Fact-Check Hub",
        "nav": "Related",
        "alt": "Fact-check result: {claim}, {verdict_prefix}{verdict}",
    },
    "ja": {
        "title": "{short}{verdict}｜{site}",
        "related": "同じテーマのほかの主張",
        "related_item": "{link}（{verdict}）",
        "lead": "「{hub}」に収録しています。",
        "desc_more": "詳しい説明と出典は外国人移住労働者ファクトチェック集に掲載しています。",
        "desc_topic": "テーマ：{topic}。",
        "topic": "「{topic}」のほかの主張",
        "legend": "判定の見方",
        "back": "外国人移住労働者ファクトチェック集に戻る",
        "nav": "関連リンク",
        "alt": "ファクトチェックの結果：{claim}、{verdict_prefix}{verdict}",
    },
}

# 短標題的字數上限（check.py 驗證）：搜尋結果的標題太長會被截斷
SHORT_TITLE_MAX = {"zh": 22, "en": 65, "ja": 28}
# 同主題的其他說法：依專區頁順序取接下來的幾條（到底後從頭接起），每一頁因此都有同樣多的站內連結
RELATED_MAX = 5

# 「常見於」的發言者（以中文頁的寫法開頭比對）→ ClaimReview 的 itemReviewed.author；None 是沒有特定發言者
SPEAKERS = {
    "台聯黨粉專": ("Organization", {"zh": "台灣團結聯盟", "en": "Taiwan Solidarity Union", "ja": "台湾団結連盟"}),
    "台聯黨主席周倪安": ("Person", {"zh": "周倪安", "en": "Chou Ni-an", "ja": "周倪安"}),
    "台聯黨前主席劉一德": ("Person", {"zh": "劉一德", "en": "Liu Yi-te", "ja": "劉一德"}),
    "國民黨立委羅廷瑋": ("Person", {"zh": "羅廷瑋", "en": "Lo Ting-wei", "ja": "羅廷瑋"}),
    "網路傳言": None,
}
# 「常見於」沒有註明年份的日期都是這一年（專區頁「方法與利益揭露」有寫）；其他年份寫成 2027/1/3
SEEN_YEAR = 2026
# 意見不判真偽，不是事實查核，專屬頁不放 ClaimReview
NO_REVIEW = ("opinion",)

CARD_RE = re.compile(
    r'<article class="claim-card" id="([^"]+)" data-topic="([^"]+)" data-verdict="([^"]+)"(?: data-title="([^"]*)")?'
    r' aria-labelledby="[^"]+">(.*?)</article>',
    re.S)


def prefix_dir(loc: str) -> str:
    return I.LOCALES[loc]["prefix"].lstrip("/")


def hub_rel(loc: str) -> str:
    p = prefix_dir(loc)
    return f"{p}/{HUB}" if p else HUB


def page_rel(loc: str, cid: str) -> str:
    p = prefix_dir(loc)
    return f"{p}/{PAGE_DIR}/{cid}.html" if p else f"{PAGE_DIR}/{cid}.html"


def page_dir(loc: str) -> Path:
    p = prefix_dir(loc)
    return ROOT / p / PAGE_DIR if p else ROOT / PAGE_DIR


def img_path(loc: str, cid: str) -> Path:
    return IMG_DIR / f"{cid}.jpg" if loc == L.DEFAULT_LOCALE else IMG_DIR / loc / f"{cid}.jpg"


def is_claim_page(rel: str) -> bool:
    return I.base_page(rel).startswith(PAGE_DIR + "/")


def plain(fragment: str) -> str:
    """畫面上看得到的文字：去掉 .visually-hidden 與「說法／事實」小標，再去掉標籤。"""
    s = re.sub(r'<span class="visually-hidden">.*?</span>', "", fragment, flags=re.S)
    s = re.sub(r'<span class="claim-label"[^>]*>.*?</span>', "", s, flags=re.S)
    s = re.sub(r"<[^>]+>", "", s)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()


def _label(fragment: str) -> str:
    s = re.sub(r'<span class="visually-hidden">.*?</span>', "", fragment, flags=re.S)
    m = re.search(r'<span class="claim-label"[^>]*>(.*?)</span>', s, re.S)
    return html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""


def load(loc: str) -> list[dict]:
    """某語系專區頁的全部說法（依頁面順序）。"""
    src = (ROOT / hub_rel(loc)).read_text(encoding="utf-8")
    topics = dict(re.findall(r'data-filter-topic="([a-z-]+)" data-label="([^"]+)"', src))
    main_tag = re.search(r'<div class="fact-main" data-fact-main([^>]*)>', src)
    crumbs = re.search(r'"@type": "BreadcrumbList".*?\]', src, re.S)
    names = re.findall(r'"name": "([^"]+)"', crumbs.group(0)) if crumbs else []
    hub_name = re.search(r"<h1>(.*?)</h1>", src, re.S).group(1).strip()
    out = []
    for cid, topic, verdict_key, short, inner in CARD_RE.findall(src):
        h3 = re.search(r"<h3 [^>]*>(.*?)</h3>", inner, re.S).group(1)
        verdict = re.search(r'<p class="verdict verdict-[a-z]+">.*?</p>', inner, re.S).group(0)
        answer = re.search(r'<p class="claim-answer">.*?</p>', inner, re.S).group(0)
        body = re.search(r'<div class="claim-body">(.*?)</div>\s*</details>', inner, re.S)
        vp = re.search(r'<span class="visually-hidden">(.*?)</span>', verdict, re.S)
        out.append({
            "id": cid, "topic": topic, "topic_name": html.unescape(topics.get(topic, topic)),
            "verdict_key": verdict_key, "loc": loc, "short": html.unescape(short),
            "h3_html": h3, "verdict_html": verdict, "answer_html": answer,
            "body_html": body.group(1).strip("\n") if body else "",
            "claim_label": _label(h3), "claim": plain(h3),
            "verdict_prefix": html.unescape(vp.group(1)) if vp else "", "verdict": plain(verdict),
            "fact_label": _label(answer), "fact": plain(answer),
            "main_attrs": main_tag.group(1) if main_tag else "",
            "home_name": names[0] if names else "", "hub_name": html.unescape(hub_name),
        })
    return out


def attr(src: str, name: str) -> str:
    m = re.search(rf'\s{name}="([^"]*)"', src)
    return html.unescape(m.group(1)) if m else ""


def image_data(c: dict) -> dict:
    """傳給 FactCheckCard.render() 的資料（字型由範本頁依語系決定）。"""
    loc = c["loc"]
    url = L.base() + I.url_path(page_rel(loc, c["id"]))
    return {
        "lang": I.LOCALES[loc]["html_lang"],
        "site": I.LOCALES[loc]["site_name"],
        "kicker": attr(c["main_attrs"], "data-share-kicker"),
        "claimLabel": c["claim_label"], "claim": c["claim"],
        "verdictKey": c["verdict_key"], "verdict": c["verdict"],
        "factLabel": c["fact_label"], "fact": c["fact"],
        "more": attr(c["main_attrs"], "data-share-more"),
        "shownUrl": re.sub(r"^[a-z]+://", "", url),
    }


def og_hash(c: dict) -> str:
    h = hashlib.sha256(json.dumps(image_data(c), ensure_ascii=False, sort_keys=True).encode())
    for f in (OG_TEMPLATE, RENDERER):
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def og_key(c: dict) -> str:
    return f'{c["loc"]}/{c["id"]}'


def og_url(c: dict) -> str:
    rel = img_path(c["loc"], c["id"]).relative_to(ROOT).as_posix()
    return f"{L.base()}/{rel}?v={og_hash(c)[:8]}"


def load_manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}


def save_manifest(m: dict) -> None:
    MANIFEST.write_text(json.dumps(dict(sorted(m.items())), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def description(c: dict) -> str:
    """50～160 字：判定＋事實；太短時補上專區說明，太長時截斷。"""
    loc = c["loc"]
    sep = " " if loc == "en" else ""
    d = f'{c["verdict_prefix"]}{c["verdict"]}{"." if loc == "en" else "。"}{sep}{c["fact"]}'
    if len(d) < 50:
        d = f'{d}{sep}{TEXT[loc]["desc_more"]}'
    if len(d) < 50:
        d = f'{d}{sep}{TEXT[loc]["desc_topic"].format(topic=c["topic_name"])}'
    if len(d) > 160:
        cut = d[:159]
        if loc == "en" and " " in cut:
            cut = cut[:cut.rfind(" ")]
        d = cut.rstrip(" ,.;:，、。；：") + "…"
    return d


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def seen_in(c: dict) -> tuple[list[str], str]:
    """中文卡片「常見於」的 (發言者清單, 最早日期)。任何一筆沒有確切日期時日期為空字串，不推算。"""
    ul = re.search(r'<ul class="claim-seen">(.*?)</ul>', c["body_html"], re.S)
    speakers, dates, exact = [], [], True
    for li in re.findall(r"<li>(.*?)</li>", ul.group(1) if ul else "", re.S):
        who = plain(li.split("<a ")[0]).rstrip("：")
        key = next((k for k in SPEAKERS if who.startswith(k)), None)
        if key is None:
            raise SystemExit(f"{HUB} #{c['id']}：「常見於」的發言者「{who}」不在 authoring/claims_lib.py 的 SPEAKERS，請先登錄三語名稱")
        if key not in speakers:
            speakers.append(key)
        rest = who[len(key):]
        found = re.findall(r"(?:(\d{4})/)?(\d{1,2})/(\d{1,2})", rest)
        dates += [f"{int(y or SEEN_YEAR):04d}-{int(m):02d}-{int(d):02d}" for y, m, d in found]
        if not found or re.search(r"\d 月", rest):
            exact = False
    return speakers, min(dates) if dates and exact else ""


def claim_review(c: dict, source: dict, url: str) -> dict:
    """ClaimReview 結構化資料。source 是同一條說法的中文卡片（發言者與日期由它讀出）。
    六級判定不是等距的分數，只給文字（alternateName），不給 ratingValue。"""
    loc = c["loc"]
    base = L.base()
    speakers, date = seen_in(source)
    item = {"@type": "Claim"}
    authors = [{"@type": SPEAKERS[k][0], "name": SPEAKERS[k][1][loc]} for k in speakers if SPEAKERS[k]]
    if authors:
        item["author"] = authors if len(authors) > 1 else authors[0]
    if date:
        item["datePublished"] = date
    return {
        "@type": "ClaimReview",
        "url": url,
        "inLanguage": I.LOCALES[loc]["html_lang"],
        "claimReviewed": c["claim"],
        "itemReviewed": item,
        "author": {"@type": "Organization", "@id": f"{base}/#org", "name": I.LOCALES[loc]["site_name"], "url": f"{base}/"},
        "reviewRating": {"@type": "Rating", "alternateName": c["verdict"]},
    }


def related(c: dict, claims: list[dict]) -> list[dict]:
    """同主題的其他說法：從這一條之後依序取，到底後從頭接起。"""
    same = [x for x in claims if x["topic"] == c["topic"]]
    i = next(n for n, x in enumerate(same) if x["id"] == c["id"])
    return (same[i + 1:] + same[:i])[:RELATED_MAX]


def render_page(c: dict, langs: set[str], source: dict, siblings: list[dict]) -> str:
    """一條說法的專屬頁（完整 HTML，含共用區塊）。langs：這個 id 在哪些語系都有（三語應該一致）；
    source：同一條說法的中文卡片；siblings：同主題的其他說法。"""
    loc = c["loc"]
    info = I.LOCALES[loc]
    t = TEXT[loc]
    base = L.base()
    rel = page_rel(loc, c["id"])
    url = base + I.url_path(rel)
    hub_href = I.page_href(loc, HUB)
    # 沒寫 data-title 時先用完整的說法（check.py 會要求補上）
    title = t["title"].format(short=c["short"] or c["claim"], verdict=c["verdict"], site=info["site_name"])
    desc = description(c)
    alt = t["alt"].format(claim=c["claim"], verdict_prefix=c["verdict_prefix"], verdict=c["verdict"])
    img = og_url(c)
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{I.LOCALES[x]["html_lang"]}" href="{base}{I.url_path(page_rel(x, c["id"]))}">'
        for x in I.LOCALE_ORDER if x in langs)
    alternates += f'\n<link rel="alternate" hreflang="x-default" href="{base}{I.url_path(page_rel(L.DEFAULT_LOCALE, c["id"]))}">'
    crumbs = {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": c["home_name"], "item": base + I.page_href(loc, "index.html")},
            {"@type": "ListItem", "position": 2, "name": c["hub_name"], "item": base + hub_href},
            {"@type": "ListItem", "position": 3, "name": c["claim"], "item": url},
        ],
    }
    graph = [crumbs]
    if c["verdict_key"] not in NO_REVIEW:
        graph.append(claim_review(c, source, url))
    ld = {"@context": "https://schema.org", "@graph": graph}
    items = "\n".join(
        "        <li>" + t["related_item"].format(
            link=f'<a class="link-standalone" href="{I.url_path(page_rel(loc, x["id"]))}">{esc(x["claim"])}</a>',
            verdict=esc(x["verdict"])) + "</li>"
        for x in siblings)
    more = f"""
    <section class="claim-related" aria-labelledby="claim-related-t">
      <h2 id="claim-related-t">{t["related"]}</h2>
      <ul>
{items}
      </ul>
    </section>""" if siblings else ""
    eyebrow = '<p class="eyebrow">FACT CHECK</p>' if loc == "en" else '<p class="eyebrow" lang="en">FACT CHECK</p>'
    h1 = c["h3_html"]
    # 卡片在專區頁是 h3、小節是 h4；專屬頁的說法是 h1，小節改成 h2
    body = textwrap.indent(textwrap.dedent(re.sub(r"<(/?)h4>", r"<\1h2>", c["body_html"])).rstrip(), " " * 10)
    lead = t["lead"].format(hub=f'<a href="{hub_href}">{esc(c["hub_name"])}</a>')
    blocks = L.shared_blocks(rel)
    return f"""<!doctype html>
<html lang="{info["html_lang"]}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="Accessible_website" content="本網站通過AA檢測等級無障礙網頁檢測">
<link rel="canonical" href="{url}">
{alternates}
<meta property="og:type" content="article">
<meta property="og:site_name" content="{esc(info["site_name"])}">
<meta property="og:locale" content="{info["og_locale"]}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{img}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{img}">
<meta name="twitter:image:alt" content="{esc(alt)}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#f8f6ec">
<link rel="expect" href="#page-end" blocking="render">
<link rel="icon" href="/favicon.ico" sizes="16x16 32x32 48x48">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml" sizes="any">
<link rel="icon" href="/assets/img/icon-192.png" type="image/png" sizes="192x192">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="manifest" href="{I.manifest_href(loc)}">
<link rel="stylesheet" href="/assets/css/style.css">
<script src="/assets/js/prefs.js"></script>
<script src="/assets/js/fact-check-card.js" defer></script>
<script src="/assets/js/fact-check-share.js" defer></script>
<script type="application/ld+json">
{json.dumps(ld, ensure_ascii=False, indent=2)}
</script>
</head>
<body>
<a class="skip-link" href="#main">{info["skip_link"]}</a>
{blocks["prefs"]}
{blocks["header"]}
<main id="main" tabindex="-1">
  <div class="wrap">
    <div class="page-head">
      {eyebrow}
      <h1 id="{c["id"]}-t">{h1}</h1>
      <p class="lead">{lead}</p>
    </div>
    <div class="fact-main claim-page" data-fact-main{c["main_attrs"]}>
      <article class="claim-card" id="{c["id"]}" data-topic="{c["topic"]}" data-verdict="{c["verdict_key"]}" aria-labelledby="{c["id"]}-t">
        {c["verdict_html"]}
        {c["answer_html"]}
        <div class="claim-body">
{body}
        </div>
      </article>
    </div>{more}
    <nav class="claim-page-nav" aria-label="{t["nav"]}">
      <ul>
        <li><a class="link-standalone" href="{hub_href}?topic={c["topic"]}#{c["id"]}">{esc(t["topic"].format(topic=c["topic_name"]))}</a></li>
        <li><a class="link-standalone" href="{hub_href}#verdicts">{t["legend"]}</a></li>
        <li><a class="link-standalone" href="{hub_href}">{t["back"]}</a></li>
      </ul>
    </nav>
  </div>
</main>
{blocks["footer"]}
<span id="page-end" hidden></span>
</body>
</html>
"""


def all_claims() -> dict[str, list[dict]]:
    return {loc: load(loc) for loc in I.LOCALE_ORDER}


def render_all() -> dict[Path, str]:
    """{檔案路徑: 內容}：三語全部專屬頁。"""
    data = all_claims()
    langs = {}
    for loc, cs in data.items():
        for c in cs:
            langs.setdefault(c["id"], set()).add(loc)
    sources = {c["id"]: c for c in data[L.DEFAULT_LOCALE]}
    out = {}
    for loc, cs in data.items():
        for c in cs:
            out[ROOT / page_rel(loc, c["id"])] = render_page(c, langs[c["id"]], sources.get(c["id"], c), related(c, cs))
    return out
