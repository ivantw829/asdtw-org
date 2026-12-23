#!/usr/bin/env python3
"""Markdown → 文章頁（移植自 me.asdtw.org，改成完全靜態、不依賴 JS）。

做的事（輸出是提交進 repo 的靜態 HTML）：
  1. 產生 articles/<slug>.html（套 authoring/article-template.html；閱讀設定、頁首、頁尾從 index.html 逐字複製）
  2. 新增／更新 data/articles.json 的該筆資料
  3. 處理圖片（給 --images 時）：png／jpg 用 cwebp 轉成 webp 放到 assets/img/articles/<slug>/，
     最寬 1600px、品質自動調整到 ≤300KB；webp 原檔直接複製
  4. 產生分享圖、sitemap、feed.xml、列表與上下篇，最後執行 check.py

用法：
  python3 authoring/md2article.py 原稿.md [--images 圖片資料夾] [--force]

原稿只用來第一次產生頁面；上架後以 HTML 為準，直接改 HTML。目標頁面已存在時會停止，
加 --force 才覆蓋（會失去直接在 HTML 做的修改與定製內容）。

原稿格式（範例見 authoring/article-sample.md）：
  ---
  title: 文章標題
  slug: my-article            # 小寫英文、數字、連字號
  date: 2026-11-20
  category: 行動記事          # 行動記事／社群公告／議題觀點／技術教學（定義在 authoring/articles_lib.py）
  tags: 標籤1, 標籤2          # 1～3 個副標籤。先看 data/articles.json 已有哪些，意思相近就沿用
  summary: 50～160 字摘要，同時用在 description／og:description／列表
  lead: 一句話導言（30～60 字），顯示在標題下
  author: 筆名               # 選填：沒填就是「福爾摩沙自閉大公社」；共同作者用「、」分隔（例如 福爾摩沙自閉大公社、筆名）
  action: pride-2026          # 選填：actions.html 的行動 id，文章頁會顯示「相關行動」連結
  readingTime: 6              # 選填，沒填就以每分鐘 400 字估算
  updated: 2026-12-01         # 選填：發布後修改過才填
  draft: true                 # 選填：草稿。不進列表／sitemap／feed，頁面 noindex；拿掉後加 --force 重跑就是正式發布
  publishAt: 2026-11-20T09:00 # 選填：排程公開（臺灣時間，日期須與 date 相同）。視同草稿上線，時間到由
                              #   GitHub Actions 執行 authoring/publish-scheduled.py 自動公開（約延遲 5～30 分鐘）
  ---

譯文（英／日文版）：同一份格式另寫一份原稿，frontmatter 加 `lang: en` 或 `lang: ja`，slug 與中文原文相同，
  只填 title、slug、lang、tags（譯名）、summary、lead，選填 readingTime、updated；日期、分類、作者、行動沿用原文
  （原文必須先上架）。產生 en/articles/<slug>.html 或 ja/articles/<slug>.html，登錄在原文的 translations 欄位。
  內文的 `## 參考資料` 依語系寫成 `## References`／`## 参考資料`；`[[目錄]]` 等標記照用中文寫法。
  選舉視覺化區塊的政黨、狀態（{{國民黨}}、{{當選}}、清單裡的政黨欄與狀態欄）與 [[縣市圖]] 的縣市欄也照寫中文代號，
  頁面上會換成 i18n.py 的 LOCALES[語系]["viz"] 譯名；標題、姓名、選區等其他欄位寫譯文。
  內文 Markdown。支援：
    ## 大標、### 小標、#### 小小標、段落、- 清單、1. 清單、| 表格 |、> 引言、--- 分隔線、```程式碼區塊```
    ![替代文字](檔名.png "圖說")  # 輸出一律 .webp。現場照片須先模糊人臉，不放社員截圖；說明用的圖放示意圖
                              # 省略 "圖說" 時替代文字兼作圖說；兩者都有時報讀器才不會重複念同一段
    [[提示框：標題]] 下一段文字（到空行為止）
    [[下載：按鈕文字｜/路徑或 https:// 網址｜下載檔名（選填，只對站內路徑有效）]] 下一段說明文字（選填，到空行為止）
                              # 非 HTML 檔（如 .md）放站內會被數位部 Freego 當成網頁檢測而不合格，請放外部（如 HackMD 的 /download）
    [[卡片]] … [[卡片結束]]   # 之間每個 ### 小標＋其下段落與清單成為一張卡片（名錄用）；「身份與特質：」開頭的段落會標成特質列
    [[頭像框合成器]]          # 內嵌本機頭像框圖片合成器（自動在該頁載入 /assets/js/avatar-frame.js）
    [[社員證產生器]]          # 內嵌本機社員證產生器（自動在該頁載入 /assets/js/member-card.js）
    [[金句：一句話]]
    [[表格：標題]]            # 寫在表格的上一行，指定表格標題（<caption>）；沒寫時用最近的標題，同篇不得重複。
                              # 第一欄每格都有內容且不重複時自動當列標題；要改寫成 [[表格：標題｜列標題：無]] 或 ｜列標題：3
    [[目錄]]                  # 在第一個大標前產生目錄
    `code`、**粗體**、*斜體*、[文字](網址)、裸網址（外部連結自動加另開新視窗的圖示與螢幕閱讀器文字）
                              # *斜體* 用在外文書名、期刊名、判決名（中文稿的書名、片名仍用《》），輸出 <i>；中文、日文稿裡只有英文字母的片段自動標 lang="en"，
                              # 法文、德文等其他外語產生後在 HTML 改成正確的 lang。圖說、表格標題與 frontmatter 不轉粗體與斜體
                              # 要顯示星號本身時用全形「＊」或放進 `code`，成對的 * 會被當成斜體
    最後可放 `## 參考資料` + 清單，會變成文末參考資料區塊：「1. 」開頭是編號清單，「- 」開頭是項目符號清單；
      項目多時用 `### 分組名稱` 分組（輸出 <h3>），每組下面接自己的清單；清單之後的一般文字（例如「本文由…協助撰寫。」）會接在清單下方

  選舉／政黨視覺化（政黨色票在 style.css 的 --party-*；政黨名稱見下方 PARTIES）：
    {{國民黨}}                # 行內：政黨色點（aria-hidden，旁邊一定要有政黨的文字）
    {{當選}}、{{未定}}、{{未當選}}  # 行內：狀態標籤（有文字）
    [[數字卡]]                # 下接「- 數字｜說明」清單 → 重點數字卡
    [[席次：標題]]            # 下接「- 政黨｜席數」（未定寫「未定」）→ 每席一格的席次圖＋圖例
    [[縣市圖：標題]]          # 下接「- 縣市全名｜政黨｜當選人」（未定只寫「- 縣市｜未定」）→ 臺灣縣市格狀圖
    [[對決：縣市｜開票進度]]  # 下接「- 政黨｜姓名｜票數｜得票率」兩行以上 → 票數對照卡，自動算第一、二名票差
    [[候選人]]                # 下接「- 政黨｜姓名｜選區｜得票｜名次｜狀態｜補充（選填）」→ 候選人卡片
    [[比例：標題｜甲｜乙]]    # 下接「- 名稱｜甲的票數｜乙的票數」→ 每列一條甲乙比例長條（如公投同意／不同意），附百分比文字
    以上區塊的清單到空行為止；色塊只是輔助，資訊一定也以文字呈現（WCAG 1.4.1）。
"""
import difflib
import html
import itertools
import json
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import articles_lib as L  # noqa: E402
import i18n as I  # noqa: E402

ROOT = L.ROOT
TEMPLATE = ROOT / "authoring" / "article-template.html"
MAX_IMG_KB = 300
MAX_W = 1600
IMG_EXT = (".png", ".jpg", ".jpeg")
LOC = "zh"  # 目前產生的語系；main() 依 frontmatter 的 lang 設定
NEW_WINDOW = I.fmt_external_suffix("zh")  # 純文字（plain() 拿掉提示用）
NEW_WINDOW_HTML = I.fmt_external_html("zh")  # 連結裡的提示：畫面上是圖示，文字給螢幕閱讀器

# 政黨 → CSS 代碼（色票 --party-<代碼>）。fill=True 的政黨可用在席次圖與縣市圖的色塊（要在 style.css 有 .fill-<代碼>）
PARTIES = {
    "國民黨": ("kmt", True), "民進黨": ("dpp", True), "無黨籍": ("ind", True),
    "時代力量": ("npp", False), "台灣基進": ("tsp", False), "台灣綠黨": ("gpt", False),
    "小歐盟": ("obs", False), "台灣前進": ("tf", False),
}
STATUSES = {"當選": "win", "未定": "pending", "未當選": "lose"}
# 縣市圖：縣市全名 → (格狀圖代碼, 顯示簡稱)；位置在 style.css 的 .tile-<代碼>
COUNTIES = {
    "臺北市": ("tpe", "臺北"), "新北市": ("ntpc", "新北"), "基隆市": ("kl", "基隆"), "桃園市": ("ty", "桃園"),
    "新竹市": ("hcc", "竹市"), "新竹縣": ("hcy", "竹縣"), "苗栗縣": ("ml", "苗栗"), "臺中市": ("tc", "臺中"),
    "彰化縣": ("ch", "彰化"), "南投縣": ("nt", "南投"), "雲林縣": ("yl", "雲林"), "嘉義市": ("cyc", "嘉市"),
    "嘉義縣": ("cyy", "嘉縣"), "臺南市": ("tn", "臺南"), "高雄市": ("ks", "高雄"), "屏東縣": ("pt", "屏東"),
    "宜蘭縣": ("il", "宜蘭"), "花蓮縣": ("hl", "花蓮"), "臺東縣": ("tt", "臺東"), "澎湖縣": ("ph", "澎湖"),
    "金門縣": ("km", "金門"), "連江縣": ("lj", "連江"),
}


