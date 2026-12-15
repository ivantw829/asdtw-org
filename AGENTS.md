# AGENTS.md

本檔是所有 AI coding agent（Claude Code、Gemini、GitHub Copilot、Cursor 等）在本專案工作的共用規範，也是唯一來源。各工具的入口檔（`CLAUDE.md`、`GEMINI.md`、`.github/copilot-instructions.md`、`.cursor/rules/`）只引用本檔，最多補充該工具專用的操作，不另訂專案規則。

福爾摩沙自閉大公社（Discord 社群）的網站，https://asdtw.org，純靜態 HTML／CSS／JS，部署在 GitHub Pages（repo：`ivantw829/asdtw-org`，`main` 推上去即上線）。沒有 build 步驟、套件管理或測試框架。內容與介面文字一律繁體中文（zh-Hant-TW），語氣認真正式。

本檔與 `CONTRIBUTING.md`（給人類維護者的完整指引）內容重疊；**改規則時兩份要同步改**。

## 開始工作前

- 先看 `git status`，保留使用者已有的修改，不覆蓋或回退無關的變更。
- 先讀 `CONTRIBUTING.md`；工作涉及文章、行動紀錄、無障礙或 SEO 時，讀其中對應的章節。
- 一個變更只處理一件事。除非使用者明確要求，不要 commit、push、開 PR、merge 或修改 GitHub 設定。
- 不加入外部 CDN、Google Fonts、追蹤碼、Cookie、分析工具或其他第三方資源。唯一例外是文章頁的 giscus 留言（`assets/js/comments.js`，只連 giscus.app），已寫進隱私說明；要再加第三方，先改三語的隱私說明（`accessibility.html#privacy`）與 README。
- 不提交社員真名、私人訊息、聯絡方式或可辨識未成年人的資訊。

## 常用命令

```bash
python3 authoring/serve.py 8000    # 本機預覽：照 GitHub Pages 把 /about 對應到 about.html、找不到的網址回網站的 404.html（不能用 python3 -m http.server，站內連結不帶 .html 會 404；也不能開 file://）
python3 authoring/check.py         # 唯一的「測試」：結構、無障礙、連結、色票對比、sitemap。CI 與 pre-commit 都會跑；本身不能只跑單一節，錯誤會一次全列出（產物是否最新可單獨用 build-shared／build-lists／build-feed 的 --check 確認）
node .github/a11y/scan.cjs         # CI 的 a11y 工作：axe-core 瀏覽器實測（代表頁面 × 配色與字級、320px 重排、不得連到 giscus 以外的主機）；試行期不擋合併，本機執行方式見 CONTRIBUTING.md 第 5 節
python3 authoring/build-sitemap.py # 重建 sitemap.xml（含文章、排除 noindex；pre-commit 會自動做並 stage）
python3 authoring/md2article.py 原稿.md [--images 資料夾]  # 第一次產生文章頁（已存在時停止，--force 覆蓋）：Markdown → 文章頁，並登錄 JSON、轉 webp、產分享圖、更新列表／feed／sitemap、跑 check（格式見 authoring/article-sample.md）
python3 authoring/publish-scheduled.py [--dry-run] [--now YYYY-MM-DDTHH:MM]  # 公開到期的排程文章（publishAt）並重建列表／feed／sitemap、跑 check；平常由 GitHub Actions 的 publish-scheduled.yml 執行（GitHub 排程不會觸發，實際由站長 Mac 的定時器以 workflow_dispatch 觸發）
python3 scripts/build_directory.py 回應檔.ods -o neurodiverse-advocates-list.md  # 倡議者名錄登錄表的回應檔（.ods／.csv／.xlsx）→ 名錄文章原稿，再交給 md2article.py；名錄已上架，只在整份重建時用（--force 會蓋掉手改）
python3 authoring/build-shared.py  # 把閱讀設定、頁首、頁尾從 authoring/partials/ 寫進每一頁（改片段檔時 pre-commit 自動）；--check 只檢查
python3 authoring/build-lists.py   # 把文章列表、上下篇（與上線後首頁「最新文章」）靜態寫進 HTML（pre-commit 自動）
python3 authoring/build-feed.py    # 重建 Atom 訂閱源 feed.xml（含全文，取自 articles/*.html；pre-commit 自動）
python3 authoring/build-members.py # 本機向 Discord 取得社員數，寫進首頁與關於頁的 <!--members:…--> 標記（pre-commit 自動；連不上只警告）
bash authoring/ship.sh [--direct|--pr] "type(scope): 描述"  # 一鍵發布：日常內容直推 main；含結構性變更則分支→PR→等 CI→squash merge；最後同步（CO_AUTHOR、PR_BODY 環境變數可選）
bash authoring/sync.sh             # 本機與 GitHub 對齊
python3 authoring/resolve-generated.py  # PR 與 main 衝突時：在 PR 分支上合併最新 main、自動解決產物（列表、feed、sitemap、articles.json 等）的衝突、重建並 commit，之後 git push；真正的內容衝突會列出來交給人
python3 authoring/build-og.py      # 重產分享圖 og.jpg＋過期的文章分享圖（需 Chrome 與 macOS sips；CI 沒有，產物要一併提交）；--articles 只補文章圖、<slug> 只產該篇
```

