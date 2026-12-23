# 文章

本檔是 `AGENTS.md` 的分冊。新增、修改、翻譯、排程或刪除文章時讀這份。對應 `CONTRIBUTING.md` 4.1 節。圖片、表格與連結的規則另見 `accessibility.md`。

## 先判斷是哪一種工作

| 情況 | 做法 |
|---|---|
| 新文章或新譯文 | 寫 Markdown 原稿，執行 `md2article.py` |
| 改已上架的文章 | **直接改 HTML**，各語系一起改，欄位同步改 `data/articles.json` |
| 列出刊在其他網站的文章 | 在 `data/articles.json` 登錄 `externalUrl`，不建立文章頁 |

原稿只用來第一次產生頁面，不進 repo，也不必保存。目標頁面已存在時 `md2article.py` 會停止。`--force` 會用原稿整頁覆蓋，手改與定製內容都會消失，只用在還沒手改過的頁面。

## 新增文章

1. 照 `authoring/article-sample.md` 寫原稿。完整語法寫在 `authoring/md2article.py` 開頭的說明。
2. 執行 `python3 authoring/md2article.py 原稿.md --images 圖片資料夾`。腳本會產生頁面、登錄 JSON、轉 webp、產分享圖、更新列表與 feed、sitemap，最後跑 `check.py`。
3. 預覽 `/articles/<slug>` 與 `/articles`。
4. 被要求發布時，訊息用 `content(article): 新增〈標題〉`。

### frontmatter

| 欄位 | 必填 | 說明 |
|---|---|---|
| `title` | ✓ | 標題 |
| `slug` | ✓ | 小寫英數與連字號，上架後不要改 |
| `date` | ✓ | `YYYY-MM-DD` |
| `category` | ✓ | 行動記事、社群公告、議題觀點、技術教學，四選一 |
| `tags` | ✓ | 1～3 個，用逗號分隔。先看 `data/articles.json` 已有的標籤，意思相近就沿用 |
| `summary` | ✓ | 50～160 字，也用在 description 與列表 |
| `lead` | ✓ | 一句話導言 |
| `author` | | 可用筆名，沒填就是社群名義。共同作者用「、」分隔，寫中文站名代表社群 |
| `action` | | `actions.html` 的行動 id |
| `readingTime` | | 沒填就以每分鐘 400 字估算 |
| `updated` | | 發布後修改過才填 |
| `draft` | | `true` 時不進列表、sitemap、feed，頁面為 noindex |
| `publishAt` | | 排程公開，見下方 |

草稿仍然開得到網址，不要放敏感內容。範例原稿可以在本機產生來看版型，看完要刪掉 `articles/sample-article.html`、JSON 那一筆與分享圖，不要提交假文章。

### 原稿寫法的重點

- **圖片**：`![替代文字](檔名 "圖說")`。替代文字不超過 75 個中文字（英文 150 字元），詳細描述寫在下一行 `[[圖片完整說明：……]]`。
- **連結**：`[描述文字](網址)`，不要直接貼網址。同篇有文字相同、目的不同的連結時，寫成 `[全文](網址 "Fazel 等（2009）")`，引號裡的補充只給螢幕閱讀器讀。
- **表格**：標題預設取最近的標題。沒有標題或同篇重名時，在表格上一行寫 `[[表格：標題]]`。第一欄每格有內容且不重複時自動成為列標題，要改寫成 `[[表格：標題｜列標題：無]]` 或 `｜列標題：3`。每個欄標題都要有文字，包括左上角。
- **參考資料**：寫在最後的 `## 參考資料`，用「1. 」或「- 」清單。項目多時用 `### 分組名稱` 分組，每組下面接自己的清單。寫作說明等一般文字放在清單後面，後面不能再接清單。
- **斜體**：外文書名、期刊名、判決名寫成 `*斜體*`，中文稿的書名、片名仍用《》。中文、日文稿裡只有英文字母的片段會自動標 `lang="en"`，法文、德文等要在產生後的 HTML 改成正確的 `lang`。圖說、表格標題與 frontmatter 不轉粗體與斜體。
- **星號**：`trans*`、`5*3` 或單獨的註記星號會照原樣顯示，成對的判斷規則在 `articles_lib.py` 的 `ITALIC_RE` 與 `STARS_RE`。要顯示的星號剛好成對時改用全形「＊」。
- **選舉與數據**：行內 `{{國民黨}}`、`{{當選}}`，區塊 `[[數字卡]]`、`[[席次：標題]]`、`[[縣市圖：標題]]`、`[[對決：縣市｜開票進度]]`、`[[候選人]]`、`[[比例：標題｜甲｜乙]]`。色塊只是輔助，政黨與狀態一定要有文字。新增政黨要同時登錄 `md2article.py` 的 `PARTIES`、`style.css` 五組配色的 `--party-*`、`check.py` 的 `NEED` 與 `i18n.py` 的 `viz` 譯名。