def party(name: str, fill: bool = False) -> str:
    """政黨代碼；fill=True 時只接受可當底色的政黨（或「未定」）"""
    name = name.strip()
    if fill and name == "未定":
        return "none"
    if name not in PARTIES:
        die(f"不認得的政黨「{name}」，請在 md2article.py 的 PARTIES 與 style.css 的 --party-* 登錄")
    code, can_fill = PARTIES[name]
    if fill and not can_fill:
        die(f"「{name}」沒有色塊底色（PARTIES 的 fill=False），席次圖與縣市圖只能用 {[k for k, v in PARTIES.items() if v[1]]} 與「未定」")
    return code


def dot(name: str) -> str:
    return f'<span class="party-dot party-{party(name)}" aria-hidden="true"></span>'


def chip(status: str) -> str:
    status = status.strip()
    if status not in STATUSES:
        die(f"不認得的狀態「{status}」，只能用 {list(STATUSES)}")
    label = I.LOCALES[LOC]["viz"]["statuses"].get(status, status)
    return f'<span class="status status-{STATUSES[status]}">{label}</span>'


def V(key: str) -> str:
    """選舉視覺化區塊的介面文字（authoring/i18n.py 的 LOCALES[語系]["viz"]）。"""
    return I.LOCALES[LOC]["viz"][key]


def pname(name: str) -> str:
    """政黨顯示名稱（譯文用譯名；原稿一律寫中文政黨名）"""
    return I.LOCALES[LOC]["viz"]["parties"].get(name.strip(), name.strip())


def fields(line: str, n_min: int, n_max: int, what: str) -> list:
    f = [x.strip() for x in re.sub(r"^- ", "", line.strip()).split("｜")]
    if not n_min <= len(f) <= n_max:
        die(f"{what} 的清單項目要有 {n_min}～{n_max} 欄（用全形「｜」分隔）：{line.strip()}")
    return f


def num(t: str) -> int:
    return int(re.sub(r"[^\d]", "", t))


def viz_block(kind: str, arg: str, items: list) -> str:
    """[[數字卡]]、[[席次：…]]、[[縣市圖：…]]、[[對決：…]]、[[候選人]] 的 HTML"""
    if not items:
        die(f"[[{kind}]] 後面要接「- …」清單")
    if kind == "數字卡":
        rows = [fields(x, 2, 2, kind) for x in items]
        return ('<ul class="stat-cards">\n' + "\n".join(
            f'  <li><span class="stat-num">{inline(a)}</span> <span class="stat-label">{inline(b)}</span></li>'
            for a, b in rows) + "\n</ul>")
    if kind in ("席次", "縣市圖"):
        if kind == "席次":
            rows = [fields(x, 2, 2, kind) for x in items]
            counts = [(p, num(c)) for p, c in rows]
        else:
            rows = [fields(x, 2, 3, kind) for x in items]
            counts = []
            for r in rows:
                if r[1] not in [p for p, _ in counts]:
                    counts.append((r[1], 0))
                counts = [(p, c + (p == r[1])) for p, c in counts]
            rank = list(PARTIES) + ["未定"]
            counts.sort(key=lambda pc: rank.index(pc[0]) if pc[0] in rank else 99)
        legend = ('  <ul class="seat-legend">\n' + "\n".join(
            f'    <li><span class="seat-key fill-{party(p, True)}" aria-hidden="true"></span>{V("seats_one" if c == 1 else "seats").format(p=html.escape(pname(p)), c=c)}</li>'
            for p, c in counts) + "\n  </ul>")
        if kind == "席次":
            cells = "".join(f'<span class="fill-{party(p, True)}"></span>' for p, c in counts for _ in range(c))
            graphic = f'  <div class="seat-waffle" aria-hidden="true">{cells}</div>'
        else:
            lis = []
            for r in rows:
                if r[0] not in COUNTIES:
                    die(f"[[縣市圖]] 不認得的縣市「{r[0]}」，請寫全名（如「臺北市」）")
                code, short = COUNTIES[r[0]]
                full, short = I.LOCALES[LOC]["viz"]["counties"].get(r[0], (r[0], short))
                who = V("who").format(p=pname(r[1]), n=r[2]) if len(r) > 2 else pname(r[1])
                lis.append(f'    <li class="tile tile-{code} fill-{party(r[1], True)}"><span aria-hidden="true">{short}</span>'
                           f'<span class="visually-hidden">{html.escape(V("tile").format(county=full, who=who))}</span></li>')
            graphic = '  <ul class="tilemap">\n' + "\n".join(lis) + "\n  </ul>"
        cls = "seats" if kind == "席次" else "seats seats-map"
        return f'<figure class="{cls}">\n  <figcaption>{inline(arg)}</figcaption>\n{graphic}\n{legend}\n</figure>'
    if kind == "對決":
        place, _, progress = arg.partition("｜")
        rows = [fields(x, 4, 4, kind) for x in items]
        if len(rows) < 2:
            die("[[對決]] 至少要兩位候選人")
        votes = sorted((num(r[2]) for r in rows), reverse=True)
        lis = "\n".join(
            f'    <li class="edge-{party(p)}"><span class="duel-name">{dot(p)}{inline(n)}<span class="duel-party">{html.escape(pname(p))}</span></span>'
            f'<span class="duel-votes">{V("votes").format(v=inline(v))}</span><span class="duel-pct">{inline(pct)}</span></li>'
            for p, n, v, pct in rows)
        return (f'<div class="duel">\n  <p class="duel-head"><strong>{inline(place)}</strong>'
                + (f' <span>{V("progress").format(p=inline(progress))}</span>' if progress else "")
                + f'</p>\n  <ul>\n{lis}\n  </ul>\n  <p class="duel-gap">{V("gap").format(n=f"{votes[0] - votes[1]:,}")}</p>\n</div>')
    if kind == "比例":
        title, a_lab, b_lab = (arg.split("｜") + ["", ""])[:3]
        if not (a_lab and b_lab):
            die("[[比例]] 要寫成 [[比例：標題｜甲｜乙]]")
        lis = []
        for x in items:
            name, a, b = fields(x, 3, 3, kind)
            a_n, b_n = num(a), num(b)
            pa = a_n / (a_n + b_n) * 100
            w = round(pa * 10)
            lis.append(f'    <li><span class="ratio-name">{inline(name)}</span>'
                       f'<svg class="ratio-bar" viewBox="0 0 1000 10" preserveAspectRatio="none" aria-hidden="true" focusable="false">'
                       f'<rect class="ratio-a" width="{w}" height="10"/><rect class="ratio-b" x="{w}" width="{1000 - w}" height="10"/>'
                       f'<line class="ratio-mid" x1="500" y1="0" x2="500" y2="10"/></svg>'
                       f'<span class="ratio-text">{html.escape(a_lab)} {pa:.1f}%{V("sep")}{html.escape(b_lab)} {100 - pa:.1f}%</span></li>')
        legend = (f'  <ul class="seat-legend">\n    <li><span class="seat-key ratio-key-a" aria-hidden="true"></span>{html.escape(a_lab)}</li>\n'
                  f'    <li><span class="seat-key ratio-key-b" aria-hidden="true"></span>{html.escape(b_lab)}</li>\n  </ul>')
        return (f'<figure class="seats">\n  <figcaption>{inline(title)}</figcaption>\n{legend}\n'
                f'  <ul class="ratio-list">\n' + "\n".join(lis) + "\n  </ul>\n</figure>")
    if kind == "候選人":
        out = []
        for x in items:
            f = fields(x, 6, 7, kind)
            p, n, dist, v, rank, st = f[:6]
            extra = f'\n    <p class="cand-note">{inline(f[6])}</p>' if len(f) > 6 else ""
            out.append(f'  <li class="cand edge-{party(p)}">\n    <p class="cand-name">{dot(p)}<strong>{inline(n)}</strong> {chip(st)}</p>\n'
                       f'    <p class="cand-meta">{html.escape(pname(p))}{V("sep")}{inline(dist)}</p>\n'
                       f'    <p class="cand-votes">{inline(v)}<span>{inline(rank)}</span></p>{extra}\n  </li>')
        return '<ul class="cand-cards">\n' + "\n".join(out) + "\n</ul>"
    die(f"不認得的區塊 [[{kind}]]")