## 架構

- 十五個公開頁面各有三語版本：預設繁體中文在根目錄（主要導覽八頁 `index.html`、`about.html`、`positions.html`、`actions.html`、`articles.html`、`resources.html`、`sponsor.html`、`accessibility.html`，加上從結構化頁尾與內頁連結的常設公開頁 `faq.html`、`directory.html`、`glossary.html`、`collaborate.html`、`anti-fraud.html`、`finances.html`、`sitemap.html`），英文在 `en/`，日文在 `ja/`；外加根目錄 `404.html`（noindex，不進 sitemap），以及文章頁 `articles/*.html`（原文）與選填的譯文 `en/articles/*.html`、`ja/articles/*.html`（見下方「文章」）。三語設定集中在 `authoring/i18n.py`（語系代碼、站名、分類譯名、日期與人數格式、另開新視窗標示）；`directory.html` 的身份特質篩選按鈕組（`[data-directory-filter]`，預設 `hidden`）由 `assets/js/directory-filter.js`（只在三語 `directory.html` 以 defer 載入）本機操作 DOM 啟用，不連外也不存資料，`check.py` 會驗證。
- **頁首、頁尾、閱讀設定（含頂部右側語言切換器）的唯一來源是 `authoring/partials/{zh,en,ja}/`（`header.html`、`footer.html`、`prefs.html`）**，由 `build-shared.py` 依頁面語系靜態寫進每一頁的 `<!--shared:…-->` 標記之間，並自動為每頁產生指向對應頁面其他語系的語言切換連結（文章頁切向沒有譯文的語系時導向該語系的 `articles.html`，連結內由 `i18n.py` 的 `lang_switch_fallback` 補一句只給報讀器讀的說明、`404.html` 導向各語系首頁）。語言切換器獨立於 `<details data-prefs hidden>` 之外，沒有 JS 時仍可見可用；不自動依瀏覽器語言導向。頁首的 `aria-current="page"` 由腳本依語系公開頁加上，片段檔裡不寫。**改共用區塊只改片段檔，不要改頁面裡標記之間的內容**（會被覆寫）；pre-commit 只在片段檔有變更時自動同步，否則 `check.py` 會報出不一致的頁面。
- 閱讀設定（字級 1–4、配色 system／default／dark／high）：`assets/js/prefs.js` 在 `<head>` 同步載入，把偏好寫到 `<html data-text data-theme>`，存 `localStorage`；面板（`<details>` 預設收合）預設 `hidden`，有 JS 才顯示。選「跟隨系統」（system）時不存配色、移除 `data-theme`；使用者沒手動選時，系統 `prefers-contrast: more` → 高對比、`prefers-color-scheme: dark` → 深色。
- **視覺風格沿用 me.asdtw.org**（奶白紙張、琥珀黃、青綠、墨黑名字標籤、襯線標題、膠囊導覽），但灰字與琥珀褐文字色已加深到 AAA，**不要換回個人站的原色票**。字體只用系統字體，不載入 Google Fonts（隱私）。首頁主視覺 `.hero-art` 是設計師交付的三個 SVG（`assets/img/hero-light/dark/high.svg`，珊瑚紅＋炭灰＋琥珀黃；深色版炭灰換米白；高對比版只有白與黃），以 CSS 背景圖依配色載入，元素 `aria-hidden`；字級調到「特大」以上時隱藏。換圖須符合 `check.py` 第 6 節規格（色票、viewBox `0 0 600 800`、<50KB、無 text／漸層／濾鏡）。
- **品牌素材**（來自品牌識別交件，放 `assets/img/brand/` 與 `assets/img/frames/`）：`lockup-dark.svg`／`lockup-light.svg`（橫式組合，頁尾以背景圖載入，淺色用 dark、深色與高對比用 light）、`lockup-rainbow.svg`（彩虹馬卡龍橫式組合，淺色配色用自帶炭灰底的版本、深色與高對比用 `lockup-rainbow-clear.svg`（去背淺字，淺底看不見），**只能放在 `.badge-pride` 內**，目前僅用於行動紀錄頁）、`banner-coral.svg`／`banner-dark.svg`／`banner-rainbow.svg`（16:9 橫幅，只用於 404 的 `.err-banner`：淺色用 coral、深色與高對比用 dark，滑鼠滑過時淡入 rainbow，沿用 me.asdtw.org 的 404）、`frames/ring.svg`／`frames/band.svg`（頭像框兩款 SVG，供文章內建頭像框合成器載入繪製，文字皆已轉路徑）。分享圖由 `authoring/og/banner-coral.svg` 經 `card.html` 產生。以上裝飾元素一律 `aria-hidden="true"`；**頁首站名維持真文字**，不要改成圖片。`check.py` 第 7 節會驗證這些素材（不得含 text／漸層／濾鏡等、色票限制）。
- **色票只有 `assets/css/style.css` 頂端的 token**。深色與高對比各有兩份（`[data-theme=…]` 按鈕版與 media query 系統版），改色必須兩處一起改；高對比的元件規則（`:root[data-theme="high"] …`，如導覽、卡片外框）也在檔尾 `prefers-contrast: more` 區塊有逐條對應的系統版，`check.py` 會比對；`check.py` 會算五組色票的 WCAG 對比，文字低於 7:1 或元件低於 3:1 即失敗。互動元件外框用 `--border`，`--line` 只用於裝飾。
- **社員數**：首頁與關於頁的「逾 N 位」由 `build-members.py` 在本機取得後靜態寫入，**不要在訪客端用 JS 呼叫 Discord API**（違反隱私聲明，見 PR #16）。往下取整到十位數，並以首頁現有數字 N 做遲滯判斷，避免 Discord 人數在十位邊界晃動時每次提交都來回改寫：即時人數 ≥ N + 11 才往上、≤ N − 5 才往下，其餘維持原數字；關於頁的年月只在數字真的改寫時更新。
- 中文與日文頁面中的外語片段要標 `lang`（WCAG 3.1.2；專有名詞、人名與網址除外），例如純英文的 eyebrow 標籤寫成 `<p class="eyebrow" lang="en">ABOUT</p>`，`check.py` 會驗證 eyebrow。反過來，**與頁面 `<html lang>` 相同的 `lang` 不要在內文重複宣告**（數位部 Freego 檢測碼 HM2310200C 會判為不合規），所以語言切換器中目前語言的連結只有 `hreflang`、不標 `lang`；`check.py` 會驗證。
- 全部使用 rem；不得用 px 的 font-size。沒有 `style=`、`<style>`、行內 `<script>`，也不載入外部資源（字體用系統字體；例外只有文章頁留言區的 giscus）。
- **Meta／SEO**：每頁 `<head>` 有 canonical、robots、OG／Twitter（`summary_large_image`，根目錄頁的圖固定為 `/assets/img/og.jpg` 1200×630，文章頁用各自的 `/assets/img/og/<slug>.jpg`）、icon 與 JSON-LD（首頁 Organization＋WebSite，內頁 BreadcrumbList；刻意不放 Event，因為沒有街道地址）。`check.py` 全部會驗證。**改站名、標語或卡片設計（`authoring/og/card.html`）後要執行 `build-og.py`**；網站圖示（`assets/img/favicon.svg`、`apple-touch-icon.png`、根目錄 `favicon.ico`）來自品牌識別交件（左閉右開的無限符號，珊瑚紅底），不由腳本產生；`favicon.ico` 必須含 16／32／48 三種尺寸、另有 `icon-192.png`（Google 搜尋結果要求圖示邊長為 48 的倍數）；這兩個由品牌包的 `標誌-含底色` PNG 縮製。換圖示時這些檔案一起換。**可安裝到手機主畫面（PWA）**：三語各一份 `manifest.webmanifest`（根目錄、`en/`、`ja/`，`start_url` 為該語系首頁、`scope` 為 `/`），每頁 `<head>` 在 apple-touch-icon 後以 `<link rel="manifest">` 指向該語系的那份（路徑由 `i18n.manifest_href()` 產生）；改站名或 `theme-color` 時一起改。主畫面圖示另用炭灰底的彩虹馬卡龍版（`assets/img/app-icon-192.png`、`app-icon-512.png`，站長交付的 1024 原圖縮製；`app-icon-maskable-512.png` 是把原圖縮到 420px 再以底色 `#3a3a3c` 補成 512，Android 裁成圓形時才不擠），只用在 manifest，不取代分頁圖示 `icon-192.png`；manifest 的 `background_color`（啟動畫面底色）也是同一個炭灰 `#3a3a3c`，`theme_color` 則跟頁面的 `theme-color` 一致。安裝方式由公告文章〈官網可以加到手機主畫面了〉（`articles/install-to-home-screen.html`）說明，改名稱、圖示或安裝行為時一併更新該文。刻意不加 service worker（不在訪客裝置快取內容，網頁更新即時生效，隱私說明也不必改）；要加離線快取前先改三語隱私說明。`check.py` 會驗證。JSON-LD 不得出現所屬團體名稱或舊信箱。
- 網域以 `CNAME` 為唯一來源；每頁的 canonical／og:url 是寫死的完整網址，`check.py` 會比對。
- **網址不帶 `.html`**：檔案仍是 `about.html`、`articles/<slug>.html`，但站內連結、canonical、og:url、hreflang、JSON-LD、sitemap、feed 一律寫 `/about`、`/en/about`、`/articles/<slug>`，首頁寫 `/`、`/en/`（GitHub Pages 會把 `/about` 對應到 `about.html`；舊的 `.html` 網址仍開得到，canonical 指向新網址）。網址由 `i18n.py` 的 `url_path()`／`page_href()` 與 `articles_lib.py` 的 `article_href()` 產生；`check.py` 會擋下帶 `.html` 的站內連結。
- **切頁轉場**（CSS 跨頁 View Transitions：頁首固定、導覽黃色膠囊 `nav-pill` 滑動、內容淡入）：每頁（404 除外）`<head>` 要有 `<link rel="expect" href="#page-end" blocking="render">`，`</footer>` 後要有 `<span id="page-end" hidden></span>`，否則切換會閃空白；`prefers-reduced-motion` 時整個轉場關閉。`check.py` 會驗證。
- **行動紀錄**：`actions.html`（與 `en/actions.html`、`ja/actions.html`）的時間軸由新到舊手寫，三語保留相同 `id`（如 `tywd-2026`）、標籤（線下聚會、技術支援等）與標題上方的「共 N 場」；新增一筆時要同步改三語的行動紀錄頁與首頁「最近的行動」（固定列最新三筆，連到該語系 `actions.html#<id>`，舊的移出首頁）。地點等沒提供的資訊不要寫。頁面上的月曆（`[data-actions-calendar]`，預設 `hidden`）由 `assets/js/actions-calendar.js`（只在三語 `actions.html` 以 defer 載入）讀時間軸每筆「時間」欄的 `<time datetime>` 產生，起訖兩個 `<time>` 之間每一天都算，新增行動時不必另外維護；點有行動的日期只留當天的行動（`?date=YYYY-MM-DD`），介面文字在該元素的 `data-*` 屬性，不連外也不存資料，`check.py` 會驗證。
- **帳目公開**：三語 `finances.html` 每月一張卡片（本月收入、本月花費、月底現金資產、負債：秘書處墊款，展開為逐筆收支、歸還墊款與月底資產負債表），頂部是最新月底的現金、其他資產（網域、旗幟、旗杆等，以取得成本列示）與負債。**唯一來源是 `data/finances.json`，固定格式與記帳規則見 `authoring/finances.md`，每月新增帳目前必讀**；由 `build-lists.py`（`finances_lib.py`）寫進 `<!--lists:finance-summary-->`、`<!--lists:finance-->` 標記之間，不要手改。`check.py` 第 11 節驗證欄位、固定類別、月份連續與期初＝上月期末。不寫個人捐款人姓名、帳號或代墊者姓名，沒提供的數字不要推算。帳目是日常內容，直推 `main`（`content(finance): …`）。
- **頁面都是手寫 HTML，沒有樣板引擎**（文章頁第一次由 `md2article.py` 產生，之後同樣直接改 HTML，見下方「文章」）。頁首、頁尾、閱讀設定見上方 `authoring/partials/{zh,en,ja}/`；改其他共用部分（`<head>` 的 meta）要對三語所有 HTML 與 `articles/*.html` 做同樣的修改，建議用一段 Python／sed 腳本批次取代再跑 `check.py`，不要逐檔手改；不要憑記憶「重新產生」頁面，會蓋掉站長直接在 HTML 裡做的文案修改。
- 新增頁面要同步：複製既有頁面的 `<head>`（含 `hreflang` 四條）與三組 `<!--shared:…-->` 標記 → 在 `authoring/partials/{zh,en,ja}/header.html` 的導覽加一項，並在 `authoring/i18n.py` 的 `NAV_PAGES` 登錄（不進導覽的頁面，如網站導覽，只登錄在 `PUBLIC_PAGES`）→ 網站導覽頁（三語 `sitemap.html`）的「網站架構」清單也要加一項 → `build-shared.py`、`build-sitemap.py` 重跑。
- **文章（參考 me.asdtw.org，改成完全靜態）**：`data/articles.json` 是單一來源；`articles/<slug>.html` 第一次由 `authoring/md2article.py` 套 `authoring/article-template.html` 產生，閱讀設定／頁首／頁尾在產生時從 `authoring/partials/` 複製（連同標記、沒有 aria-current）。分類、日期格式、共用區塊擷取、分享圖雜湊都在 `authoring/articles_lib.py`，改分類只改那裡。分類固定四類：行動記事、社群公告、議題觀點、技術教學；`author` 選填（可用筆名，沒填即社群名義，JSON-LD 為 Organization；共同作者寫成陣列，如 `["福爾摩沙自閉大公社", "筆名"]`，原稿寫 `author: 福爾摩沙自閉大公社、筆名`，陣列裡的中文站名代表社群、譯文頁換成該語系站名，頁面以「、」連接、英文用 and，JSON-LD 為 Organization／Person 陣列，名稱處理在 `articles_lib.py` 的 `authors()`）；`action` 選填，連到 `actions.html#<id>`；`draft: true` 為 noindex 且不進列表／sitemap／feed。**排程公開**：`publishAt: "YYYY-MM-DDTHH:MM"`（臺灣時間，日期須等於 `date`，必須同時 `draft: true`，`check.py` 驗證；原稿 frontmatter 寫 `publishAt` 即視同草稿）。頁面先以草稿上線，`.github/workflows/publish-scheduled.yml` 執行 `authoring/publish-scheduled.py`（本 repo 的 GitHub 排程從未觸發，改由站長 Mac 上的 launchd 定時器每 15 分鐘檢查、有到期文章才以 workflow_dispatch 觸發；Mac 關機或睡眠時不會公開，急著公開就手動 Run workflow）：到期就移除 `draft`／`publishAt`、把原文與譯文頁的 robots 改成 index 並刪掉草稿提示、重建列表／feed／sitemap、跑 `check.py`，再以 repo secret `PUBLISH_TOKEN`（站長的 fine-grained PAT，main 有分支保護）推上 `main`。列表與 feed 不讀現在時間（產物才可重現），公開一律靠這支腳本。列表（`articles.html` 由新到舊，卡片標示分類；文章頁的分類標籤連到列表頁並預先篩選該分類，`/articles?category=<代號>`）、上下篇、首頁最新文章都由 `build-lists.py` 寫在 `<!--lists:…-->`／`<!--articlenav:…-->` 標記之間，不依賴 JS。**分類篩選**：列表前的按鈕組（`<fieldset data-article-filter hidden>`，切換按鈕 `aria-pressed`，只列有文章的分類並附篇數）也由 `build-lists.py` 產生，預設 `hidden`，由 `assets/js/article-filter.js`（只在三語 `articles.html` 以 defer 載入）顯示並以 `hidden` 隱藏其他分類的卡片，結果寫進 `role="status"` 告知報讀器，焦點不移動，所選分類存在網址 `?category=<代號>`（代號在 `articles_lib.py` 的 `CATEGORY_KEYS`，介面文字在 `i18n.py` 的 `filter`）；沒有 JS 時列出全部。`check.py` 驗證載入方式，且這支程式不得連外或儲存資料。**頭像框合成器**：原稿寫 `[[頭像框合成器]]` 時，`md2article.py` 產生無 JS 提示框（`[data-avatar-frame-fallback]`）與預設 `hidden` 的 `<section class="avatar-maker" data-avatar-frame hidden>`（介面文字在 `i18n.py` 的 `avatar_frame`），並在該頁 `<head>` 以 defer 載入 `assets/js/avatar-frame.js`，全程在本機 `<canvas>` 合成圖片，不得連外或儲存資料（`check.py` 會驗證）；`build-feed.py` 輸出訂閱源時會移除互動表單、保留提示框。**分享按鈕**：每篇文章（含譯文）頂端、`.article-head` 開頭有小的「分享」按鈕（按下複製本文連結；畫面只顯示「分享」，`visually-hidden` 補上「：複製本文連結」給報讀器；`i18n.share_html()` 產生，`md2article.py` 與 `check.py` 共用；介面文字在 `i18n.py` 的 `share_copy`／`share_copy_sr`／`share_done`／`share_fail`），預設 `hidden`，由 `<head>` 以 defer 載入的 `assets/js/share.js` 顯示並把 canonical 網址寫進剪貼簿，結果寫進 `role="status"`；不連外也不存資料，`check.py` 驗證每篇文章頁都有。沒有 18+ 閘門與標籤篩選。**留言**用 giscus（GitHub Discussions，分類「文章留言」）：文章頁 `<head>` 以 defer 載入 `assets/js/comments.js`，`.article-nav` 後的 `<section class="comments" data-comments data-term="<slug>">` 是掛載點；**讀者捲動到留言區附近、焦點移進留言區或網址直接指向留言區時才向 giscus 連線**（`IntersectionObserver`，隱私說明如此揭露，`check.py` 會驗證；要改先改三語隱私說明與 README）。介面文字在 `i18n.py` 的 `comments`／`comments_note`／`comments_fallback`／`comments_error`（留言區只放一句提醒並連到隱私說明，外加 giscus 載入不了時可用的 GitHub Discussions 後備連結；載入失敗的訊息放在 `[data-comments-status]` 的 `data-error`，由程式寫進 `role="status"`；giscus 會連到哪裡、資料存在哪等隱私內容只寫在三語 `accessibility.html#privacy`，不在文章頁另寫）；mapping 為 specific＝slug，原文與譯文共用一串留言，主題跟著本站配色切換。repo 與分類 ID 寫在 `comments.js` 的 `CONFIG`，`check.py` 驗證每篇文章頁都有留言區，且 `comments.js` 只連 giscus.app。每篇分享圖 `assets/img/og/<slug>.jpg` 由 `authoring/og/article-card.html` 產生（有 `authoring/og/custom/<slug>.html` 的文章改用該專屬範本，只限原文），`authoring/og/manifest.json` 記錄輸入雜湊，`check.py` 以此判斷過期。`check.py` 第 9 節驗證 JSON ⇄ HTML 逐字一致、分享圖、列表與 feed 是否最新。`authoring/article-sample.md` 是範例原稿（`draft: true`）。
- **文章譯文**：原文上架後可另寫 `lang: en`／`lang: ja` 的原稿（slug 與原文相同），由 `md2article.py` 產生 `en/articles/<slug>.html`、`ja/articles/<slug>.html`，登錄在原文的 `translations`（只放 title、summary、tags、readingTime、updated；其他沿用原文）。介面文字在 `authoring/i18n.py` 的 `LOCALES[…]["article"]`；原文與譯文的 hreflang 寫在 `<!--alternates:…-->` 標記之間，由 `build-lists.py` 維護；譯文分享圖用 `authoring/og/article-card-i18n.html`，存在 `assets/img/og/<語系>/`。譯文頁要標明是譯文、連回原文並以原文為準；訂閱源只收原文。格式見 CONTRIBUTING.md 4.1。
- **上架後的文章以 HTML 為準**：Markdown 原稿只用來第一次產生頁面，不進 repo，也不要求保存或同步。改已上架的文章（內容、分類、定製版型）直接改 `articles/*.html` 與譯文頁，各語系一起改；標題、摘要、分類、標籤、閱讀時間、更新日期等欄位同步改 `data/articles.json`，之後執行 `build-og.py`（標題或分類有變時，並更新頁面裡分享圖網址的 `?v=` 版本）、`build-lists.py`、`build-feed.py`、`check.py`。**不要對已上架的文章重跑 `md2article.py`**，會蓋掉手改與定製內容（目標頁面已存在時腳本會停止，`--force` 才覆蓋）。單篇需要互動或特殊樣式時，程式放 `assets/js/`、樣式放 `style.css`（結構性變更，走 PR），不寫行內 `<script>`／`<style>`。
- **文章欄位已公開**：導覽在「行動紀錄」後有「文章」；`check.py` 要求「`articles.html` 公開（index）⇔ 導覽有『文章』」。首頁「最新文章」區塊的 `<!--lists:latest-->` 標記由 `build-lists.py` 填入最新三篇（沒有文章時顯示「還沒有文章，敬請期待。」），不要手改。範例原稿 `authoring/article-sample.md` 只在本機產生來看版型，看完要刪掉產出的 `articles/sample-article.html` 與 JSON 那一筆，不要提交假文章。
- 品牌素材（標誌、圖示、主視覺）的原始檔在 repo 之外：`~/Pictures/福爾摩沙自閉大公社_品牌識別_v1/`（內含設計規格書，色票與使用規範以它為準）。

