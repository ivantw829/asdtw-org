# 設計、CSS 與品牌素材

本檔是 `AGENTS.md` 的分冊。改樣式、色票、品牌素材或分享圖時讀這份。對應 `CONTRIBUTING.md` 第 8 節。

## 視覺方向

沿用 me.asdtw.org 的風格：奶白紙張、琥珀黃、青綠、墨黑名字標籤、襯線標題、膠囊導覽。灰字與琥珀褐文字色已加深到 AAA，**不要換回個人站的原色票**。沒有被要求時不要重新設計。

## 色票與 CSS

- 全站只有 `assets/css/style.css` 一份樣式表，顏色定義在頂端的 token。寫死的顏色只允許在頭像框色票、彩虹徽章、404 橫幅與標誌動畫。
- 色票共五組：預設、深色（按鈕、系統）、高對比（按鈕、系統）。深色與高對比各有兩份，**改色必須兩處一起改**：

| 配色 | 按鈕版 | 系統版 |
|---|---|---|
| 深色 | `:root[data-theme="dark"]` | `@media (prefers-color-scheme: dark)` 裡的 `:root:not([data-theme])` |
| 高對比 | `:root[data-theme="high"]` | `@media (prefers-contrast: more)` 裡的 `:root:not([data-theme])` |

- 高對比的元件規則（`:root[data-theme="high"] …`）也要在檔尾的 `prefers-contrast: more` 區塊有逐條對應的系統版。
- 互動元件的外框用 `--border`，`--line` 只用於裝飾。
- 已選取狀態不能只靠填色，要有 `--accent-ink` 的外框或內框。
- `font-size` 一律用 rem。
- 改了預設色票時，檢查 `fact-check-card.js` 與 `authoring/og/` 的範本是否用到同樣的顏色。

切頁轉場使用跨頁 View Transitions：頁首固定，導覽膠囊 `nav-pill` 滑動，內容淡入。`prefers-reduced-motion` 時整個關閉。每頁需要的 HTML 見 `pages.md`。

改 CSS 後在瀏覽器檢查淺色、深色、高對比、字級 1～4 與 320px 寬。瀏覽器可能套用快取的舊樣式，確認時在樣式表網址加上查詢參數。

## 品牌素材

原始檔與設計規格書在 repo 之外：`~/Pictures/福爾摩沙自閉大公社_品牌識別_v1/`，色票與使用規範以規格書為準。不要自行重畫標誌。

| 素材 | 用途 |
|---|---|
| `assets/img/hero-{light,dark,high}.svg` | 首頁主視覺，CSS 背景圖，字級「特大」以上隱藏 |
| `brand/lockup-dark.svg`、`lockup-light.svg` | 頁尾標誌。淺色配色用 dark，深色與高對比用 light |
| `brand/lockup-rainbow.svg`、`lockup-rainbow-clear.svg` | 彩虹版。**只能放在 `.badge-pride` 內**，目前僅用於行動紀錄頁。淺色用前者（自帶炭灰底），深色與高對比用去背的後者 |
| `brand/banner-{coral,dark,rainbow}.svg` | 404 的 `.err-banner`。淺色用 coral，深色與高對比用 dark，滑鼠滑過時淡入 rainbow |
| `frames/{ring,strip,band}.svg`、`frames/solid/` | 頭像框三種版型：開口環、字帶、環加字帶。各有彩虹版與八種單色版，供合成器繪製 |
| `roles/<區塊>{,-en,-ja}.svg` | 關於頁的身分組示意圖，六區各三語 |
| `icons/external-link.svg` | 另開新視窗圖示，Feather Icons，MIT 授權 |

- 頁首站名維持真文字，不要改成圖片。
- 主視覺規格：viewBox `0 0 600 800`、小於 50KB、只用指定色票、描邊至少 8、不寫死寬高，不含 text、漸層、濾鏡、點陣圖或外部連結。
- 品牌 SVG 小於 60KB，文字轉成路徑，不含漸層、濾鏡或遮色片。
- 身分組示意圖要有 `<title>` 與 `<desc>`，不得出現政黨名稱。六區是通知偏好、神經多樣性、精神障礙、性別認同、性取向、浪漫傾向。通知偏好只畫選項名，其餘五區含各選項的說明文字，後三區附旗幟圖示。「想查看的頻道」與「臺灣政黨傾向」不畫進示意圖。

## 網站圖示

`favicon.svg`、`apple-touch-icon.png`、`icon-192.png` 與根目錄的 `favicon.ico` 來自品牌識別交件，不由腳本產生，換圖示時一起換。`icon-192.png` 是因為 Google 搜尋結果要求圖示邊長為 48 的倍數。`favicon.ico` 必須含 16、32、48 三種尺寸，後兩個檔案由品牌包的 `標誌-含底色` PNG 縮製。手機主畫面圖示見 `pages.md`。

## 分享圖

| 範本 | 產物 | 重產 |
|---|---|---|
| `authoring/og/card.html` 與 `banner-coral.svg` | `assets/img/og.jpg` | `build-og.py`，改站名、標語或設計後手動執行 |
| `article-card.html`、`article-card-i18n.html`、`custom/` | `assets/img/og/` | `build-og.py --articles` |
| `claim-card.html` 與 `fact-check-card.js` | `assets/img/fact-check/` | `build-og.py --claims` |

- 尺寸 1200×630，小於 300KB。產生後要打開圖片看過，確認沒有截字或缺字。
- 是否過期由 `authoring/og/manifest.json` 與 `data/fact-check-og.json` 的雜湊判斷，不要手改。
- 需要本機 Chrome 與 macOS 的 `sips`，可用環境變數 `CHROME` 指定瀏覽器路徑。
