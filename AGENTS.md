# AGENTS.md

本檔是所有 AI coding agent（Claude Code、Gemini、GitHub Copilot、Cursor 等）在本專案工作的共用規範。每次工作都要遵守本檔，另外依〈任務導引〉讀 `authoring/agents/` 裡對應的分冊。各工具的入口檔（`CLAUDE.md`、`GEMINI.md`、`.github/copilot-instructions.md`、`.cursor/rules/`）只引用本檔，不另訂專案規則。

## 專案是什麼

福爾摩沙自閉大公社（Discord 社群）的官方網站 <https://asdtw.org>，repo 是 `ivantw829/asdtw-org`。

- 純靜態 HTML／CSS／JS，部署在 GitHub Pages。**推上 `main` 就是上線**。
- 沒有 build 步驟、套件管理、樣板引擎或測試框架。頁面是手寫 HTML，重複的區塊由 `authoring/` 的 Python 腳本（只用標準函式庫）寫進頁面，產物一起提交。
- 繁體中文（zh-Hant-TW）是預設語系，放在根目錄。英文在 `en/`，日文在 `ja/`。
- 讀者包含身心障礙者與使用輔助科技的人，文字對比以 WCAG AAA 為準，網站張貼數位發展部 AA 無障礙標章。無障礙與隱私規則是硬性要求，不能為了外觀或方便放寬。
- repo 裡的檔案（包含本檔）都會公開，也會被 GitHub Pages 送上網站，任何檔案都不要寫入敏感資訊。

## 最重要的規則

1. **沒有被要求就不要 commit、push、開 PR、merge 或修改 GitHub 設定。** 只要求 commit 或開 PR 時，不要用會直接上線的 `ship.sh`。
2. **保留站長已有的修改。** 動手前先看 `git status`，不覆蓋、不還原無關的變更。
3. **不要編造事實**：日期、地點、人數、金額、經歷、無障礙測試結果都算。沒有提供就留空或詢問。
4. **站長定稿的文字一字不改**，包括標點，範圍見〈內容守則〉。
5. **不改產物，改來源。** 註解標記之間的內容與下方〈來源與產物〉表列的檔案都由腳本覆寫。
6. **三語一起改。** 公開頁的內容或結構有變動時，中、英、日三個版本都要更新。
7. **不加入第三方資源**：外部 CDN、Google Fonts、追蹤碼、Cookie、分析工具都不行。唯一例外是文章頁的 giscus 留言。
8. **不提交個人資訊**：社員真名、私人訊息、聯絡方式、可辨識的未成年人資訊、金鑰。刪除後仍會留在 git 歷史裡。
9. 一次變更只做一件事。不 force push，不在 `main` 上 rebase。

## 任務導引

先判斷工作屬於哪一類，**動手前讀完對應的分冊**。一項工作跨好幾類時，每一份都要讀。

| 要做的事 | 必讀 | 發布路徑 |
|---|---|---|
| 新增、修改、翻譯、排程、刪除文章 | [`authoring/agents/articles.md`](authoring/agents/articles.md) | 日常內容 |
| 新增行動紀錄 | [`authoring/agents/pages.md`](authoring/agents/pages.md)〈行動紀錄〉 | 日常內容 |
| 改頁面文案、新增頁面、改頁首頁尾、SEO、PWA、贊助跳轉頁 | [`authoring/agents/pages.md`](authoring/agents/pages.md) | 看改到的檔案 |
| 更新外籍移工事實查核 | [`authoring/agents/fact-check.md`](authoring/agents/fact-check.md) | 日常內容 |
| 新增每月帳目 | [`authoring/finances.md`](authoring/finances.md) | 日常內容 |
| 改 HTML 結構、元件、表單、表格、圖片、連結 | [`authoring/agents/accessibility.md`](authoring/agents/accessibility.md) | 看改到的檔案 |
| 改 CSS、色票、品牌素材、分享圖 | [`authoring/agents/design.md`](authoring/agents/design.md) 與 `accessibility.md` | 多半走 PR |
| commit、發布、開 PR、解衝突、處理 hook 或 CI 錯誤 | [`authoring/agents/publishing.md`](authoring/agents/publishing.md) | |