## 內容守則（來自站長的明確決定）

- **網站上不得出現「捍衛全台學權行動」**（社群所屬團體）；活動只寫社群自己的參與。
- **可放現場照片，但照片中的人臉與其他可辨識個人的特徵必須先模糊處理**；不列社員名單，不放社員的私訊或 Discord 截圖。照片要有非空 alt、width／height 與圖說。
- 說明社群設計（如身分組）時，**用重畫的示意圖，不用站長或社員的截圖**；示意圖不得出現真實社員的選擇、頭像或政黨名稱，並標明「示意圖」。關於頁的身分組示意圖依區塊拆分為六張、三語各一（`assets/img/roles/<區塊>{,-en,-ja}.svg`，含通知偏好、神經多樣性、精神障礙、性別認同、性取向、浪漫傾向；「想查看的頻道」與「臺灣政黨傾向」不畫進示意圖；通知偏好只畫選項名，其餘五區含各選項說明文字，性別認同／性取向／浪漫傾向附旗幟圖示），`check.py` 第 8 節會驗證；說明性圖片必須有非空 alt、width／height 與 `<figcaption>`，圖中資訊在正文要有同樣內容的文字。
- **綱領文字**（首頁定位句與四點主張、`positions.html`「我們的立場」全文）由站長定稿，**一字不改照登**，包括標點；只能為版面斷行，不要改寫、刪減或新增句子。
- 不要編造事實（日期、人數、經歷、無障礙測試結果）。沒有提供就留空或詢問。無障礙聲明不得宣稱已通過認證或實機測試，除非真的做過。
- 關於頁「社群秩序」（`about.html#order`）原文：「管理員依本社群的綱領維持秩序。當社員的言行讓其他社員，特別是障礙者與性少數，無法安心參與時，管理員會介入處理，必要時可將其移出社群。」不要改寫成其他規則。
- 歡迎對象措辭為「當事人優先」：歡迎各程度身心障礙者、任何性別與性傾向；健全者與異性戀者可加入但以當事人需求為優先。不要寫成「不歡迎」。
- 網站不列出創辦人（關於頁、頁尾、首頁文案與 JSON-LD 都不寫），也不另寫簡介；文章署名不在此限。
- **授權**：網站原始碼採 MIT（`LICENSE`）；文章採 CC BY-NC-ND 4.0，著作權屬作者（社群名義的文章屬社群）；綱領、標誌、品牌素材與各頁文案保留所有權利，所有繪師皆不接受 AI 二次創作。範圍寫在 README「授權」、頁尾（`authoring/partials/footer.html`）與投稿指引「文章的授權」，改授權時三處一起改，並取得已刊出文章作者的同意。
- 排版：全形標點，中文與英數之間加半形空格，引號用「」；外部連結 `target="_blank" rel="noopener"`，連結文字結尾加 `<span class="visually-hidden">（另開新視窗）</span>`（英文 ` <span class="visually-hidden">(opens in a new tab)</span>`，日文「（新しいタブで開きます）」；`i18n.fmt_external_html()` 產生）：畫面上由 `style.css` 的 `a[target="_blank"]::after` 顯示成 `assets/img/icons/external-link.svg` 圖示（Feather Icons，MIT），文字留給螢幕閱讀器，`check.py` 會驗證。
- 點擊範圍至少 44px 見方（WCAG 2.5.5）：句子中的內文連結不受此限；獨立成段、不在句子裡的連結加 `class="link-standalone"`（手寫頁面自己加，文章由 `md2article.py` 在「整段只有一個連結」時自動加）；目錄、參考資料、上下篇、行動紀錄相關連結與分類標籤已由 `style.css` 處理。
- `check.py` 第 12 節另外驗證：`<title>` 全站唯一、`aria-labelledby` 等參照的 id 存在、表單控制項有標籤、標籤巢狀正確，以及同一頁不得有同名不同目的的連結或同名的 `<summary>`（手寫頁面在裡面加 `visually-hidden` 補充；同篇有多個「圖片完整說明」時 `md2article.py` 自動補「第 N 張圖」，字串在 `i18n.py` 的 `figure_desc_n`）。
- **數位部無障礙檢測（2026 年 12 月限期改善）的三條規則，`check.py` 全部會驗證**：
  - 替代文字不超過 75 個中文字（英文頁 150 字元，HM1110103E）：`alt` 只寫摘要，詳細描述放在圖片 `</figure>` 後的 `<details class="figure-desc">`（summary 為「圖片完整說明」／Full image description／画像の詳しい説明）；文章原稿寫在圖片下一行的 `[[圖片完整說明：……]]`，`md2article.py` 遇到過長的替代文字會停止。
  - 連結文字不得直接用網址（GN1240401E）：參考資料把標題做成連結（例如〈<a>標題</a>〉），文章原稿寫成 `[描述文字](網址)`；`md2article.py` 遇到裸網址或以網址當連結文字會停止。
  - 定位點與快速鍵（GN1240500E）：頁首片段檔開頭是 `accesskey="U"`（上方功能區塊）、結尾是 `accesskey="C"`（中央內容區塊），頁尾片段檔開頭是 `accesskey="Z"`（下方功能區塊），平時隱藏、聚焦時顯示「:::」；按法與全站架構寫在三語 `sitemap.html`（網站導覽，頁尾有連結）的最上方。每頁（404 除外）必須恰好有 U、C、Z 各一。
