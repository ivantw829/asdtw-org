# 頁面、多語系與 SEO

本檔是 `AGENTS.md` 的分冊。改頁面、新增頁面、改頁首頁尾、行動紀錄、SEO 或 PWA 時讀這份。對應 `CONTRIBUTING.md` 第 4、6、9、10 節。

## 公開頁

每個公開頁都有三語版本，清單在 `authoring/i18n.py`：

- `NAV_PAGES`（主要導覽）：`index`、`about`、`positions`、`actions`、`articles`、`resources`、`sponsor`、`accessibility`。
- `PUBLIC_PAGES` 另含只從頁尾與內頁連結的常設頁：`faq`、`directory`、`glossary`、`migrant-fact-check`、`collaborate`、`anti-fraud`、`finances`、`sitemap`。

根目錄的 `404.html` 是 noindex，不進 sitemap，也沒有英、日文版。

語系設定、站名、分類譯名、日期與人數格式、介面文字都在 `i18n.py`。網址用 `url_path()`、`page_href()`、`page_url()` 與 `articles_lib.py` 的 `article_href()` 產生，不要自己拼字串。

## 頁首、頁尾與閱讀設定

唯一來源是 `authoring/partials/{zh,en,ja}/` 的 `header.html`、`footer.html`、`prefs.html`。改完執行 `build-shared.py`，會寫進每一頁的 `<!--shared:…-->` 標記之間。

- 片段檔不要寫 `aria-current`，腳本會依頁面加上。
- 語言切換器由腳本產生，獨立於閱讀設定的 `<details data-prefs hidden>` 之外，沒有 JS 也能用。不要依瀏覽器語言自動導向。
- 文章沒有某語系的譯文時，切換器連到該語系的文章列表，並以 `lang_switch_fallback` 補一句給螢幕閱讀器的說明。404 連到各語系首頁。
- 切換器裡目前語言的連結只標 `hreflang`，不標 `lang`。

閱讀設定有字級 1～4 與配色 system、default、dark、high。`prefs.js` 在 `<head>` 同步載入，寫到 `<html data-text data-theme>` 並存在 `localStorage`。選「跟隨系統」時移除 `data-theme`，由 media query 決定：`prefers-contrast: more` 用高對比，`prefers-color-scheme: dark` 用深色。

## 新增頁面

1. 複製性質最接近的既有頁面到根目錄、`en/`、`ja/`，保留完整的 `<head>`、三組 `<!--shared:…-->` 標記與切頁轉場元素。
2. 在 `i18n.py` 登錄。進導覽的加到 `NAV_PAGES`，並在三語 `header.html` 加一項。不進導覽的只加到 `PUBLIC_PAGES`，並放進三語 `footer.html`。
3. 三語 `sitemap.html`（網站導覽）的「網站架構」清單加一項。README 的頁面表也加一列。
4. 執行 `build-shared.py`、`build-sitemap.py`、`check.py`。
5. 把代表頁面加進 `.github/a11y/scan.cjs` 的 `PAGES`。

要開新的頁面資料夾時，注意 `check.py`、`build-shared.py` 與 `build-sitemap.py` 只掃描根目錄、`en/`、`ja/` 的第一層，以及各語系的 `articles/` 與 `fact-check/`。其他資料夾的頁面不會被檢查。

## `<head>` 的必要內容

`check.py` 會驗證：

