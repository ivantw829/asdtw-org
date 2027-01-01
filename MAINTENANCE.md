# 網站維護手冊

這份手冊說明如何維護福爾摩沙自閉大公社的官方網站 <https://asdtw.org>，寫給接手的維護者，也寫給協助維護的 AI coding agent。第一次接觸這個專案時，從頭讀到第 4 節就能開始修改，其他章節需要時再查。

## 目錄

1. [先知道這幾件事](#1-先知道這幾件事)
2. [網站怎麼運作](#2-網站怎麼運作)
3. [第一次設定電腦](#3-第一次設定電腦)
4. [每次修改的標準流程](#4-每次修改的標準流程)
5. [檔案在哪裡](#5-檔案在哪裡)
6. [哪些內容不能手改](#6-哪些內容不能手改)
7. [常見工作的步驟](#7-常見工作的步驟)
8. [發布與還原](#8-發布與還原)
9. [檢查與測試](#9-檢查與測試)
10. [不能違反的規則](#10-不能違反的規則)
11. [定期維護](#11-定期維護)
12. [外部服務與帳號](#12-外部服務與帳號)
13. [故障排除](#13-故障排除)
14. [交接](#14-交接)
15. [給 AI agent 的補充](#15-給-ai-agent-的補充)
16. [指令速查](#16-指令速查)

## 1. 先知道這幾件事

- **推上 `main` 就是上線。** 沒有測試站，也沒有另外的發布按鈕。
- 網站是手寫的靜態 HTML，沒有 build 步驟、套件管理或框架。重複的區塊由 `authoring/` 的 Python 腳本寫進頁面，產物和來源一起提交。
- 公開頁有中、英、日三個版本，內容有變動時三個版本都要改。
- 讀者包含身心障礙者與使用輔助科技的人，無障礙與隱私規則不能為了外觀或方便放寬。
- repo 裡的每個檔案都會公開，也會被 GitHub Pages 送上網站，本檔也不例外，所以任何檔案都不要寫入密碼、金鑰或個人資料。
- 日期、人數、金額、地點等事實，沒有人提供就留空或詢問站長，不要推測。

### 各份文件的分工

| 文件 | 內容 | 什麼時候讀 |
|---|---|---|
| `MAINTENANCE.md`（本檔） | 網站全貌、常見工作步驟、定期維護、外部服務、故障排除與交接 | 接手時，或不知道從哪裡開始時 |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | 各項工作的完整細節，寫給人看 | 動手做某項工作時 |
| [`AGENTS.md`](AGENTS.md) 與 [`authoring/agents/`](authoring/agents/) | 同一套規則，依工作分冊，寫給 AI agent | AI agent 每次工作都要讀 |
| [`authoring/finances.md`](authoring/finances.md) | 帳目的資料格式與記帳規則 | 公開每月帳目時 |
| [`README.md`](README.md) | 專案簡介、頁面清單與授權 | 認識專案時 |

規則以 `AGENTS.md` 與分冊為準。文件彼此不一致，或文件與程式不一致時，先查程式的實際行為，再修正文件。

## 2. 網站怎麼運作

一次修改從電腦到讀者眼前，會經過以下步驟：

1. 維護者修改來源檔，例如 `about.html` 或 `data/finances.json`。
2. 執行 `git commit` 時，pre-commit hook 自動更新列表、訂閱源、sitemap 等產物，加入同一個 commit，再執行 `authoring/check.py`，有任何錯誤就擋下。
3. 日常內容直接推上 `main`，結構性變更先開 PR，CI 通過後再合併（分類見第 8 節）。
4. GitHub Pages 偵測到 `main` 有新的 commit，把整個 repo 部署到 `asdtw.org`。

網址與檔案的對應如下，站內連結一律用 `/` 開頭的絕對路徑，不寫 `.html`：

| 檔案 | 網址 |
|---|---|
| `index.html` | `/` |
| `about.html` | `/about` |
| `en/about.html`、`ja/about.html` | `/en/about`、`/ja/about` |
| `articles/<slug>.html` | `/articles/<slug>` |
| `en/articles/<slug>.html` | `/en/articles/<slug>` |
| `fact-check/<id>.html` | `/fact-check/<id>` |
| `404.html` | 所有不存在的網址 |

沒有 JavaScript 時，所有內容仍然完整可讀，篩選、月曆、分享等按鈕由程式啟用後才會出現。讀者的閱讀設定（字級與配色）只存在讀者自己的瀏覽器。全站唯一會連到第三方的地方是文章頁底部的 giscus 留言，讀者捲動到附近才會載入。

## 3. 第一次設定電腦

### 需要的工具

| 工具 | 用途 | 必要性 |
|---|---|---|
| Git | 版本控制 | 必要 |
| Python 3.12 以上 | 所有產生與檢查腳本，只用標準函式庫，不必安裝套件 | 必要 |
| [GitHub CLI](https://cli.github.com/)（`gh`） | `ship.sh` 用來開 PR 與合併 | 發布時需要 |
| Google Chrome 與 macOS 內建的 `sips` | 產生分享圖 | 新增文章、改文章標題或分類、改查核說法時需要 |
| `cwebp` | 把文章圖片轉成 webp | 用 png 或 jpg 圖片發表文章時需要 |

分享圖只能在裝有 Chrome 的 Mac 上產生。用其他系統仍然可以改文案、行動紀錄與帳目，需要重產分享圖的工作則交給有 Mac 的維護者。

在 Mac 上可以用 Homebrew 安裝 `gh` 與 `cwebp`：

```bash
brew install gh webp
```

### 取得原始碼並啟用 hooks

```bash
gh auth login
gh repo clone ivantw829/asdtw-org
cd asdtw-org
git config core.hooksPath .githooks
git config commit.template .gitmessage
git config pull.ff only
git config push.autoSetupRemote true
git config fetch.prune true
```

`core.hooksPath` 一定要設定，少了它，自動更新產物與提交前的檢查都不會執行。提交用的電子郵件請使用 GitHub 提供的 noreply 位址，避免個人信箱留在公開的歷史紀錄裡。

### 確認環境正常

```bash
python3 authoring/check.py
python3 authoring/serve.py 8000
```

第一個指令應該顯示通過。第二個指令會啟動預覽，用瀏覽器開啟 <http://localhost:8000/>，結束時按 Ctrl-C。

預覽只能用 `serve.py`。`python3 -m http.server` 不會解析省略 `.html` 的網址，站內連結會變成 404，直接雙擊 HTML 檔也無法正確載入樣式。

## 4. 每次修改的標準流程

1. 執行 `git status`，確認目前的分支，以及有沒有別人還沒提交的修改。有的話先保留，不要覆蓋或還原。
2. 在 `main` 上執行 `git pull` 取得最新版本。
3. 從第 7 節找到對應的工作，照步驟修改來源檔，三個語系一起改。
4. 執行對應的產生腳本，再執行 `python3 authoring/check.py`，直到通過。
5. 執行 `python3 authoring/serve.py 8000`，打開改過的頁面，中、英、日三版都要看。
6. 依第 8 節發布。
7. 部署完成後打開正式網站確認，看到舊內容時先強制重新整理。

改到版面、樣式或互動時，第 5 步還要檢查深色、高對比、最大字級與 320px 寬的畫面，並且只用鍵盤走完整頁。`check.py` 通過只代表規則沒有違反，畫面仍要親自看過。

## 5. 檔案在哪裡

```text
*.html                     中文公開頁與 404.html
en/、ja/                   英文、日文的對應頁面
articles/                  中文文章；譯文在 en/articles/、ja/articles/
fact-check/                每條查核說法的專屬頁（產物），另有 en/、ja/ 版
oen/、oen-link/            贊助跳轉頁，連到 OEN 付款頁
discord/、dc/              Discord 跳轉頁，連到社群邀請連結
assets/css/style.css       唯一的樣式表，色票在檔案頂端
assets/js/                 每支程式負責一項功能
assets/img/                圖片；og/ 與 fact-check/ 是產生的分享圖
data/articles.json         文章資料（來源）
data/finances.json         帳目資料（來源）
authoring/                 產生、檢查與發布腳本
authoring/partials/        頁首、頁尾、閱讀設定的來源，分 zh、en、ja
authoring/og/              分享圖範本
authoring/agents/          AI agent 的分冊
scripts/                   倡議者名錄登錄表轉文章原稿
.githooks/                 提交與推送前的檢查
.github/                   CI、排程公開、issue 與 PR 範本
manifest.webmanifest       安裝到手機主畫面的設定，三語各一份
feed.xml、sitemap.xml      訂閱源與網站地圖（產物）
robots.txt、CNAME          搜尋引擎設定、自訂網域
```

`CNAME` 存放網域名稱，腳本也用它組出完整網址，刪掉或改錯會讓網站無法從 `asdtw.org` 開啟。`.nojekyll` 是空檔案，用途是讓 GitHub Pages 原樣送出檔案，也不要刪除。

### 共用的定義

| 想改什麼 | 檔案 |
|---|---|
| 語系、公開頁清單、介面文字、分類譯名、專題 | `authoring/i18n.py` |
| 文章欄位、分類、相關文章的計分 | `authoring/articles_lib.py` |
| 查核說法的主題、判定與發言者 | `authoring/claims_lib.py` |
| 帳目類別與計算方式 | `authoring/finances_lib.py` |
| 哪些檔案算結構性變更 | `authoring/structural.sh` |

同一項定義只放一處。新增介面文字或設定之前，先到這些檔案找有沒有現成的。

## 6. 哪些內容不能手改

HTML 裡有一些成對的註解標記，例如 `<!--shared:header-->` 到 `<!--/shared:header-->`。標記之間的內容由腳本覆寫，手改會在下次執行時消失，`check.py` 也會報錯。要改這些內容，請改下表的來源：

| 看到的內容 | 要改的來源 | 腳本 |
|---|---|---|
| 頁首、頁尾、閱讀設定（`shared:`） | `authoring/partials/{zh,en,ja}/` | `build-shared.py` |
| 文章列表、分類篩選、首頁最新文章、相關文章、上下篇（`lists:`、`articlenav:`） | `data/articles.json` | `build-lists.py` |
| 帳目卡片（`lists:finance…`） | `data/finances.json` | `build-lists.py` |
| 社員數（`members:`） | Discord 邀請連結回傳的人數 | `build-members.py` |
| `feed.xml` | `data/articles.json` 與 `articles/*.html` | `build-feed.py` |
| `sitemap.xml` | 各頁內容與 git 歷史 | `build-sitemap.py` |
| `fact-check/` 的頁面（三語） | 三語 `migrant-fact-check.html` 的卡片 | `build-claims.py` |
| 全站分享圖 `assets/img/og.jpg` | `authoring/og/card.html` | `build-og.py` |
| 文章分享圖 `assets/img/og/` | 文章標題、分類與 `authoring/og/` 的範本 | `build-og.py --articles` |
| 查核分享圖 `assets/img/fact-check/` | 查核卡片、`fact-check-card.js` 與 `claim-card.html` | `build-og.py --claims` |

腳本都放在 `authoring/`，用 `python3 authoring/<腳本>` 執行。pre-commit 會自動執行其中大部分，全站分享圖、`custom/` 的專屬範本與譯文範本 `article-card-i18n.html` 有變更時，則要自己執行 `build-og.py`。

文章頁 `articles/*.html` 雖然最初由腳本產生，上架後就以 HTML 為準，可以直接修改。

## 7. 常見工作的步驟

每項工作只列出必要步驟，完整細節見各小節最後列出的文件。

### 改頁面上的文字

1. 修改根目錄、`en/` 與 `ja/` 的同名檔案。
2. 改到 `<title>` 或 description 時，同一頁的 `og:title`、`twitter:title`、`og:description`、`twitter:description` 要一起改成相同內容。
3. 首頁的定位句與四點主張、「我們的立場」全文，以及關於頁的社群秩序是定稿文字，一字不改。

### 改頁首、頁尾或導覽

1. 修改 `authoring/partials/{zh,en,ja}/` 的 `header.html`、`footer.html` 或 `prefs.html`。
2. 執行 `python3 authoring/build-shared.py`，腳本會寫進每一頁。
3. 這是結構性變更，要走 PR。

### 發表新文章

1. 參考 `authoring/article-sample.md` 寫 Markdown 原稿。開頭的欄位至少要有 `title`、`slug`、`date`、`category`、`tags`、`summary` 與 `lead`。
2. 產生文章頁，腳本會一併轉換圖片、產生分享圖並更新列表：

   ```bash
   python3 authoring/md2article.py 原稿.md --images 圖片資料夾
   ```

3. 預覽 `/articles/<slug>` 與 `/articles`，並打開 `assets/img/og/<slug>.jpg` 確認標題沒有被截斷。
4. 發布，訊息寫成 `content(article): 新增〈標題〉`。

分類只有行動記事、社群公告、議題觀點與技術教學四種。`slug` 是網址的一部分，上架後不要更改。原稿不放進 repo。現場照片的人臉必須先模糊處理。

原文上架後才能加英文或日文譯文。另寫一份原稿，`slug` 與原文相同，加上 `lang: en` 或 `lang: ja`，再執行同一支腳本。

細節見 [`authoring/agents/articles.md`](authoring/agents/articles.md) 與 `CONTRIBUTING.md` 4.1 節。

### 修改已上架的文章

1. 直接改 `articles/<slug>.html`，有譯文時一起改譯文頁。不要用 `md2article.py --force`，它會覆蓋整頁，手改的內容都會消失。
2. 標題、摘要、分類、標籤、閱讀時間或更新日期有變時，同步修改 `data/articles.json`。
3. 標題或分類有變時，執行 `python3 authoring/build-og.py <slug>` 重產分享圖，並更新頁面裡分享圖網址的 `?v=` 版本。
4. 執行 `build-lists.py`、`build-feed.py` 與 `check.py`。

### 排程公開文章

1. 在原稿加上 `publishAt: 2027-02-01T09:00`（臺灣時間，日期要與 `date` 相同），照新文章的步驟產生並發布。文章會先以草稿上線，不出現在列表、sitemap 與訂閱源。
2. 到期後由 GitHub Actions 的「排程公開文章」改成公開。
3. 公開後在自己的電腦執行 `bash authoring/sync.sh`，取得自動產生的 commit。

草稿的網址仍然開得到，不要放敏感內容。查看排程狀態用 `python3 authoring/publish-scheduled.py --dry-run`。觸發機制與延遲時間見第 12 節。

### 刪除文章

1. 先搜尋其他頁面有沒有連到這篇文章，有的話先改掉。
2. 刪除原文頁、譯文頁，以及 `data/articles.json` 裡的那一筆。
3. 依序執行：

   ```bash
   python3 authoring/build-og.py --articles
   python3 authoring/build-lists.py
   python3 authoring/build-feed.py
   python3 authoring/build-sitemap.py
   python3 authoring/check.py
   ```

### 新增行動紀錄

1. 在三語 `actions.html` 的時間軸 `<ol class="timeline">` 最上方複製一個 `<li>`，改成新行動的內容，三語使用相同的 `id`。
2. 三語的場次總數各加一。
3. 更新三語首頁「最近的行動」。這裡固定列最新三場，新的放最上面，最舊的移除。
4. 預覽三語的行動紀錄頁與首頁。月曆會自動讀取時間軸，不必另外更新。
5. 發布，訊息寫成 `content(actions): 新增〈行動名稱〉紀錄`。

### 公開每月帳目

1. 向站長或財務負責人取得當月的收支、墊款與資產資料。
2. 在 `data/finances.json` 最後面新增一個月。月份必須連續，`opening` 必須等於上個月的月底數字。
3. 執行 `build-lists.py` 與 `check.py`。月底數字由腳本計算，登錄 12 月後會自動產生全年結算卡片。
4. 預覽三語 `/finances`，展開明細逐筆對照原始資料。
5. 發布，訊息寫成 `content(finance): 公開 2027 年 1 月帳目`。

不寫贊助者與代墊者的姓名，也不放帳號、收據或轉帳截圖。格式與記帳規則見 [`authoring/finances.md`](authoring/finances.md)。

### 更新外籍移工事實查核

1. 先確認同一則說法有沒有卡片。已經有的，在「常見於」補上發言者與日期，結論有變才改判定與說明。沒有的才新增卡片。
2. 三語 `migrant-fact-check.html` 一起改，`id`、主題與判定必須相同，並更新頁首的最後更新日期與條數。
3. 數字、判定與來源照查核原文，不另做查核。
4. 「常見於」沒有寫年份的日期一律視為 2026 年，2027 年起的日期要寫成 `2027/1/3`。
5. 執行 `build-claims.py`、`build-og.py --claims`、`build-sitemap.py` 與 `check.py`，再打開預覽圖確認文字沒有超出版面。

出現新的發言者時，要先在 `authoring/claims_lib.py` 登錄，這是結構性變更，整包走 PR。細節見 [`authoring/agents/fact-check.md`](authoring/agents/fact-check.md)。

### 新增頁面

1. 複製性質最接近的頁面到根目錄、`en/` 與 `ja/`，保留完整的 `<head>`、三組 `shared:` 標記與切頁轉場元素。
2. 在 `authoring/i18n.py` 登錄。要放進主要導覽的加到 `NAV_PAGES`，並修改三語 `header.html`。其他的加到 `PUBLIC_PAGES`，並放進三語 `footer.html`。
3. 在三語 `sitemap.html` 的「網站架構」與 `README.md` 的頁面表各加一項。
4. 把代表頁面加進 `.github/a11y/scan.cjs` 的 `PAGES`。
5. 執行 `build-shared.py`、`build-sitemap.py` 與 `check.py`，再走 PR 發布。

`<head>` 的必要內容見 [`authoring/agents/pages.md`](authoring/agents/pages.md)。

### 改樣式、配色或互動程式

1. 樣式只改 `assets/css/style.css`，顏色用頂端的 token，字級用 rem。
2. 深色與高對比各有兩份色票，一份給讀者手動選擇，一份跟隨系統設定，兩份要改成相同的值。
3. 新增 JavaScript 檔時，要加進 `check.py` 的載入許可與隱私檢查，程式不得連外或儲存資料。
4. 這些都是結構性變更，要走 PR。規則見 [`authoring/agents/design.md`](authoring/agents/design.md) 與 [`authoring/agents/accessibility.md`](authoring/agents/accessibility.md)。

### 更換 Discord 邀請連結

邀請連結出現在全站大部分頁面，社員數腳本也從首頁的連結讀取邀請碼，漏改會讓讀者點到失效的連結。

1. 取得不會過期的新連結，用 `git grep -l "discord.gg/"` 列出所有用到的檔案。
2. 用一次性的腳本取代 HTML、`authoring/partials/` 與 `README.md` 裡的舊連結，包含 `discord/` 與 `dc/` 兩個跳轉頁。
3. 執行 `build-shared.py`、`build-members.py`、`build-claims.py`、`build-feed.py` 與 `check.py`，再搜尋一次舊的邀請碼，確認沒有遺漏。
4. 走 PR 發布。

### 更換贊助方案或付款網址

三語 `sponsor.html`、`oen/`（每月定期定額）與 `oen-link/`（單次贊助）要一起改，包含跳轉頁的說明與各自的 `og.jpg`。付款網址必須由站長提供。官方網址或付款方式有變時，另外檢查三語 `anti-fraud.html`。

`check.py` 不檢查 `oen/`、`oen-link/`、`discord/` 與 `dc/`，改完要自己點過每個連結。

## 8. 發布與還原

### 先判斷變更的類型

| 類型 | 範圍 | 發布方式 |
|---|---|---|
| 日常內容 | 文章、行動紀錄、帳目、頁面文案、產物與分享圖 | 直接推上 `main` |
| 結構性變更 | `assets/css/`、`assets/js/`、`authoring/`（`og/manifest.json` 與 `og/custom/` 除外）、`.githooks/`、`.github/`、`CNAME`、`LICENSE`、`README.md`、`AGENTS.md`、`CLAUDE.md`、`CONTRIBUTING.md`、三語 `accessibility.html` | 分支、PR、CI 通過後 squash merge |

一次變更同時含兩類時，整包走 PR。判斷規則寫在 `authoring/structural.sh`，hook 與發布腳本都使用同一份。

### 一鍵發布

```bash
bash authoring/ship.sh "content(actions): 新增某某行動紀錄"
```

腳本會自動判斷類型。日常內容直接推上 `main`，結構性變更則開分支與 PR，CI 通過後自動合併。兩種情況最後都會上線。

執行前一定要先看 `git status`，因為 `ship.sh` 會把工作區所有未提交的修改一起發布。

### 只開 PR，不自動合併

```bash
git switch -c docs/<名稱>
git add <檔案>
git commit
git push -u origin HEAD
gh pr create
```

### Commit 訊息

格式是 `type(scope): 描述`，描述最多 72 字，不加句號。type 只能用 `feat`、`fix`、`content`、`docs`、`style`、`refactor`、`perf`、`chore`、`ci`、`revert`。PR 標題使用相同格式，合併後會成為 `main` 上的 commit 訊息。

### 還原

```bash
git revert <commit>
```

日常內容還原後可以直接推上 `main`，結構性變更走 PR。不要 force push，也不要在 `main` 上 rebase。

網站壞掉、必須立刻修復結構性檔案時，站長可以用 `ALLOW_MAIN_COMMIT=1` 與 `ALLOW_MAIN_PUSH=1` 略過限制，事後要補 PR 或 issue 說明。

## 9. 檢查與測試

`python3 authoring/check.py` 是唯一的自動測試，會一次列出所有錯誤。檢查範圍包含：

- 頁面結構、標題層級、語系標示、替代文字、表格與表單
- 色票對比（文字 7:1 以上、介面元件 3:1 以上）與字級單位
- 站內連結與錨點、導覽、sitemap、meta 與結構化資料
- 文章、查核說法與帳目的資料格式，以及三語是否一致
- 產物是不是最新，分享圖是否存在
- 程式有沒有連到外部或儲存資料

同一支程式會在三個時機執行：提交前、推上 `main` 前，以及 CI。

CI（`.github/workflows/ci.yml`）有三項工作。`check` 與 `pr-title` 沒通過就不能合併。`a11y` 用瀏覽器實測代表頁面，目前是試行，失敗不會擋合併，但出現的問題仍要處理。

以下項目自動檢查查不到，需要人工確認：

- 只用鍵盤能不能完成所有操作，焦點順序是否合理
- 320px 寬、最大字級、深色與高對比的畫面
- 外語片段有沒有標示 `lang`，圖片裡的資訊在正文有沒有對應的文字
- 外部連結是否仍然有效
- 分享圖上的文字有沒有截斷或缺字

沒有實際用螢幕閱讀器測過，就不要在任何地方寫「已測試」。

## 10. 不能違反的規則

完整內容見 `AGENTS.md`〈內容守則〉與 `CONTRIBUTING.md` 第 7 節，以下是最容易誤觸的部分。

### 隱私

- 不使用 Cookie、分析或追蹤工具，不載入外部字體、CDN 或腳本。唯一例外是文章頁的 giscus 留言。
- 新增第三方服務、儲存行為或離線快取之前，先取得站長同意，並先修改三語隱私說明（`accessibility.html#privacy`）與 `README.md`。
- 社員數只能由維護者的電腦取得後寫進 HTML，不能改成讓讀者的瀏覽器連到 Discord。
- 不刊登社員名單、真名、聯絡方式、私訊或 Discord 截圖。現場照片的人臉與其他可辨識特徵要先模糊處理。

### 內容

- 定稿文字一字不改，範圍見第 7 節「改頁面上的文字」。
- 網站不列出創辦人，也不得出現社群所屬團體的名稱。名稱與唯一的例外記在 `AGENTS.md`，`check.py` 會擋下。
- 歡迎對象的措辭是「當事人優先」，不要寫成不歡迎健全者或異性戀者。
- 不宣稱沒有取得的認證，也不宣稱沒有做過的測試。
- 所有繪師皆不接受 AI 二次創作，不要用 AI 改作繪師的作品。

### 授權

原始碼採 MIT，文章採 CC BY-NC-ND 4.0，綱領、標誌、品牌素材與各頁文案保留所有權利。修改授權時，`README.md`、三語頁尾與投稿指引要一起改，並取得已刊出文章作者的同意。

## 11. 定期維護

| 頻率 | 工作 |
|---|---|
| 每次發布後 | 打開正式網站確認，並查看 GitHub Actions 有沒有失敗 |
| 有文章排程時 | 到期後確認文章已經公開 |
| 每週 | 查看 issue、PR、文章留言（GitHub Discussions）與 <info@asdtw.org> 的來信 |
| 每月 | 公開上個月帳目，處理 Dependabot 更新 GitHub Actions 版本的 PR |
| 每季 | 檢查求助資源頁的電話、服務時間與連結，確認 Discord 邀請連結、贊助頁與名錄的連結有效 |
| 每季 | 抽查代表頁面的鍵盤操作、最大字級、高對比與 320px 寬，處理 CI `a11y` 工作列出的問題 |
| 每年 | 續約網域、更換 `PUBLISH_TOKEN`（見第 12 節），並檢視隱私說明與無障礙聲明是否符合現況 |

每季與每週的頻率是建議值，可以依人力調整。求助資源頁的資訊過期可能耽誤需要幫助的人，人力不足時請優先檢查這一頁。

CI 使用的 `playwright-core` 與 `@axe-core/playwright` 版本寫在 `.github/workflows/ci.yml`，Dependabot 不會更新。升級時先在本機執行一次，做法見 `authoring/agents/accessibility.md`〈瀏覽器實測〉。

## 12. 外部服務與帳號

密碼、token 與帳號持有人不寫在 repo 裡，需要時詢問站長。

| 服務 | 用途 | 出問題時的影響 |
|---|---|---|
| GitHub（`ivantw829/asdtw-org`） | 原始碼、Pages 代管、CI、issue、Discussions | 網站無法更新或無法開啟 |
| Spaceship | `asdtw.org` 網域註冊，目前到期日是 2027 年 11 月 11 日 | 過期後網站與電子郵件都會失效 |
| Cloudflare | 網域的 DNS 與 `@asdtw.org` 收信 | 網域無法解析，收不到信 |
| Discord | 社群本體，也是社員數的來源 | 邀請連結失效，社員數停止更新 |
| giscus | 文章留言，內容存在本 repo 的 Discussions「文章留言」分類 | 留言區無法載入，文章不受影響 |
| OEN（`asdtw.oen.tw`） | 線上贊助付款頁 | 無法線上贊助 |
| 數位發展部 | 無障礙網站標章 | 標章狀態與頁尾圖示不符 |

### GitHub 的設定

- Pages 從 `main` 分支的根目錄部署，自訂網域是 `asdtw.org`，強制使用 HTTPS，憑證由 GitHub 自動更新。
- 只允許 squash merge，合併後自動刪除分支。
- `main` 要求 PR 通過 `check` 與 `pr-title`、分支包含最新的 `main`，並禁止 force push。管理員可以繞過這些限制，直接推送日常內容時會看到「Bypassed rule violations」，這是正常訊息。
- 重新建立 repo 設定時，執行 `bash authoring/setup-github.sh`。這個指令會修改 GitHub 設定，只由站長執行。

### 排程公開的觸發方式

排程公開有三種觸發方式，任何一種執行後都會公開所有到期的文章，重複執行沒有影響：

1. 站長的 Mac 每 15 分鐘檢查一次，有到期文章才觸發。這支定時器由 launchd 執行，名稱是 `com.ivantw829.asdtw-publish-trigger`，不在 repo 裡，Mac 關機或睡眠時不會執行。
2. GitHub 內建的排程。設定是每 15 分鐘一次，實際上會延遲很久，2026 年 12 月下旬的紀錄是每隔約 4 到 11 小時才執行一次，只能當成備援。
3. 手動執行。到 GitHub 的 Actions →「排程公開文章」→ Run workflow，需要準時公開時用這個方式。

自動推送需要 repo secret `PUBLISH_TOKEN`，它是站長的 fine-grained personal access token，只授權這個 repo，權限是 Contents: Read and write。token 最長一年要更換一次。更換後手動執行一次 workflow，會順便驗證寫入權限。

## 13. 故障排除

| 狀況 | 可能原因 | 處理方式 |
|---|---|---|
| 推送後網站沒有更新 | 部署還沒完成，或瀏覽器使用快取 | 到 Actions 查看 `pages-build-deployment`，完成後強制重新整理 |
| 整個網站無法開啟 | 網域過期、DNS 設定被改、`CNAME` 被刪，或 GitHub 故障 | 依序檢查 GitHub Status、repo 的 Settings → Pages、Cloudflare 的 DNS 與 Spaceship 的網域狀態 |
| 預覽時站內連結都是 404 | 使用了 `python3 -m http.server` | 改用 `python3 authoring/serve.py 8000` |
| 改了 CSS 卻沒有變化 | 瀏覽器快取 | 強制重新整理，或在樣式表網址後面加上 `?v=1` |
| 手改的內容不見了 | 改到標記之間的產物 | 依第 6 節改來源，再執行腳本 |
| commit 被擋，顯示「結構性變更要走 PR」 | 在 `main` 上改了結構性檔案 | 用 `git switch -c <type>/<名稱>` 開分支後再提交 |
| commit 被擋，顯示訊息格式不符 | type 拼錯，或描述太長 | 依第 8 節修改。中文描述在 72 字內仍被擋時，是終端機沒有設定 `LANG`，長度以位元組計算，可以先執行 `export LANG=zh_TW.UTF-8` |
| `check.py` 說產物過期 | 改了來源但沒有執行腳本 | 執行錯誤訊息指出的腳本 |
| `check.py` 說分享圖過期 | 標題、分類或範本改過 | 在有 Chrome 的 Mac 上執行 `build-og.py --articles` 或 `--claims` |
| 出現「社員數未更新」 | 電腦離線、Discord 限流或邀請連結失效 | 不影響提交。持續出現時檢查邀請連結 |
| PR 與 `main` 衝突 | 兩邊都更新了列表、feed 或 sitemap | 在 PR 分支執行 `python3 authoring/resolve-generated.py`，再執行 `git push` |
| 排程文章沒有公開 | 定時器沒有執行、token 過期，或草稿提示的文字被改過 | 查看 Actions 的錯誤訊息，處理後手動執行 workflow |
| 留言區無法載入 | giscus 故障，或讀者的瀏覽器阻擋第三方內容 | 留言區有連到 GitHub Discussions 的備用連結，等待服務恢復 |

### 誤傳了敏感資料

刪除檔案後再提交，舊內容仍然留在 git 歷史裡，任何人都看得到。請依下列順序處理：

1. 金鑰或 token 立刻撤銷並重新產生。
2. 從目前的版本移除內容並發布，讓網站停止顯示。
3. 通知站長，由站長決定是否清除歷史紀錄，以及是否聯絡受影響的人。不要自行改寫歷史或 force push。

## 14. 交接

交接前，原維護者與接手的人一起確認以下項目：

- [ ] 接手的人有 GitHub repo 的權限，並已啟用兩步驟驗證
- [ ] 接手的人已完成第 3 節的設定，能執行 `check.py` 與預覽
- [ ] Spaceship、Cloudflare、Discord、OEN 與 `info@asdtw.org` 收信都有人負責，續約通知寄得到
- [ ] `PUBLISH_TOKEN` 由新的負責人重新建立，舊的 token 已撤銷
- [ ] 排程公開的定時器已移到新負責人的 Mac，或約定改用手動執行
- [ ] 品牌識別原始檔與設計規格書已移交，這些檔案不在 repo 裡
- [ ] 帳目的原始資料與財務負責人的聯絡方式已移交
- [ ] `.github/CODEOWNERS` 與 `authoring/setup-github.sh` 裡的 GitHub 帳號已更新
- [ ] 接手的人實際發布過一次小修改，也練習過一次 `git revert`

repo 改名或移到另一個帳號時，另外要更新 `assets/js/comments.js` 的 giscus 設定、文章頁連到 Discussions 的備用連結，以及 workflow 與定時器裡的 repo 名稱。可以用 `git grep "ivantw829"` 找出所有位置。

## 15. 給 AI agent 的補充

本檔提供全貌，不能取代 `AGENTS.md`。開始工作前依序完成：

1. 讀完 `AGENTS.md`，再依其中的〈任務導引〉讀 `authoring/agents/` 對應的分冊。
2. 執行 `git status`，確認分支與既有的修改。
3. 找到既有頁面或資料裡最接近的寫法，照著做，不要憑記憶重新產生整頁。

工作期間遵守以下界線：

| 可以直接做 | 使用者明確要求才能做 | 不要做 |
|---|---|---|
| 讀檔、修改來源檔、執行產生腳本與 `check.py`、本機預覽 | commit、push、開 PR、合併、執行 `ship.sh`、修改 GitHub 設定 | 編造事實、改寫定稿文字、手改產物、經手 token 或密碼、force push、用 `--no-verify` 略過檢查 |

- 只有 `build-shared.py`、`build-lists.py`、`build-feed.py` 與 `build-claims.py` 支援 `--check`。不要用 `--check` 或 `--help` 試探其他腳本，有些會直接執行。
- 提交後用 `git show --stat` 檢查，因為 hook 會加入社員數與 sitemap 等檔案。
- 回報時寫清楚改了什麼、`check.py` 的結果，以及哪些部分沒有驗證。

### 維護本檔

流程、外部服務或檔案結構改變時，在同一個 PR 更新本檔。規則改變時先改 `AGENTS.md` 或分冊，再同步 `CONTRIBUTING.md` 與本檔。文章篇數、說法條數等經常變動的數字不要寫進來。

## 16. 指令速查

所有指令都從 repo 根目錄執行。

```bash
# 預覽與檢查
python3 authoring/serve.py 8000
python3 authoring/check.py

# 更新產物
python3 authoring/build-shared.py          # 頁首、頁尾、閱讀設定
python3 authoring/build-lists.py           # 文章列表、相關文章、帳目
python3 authoring/build-feed.py            # 訂閱源
python3 authoring/build-claims.py          # 查核說法專屬頁
python3 authoring/build-sitemap.py         # sitemap
python3 authoring/build-members.py         # 社員數
python3 authoring/build-og.py              # 全站分享圖，並補過期的文章圖
python3 authoring/build-og.py --articles   # 只補過期的文章分享圖
python3 authoring/build-og.py --claims     # 只補過期的查核分享圖

# 文章
python3 authoring/md2article.py 原稿.md --images 圖片資料夾
python3 authoring/publish-scheduled.py --dry-run

# 發布與同步
bash authoring/ship.sh "type(scope): 描述"  # 會直接上線
bash authoring/sync.sh                     # 讓本機與 GitHub 一致
python3 authoring/resolve-generated.py     # 解決 PR 與 main 的產物衝突
```