- 表格要有 `<caption>` 與欄標題，`check.py` 會驗證：文章原稿的表格標題預設取最近的標題，沒有標題或同篇重名時在表格上一行寫 `[[表格：標題]]`；第一欄每格有內容且不重複時自動成為列標題，要改寫成 `[[表格：標題｜列標題：無]]` 或 `｜列標題：3`。改已上架文章的表格時直接改 HTML（`<caption id="tbl-N">`、外層 `aria-labelledby="tbl-N"`、`<th scope="row">`）。
- 文章原稿中文字相同、目的不同的連結（如參考資料的「全文」「PubMed」）寫成 `[全文](網址 "Fazel 等（2009）")`：`md2article.py` 把引號裡的補充放進 `visually-hidden`，只給螢幕閱讀器讀（WCAG 2.4.9）。

## 工作流程（完整版見 CONTRIBUTING.md）

- **兩條發布路徑，以變更內容區分**（判斷規則在 `authoring/structural.sh`，hooks 與 `ship.sh` 共用）：
  - **日常內容直接 commit 到 `main` 並推送**（文章、行動紀錄、文案、社員數、產物、分享圖）：commit 訊息仍須是約定式 commit（`commit-msg` hook 檢查），推送前 pre-commit 與 pre-push 都會跑 `check.py`。
  - **結構性變更走 PR**：`assets/css/`、`assets/js/`、`authoring/`（`og/manifest.json` 與 `og/custom/` 除外）、`.githooks/`、`.github/`、`CNAME`、`LICENSE`、`README.md`、`AGENTS.md`／`CLAUDE.md`／`CONTRIBUTING.md`、三語 `accessibility.html`（隱私說明）。hooks 會在 `main` 上擋下這類變更；PR 需 CI（`check`、`pr-title`）通過後 squash merge，PR 標題即 commit 訊息，分支前綴對應 type。
  - 一次變更同時含兩類時，整包走 PR，或拆成兩次。