def S(key: str) -> str:
    """文章頁的介面文字（authoring/i18n.py 的 LOCALES[語系]["article"]）。"""
    return I.LOCALES[LOC]["article"][key]


def avatar_frame_block(slug: str) -> str:
    """[[頭像框合成器]]：無 JS 提示框＋預設 hidden 的本機 Canvas 合成器（介面文字取自 i18n.py）。"""
    af = I.LOCALES[LOC]["avatar_frame"]
    e = L.esc
    href = L.article_href(slug, LOC)
    init_label = af["canvas_sample"].format(style=af["style_ring"], crop=af["crop_outer"])
    swatches = [
        ("transparent", af["bg_transparent"], "true"),
        ("paper", af["bg_paper"], "false"),
        ("charcoal", af["bg_charcoal"], "false"),
        ("white", af["bg_white"], "false"),
        ("black", af["bg_black"], "false"),
    ]
    bg_btns = "\n".join(
        f'        <button type="button" data-frame-bg="{k}" data-label="{e(lbl)}" aria-pressed="{pr}">'
        f'<span class="avatar-swatch swatch-{k}" aria-hidden="true"></span>{e(lbl)}</button>'
        for k, lbl, pr in swatches
    )
    color_keys = ["rainbow", "sky", "cream", "charcoal", "coral", "ivory", "pink", "mint", "lavender"]
    color_btns = "\n".join(
        f'        <button type="button" data-frame-color="{k}" data-label="{e(af["color_" + k])}" '
        f'aria-pressed="{"true" if k == "rainbow" else "false"}">'
        f'<span class="avatar-swatch swatch-frame-{k}" aria-hidden="true"></span>{e(af["color_" + k])}</button>'
        for k in color_keys
    )
    return (
        f'<div class="note" data-avatar-frame-fallback>\n'
        f'  <p class="note-title">{e(af["fallback_title"])}</p>\n'
        f'  <p>{af["fallback_body"].format(href=e(href))}</p>\n'
        f'</div>\n\n'
        f'<section class="avatar-maker" aria-label="{e(af["title"])}" data-avatar-frame hidden\n'
        f'  data-msg-no-file="{e(af["no_file"])}"\n'
        f'  data-msg-file-chosen="{e(af["file_chosen"])}"\n'
        f'  data-msg-file-error="{e(af["file_error"])}"\n'
        f'  data-msg-canvas-sample="{e(af["canvas_sample"])}"\n'
        f'  data-msg-canvas-ready="{e(af["canvas_ready"])}"\n'
        f'  data-msg-status-updated="{e(af["status_updated"])}"\n'
        f'  data-msg-status-reset="{e(af["status_reset"])}"\n'
        f'  data-msg-status-downloaded="{e(af["status_downloaded"])}">\n'
        f'  <p class="avatar-maker-hint muted">{e(af["privacy_hint"])}</p>\n'
        f'  <div class="avatar-stage-wrap" data-avatar-dropzone>\n'
        f'    <div class="avatar-stage">\n'
        f'      <canvas class="avatar-canvas" width="1024" height="1024" role="img" '
        f'aria-label="{e(init_label)}" data-avatar-canvas></canvas>\n'
        f'    </div>\n'
        f'    <div class="avatar-upload-row">\n'
        f'      <input class="avatar-file-input visually-hidden" type="file" id="avatar-file" accept="image/*" aria-describedby="avatar-filename" data-avatar-input>\n'
        f'      <label class="btn btn-primary avatar-upload-btn" for="avatar-file">{e(af["upload_btn"])}</label>\n'
        f'      <p class="avatar-filename muted" id="avatar-filename" data-avatar-filename>{e(af["no_file"])}</p>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'  <div class="avatar-controls">\n'
        f'    <fieldset class="prefs-group avatar-group">\n'
        f'      <legend>{e(af["style_legend"])}</legend>\n'
        f'      <div class="prefs-buttons">\n'
        f'        <button type="button" data-frame-style="ring" data-label="{e(af["style_ring"])}" aria-pressed="true">{e(af["style_ring"])}</button>\n'
        f'        <button type="button" data-frame-style="band" data-label="{e(af["style_band"])}" aria-pressed="false">{e(af["style_band"])}</button>\n'
        f'        <button type="button" data-frame-style="strip" data-label="{e(af["style_strip"])}" aria-pressed="false">{e(af["style_strip"])}</button>\n'
        f'      </div>\n'
        f'    </fieldset>\n'
        f'    <fieldset class="prefs-group avatar-group">\n'
        f'      <legend>{e(af["color_legend"])}</legend>\n'
        f'      <div class="prefs-buttons">\n'
        f'{color_btns}\n'
        f'      </div>\n'
        f'    </fieldset>\n'
        f'    <fieldset class="prefs-group avatar-group">\n'
        f'      <legend>{e(af["crop_legend"])}</legend>\n'
        f'      <div class="prefs-buttons">\n'
        f'        <button type="button" data-frame-crop="outer" data-label="{e(af["crop_outer"])}" aria-pressed="true">{e(af["crop_outer"])}</button>\n'
        f'        <button type="button" data-frame-crop="inner" data-label="{e(af["crop_inner"])}" aria-pressed="false">{e(af["crop_inner"])}</button>\n'
        f'        <button type="button" data-frame-crop="none" data-label="{e(af["crop_none"])}" aria-pressed="false">{e(af["crop_none"])}</button>\n'
        f'      </div>\n'
        f'    </fieldset>\n'
        f'    <fieldset class="prefs-group avatar-group">\n'
        f'      <legend>{e(af["bg_legend"])}</legend>\n'
        f'      <div class="prefs-buttons">\n'
        f'{bg_btns}\n'
        f'      </div>\n'
        f'    </fieldset>\n'
        f'    <div class="avatar-sliders">\n'
        f'      <div class="avatar-slider-row">\n'
        f'        <div class="avatar-slider-head">\n'
        f'          <label for="avatar-zoom">{e(af["zoom_label"])}</label>\n'
        f'          <output for="avatar-zoom" aria-live="off" data-avatar-zoom-out>100%</output>\n'
        f'        </div>\n'
        f'        <input class="avatar-range" type="range" id="avatar-zoom" min="50" max="300" step="1" value="100" aria-valuetext="100%" data-avatar-zoom>\n'
        f'      </div>\n'
        f'      <div class="avatar-slider-row">\n'
        f'        <div class="avatar-slider-head">\n'
        f'          <label for="avatar-pan-x">{e(af["pan_x_label"])}</label>\n'
        f'          <output for="avatar-pan-x" aria-live="off" data-avatar-x-out>0%</output>\n'
        f'        </div>\n'
        f'        <input class="avatar-range" type="range" id="avatar-pan-x" min="-100" max="100" step="1" value="0" aria-valuetext="0%" data-avatar-x>\n'
        f'      </div>\n'
        f'      <div class="avatar-slider-row">\n'
        f'        <div class="avatar-slider-head">\n'
        f'          <label for="avatar-pan-y">{e(af["pan_y_label"])}</label>\n'
        f'          <output for="avatar-pan-y" aria-live="off" data-avatar-y-out>0%</output>\n'
        f'        </div>\n'
        f'        <input class="avatar-range" type="range" id="avatar-pan-y" min="-100" max="100" step="1" value="0" aria-valuetext="0%" data-avatar-y>\n'
        f'      </div>\n'
        f'      <div class="avatar-reset-row">\n'
        f'        <button type="button" data-avatar-reset>{e(af["reset_btn"])}</button>\n'
        f'      </div>\n'
        f'    </div>\n'
        f'    <fieldset class="prefs-group avatar-group">\n'
        f'      <legend>{e(af["size_legend"])}</legend>\n'
        f'      <div class="prefs-buttons">\n'
        f'        <button type="button" data-frame-size="1024" data-label="{e(af["size_1024"])}" aria-pressed="true">{e(af["size_1024"])}</button>\n'
        f'        <button type="button" data-frame-size="512" data-label="{e(af["size_512"])}" aria-pressed="false">{e(af["size_512"])}</button>\n'
        f'      </div>\n'
        f'    </fieldset>\n'
        f'  </div>\n'
        f'  <div class="avatar-actions">\n'
        f'    <button type="button" class="btn btn-primary avatar-download-btn" data-avatar-download disabled>{e(af["download_btn"])}</button>\n'
        f'    <p class="avatar-download-hint muted" data-avatar-download-hint>{e(af["download_need_img"])}</p>\n'
        f'  </div>\n'
        f'  <p class="visually-hidden" role="status" aria-live="polite" data-avatar-status></p>\n'
        f'</section>'
    )