## 修改已上架的文章

1. 改 `articles/<slug>.html`，有譯文時一起改 `en/articles/` 與 `ja/articles/`。
2. 標題、摘要、分類、標籤、閱讀時間、更新日期等欄位，同步改 `data/articles.json`。`check.py` 會比對兩邊是否逐字一致，包括 `<title>`、description、`og:*`、JSON-LD 與畫面上的作者。
3. 標題或分類有變時，執行 `python3 authoring/build-og.py <slug>`（譯文寫 `en/<slug>`、`ja/<slug>`），並更新頁面裡分享圖網址的 `?v=` 版本。
4. 執行 `build-lists.py`、`build-feed.py`、`check.py`。

- 直接改 HTML 時，表格用 `<caption id="tbl-N">`、外層 `aria-labelledby="tbl-N"` 與 `<th scope="row">`。參考資料的分組名稱用 `<h3>`，項目用 `<ol>` 或 `<ul>` 裡的 `<li>`。
- 斜體寫 `<i lang="en">…</i>`，英文頁只寫 `<i>`。不要用 `<cite>`，它在 `.prose` 裡是獨立一行的引言出處。
- 不要改標記之間的上下篇、相關文章與 hreflang。
- 單篇需要互動或特殊樣式時，程式放 `assets/js/`、樣式放 `style.css`，走 PR。

## 譯文

原文上架後才能加譯文。另寫一份原稿，frontmatter 加 `lang: en` 或 `lang: ja`，`slug` 與原文相同，只填 `title`、`tags`、`summary`、`lead`，選填 `readingTime`、`updated`。標籤逐一翻譯，數量與原文相同。日期、分類、作者與行動沿用原文。

- `## 參考資料` 寫成 `## References` 或 `## 参考資料`。`[[目錄]]`、`[[提示框：…]]` 等標記照用中文寫法。
- 選舉區塊裡的政黨、狀態與縣市照寫中文代號，頁面會換成 `i18n.py` 的 `viz` 譯名。標題、姓名、選區寫譯文。
- 譯文登錄在原文的 `translations`，欄位只有 `title`、`summary`、`tags`、`readingTime`、`updated`。
- 譯文頁標明是譯文、連回原文並以原文為準。訂閱源只收中文原文。
- 原文改了，譯文也要跟著改。

## 排程公開

原稿寫 `publishAt: 2026-12-20T09:00`（臺灣時間，日期必須等於 `date`），文章會以草稿上線。到期後 `publish-scheduled.py` 移除 `draft` 與 `publishAt`、把原文與譯文改成 index、刪掉草稿提示、重建產物並跑檢查，再由 workflow 推上 `main`。

- 草稿提示的文字不要手改，腳本靠它辨認要刪的區塊。
- 查看狀態：`python3 authoring/publish-scheduled.py --dry-run`。
- 立刻公開：`python3 authoring/publish-scheduled.py --now <publishAt 的時間>`，再發布。不是排定那一天公開時，`date` 與頁面裡的日期也要改。
- 延後：同步改 `publishAt`、`date` 與頁面裡的日期，再直推。
- 站長想手動觸發時，到 GitHub 的 Actions →「排程公開文章」→ Run workflow。觸發機制的限制見 `publishing.md`。

## `data/articles.json`

`check.py` 會擋下未知欄位。除了 frontmatter 對應的欄位（`lead` 只在頁面上，不進 JSON），另有：

- `related`：指定相關文章的 slug 陣列，最多三個，會完全取代自動結果，空陣列表示不顯示。沒有這個欄位時，`articles_lib.py` 的 `related()` 依中文標籤計分，越少文章用的標籤分數越高，同一場行動加分，`RELATED_GENERIC_TAGS` 的籠統標籤不算。譯文頁只列有該語系譯文的文章。
- `externalUrl`、`externalSite`：刊在其他網站的文章，網址必須是 `https://`。不能有站內文章頁或 `translations`。
- `author` 是字串，共同作者是至少兩位的陣列。頁面以「、」連接，英文用 and，陣列裡的中文站名在譯文頁換成該語系站名。JSON-LD 的社群是 Organization，其他作者是 Person，由 `articles_lib.py` 的 `authors()` 與 `author_ld()` 處理。