- 本機 hooks 在 `.githooks/`，每個 clone 要自己啟用：`git config core.hooksPath .githooks`。pre-commit 在 `main` 上拒絕結構性變更、更新產物與 sitemap、跑 `check.py`；pre-push 推 `main` 時拒絕結構性變更並再跑一次 `check.py`。
- **`ship.sh` 會依變更自動選路徑並直接上線**：在 `main` 且只有非結構性變更 → 直接推 `main`；含結構性變更或在功能分支上 → 開 PR、CI 通過後自動 squash merge（`--direct`／`--pr` 可強制，`--direct` 遇結構性變更會拒絕）。使用者只要求 commit 或開 PR 時不要用它，改用 `git commit`／`git push`／`gh pr create`。直接推 `main` 就是上線，壞了用 `git revert` 新增一個 commit 還原，不得 force push。
- **pre-commit 會把社員數（`build-members.py` 連 Discord）與 sitemap 日期的變更一起帶進 commit**。提交後用 `git show --stat` 檢查，與本次工作無關的變更要告知使用者，必要時拆成另一個 PR。
- **`ship.sh` 會 `git add -A`，把工作區所有未提交的變更都帶進這次發布（直推或 PR）**（包含站長直接改的文案）。發布前先 `git status`，確認內容都是要一起發布的；站長可能在另一個流程已經合併過同樣的變更，這時 `ship.sh` 會回報「沒有任何變更可以發布」，（PR 路徑可能留下一個空分支），用 `git switch main && git branch -d <分支>` 清掉即可。
- 一個 PR（或一次直推）做一件事。不要 force push、不要在 `main` 上 rebase。
- PR 與 `main` 衝突（通常是兩篇文章同時進行，產物互撞）時，在 PR 分支上執行 `python3 authoring/resolve-generated.py`，不要手改產物的衝突標記。
- 沒有被要求就不要 commit、push 或開 PR。