def member_card_block(slug: str) -> str:
    """[[社員證產生器]]：無 JS 提示框＋預設 hidden 的本機 Canvas 產生器（介面文字取自 i18n.py 的 member_card）。
    外框、滑桿與下載按鈕沿用頭像框合成器的 .avatar-* 樣式。"""
    mc = I.LOCALES[LOC]["member_card"]
    colors = I.LOCALES[LOC]["avatar_frame"]
    e = L.esc
    canvas_label = mc["canvas"].format(theme=colors["color_coral"], name=mc["empty"], no=mc["empty"], date=mc["empty"], photo=mc["photo_logo"])
    msgs = "\n".join(f'  data-msg-{k.replace("_", "-")}="{e(mc[k])}"' for k in (
        "sample_name", "empty", "canvas", "photo_own", "photo_logo", "no_file", "file_chosen", "file_error",
        "photo_reset", "theme_updated", "downloaded"))
    themes = "\n".join(
        f'        <button type="button" data-card-theme="{k}" data-label="{e(colors["color_" + k])}" '
        f'aria-pressed="{"true" if k == "coral" else "false"}">'
        f'<span class="avatar-swatch swatch-frame-{k}" aria-hidden="true"></span>{e(colors["color_" + k])}</button>'
        for k in ("coral", "rainbow", "charcoal", "ivory", "sky", "cream", "pink", "mint", "lavender"))
    sliders = "\n".join(
        f'        <div class="avatar-slider-row">\n'
        f'          <div class="avatar-slider-head">\n'
        f'            <label for="card-{k}">{e(mc[label])}</label>\n'
        f'            <output for="card-{k}" aria-live="off" data-card-{k}-out>{val}%</output>\n'
        f'          </div>\n'
        f'          <input class="avatar-range" type="range" id="card-{k}" min="{lo}" max="{hi}" step="1" value="{val}" aria-valuetext="{val}%" data-card-{k}>\n'
        f'        </div>'
        for k, label, lo, hi, val in (("zoom", "zoom_label", 50, 300, 100), ("x", "pan_x_label", -100, 100, 0), ("y", "pan_y_label", -100, 100, 0)))
    return (
        f'<div class="note" data-member-card-fallback>\n'
        f'  <p class="note-title">{e(mc["fallback_title"])}</p>\n'
        f'  <p>{mc["fallback_body"].format(href=e(L.article_href(slug, LOC)))}</p>\n'
        f'</div>\n\n'
        f'<section class="avatar-maker" aria-label="{e(mc["title"])}" data-member-card hidden\n'
        f'{msgs}>\n'
        f'  <p class="avatar-maker-hint muted">{e(mc["privacy_hint"])}</p>\n'
        f'  <div class="avatar-stage-wrap" data-card-dropzone>\n'
        f'    <div class="card-stage">\n'
        f'      <canvas class="card-canvas" width="1712" height="1080" role="img" aria-label="{e(canvas_label)}" data-card-canvas></canvas>\n'
        f'    </div>\n'
        f'    <div class="avatar-upload-row">\n'
        f'      <input class="avatar-file-input visually-hidden" type="file" id="card-photo" accept="image/*" aria-describedby="card-photo-note" data-card-photo>\n'
        f'      <label class="btn btn-primary avatar-upload-btn" for="card-photo">{e(mc["photo_btn"])}</label>\n'
        f'      <p class="avatar-filename muted" id="card-photo-note" data-card-photo-note>{e(mc["no_file"])}</p>\n'
        f'    </div>\n'
        f'  </div>\n'
        f'  <div class="avatar-controls">\n'
        f'    <fieldset class="prefs-group avatar-group" data-card-photo-panel hidden>\n'
        f'      <legend>{e(mc["photo_legend"])}</legend>\n'
        f'      <p class="card-note muted">{e(mc["photo_hint"])}</p>\n'
        f'      <div class="avatar-sliders">\n'
        f'{sliders}\n'
        f'        <div class="prefs-buttons">\n'
        f'          <button type="button" data-card-photo-reset>{e(mc["reset_btn"])}</button>\n'
        f'          <button type="button" data-card-photo-remove>{e(mc["remove_btn"])}</button>\n'
        f'        </div>\n'
        f'      </div>\n'
        f'    </fieldset>\n'
        f'    <div class="card-fields">\n'
        f'      <div class="card-field card-field-name">\n'
        f'        <label for="card-name">{e(mc["name_label"])}</label>\n'
        f'        <input type="text" id="card-name" autocomplete="nickname" spellcheck="false" data-card-name>\n'
        f'      </div>\n'
        f'      <div class="card-field">\n'
        f'        <label for="card-no">{e(mc["no_label"])}</label>\n'
        f'        <input type="text" id="card-no" autocomplete="off" spellcheck="false" aria-describedby="card-fixed-note" data-card-no>\n'
        f'      </div>\n'
        f'      <div class="card-field">\n'
        f'        <label for="card-date">{e(mc["date_label"])}</label>\n'
        f'        <input type="date" id="card-date" autocomplete="off" aria-describedby="card-fixed-note" data-card-date>\n'
        f'      </div>\n'
        f'      <p class="card-note muted" id="card-fixed-note">{e(mc["fixed_note"])}</p>\n'
        f'    </div>\n'
        f'    <fieldset class="prefs-group avatar-group">\n'
        f'      <legend>{e(mc["theme_legend"])}</legend>\n'
        f'      <div class="prefs-buttons">\n'
        f'{themes}\n'
        f'      </div>\n'
        f'    </fieldset>\n'
        f'  </div>\n'
        f'  <div class="avatar-actions">\n'
        f'    <button type="button" class="btn btn-primary avatar-download-btn" data-card-download disabled>{e(mc["download_btn"])}</button>\n'
        f'    <p class="avatar-download-hint muted" data-card-download-hint>{e(mc["download_need_name"])}</p>\n'
        f'  </div>\n'
        f'  <p class="visually-hidden" role="status" aria-live="polite" data-card-status></p>\n'
        f'</section>'
    )


def die(msg: str) -> None:
    sys.exit(f"✗ {msg}")


# ---------------------------------------------------------------- 圖片
def webp_size(path: Path):
    d = path.read_bytes()[:40]
    if d[:4] != b"RIFF" or d[8:12] != b"WEBP":
        return None
    kind = d[12:16]
    if kind == b"VP8 ":
        w, h = struct.unpack("<HH", d[26:30])
        return w & 0x3FFF, h & 0x3FFF
    if kind == b"VP8L":
        b = struct.unpack("<I", d[21:25])[0]
        return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
    if kind == b"VP8X":
        return int.from_bytes(d[24:27], "little") + 1, int.from_bytes(d[27:30], "little") + 1
    return None


def to_webp(src: Path, dst: Path) -> None:
    cwebp = shutil.which("cwebp") or next((p for p in ("/opt/homebrew/bin/cwebp", "/usr/local/bin/cwebp") if Path(p).exists()), None)
    if not cwebp:
        die("找不到 cwebp，請先安裝：brew install webp（或先把圖片轉成 webp 再放進 --images 資料夾）")
    out = subprocess.run(["sips", "-g", "pixelWidth", str(src)], capture_output=True, text=True).stdout
    m = re.search(r"pixelWidth: (\d+)", out)
    args = ["-resize", str(MAX_W), "0"] if m and int(m.group(1)) > MAX_W else []
    dst.parent.mkdir(parents=True, exist_ok=True)
    for q in (88, 80, 72, 64, 56, 48, 40):
        subprocess.run([cwebp, "-quiet", "-q", str(q), *args, str(src), "-o", str(dst)], check=True)
        if dst.stat().st_size <= MAX_IMG_KB * 1024:
            return
    print(f"! {dst.name}：壓到最低品質仍有 {dst.stat().st_size // 1024}KB（建議 ≤{MAX_IMG_KB}KB），請換較小的原圖")


def normalize_refs(body: str) -> str:
    """![](x.png) → ![](x.webp)"""
    def fix(m):
        name = m.group(2)
        if re.match(r"https?://", name):
            die(f"不得引用外部圖片（本站不載入外部資源）：{name}")
        stem, ext = (name.rsplit(".", 1) + [""])[:2]
        if ext.lower() in ("png", "jpg", "jpeg", "webp"):
            name = f"{stem}.webp"
        return f"![{m.group(1)}]({name}{m.group(3)})"
    return re.sub(r'!\[(.*?)\]\(([^)\s]*)((?:\s+"[^"]*")?)\)', fix, body)