分類定義在 `articles_lib.py` 的 `CATEGORIES` 與 `CATEGORY_KEYS`，譯名在 `i18n.py` 的 `categories`，新增分類時三處一起改。導覽有「文章」與 `articles.html` 公開（index）必須同時成立。

**專題**不是文章分類，不寫進 `articles.json`，也沒有獨立頁面，只在三語文章列表頁的分類篩選多一個選項（`?category=topics`），卡片排在列表最後，「全部」的篇數含專題。內容在 `i18n.py` 三語的 `topics`，新增時三語一起加，再執行 `build-lists.py`。

## 文章頁的固定元件

每篇文章（含譯文）都要有以下元件，由 `md2article.py` 套 `authoring/article-template.html` 產生，`check.py` 驗證：

- **分享按鈕**：緊接在 `<div class="article-head">` 後，內容必須等於 `i18n.share_html()`。`share.js` 只把 canonical 網址寫進剪貼簿，結果寫進 `role="status"`。
- **分類標籤**：連到 `/articles?category=<代號>`。
- **留言區**：`<section class="comments" data-comments data-term="<slug>">`，由 `comments.js` 載入 giscus，對應 GitHub Discussions 的「文章留言」分類，原文與譯文共用一串。捲動到附近、焦點移進留言區或網址直接指向留言區時才連線。留言區只放一句提醒、隱私說明連結與 GitHub Discussions 後備連結，giscus 的隱私內容只寫在三語 `accessibility.html#privacy`。載入失敗的訊息放在 `[data-comments-status]` 的 `data-error`，由程式寫進 `role="status"`。介面文字在 `i18n.py` 的 `comments*`，repo 與分類 ID 在 `comments.js` 的 `CONFIG`。

網站沒有 18+ 閘門，也沒有標籤篩選。

列表頁的分類篩選由 `build-lists.py` 產生、`article-filter.js` 啟用，沒有 JS 時列出全部文章，選擇存在網址的 `?category=`。

## 內嵌的互動工具

兩種工具都在讀者的瀏覽器以 `<canvas>` 處理，不連外也不存資料。`md2article.py` 會產生無 JS 提示框與預設 `hidden` 的介面，並在該頁載入程式。訂閱源會移除表單、保留提示框。

| 原稿標記 | 程式 | 介面文字 |
|---|---|---|
| `[[頭像框合成器]]` | `avatar-frame.js` | `i18n.py` 的 `avatar_frame` |
| `[[社員證產生器]]` | `member-card.js` | `i18n.py` 的 `member_card`，配色名稱沿用 `avatar_frame` 的 `color_*` |

社員證另有幾項決定：

- 讀者自填名字、編號、入社日並選照片，輸出 1712×1080 的 PNG，身分固定為「Discord 社員」。卡片上的固定文字中英並列，三語頁面相同，配色依品牌識別的色票與標誌版本。
- 名字上限 12 字、編號上限 16 字（`NAME_MAX`、`NO_MAX`）。站長決定不在介面上提示，超過就輸入不進去。不要改用 `maxlength`，它會切斷注音組字，也會把表情符號算成好幾個字。
- 改卡片設計時，要重產九色示意圖（`assets/img/articles/member-card/card-colors.webp`）與分享圖用的範例卡片（`authoring/og/custom/member-card*.webp`）。

## 專屬分享圖

在 `authoring/og/custom/<slug>.html` 放一份 1200×630、內容寫死的範本，`build-og.py` 就會改用它。譯文放 `custom/en/` 或 `custom/ja/`，沒有就用通用的 `article-card-i18n.html`，不會沿用原文的專屬範本。改了專屬範本或 `article-card-i18n.html` 之後要手動執行 `build-og.py --articles`，pre-commit 只在 `articles.json` 或 `article-card.html` 有變更時自動執行。

## 倡議者名錄

〈中文區神經多樣自我倡議者名錄〉（`neurodiverse-advocates-list`）已上架，平常增修直接改 HTML。整份重建時才用 `python3 scripts/build_directory.py 回應檔.ods -o neurodiverse-advocates-list.md` 產生原稿（也接受 `.csv`、`.xlsx`），再以 `md2article.py --force` 覆蓋，會蓋掉手改的內容。只列同意公開的登錄者，回應檔不要放進 repo。

## 刪除文章

刪掉原文頁、譯文頁與 `data/articles.json` 那一筆，再執行 `build-og.py --articles`、`build-lists.py`、`build-feed.py`、`build-sitemap.py`、`check.py`。刪除前先確認其他頁面沒有連到這篇。