給人類維護者的細節指引是 `CONTRIBUTING.md`，內容與本檔及分冊重疊。網站全貌、定期維護、外部服務、故障排除與交接寫在 `MAINTENANCE.md`。

## repo 結構

```text
*.html                   中文公開頁與 404.html
en/、ja/                 英文、日文的對應頁面
articles/                中文文章；譯文在 en/articles/、ja/articles/
fact-check/              每條查核說法的專屬頁（產物），另有 en/、ja/ 版
oen/、oen-link/          贊助跳轉頁，連到 OEN 付款頁
discord/、dc/            Discord 跳轉頁，連到社群邀請連結
assets/css/style.css     唯一的樣式表，色票 token 在檔案頂端
assets/js/               每支程式負責一項功能，沒有框架或打包
assets/img/              articles/ 文章圖、og/ 與 fact-check/ 分享圖（產物）、brand/、frames/、roles/、icons/
data/                    articles.json、finances.json（來源）；fact-check-og.json（產物雜湊）
authoring/               產生、檢查與發布腳本
authoring/partials/      頁首、頁尾、閱讀設定的來源，分 zh、en、ja
authoring/og/            分享圖範本，custom/ 是單篇文章的專屬範本
authoring/agents/        本檔的分冊
scripts/                 名錄登錄表轉文章原稿
.githooks/、.github/     本機 hooks、CI、排程公開
```

共用程式庫有四支：`i18n.py`（語系、網址、介面文字）、`articles_lib.py`（文章欄位、分類、分享圖雜湊）、`claims_lib.py`（查核說法）、`finances_lib.py`（帳目）。同一項定義只放一處，新增介面文字時先找這裡。

## 來源與產物

左欄的內容不要手改，改中間的來源再執行腳本。「自動」指 pre-commit 會執行並加入這次 commit。

| 產物 | 唯一來源 | 腳本 | 何時執行 |
|---|---|---|---|
| 頁首、頁尾、閱讀設定、語言切換器：`<!--shared:…-->` | `authoring/partials/{zh,en,ja}/` | `build-shared.py` | 暫存區有片段檔時自動 |
| 文章列表、分類篩選、首頁最新文章、相關文章、上下篇、文章 hreflang：`<!--lists:…-->`、`<!--articlenav:…-->`、`<!--alternates:…-->` | `data/articles.json`，專題在 `i18n.py` 的 `topics` | `build-lists.py` | 自動 |
| 帳目卡片：`<!--lists:finance…-->` | `data/finances.json` | `build-lists.py` | 自動 |
| 社員數：`<!--members:…-->` | Discord 邀請連結 | `build-members.py` | 自動，連不上只警告 |
| `feed.xml` | `data/articles.json` 與 `articles/*.html` | `build-feed.py` | 自動 |
| `sitemap.xml` | 各頁內容、robots 與 git 歷史 | `build-sitemap.py` | 自動 |
| `[en/\|ja/]fact-check/*.html` | 三語 `migrant-fact-check.html` 的卡片 | `build-claims.py` | 自動 |
| `assets/img/og.jpg` | `authoring/og/card.html` | `build-og.py` | 手動 |
| `assets/img/og/[<語系>/]<slug>.jpg` | 標題、分類與 `authoring/og/` 的範本 | `build-og.py --articles` | 暫存區有 `articles.json` 或 `article-card.html` 時自動，改其他範本要手動 |
| `assets/img/fact-check/[<語系>/]<id>.jpg` | 說法卡片、`fact-check-card.js`、`claim-card.html` | `build-og.py --claims` | 專區頁或繪圖程式有變更時自動 |

