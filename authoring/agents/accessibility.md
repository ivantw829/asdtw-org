# 無障礙

本檔是 `AGENTS.md` 的分冊。改 HTML 結構、元件、表單、表格、圖片或連結時讀這份。對應 `CONTRIBUTING.md` 第 5 節。標「人工」的項目 `check.py` 不檢查，要自己確認。

## 頁面結構

- `<html lang>` 是 `zh-Hant-TW`、`en` 或 `ja`。恰好一個 `<h1>` 與 `<main id="main" tabindex="-1">`，有 `<header>`、`<footer>` 與帶 `aria-label` 的 `<nav>`，標題不跳級。
- 第一個可聚焦元素是 `class="skip-link"`、連到 `#main` 的連結。
- 定位點 accesskey 恰好各一：`U` 與 `C` 在頁首片段檔，`Z` 在頁尾片段檔（數位部 GN1240500E）。404 除外。按法寫在三語 `sitemap.html`。
- viewport 不得禁止縮放。id 不重複，標籤正確巢狀與關閉。
- `aria-labelledby`、`aria-describedby`、`aria-controls`、`<label for>` 指向的 id 必須存在。
- 裝飾元素加 `aria-hidden="true"`。

## 語言

- 中文、日文頁的外語片段要標 `lang`，專有名詞、人名與網址除外。例如 `<p class="eyebrow" lang="en">ABOUT</p>`。`check.py` 只驗證 eyebrow，其他靠人工。
- **不要重複標與頁面相同的 `lang`**，數位部 Freego 會判為不合規（HM2310200C）。

## 連結

- 文字說明目的，不用「點此」「更多」，不直接顯示網址（GN1240401E）。參考資料把標題做成連結。
- 同一頁文字相同的連結必須到同一處，否則加 `<span class="visually-hidden">補充</span>` 區分。同頁的 `<summary>` 也不得同名，同篇有多個「圖片完整說明」時 `md2article.py` 會自動補「第 N 張圖」。
- 站內連結不另開視窗。外部連結用 https，加 `target="_blank" rel="noopener"`，結尾依語系加提示：

```html
<a href="https://…" target="_blank" rel="noopener">文字<span class="visually-hidden">（另開新視窗）</span></a>
<a href="https://…" target="_blank" rel="noopener">Text&nbsp;<span class="visually-hidden">(opens in a new tab)</span></a>
<a href="https://…" target="_blank" rel="noopener">文字<span class="visually-hidden">（新しいタブで開きます）</span></a>
```

- 提示由 `i18n.fmt_external_html()` 產生，手寫 HTML 要自己加。畫面上的圖示由 CSS 加上。英文提示前的 `&nbsp;` 要放在 span 外，不能改成普通空格或省略，否則連結後的標點會單獨換行，或文字黏在一起。（人工）
- 點擊範圍至少 44px 見方。句子裡的連結不受限，獨立成段的連結加 `class="link-standalone"`，`md2article.py` 會自動處理「整段只有一個連結」的情況。目錄、參考資料、上下篇、行動紀錄相關連結與分類標籤已由 `style.css` 處理。（人工）

## 圖片

- 每張 `<img>` 都要有非空的 `alt`、`width`、`height`，放在 `<figure>` 裡並附 `<figcaption>`。純裝飾的圖改用 CSS 背景圖。唯一例外是頁尾的無障礙標章，尺寸固定 88×31，不要更動。
- `alt` 不超過 75 個中文字，英文 150 字元（HM1110103E）。詳細描述放在 `</figure>` 後的 `<details class="figure-desc">`，標題是「圖片完整說明」、Full image description 或「画像の詳しい説明」。
- 圖中的重要資訊在正文也要有文字。（人工）
- 文章圖片只收 webp 或 svg，單檔 300KB 以內，寬度 2000px 以內。

## 表格與清單

- `<table>` 要有非空的 `<caption>` 與 `<th scope="col">`，欄標題每一格都要有文字，包括左上角。
- 捲動容器 `.table-wrap` 要有 `role="region"`、`tabindex="0"` 與名稱。
- `<ol>`、`<ul>` 必須有 `<li>`。參考資料用真正的清單，不要寫成「- 」開頭的段落。
- 頁面上不得直接出現成對的 Markdown 星號，斜體寫 `<i>`，粗體寫 `<strong>`。

## 表單與互動

- `<button>` 都要寫 `type="button"`，表單控制項要有名稱。
- 切換按鈕用 `aria-pressed`，結果寫進 `role="status"`，焦點不移動。
- 全部功能都能只用鍵盤操作，焦點順序合理。不得移除焦點框，唯一例外是 `main:focus`。
- 狀態與分類不能只靠顏色表示。
- 動態效果要尊重 `prefers-reduced-motion`。
- 目前不允許 `<iframe>`、`<video>`、`<audio>`、`<embed>`、`<object>`。要加入時，先訂字幕與文字稿規範，更新 `check.py` 與無障礙聲明。giscus 的 iframe 由程式載入，不寫在 HTML。

## 對比

五組色票都要符合：文字 7:1 以上，介面元件 3:1 以上。色票規則見 `design.md`。

## 瀏覽器實測

CI 的 `a11y` 工作執行 `.github/a11y/scan.cjs`，以 axe-core 掃代表頁面的七種狀態，檢查 320px 寬不出現水平捲軸，並確認頁面不連到 giscus 以外的主機。目前試行，不擋合併，但出現的問題仍要處理。

在本機執行時，工具裝在 repo 以外的暫存目錄，版本照 `.github/workflows/ci.yml`：

```bash
npm install --no-save --prefix /tmp/a11y playwright-core@<版本> @axe-core/playwright@<版本>
python3 authoring/serve.py 8000    # 另一個終端機
NODE_PATH=/tmp/a11y/node_modules node .github/a11y/scan.cjs http://localhost:8000
```

新增頁面類型或互動元件時，把代表頁面加進 `PAGES`。

自動檢查只能找出一部分問題。改到互動或版面時，要用鍵盤走完整頁，並檢查字級最大與高對比。沒有用螢幕閱讀器實測過，就不要說測過。網站目前的檢測與標章狀態以 `accessibility.html` 為準。