def prepare_images(body: str, slug: str, images_dir):
    """依原稿引用的圖片處理檔案，回傳 {檔名: (寬, 高)}。"""
    refs = sorted(set(re.findall(r'!\[.*?\]\(([^)/\s]+\.webp)(?:\s+"[^"]*")?\)', body)))
    if refs:
        print("! 提醒：現場照片請先模糊人臉，不放社員截圖；說明用的圖請重畫成示意圖，並在圖說標明「示意圖」。")
    out_dir = ROOT / "assets" / "img" / "articles" / slug
    dims = {}
    for f in refs:
        dst = out_dir / f
        stem = f[:-5]
        if images_dir:
            cands = [images_dir / f, *[images_dir / (stem + e) for e in IMG_EXT],
                     *[images_dir / (stem + e.upper()) for e in IMG_EXT]]
            src = next((c for c in cands if c.exists()), None)
            if src is None:
                print(f"! 在 {images_dir} 找不到 {stem}.(webp|png|jpg)")
            elif src.suffix.lower() == ".webp":
                out_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dst)
            else:
                to_webp(src, dst)
                print(f"  ✓ {src.name} → {dst.relative_to(ROOT)}（{dst.stat().st_size // 1024}KB）")
        if not dst.exists():
            die(f"缺少圖片 {dst.relative_to(ROOT)}（請用 --images 指定圖片資料夾）")
        size = webp_size(dst)
        if not size:
            die(f"{dst.relative_to(ROOT)} 不是有效的 webp")
        dims[f] = size
        if dst.stat().st_size > MAX_IMG_KB * 1024:
            print(f"! {f}：{dst.stat().st_size // 1024}KB 超過建議的 {MAX_IMG_KB}KB")
    return dims


def tag_warnings(tags, others):
    known = sorted({t for a in others for t in a.get("tags", [])})
    new = [t for t in tags if t not in known]
    if new and known:
        print(f"! 新標籤 {new}；既有標籤：{'、'.join(known)}。意思相近請改用既有的。")
    for t in new:
        near = difflib.get_close_matches(t, known, n=1, cutoff=0.6)
        if near:
            print(f"! 標籤「{t}」是新的，但跟既有標籤「{near[0]}」很像，要統一用詞嗎？")


# ---------------------------------------------------------------- Markdown
def parse_frontmatter(text: str):
    m = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", text, re.S)
    if not m:
        die("原稿開頭必須有 --- frontmatter ---")
    fm = {}
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        k, _, v = line.partition(":")
        v = re.sub(r"\s+#.*$", "", v).strip()  # 允許行尾註解
        fm[k.strip()] = v
    return fm, m.group(2)


def inline(t: str) -> str:
    t = re.sub(r"<(https?://[^>\s]+)>", r"\1", t)
    t = html.escape(t, quote=False)
    stash = []

    def keep(s: str) -> str:
        stash.append(s)
        return f"\x00{len(stash) - 1}\x00"

    def restore(s: str) -> str:
        while "\x00" in s:
            s = re.sub(r"\x00(\d+)\x00", lambda m: stash[int(m.group(1))], s)
        return s

    def italic(s: str) -> str:
        """中文、日文頁裡只有英文字母的片段標 lang="en"（WCAG 3.1.2）；與頁面同語言的不標（Freego HM2310200C）。"""
        letters = "".join(re.findall(r"[^\W\d_]", html.unescape(re.sub(r"<[^>]+>", "", restore(s)))))
        lang = ' lang="en"' if LOC != "en" and letters and letters.isascii() else ""
        return keep(f"<i{lang}>{s}</i>")

    def emphasis(s: str) -> str:
        """粗體與斜體。轉好的先收進 stash，互相包含時標籤才不會交錯；斜體轉兩次，第二次處理裡面有粗體的。"""
        s = L.ITALIC_RE.sub(lambda m: italic(m.group(1)), s)
        s = re.sub(r"\*\*(?!\*)(.+?)\*\*", lambda m: keep(f"<strong>{m.group(1)}</strong>"), s)
        return L.ITALIC_RE.sub(lambda m: italic(m.group(1)), s)

    t = re.sub(r"`([^`]+)`", lambda m: keep(f"<code>{m.group(1)}</code>"), t)
    t = re.sub(r"\{\{(.+?)\}\}", lambda m: keep(chip(m.group(1)) if m.group(1).strip() in STATUSES else dot(m.group(1))), t)

    def link(m):
        star, text, href, hint = m.groups()
        if href.startswith("http://"):
            die(f"外部連結請用 https：{href}")
        if re.match(r"(?:https?://|www\.)", text):
            die(f"連結文字不能直接用網址（數位部檢測 GN1240401E），請寫成 [描述連結目的的文字](網址)：{text}")
        text = italic(emphasis(text)) if star else emphasis(text)
        # [文字](網址 "補充")：補充只給螢幕閱讀器（visually-hidden），讓文字相同的連結也能分辨目的（WCAG 2.4.9）
        if hint:
            text += f'<span class="visually-hidden">{": " if LOC == "en" else "："}{emphasis(hint)}</span>'
        if href.startswith("https://") and f"//{L.domain()}" not in href:
            return keep(f'<a href="{href.replace(chr(34), "&quot;")}" target="_blank" rel="noopener">{text}{NEW_WINDOW_HTML}</a>')
        return keep(f'<a href="{href.replace(chr(34), "&quot;")}">{text}</a>')

    # *[書名](網址)*：星號由 link() 處理，斜體與 lang 只包住書名，不包住連結結尾的「（另開新視窗）」
    t = re.sub(r'((?<![A-Za-z0-9*])\*)?\[([^\]]+)\]\(([^)\s]+)(?:\s+"([^"]+)")?\)(?(1)\*(?!\*))', link, t)
    m = re.search(r"https?://[^\s<）」，。、；：]+", t)
    if m:
        die(f"原稿不能直接放網址當連結（數位部檢測 GN1240401E），請寫成 [描述連結目的的文字](網址)：{m.group(0)}")
    return restore(emphasis(t))


def plain(t: str) -> str:
    """標題的純文字（給 aria-label 用）"""
    return html.unescape(re.sub(r"<[^>]+>", "", inline(t))).replace(NEW_WINDOW, "").strip()


def profile_cards(blocks: list) -> str:
    """[[卡片]]…[[卡片結束]]：以 <h3> 為界把區塊分成卡片，輸出 <ul class="profile-cards">。"""
    cards = []
    for b in blocks:
        if b.startswith("<h3>"):
            cards.append([b])
        elif not cards:
            die("[[卡片]] 之後必須先有 ### 小標")
        else:
            if b.startswith(("<p>身份與特質：", "<p>Identities", "<p>アイデンティティ")):
                b = b.replace("<p>", '<p class="profile-traits">', 1)
            elif b.startswith("<ul>"):
                b = b.replace("<ul>", '<ul class="profile-links">', 1)
            cards[-1].append(b)
    return ('<ul class="profile-cards">\n'
            + "\n".join('<li class="profile-card">\n' + "\n".join(c) + "\n</li>" for c in cards)
            + "\n</ul>")


def parse_sources(lines: list) -> list:
    """`## 參考資料` 底下的原稿 → [(種類, 文字)]：ol／ul 是清單項目，h3 是分組名稱，note 是清單後的說明文字。"""
    out = []
    for s in filter(None, (x.strip() for x in lines)):
        m = re.match(r"(\d+\.|-|###) (.+)", s)
        out.append(({"-": "ul", "###": "h3"}.get(m.group(1), "ol"), m.group(2)) if m else ("note", s))
    for (kind, text), (following, _) in zip(out, [*out[1:], ("end", "")]):
        is_list = following in ("ol", "ul")
        if kind == "h3" and not is_list:
            die(f"參考資料的分組「{text}」下面沒有接清單，請補上「- 項目」或刪掉這個分組")
        if kind == "note" and is_list:
            die(f"參考資料的「{text}」後面接著清單：如果是分組名稱，請寫成「### {text}」；如果是說明文字，請移到清單後面")
    return out


def sources_block(sources: list) -> str:
    """文末參考資料區塊：依原稿順序輸出，連續的同種項目是同一個清單。"""
    out = []
    for kind, group in itertools.groupby(sources, key=lambda x: x[0]):
        texts = [inline(text) for _, text in group]
        if kind in ("ol", "ul"):
            out += [f"<{kind}>", *(f"  <li>{x}</li>" for x in texts), f"</{kind}>"]
        else:
            out += [f"<h3>{x}</h3>" if kind == "h3" else f'<p class="sources-note">{x}</p>' for x in texts]
    return ('      <aside class="article-sources" aria-labelledby="sources-title">\n'
            f'        <h2 id="sources-title">{S("sources")}</h2>\n'
            + "".join(f"        {x}\n" for x in out)
            + "      </aside>")