- `<title>` 全站唯一，`title`、`og:title`、`twitter:title` 逐字一致。
- description 50～160 字，`og:description`、`twitter:description` 逐字一致。
- canonical 等於 `og:url`，寫完整網址，網域以 `CNAME` 為準。公開頁有四條 hreflang（zh-Hant-TW、en、ja、x-default）。
- robots、`og:locale`、`twitter:card` 為 `summary_large_image`、圖片寬高 1200／630，`og:image:alt` 與 `twitter:image:alt` 相同。
- 一般頁面共用 `/assets/img/og.jpg`，文章與查核說法用各自的圖，網址帶 `?v=<雜湊>`，圖換了社群平台才會重新抓。
- icon、apple-touch-icon，以及指向該語系的 `<link rel="manifest">`。
- `<meta name="Accessible_website" content="本網站通過AA檢測等級無障礙網頁檢測">`，這是無障礙標章的張貼規定，三語頁面都用這段中文。
- JSON-LD：首頁是 Organization 與 WebSite，內頁是 BreadcrumbList，最後一項等於 canonical。文章另有 Article，查核說法另有 ClaimReview。刻意不放 Event，因為行動沒有街道地址。不得出現所屬團體名稱或舊信箱。
- 切頁轉場：`<link rel="expect" href="#page-end" blocking="render">`，並在 `</footer>` 後放 `<span id="page-end" hidden></span>`，少了會閃白。404 除外。

## 行動紀錄

1. 在三語 `actions.html` 的 `<ol class="timeline">` **最上方**加一個 `<li>`（由新到舊），三語用相同的 `id`，例如 `tywd-2026`。寫標籤（線下聚會、技術支援等）、標題、`<time datetime>` 與說明。**地點等沒有提供的資訊不要寫，也不要推測。**
2. 三語標題上方的場次數加一：「共 N 場」、`N Actions`、`全N件`。
3. 三語首頁「最近的行動」固定列最新三場，連到該語系的 `actions#<id>`。新的放最上面，最舊的移出。
4. 預覽三語頁面，訊息用 `content(actions): 新增〈行動名稱〉紀錄`。

月曆由 `actions-calendar.js` 讀時間軸的 `<time datetime>` 產生，起訖兩個 `<time>` 之間每一天都算，不必另外維護。點日期會以 `?date=YYYY-MM-DD` 篩選，介面文字在元素的 `data-*`。

## 其他頁面的注意事項

- **社員數**：首頁與關於頁的「逾 N 位」由 `build-members.py` 在本機取得後寫入。**不要在訪客端用 JS 呼叫 Discord API**，會違反隱私說明。數字往下取整到十位數，即時人數 ≥ N + 11 才往上、≤ N − 5 才往下，避免在邊界來回改寫。
- **名錄頁**：`directory-filter.js` 啟用身份特質篩選，按鈕預設 `hidden`。
- **關於頁**：身分組示意圖的規格見 `design.md`。
- **贊助頁**：`oen/`（每月定期定額）與 `oen-link/`（單次贊助）是 noindex 的跳轉頁，以 meta refresh 連到 `asdtw.oen.tw`，各有自己的 `og.jpg`，不使用共用的頁首頁尾。`check.py` 不檢查這兩頁。改金額、方案或回饋時，同步改三語 `sponsor.html`、這兩頁的 description 與 `og.jpg`。付款網址由站長提供，不要自行更換。官方網址、帳號或付款方式有變時，另外檢查三語 `anti-fraud.html`。
- **Discord 跳轉頁**：`discord/` 與 `dc/` 是 noindex 的跳轉頁，以 meta refresh 連到 Discord 邀請連結，做法與贊助跳轉頁相同，各有自己的 `og.jpg`，`check.py` 也不檢查。更換邀請連結時，這兩頁要和全站其他頁面的連結一起改。

## 手機主畫面（PWA）

三語各有一份 `manifest.webmanifest`（根目錄、`en/`、`ja/`）。`start_url` 是該語系首頁，`scope` 是 `/`，`theme_color` 與頁面一致，`background_color` 是炭灰 `#3a3a3c`。

- 主畫面圖示用 `assets/img/app-icon-*.png`（炭灰底彩虹版），只用在 manifest，不取代分頁圖示。maskable 版外圍留邊較多。
- 改站名、`theme-color` 或圖示時一起改 manifest。改名稱、圖示或安裝行為時，另外更新〈官網可以加到手機主畫面了〉（`articles/install-to-home-screen.html`）。
- 刻意不加 service worker，不在訪客裝置上快取內容。要加離線快取，得先改三語隱私說明。