- 分享圖需要本機 Chrome 與 macOS 的 `sips`，CI 沒有這些工具，產物必須一起提交。
- 文章頁 `articles/*.html` **不是**產物。`md2article.py` 只用來第一次產生頁面，上架後以 HTML 為準，重跑會蓋掉手改的內容。
- 頁面沒有樣板。不要憑記憶重新產生整頁，會蓋掉站長直接在 HTML 改的文案。所有頁面都要改的地方（例如 `<head>` 的 meta）用一次性的 Python 腳本批次取代，再跑 `check.py`。

## 常用命令

從 repo 根目錄執行。

```bash
python3 authoring/serve.py 8000        # 本機預覽，照 GitHub Pages 解析不帶 .html 的網址
python3 authoring/check.py             # 唯一的測試，一次列出所有錯誤，不能只跑單一節
python3 authoring/build-shared.py      # 改片段檔後同步到各頁
python3 authoring/build-lists.py       # 列表、上下篇、相關文章、帳目
python3 authoring/build-feed.py        # 訂閱源
python3 authoring/build-claims.py      # 查核說法專屬頁
python3 authoring/build-sitemap.py     # sitemap
python3 authoring/build-og.py          # 全站分享圖，並補過期的文章圖
python3 authoring/md2article.py 原稿.md --images 圖片資料夾   # 第一次產生文章頁
python3 authoring/publish-scheduled.py --dry-run             # 查看排程文章的狀態
python3 authoring/resolve-generated.py                       # PR 與 main 衝突時，解決產物衝突並 commit
bash authoring/ship.sh "type(scope): 描述"                   # 發布並上線
bash authoring/sync.sh                                       # 本機與 GitHub 對齊
```

- `build-shared.py`、`build-lists.py`、`build-feed.py`、`build-claims.py` 加 `--check` 只檢查產物是否最新，不改檔案。其他腳本**不要**用 `--check` 或 `--help` 試探，有些會直接執行。
- 預覽不能用 `python3 -m http.server`（站內連結不帶 `.html`，會 404），也不能用 `file://` 開啟。
- `serve.py` 只接受埠號，永遠以腳本所在的 repo 為根目錄。

## 寫程式的共同規則

`check.py` 會驗證大部分項目，細節在 `accessibility.md`、`design.md` 與 `pages.md`。

- **HTML**：不用 `style=`、`<style>`、行內 `<script>` 或行內事件屬性。樣式放 `style.css`，程式放 `assets/js/`。
- **網址**：檔案是 `about.html`，站內連結寫 `/about`、`/en/about`、`/articles/<slug>`，首頁寫 `/`、`/en/`。一律用 `/` 開頭的絕對路徑，不帶 `.html`。
- **CSS**：顏色用 token（`var(--…)`），`font-size` 用 rem。不得移除焦點框或禁止選取文字。
- **字體**：只用系統字體。
- **JavaScript**：沒有 JS 時內容仍要完整可讀，互動元件預設 `hidden`，由程式顯示。除了 `prefs.js` 同步載入，其他都用 `defer`，只在需要的頁面載入。
- **隱私**：程式不得連外或儲存資料。例外只有 `prefs.js`（閱讀設定存在 `localStorage`）與 `comments.js`（只連 giscus.app，讀者接近留言區才載入）。新增 JS 檔時，要把它加進 `check.py` 的載入許可與隱私檢查。
- **介面文字**：三語字串放在 `i18n.py` 或元件的 `data-*` 屬性，不寫死在 JS（既有的 `prefs.js` 除外）。
- 新增第三方服務、儲存行為或離線快取前，先取得站長同意，並先改三語隱私說明（`accessibility.html#privacy`）與 README。
- Python 只用標準函式庫，CI 是 Python 3.12。

## 內容守則

以下是站長明確做過的決定，`check.py` 大多擋不到。

### 不可改動的文字

- **綱領**：首頁的定位句與四點主張、三語 `positions.html`「我們的立場」全文。一字不改照登，只能為版面斷行，不要改寫、刪減或新增句子。
- **社群秩序**（`about.html#order`）：「管理員依本社群的綱領維持秩序。當社員的言行讓其他社員，特別是障礙者與性少數，無法安心參與時，管理員會介入處理，必要時可將其移出社群。」不要改寫成其他規則。
- **歡迎對象**的措辭是「當事人優先」：歡迎各種程度的身心障礙者、任何性別與性傾向的人，健全者與異性戀者可以加入，但以當事人的需求為優先。不要寫成「不歡迎」。