def convert(body: str, slug: str, dims):
    """回傳 (內文 HTML, 參考資料清單)；參考資料清單的格式見 parse_sources()"""
    lines = body.strip("\n").split("\n")
    out, h2s = [], []
    sources = None
    want_toc = False
    tables = 0
    last_head = ""  # 表格的標題預設用最近的標題，報讀器才知道是哪張表
    table_titles: set[str] = set()
    pending_table = None  # [[表格：標題｜列標題：…]] 指定的（標題, 列標題欄），給下一張表格用
    card_start = None  # [[卡片]] 開始時 out 的長度
    seen_h3 = -1  # 最近一個 ### 所屬的 ## 序號，用來擋 ## 之後直接 ####
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if pending_table and not s.startswith("|"):
            die("[[表格：…]] 的下一行必須是表格")
        m = re.match(r"\[\[表格：(.+?)(?:｜列標題：(無|\d+))?\]\]$", s)
        if m:
            pending_table = (m.group(1).strip(), m.group(2))
            i += 1
            continue
        if s.startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            out.append("<pre><code>" + html.escape("\n".join(code), quote=False) + "</code></pre>")
            continue
        if s == "[[目錄]]":
            want_toc = True
            i += 1
            continue
        if s == "[[卡片]]":
            card_start = len(out)
            i += 1
            continue
        if s == "[[卡片結束]]":
            if card_start is None:
                die("[[卡片結束]] 前面沒有 [[卡片]]")
            out[card_start:] = [profile_cards(out[card_start:])]
            card_start = None
            i += 1
            continue
        if s == "[[頭像框合成器]]":
            out.append(avatar_frame_block(slug))
            i += 1
            continue
        if s == "[[社員證產生器]]":
            out.append(member_card_block(slug))
            i += 1
            continue
        if s == "---":
            out.append("<hr>")
            i += 1
            continue
        m = re.match(r'!\[(.*?)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)$', s)
        if m:
            alt, fname, cap = m.group(1).strip(), m.group(2), (m.group(3) or "").strip()
            if not alt:
                die(f"圖片 {fname} 缺少替代文字（![替代文字](檔名 \"圖說\")），不能空白")
            alt_max = 150 if LOC == "en" else 75
            if len(alt) > alt_max:
                die(f"圖片 {fname} 的替代文字超過 {alt_max} 字（數位部檢測 HM1110103E）：請縮短，"
                    f"詳細描述寫在下一行的 [[圖片完整說明：……]]")
            w, h = dims[fname]
            a, c = html.escape(alt), html.escape(cap or alt)
            # 開頭的主圖（前面不超過三個段落、也沒有別的圖）多半一開頁就看得到，不延後載入；其餘的捲到附近才載入
            lead = len([o for o in out if o != "@@TOC@@"]) <= 3 and not any(o.startswith('<figure class="figure">') for o in out)
            lazy = "" if lead else 'loading="lazy" '
            out.append(f'<figure class="figure">\n  <img src="/assets/img/articles/{slug}/{fname}" alt="{a}" '
                       f'{lazy}decoding="async" width="{w}" height="{h}">\n'
                       f'  <figcaption>{c}</figcaption>\n</figure>')
            i += 1
            # 緊接的 [[圖片完整說明：…]]：收合在圖片下方，給需要詳細描述的讀者
            if i < len(lines):
                d = re.match(r"\[\[圖片完整說明：(.+)\]\]$", lines[i].strip())
                if d:
                    # 同一篇有兩個以上時，結尾會把 @@FIGN@@ 換成只給報讀器讀的「第 N 張圖」，名稱才不會重複
                    fig_n = sum(o.startswith('<figure class="figure">') for o in out)
                    out.append(f'<details class="figure-desc">\n  <summary>{S("figure_desc")}@@FIGN:{fig_n}@@</summary>\n'
                               f'  <p>{inline(d.group(1).strip())}</p>\n</details>')
                    i += 1
            continue
        m = re.match(r"\[\[(數字卡|候選人|席次|縣市圖|對決|比例)(?:：(.*?))?\]\]$", s)
        if m:
            i += 1
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(lines[i])
                i += 1
            out.append(viz_block(m.group(1), m.group(2) or "", items))
            continue
        m = re.match(r"\[\[提示框：(.*?)\]\]$", s)
        if m:
            i += 1
            ps = []
            while i < len(lines) and lines[i].strip():
                ps.append(lines[i].strip())
                i += 1
            out.append(f'<div class="note">\n  <p class="note-title">{inline(m.group(1))}</p>\n'
                       + "\n".join(f"  <p>{inline(p)}</p>" for p in ps) + "\n</div>")
            continue
        m = re.match(r"\[\[下載：(.*?)\]\]$", s)
        if m:
            parts = [x.strip() for x in m.group(1).split("｜")]
            if len(parts) < 2 or not parts[0] or not parts[1]:
                die(f"[[下載：…]] 格式應為 [[下載：按鈕文字｜/路徑｜下載檔名（選填）]]：{s}")
            label, href = parts[0], parts[1]
            fname = parts[2] if len(parts) >= 3 and parts[2] else ""
            external = href.startswith("https://")
            if not (href.startswith("/") or external):
                die(f"[[下載：…]] 的路徑必須以 / 或 https:// 開頭：{href}")
            i += 1
            ps = []
            while i < len(lines) and lines[i].strip():
                ps.append(lines[i].strip())
                i += 1
            # 外部網址：跨網域時瀏覽器不理會 download 屬性，改用另開新視窗的外部連結慣例（由對方網站決定下載）
            dl = (' target="_blank" rel="noopener"' if external
                  else f' download="{html.escape(fname)}"' if fname else " download")
            tail = NEW_WINDOW_HTML if external else ""
            body_ps = "".join(f"\n  <p>{inline(p)}</p>" for p in ps)
            out.append(f'<div class="article-download">{body_ps}\n'
                       f'  <p><a class="btn" href="{html.escape(href)}"{dl}>{inline(label)}{tail}</a></p>\n</div>')
            continue
        m = re.match(r"\[\[金句：(.*?)\]\]$", s)
        if m:
            out.append(f'<p class="pullquote">{inline(m.group(1))}</p>')
            i += 1
            continue
        if s.startswith("## "):
            title = s[3:].strip()
            if title in ("參考資料", S("sources")):
                start = i = i + 1
                while i < len(lines) and not lines[i].startswith("## "):
                    i += 1
                sources = parse_sources(lines[start:i])
                continue
            h2s.append(title)
            last_head = plain(title)
            if len(h2s) == 1 and want_toc:
                out.append("@@TOC@@")
            out.append(f'<h2 id="s{len(h2s)}">{inline(title)}</h2>')
            i += 1
            continue
        if s.startswith("### "):
            if not h2s:
                die(f"「{s}」：### 小標前必須先有 ## 大標（標題不能跳級）")
            out.append(f"<h3>{inline(s[4:])}</h3>")
            last_head = plain(s[4:])
            seen_h3 = len(h2s)
            i += 1
            continue
        if s.startswith("#### "):
            if seen_h3 != len(h2s) or not h2s:
                die(f"「{s}」：#### 小標前必須先有 ### 小標（標題不能跳級）")
            out.append(f"<h4>{inline(s[5:])}</h4>")
            last_head = plain(s[5:])
            i += 1
            continue
        if s.startswith(">"):
            qs = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                qs.append(lines[i].strip().lstrip(">").strip())
                i += 1
            cite = qs.pop() if len(qs) > 1 and qs[-1].startswith(("—", "－")) else None
            out.append("<blockquote>\n" + "\n".join(f"  <p>{inline(q)}</p>" for q in qs if q)
                       + (f"\n  <cite>{inline(cite)}</cite>" if cite else "") + "\n</blockquote>")
            continue
        if s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            cells = lambda r: [c.strip() for c in r.strip("|").split("|")]  # noqa: E731
            head, rest = cells(rows[0]), [cells(r) for r in rows[2:]]
            tables += 1
            # 表格標題（<caption>，也是捲動區域的名稱）：[[表格：標題]] 指定，沒寫就用最近的標題；同篇不得重複
            title, row_opt = pending_table or (last_head, None)
            pending_table = None
            if not title:
                die("表格前面沒有標題：請在表格的上一行寫 [[表格：這張表的標題]]，報讀器才知道是哪張表")
            if title in table_titles:
                die(f"同一篇有兩張表格都叫「{title}」：請在後面那張的上一行寫 [[表格：不同的標題]]")
            table_titles.add(title)
            # 列標題（<th scope="row">）：[[表格：標題｜列標題：無]] 或 ｜列標題：3 指定；
            # 沒寫時，第一欄每格都有內容且互不重複才當列標題
            if row_opt == "無":
                row_col = None
            elif row_opt:
                row_col = int(row_opt) - 1
                if not 0 <= row_col < len(head):
                    die(f"表格「{title}」只有 {len(head)} 欄，列標題不能指定第 {row_opt} 欄")
            else:
                firsts = [r[0] for r in rest]
                row_col = 0 if len(head) >= 2 and all(firsts) and len(set(firsts)) == len(firsts) else None
            print(f"  表格「{title}」：" + (f"第 {row_col + 1} 欄（{head[row_col]}）是列標題" if row_col is not None
                                        else "沒有列標題") + "；不對的話用 [[表格：標題｜列標題：無 或 欄號]] 指定")
            cell = lambda j, c: (f'<th scope="row">{inline(c)}</th>' if j == row_col  # noqa: E731
                                 else f"<td>{inline(c)}</td>")
            out.append(f'<div class="table-wrap" role="region" aria-labelledby="tbl-{tables}" tabindex="0">\n'
                       f'<table>\n  <caption id="tbl-{tables}"><span class="visually-hidden">{html.escape(title)}</span></caption>\n'
                       "  <thead><tr>" + "".join(f'<th scope="col">{inline(c)}</th>' for c in head)
                       + "</tr></thead>\n  <tbody>\n"
                       + "\n".join("    <tr>" + "".join(cell(j, c) for j, c in enumerate(r)) + "</tr>" for r in rest)
                       + "\n  </tbody>\n</table>\n</div>")
            continue
        if re.match(r"(- |\d+\. )", s):
            tag = "ul" if s.startswith("- ") else "ol"
            items = []
            while i < len(lines) and re.match(r"(- |\d+\. )", lines[i].strip()):
                items.append(re.sub(r"^(- |\d+\. )", "", lines[i].strip()))
                i += 1
            out.append(f"<{tag}>\n" + "\n".join(f"  <li>{inline(x)}</li>" for x in items) + f"\n</{tag}>")
            continue
        para = inline(s)
        # 整段只有一個連結：不在句子裡，點擊範圍要撐到 44px（WCAG 2.5.5），見 style.css 的 .link-standalone
        if re.fullmatch(r"<a [^>]*>(?:(?!</a>).)*</a>", para):
            para = para.replace("<a ", '<a class="link-standalone" ', 1)
        out.append(f"<p>{para}</p>")
        i += 1
    if pending_table:
        die("[[表格：…]] 的下一行必須是表格")

    toc = ""
    if want_toc and h2s:
        toc = (f'<nav class="note toc" aria-label="{S("toc")}">\n  <p class="note-title">{S("toc")}</p>\n  <ol>\n'
               + "\n".join(f'    <li><a href="#s{n + 1}">{inline(t)}</a></li>' for n, t in enumerate(h2s))
               + "\n  </ol>\n</nav>")
    body_html = "\n\n".join(out).replace("@@TOC@@", toc)
    many = len(re.findall(r"@@FIGN:\d+@@", body_html)) > 1
    body_html = re.sub(r"@@FIGN:(\d+)@@", lambda m: (
        f'<span class="visually-hidden">{S("figure_desc_n").format(n=m.group(1))}</span>' if many else ""), body_html)
    return body_html, sources


# ---------------------------------------------------------------- 組頁
def ldjson(a: dict) -> str:
    url, b = L.article_url(a["slug"], LOC), L.base()
    org = {"@type": "Organization", "name": L.site_name(LOC), "url": I.page_url(b, LOC, "index.html")}
    author = L.author_ld(a, LOC)
    data = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": a["title"], "description": a["summary"],
         "datePublished": a["date"], "dateModified": a.get("updated") or a["date"],
         "inLanguage": I.LOCALES[LOC]["html_lang"], "articleSection": I.LOCALES[LOC]["categories"][a["category"]],
         "keywords": (", " if LOC == "en" else "、").join(a["tags"]),
         "image": [L.og_url(a["slug"], LOC)], "mainEntityOfPage": url, "author": author,
         "publisher": {**org, "logo": f"{b}/assets/img/icon-192.png"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": S("home"), "item": I.page_url(b, LOC, "index.html")},
            {"@type": "ListItem", "position": 2, "name": {"zh": "文章", "en": "Articles", "ja": "記事"}[LOC],
             "item": I.page_url(b, LOC, "articles.html")},
            {"@type": "ListItem", "position": 3, "name": a["title"], "item": url}]},
    ]}
    return json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")


def build(a: dict, lead: str, body_html: str, sources) -> str:
    e = L.esc
    info = I.LOCALES[LOC]
    t = TEMPLATE.read_text(encoding="utf-8")
    t = re.sub(r"<!--\n.*?-->\n", "", t, count=1, flags=re.S)  # 移除範本說明
    shared = L.shared_blocks(L.article_rel(a["slug"], LOC))
    sep = I.fmt_sep_html(LOC)
    meta = (f'<time datetime="{a["date"]}">{I.fmt_date(a["date"], LOC)}</time>{sep}'
            f'{S("by")}{e(L.author_name(a, LOC))}{sep}{I.fmt_reading_time(a["readingTime"], LOC)}')
    if a.get("updated"):
        meta += f'{sep}{S("updated")}<time datetime="{a["updated"]}">{I.fmt_date(a["updated"], LOC)}</time>'
    metas = []
    if a.get("updated"):
        metas.append(f'<meta property="article:modified_time" content="{a["updated"]}">')
    cat = a["category"]
    cat_name = info["categories"][cat]
    metas.append(f'<meta property="article:section" content="{e(cat_name)}">')
    metas += [f'<meta property="article:tag" content="{e(x)}">' for x in a["tags"]]
    tags = (f'<span class="visually-hidden">{S("category")}</span>'
            # 連到列表頁並預先篩選此分類（assets/js/article-filter.js；沒有 JS 時列出全部）
            f'<a class="tag" href="{I.page_href(LOC, "articles.html")}?category={L.CATEGORY_KEYS[cat]}">{e(cat_name)}</a>'
            f'<span class="visually-hidden">{S("tags")}</span>'
            + I.sr_sep_html(LOC).join(f'<span class="tag tag-sub">{e(x)}</span>' for x in a["tags"]))
    action = ""
    if a.get("action"):
        title = L.action_title(a["action"], LOC)
        action = (f'        <p class="article-action">{S("action")}<a href="{I.page_href(LOC, "actions.html")}#{a["action"]}">'
                  f'{e(title)}</a></p>')
    note = ""
    if LOC != "zh":
        note = f'        <p class="article-translation muted">{S("translation_note").format(href=L.article_href(a["slug"]))}</p>'
    draft = ""
    if a.get("draft"):
        draft = f'      <div class="note">\n        <p>{S("draft")}</p>\n      </div>'
    src = sources_block(sources) if sources else ""
    pres = []
    body = re.sub(r"<pre>.*?</pre>", lambda m: pres.append(m.group(0)) or f"@@PRE{len(pres) - 1}@@", body_html, flags=re.S)
    body = "\n".join((" " * 8 + x if x else x) for x in body.split("\n"))
    body = re.sub(r"@@PRE(\d+)@@", lambda m: pres[int(m.group(1))], body)
    extra_scripts = "\n".join(f'<script src="/assets/js/{js}" defer></script>' for attr, js in
                              (("data-avatar-frame", "avatar-frame.js"), ("data-member-card", "member-card.js")) if attr in body_html)
    rep = {
        "TITLE": e(a["title"]), "PAGE_TITLE": e(L.page_title(a["title"], LOC)), "SUMMARY": e(a["summary"]),
        "URL": L.article_url(a["slug"], LOC), "ALTERNATES": "",
        "HTML_LANG": info["html_lang"], "MANIFEST": I.manifest_href(LOC), "OG_LOCALE": info["og_locale"], "SITE_NAME": e(info["site_name"]),
        "FEED_TITLE": e(S("feed")), "SKIP": e(info["skip_link"]), "NAV_LABEL": e(S("nav")),
        "ROBOTS": "noindex,follow" if a.get("draft") else "index,follow,max-image-preview:large",
        "OG_IMAGE": L.og_url(a["slug"], LOC), "OG_ALT": e(L.og_alt(a["title"], LOC)), "DATE": a["date"],
        "ARTICLE_METAS": "\n".join(metas), "EXTRA_SCRIPTS": extra_scripts, "LDJSON": ldjson(a), "SLUG": a["slug"],
        "PREFS": shared["prefs"], "HEADER": shared["header"], "FOOTER": shared["footer"],
        "SHARE": I.share_html(LOC), "TAGS": tags, "LEAD": e(lead), "META": meta, "ACTION": action, "TRANSLATION_NOTE": note, "DRAFT_NOTE": draft,
        "BODY": body, "SOURCES": src,
        "COMMENTS_TITLE": e(S("comments")),
        "COMMENTS_NOTE": I.comments_note_html(LOC),
        "COMMENTS_ERROR": html.escape(S("comments_error"), quote=True),
    }
    # 獨占一行的選填區塊：沒有內容就連同整行刪除
    t = re.sub(r"^\{\{([A-Z_]+)\}\}\n", lambda m: rep[m.group(1)] + "\n" if rep[m.group(1)] else "", t, flags=re.M)
    return re.sub(r"\{\{([A-Z_]+)\}\}", lambda m: rep[m.group(1)], t)


def guard_overwrite(out: Path, force: bool) -> None:
    """上架後以 HTML 為準：沒有 --force 不覆蓋既有頁面。必須在寫入任何檔案之前呼叫。"""
    if out.exists() and not force:
        die(f"{out.relative_to(ROOT)} 已存在，沒有寫入任何檔案。上架後的文章請直接改 HTML；"
            "確定要用原稿整頁覆蓋（手改與定製內容會消失）才加 --force")