### 不可出現的內容

- **「捍衛全台學權行動」**（社群所屬的團體）不得出現在網站上，包含 JSON-LD。活動只寫社群自己的參與。唯一例外是〈站出來！爭取家務移工合理薪資與休假權益〉（`articles/migrant-care-workers-rally.html` 與譯文頁）的聲援單位名單與圖卡，比照其他團體列名，不註明與社群的關係。
- 不列出創辦人，也不寫簡介，範圍包括關於頁、頁尾、首頁文案與 JSON-LD。文章署名不受限。
- 不列社員名單，不放社員的私訊或 Discord 截圖。
- 無障礙聲明不得宣稱沒有做過的認證或實機測試。

### 照片與示意圖

- 可以放現場照片，但人臉與其他可辨識個人的特徵**必須先模糊處理**。照片要有替代文字、尺寸與圖說。
- 說明社群設計（例如身分組）時用**重畫的示意圖**，不用站長或社員的截圖。圖中不得出現真實社員的選擇、頭像或政黨名稱，圖說標明「示意圖」，正文要有同樣內容的文字。
- 所有繪師皆不接受 AI 二次創作，不要用 AI 改作繪師作品。

### 文字風格

- 內容與介面文字使用臺灣繁體中文，語氣認真正式。英文頁與日文頁使用該語言。
- 使用全形標點，中文與英數之間加半形空格，引號用「」。
- 作者可用筆名，沒填就是社群名義。未經本人同意不寫社員真名。

### 授權

網站原始碼採 MIT（`LICENSE`）。文章採 CC BY-NC-ND 4.0，著作權屬作者，社群名義的文章屬社群。綱領、標誌、品牌素材與各頁文案保留所有權利。授權範圍寫在 README「授權」、頁尾（三語 `authoring/partials/*/footer.html`）與投稿指引「文章的授權」，改授權時三處一起改，並取得已刊出文章作者的同意。

## 工作流程

1. `git status`，確認目前分支與站長未提交的修改。
2. 依〈任務導引〉讀分冊，再看既有頁面或資料裡最接近的寫法，照著做。
3. 修改來源，執行對應腳本。
4. 執行 `python3 authoring/check.py`，直到通過。
5. 看得見的變更要在本機預覽，三語都看。改版面或互動時，另外檢查深色、高對比、字級最大與 320px 寬，並用鍵盤走一遍。`check.py` 通過不代表畫面正確。
6. 回報改了什麼、檢查結果，以及沒有驗證的部分。
7. 被要求發布時，依 `publishing.md` 選擇路徑。

發布路徑依變更的檔案決定，判斷規則在 `authoring/structural.sh`：

- **日常內容**（文章、行動紀錄、帳目、文案、社員數、產物、分享圖）：直接 commit 到 `main` 並推送。
- **結構性變更**：走分支、PR 與 CI，再 squash merge。範圍是 `assets/css/`、`assets/js/`、`authoring/`（`og/manifest.json` 與 `og/custom/` 除外）、`.githooks/`、`.github/`、`CNAME`、`LICENSE`、`README.md`、`AGENTS.md`、`CLAUDE.md`、`CONTRIBUTING.md`、三語 `accessibility.html`。
- 一次變更同時含兩類時，整包走 PR，或拆成兩次。

## 維護這些文件

- 每次工作都用得到的規則寫在本檔，只在特定任務用到的寫進分冊，單一工具專用的操作寫進該工具的入口檔。
- **改規則時，`CONTRIBUTING.md` 與 `MAINTENANCE.md` 對應的章節要同步改。** 結構性變更的範圍另外要改 `authoring/structural.sh`。
- 文件與程式不一致時，先查程式的實際行為，再修正文件。
- 會變動的數字（文章篇數、說法條數）不要寫進文件，由程式計算。