def main() -> None:
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__)
        return
    force = "--force" in args
    args = [a for a in args if a != "--force"]
    images_dir = None
    if "--images" in args:
        k = args.index("--images")
        images_dir = Path(args[k + 1]).expanduser()
        del args[k:k + 2]
    fm, body = parse_frontmatter(Path(args[0]).expanduser().read_text(encoding="utf-8"))
    if fm.get("lang"):
        return main_translation(fm, body, images_dir, force)
    for k in ("title", "slug", "date", "category", "tags", "summary", "lead"):
        if not fm.get(k):
            die(f"frontmatter 缺少 {k}")
    if fm["category"] not in L.CATEGORIES:
        die(f"category「{fm['category']}」不在允許清單：{'、'.join(L.CATEGORIES)}")
    slug = fm["slug"]
    if not L.SLUG_RE.fullmatch(slug):
        die("slug 只能是小寫英文、數字與連字號")
    guard_overwrite(L.ARTICLES_DIR / f"{slug}.html", force)
    for k in ("date", "updated"):
        if fm.get(k) and not L.DATE_RE.fullmatch(fm[k]):
            die(f"{k} 格式必須是 YYYY-MM-DD")
    if fm.get("updated") and fm["updated"] < fm["date"]:
        die("updated 不能早於 date")
    if fm.get("publishAt"):
        if not L.PUBLISH_AT_RE.fullmatch(fm["publishAt"]):
            die("publishAt 格式必須是 YYYY-MM-DDTHH:MM（臺灣時間，例如 2026-12-20T09:00）")
        if fm["publishAt"][:10] != fm["date"]:
            die("publishAt 的日期必須與 date 相同（公開後的發布日期就是 date）")
        if fm.get("draft", "true").lower() != "true":
            die("排程文章公開前一律是草稿，不要寫 draft: false")
    if fm.get("action") and not L.action_title(fm["action"]):
        die(f"actions.html 沒有 id 為「{fm['action']}」的行動")
    tags = [x.strip() for x in re.sub(r"^\[|\]$", "", fm["tags"]).split(",") if x.strip()]
    if not 1 <= len(tags) <= 3:
        die("標籤必須是 1～3 個")
    if not 50 <= len(fm["summary"]) <= 160:
        die(f"summary 必須是 50～160 字（目前 {len(fm['summary'])} 字）")
    for k in ("title", "summary", "lead"):
        if "捍衛全台學權行動" in fm[k] or "捍衛全台學權行動" in body:
            die("網站上不得出現「捍衛全台學權行動」（內容守則）")

    body = normalize_refs(body)
    dims = prepare_images(body, slug, images_dir)
    body_html, sources = convert(body, slug, dims)
    text_len = len(re.sub(r"\s|<[^>]+>", "", body_html))
    rt = int(fm["readingTime"]) if fm.get("readingTime") else max(1, round(text_len / 400))

    entry = {"slug": slug, "title": fm["title"], "date": fm["date"], "category": fm["category"], "tags": tags,
             "summary": fm["summary"], "readingTime": rt}
    for k in ("author", "action", "updated"):
        if fm.get(k):
            entry[k] = fm[k]
    if fm.get("author") and "、" in fm["author"]:  # 共同作者：author: 甲、乙
        entry["author"] = [x.strip() for x in fm["author"].split("、") if x.strip()]
    if fm.get("draft", "").lower() == "true" or fm.get("publishAt"):
        entry["draft"] = True
    if fm.get("publishAt"):
        entry["publishAt"] = fm["publishAt"]

    data = L.load_articles()
    tag_warnings(tags, [a for a in data if a["slug"] != slug])
    for k, a in enumerate(data):
        if a["slug"] == slug:
            if "related" in a:
                entry["related"] = a["related"]  # 手動指定的相關文章只登錄在 JSON，重新產生時保留
            if a.get("translations"):
                entry["translations"] = a["translations"]  # 重新產生原文時保留譯文登錄
                print("! 這篇有譯文（" + "、".join(a["translations"]) + "）：原文內容改了的話，譯文頁也要跟著改。")
            data[k] = entry
            break
    else:
        data.append(entry)
    data.sort(key=lambda a: (a["date"], a["slug"]))
    L.save_articles(data)  # 先存 JSON 再產頁面：分享圖網址的版本雜湊（L.og_url）讀的是 JSON 裡的這筆

    out = L.ARTICLES_DIR / f"{slug}.html"
    existed = out.exists()
    out.parent.mkdir(exist_ok=True)
    out.write_text(build(entry, fm["lead"], body_html, sources), encoding="utf-8")
    print(f"{'更新' if existed else '建立'} {out.relative_to(ROOT)}（閱讀約 {rt} 分鐘）")
    if entry.get("publishAt"):
        print(f"! 排程：{entry['publishAt']}（臺灣時間）前是草稿，之後由 GitHub Actions 自動公開（約延遲 5～30 分鐘）。")
    if entry.get("draft"):
        print("! 草稿：不會出現在列表、sitemap 與 feed，但知道網址的人仍看得到頁面，不要放敏感內容。")

    py, au = sys.executable, ROOT / "authoring"
    subprocess.run([py, str(au / "build-og.py"), slug], check=True)
    rebuild()


def rebuild() -> None:
    py, au = sys.executable, ROOT / "authoring"
    subprocess.run([py, str(au / "build-shared.py")], check=True)  # 語言切換器依譯文是否存在而變
    subprocess.run([py, str(au / "build-lists.py")], check=True)
    subprocess.run([py, str(au / "build-feed.py")], check=True)
    subprocess.run([py, str(au / "build-sitemap.py")], check=True)
    sys.exit(subprocess.run([py, str(au / "check.py")]).returncode)


def main_translation(fm: dict, body: str, images_dir, force: bool) -> None:
    """英／日文譯文：登錄在原文的 translations.<語系>，產生 <語系>/articles/<slug>.html。"""
    global LOC, NEW_WINDOW, NEW_WINDOW_HTML
    loc = fm["lang"]
    if loc not in L.TRANSLATION_LOCALES:
        die(f"lang 必須是 {'、'.join(L.TRANSLATION_LOCALES)}（中文原文不寫 lang）")
    LOC, NEW_WINDOW, NEW_WINDOW_HTML = loc, I.fmt_external_suffix(loc), I.fmt_external_html(loc)
    for k in ("title", "slug", "tags", "summary", "lead"):
        if not fm.get(k):
            die(f"frontmatter 缺少 {k}")
    for k in ("date", "category", "author", "action", "draft", "publishAt"):
        if fm.get(k):
            die(f"譯文不寫 {k}：日期、分類、作者、行動、草稿與排程狀態沿用中文原文")
    slug = fm["slug"]
    data = L.load_articles()
    src = next((a for a in data if a["slug"] == slug and not L.is_external(a)), None)
    if src is None:
        die(f"data/articles.json 沒有 {slug}：請先上架中文原文，譯文的 slug 要與原文相同")
    guard_overwrite(L.article_path(slug, loc), force)
    if fm.get("updated"):
        if not L.DATE_RE.fullmatch(fm["updated"]):
            die("updated 格式必須是 YYYY-MM-DD")
        if fm["updated"] < src["date"]:
            die("updated 不能早於原文的 date")
    tags = [x.strip() for x in re.sub(r"^\[|\]$", "", fm["tags"]).split(",") if x.strip()]
    if len(tags) != len(src["tags"]):
        die(f"標籤數量要與原文相同（原文：{'、'.join(src['tags'])}），逐一翻譯")
    if not 50 <= len(fm["summary"]) <= 160:
        die(f"summary 必須是 50～160 字元（目前 {len(fm['summary'])}）")
    for k in ("title", "summary", "lead"):
        if "捍衛全台學權行動" in fm[k] or "捍衛全台學權行動" in body:
            die("網站上不得出現「捍衛全台學權行動」（內容守則）")

    body = normalize_refs(body)
    dims = prepare_images(body, slug, images_dir)
    body_html, sources = convert(body, slug, dims)
    if fm.get("readingTime"):
        rt = int(fm["readingTime"])
    else:
        text = re.sub(r"<[^>]+>", " ", body_html)
        rt = max(1, round(len(text.split()) / 200)) if loc == "en" else max(1, round(len(re.sub(r"\s", "", text)) / 500))
    tr = {"title": fm["title"], "summary": fm["summary"], "tags": tags, "readingTime": rt}
    if fm.get("updated"):
        tr["updated"] = fm["updated"]
    src.setdefault("translations", {})[loc] = tr
    src["translations"] = {k: src["translations"][k] for k in L.TRANSLATION_LOCALES if k in src["translations"]}
    entry = L.localized(src, loc)
    L.save_articles(data)  # 先存 JSON 再產頁面：分享圖網址的版本雜湊（L.og_url）讀的是 JSON 裡的譯文登錄

    out = L.article_path(slug, loc)
    existed = out.exists()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(entry, fm["lead"], body_html, sources), encoding="utf-8")
    print(f"{'更新' if existed else '建立'} {out.relative_to(ROOT)}（{I.fmt_reading_time(rt, loc)}）")

    py, au = sys.executable, ROOT / "authoring"
    subprocess.run([py, str(au / "build-og.py"), L.og_key(slug, loc)], check=True)
    rebuild()


if __name__ == "__main__":
    main()
