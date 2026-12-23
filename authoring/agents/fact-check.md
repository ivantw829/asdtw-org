# 外籍移工事實查核專區

本檔是 `AGENTS.md` 的分冊。更新查核說法、判定或專屬頁時讀這份。對應 `CONTRIBUTING.md` 4.3 節。

## 架構

| 內容 | 位置 | 可以手改 |
|---|---|---|
| 說法卡片 | 三語 `migrant-fact-check.html` | 是，唯一來源 |
| 每條說法的專屬頁 | `[en/\|ja/]fact-check/<id>.html`，網址 `/fact-check/<id>` | 否，`build-claims.py` 產生 |
| 連結預覽圖 | `assets/img/fact-check/[<語系>/]<id>.jpg` | 否，`build-og.py --claims` 產生 |
| 共用邏輯 | `authoring/claims_lib.py` | 結構性變更 |

說法來自愛聯說各集與立委質詢查核的文章。專區只整理原文，**數字、判定與來源照原文，不另做查核**。原文更正時本區跟著改。

## 新增或更新說法

1. 先找有沒有同一則說法的卡片。有的話只在「常見於」補上發言者與日期，連到新文章的段落，結論有變才改判定與說明。
2. 沒有才新增卡片，複製既有卡片修改，放進對應主題。三語使用相同的 `id`（英文 kebab-case）、主題與判定。
3. 出現新的發言者時，先在 `claims_lib.py` 的 `SPEAKERS` 登錄三語名稱。這是結構性變更，整包要走 PR。
4. 更新三語頁首的最後更新日期與條數。
5. 新文章開頭加上連到專區的 `.note`。
6. 執行 `build-claims.py`、`build-og.py --claims`（需要 Chrome）、`build-sitemap.py`、`check.py`，並打開預覽圖確認文字沒有超出版面。
7. 訊息用 `content(fact-check): …`。

## 卡片格式

`<article class="claim-card" id data-topic data-verdict data-title aria-labelledby="<id>-t">`，屬性順序照既有卡片。

- **主題** `data-topic` 固定七類：`insurance`、`pregnancy`、`shelter`、`absconding`、`wages`、`fund`、`rights`。
- **判定** `data-verdict` 固定六級，標籤的 class `verdict-…` 必須一致：

| 代號 | 判定 |
|---|---|
| `false` | 錯誤 |
| `partly` | 部分正確 |
| `misleading` | 誤導或缺脈絡 |
| `mostly` | 大致正確 |
| `unverified` | 無法確認 |
| `opinion` | 意見 |

- 各集原文用語與六級的對照表在頁面的「方法與利益揭露」。判定一律用文字加形狀圖示，不只靠顏色。
- **短標題** `data-title` 接在 `data-verdict` 後面，寫成問句，專屬頁的 `<title>` 會在後面接上判定，例如「移工懷孕月領 3.9 萬？錯誤」。兩段連起來讀不能失真。說法有好幾句、只有一部分成立時，不要拿不成立的那句配「部分正確」。字數上限在 `SHORT_TITLE_MAX`。
- 標題是說法本身，接著是判定與一句話結論。`<details class="claim-more">` 收合完整說明、「說對的部分」、常見於與資料來源。
- `</details>` 後要有 `<p class="claim-permalink">` 連到專屬頁。
- 「常見於」沒寫年份的日期都算 2026 年，其他年份寫成 `2027/1/3`。

## 專屬頁與結構化資料

- 專屬頁由卡片展開，列出同主題的其他五條說法，三語 hreflang 互指，並收進 sitemap。專區刪掉的說法，專屬頁也會刪掉。
- `ClaimReview` 只放在專屬頁，不在專區重複。只寫判定文字，不給分數。判定為「意見」的不放。

## 篩選與分享

- `fact-check-filter.js` 只在專區載入，一次顯示一項，預設「先看重點數字」。選擇存在網址的 `?topic=&verdict=`，網址指向某條說法時自動切到它的主題。沒有 JS 時顯示主題跳轉連結與全部說法。條數由程式計算。
- `fact-check-share.js` 提供「分享」（只複製專屬頁網址，不開系統分享選單，複製不了時顯示網址）與「下載圖片」（在瀏覽器以 `<canvas>` 畫 1080×1350 的 PNG）。`fact-check-card.js` 是共用的繪圖程式（`window.FactCheckCard.render`），必須在它之前載入。專屬頁也載入這兩支程式，沒有 JS 時按鈕不出現。
- 介面文字在 `[data-fact-main]` 的 `data-share-*`，其中 `data-share-base` 是專屬頁的路徑前綴。
- 繪圖程式的色票與 `style.css` 的淺色 token 相同，改色要一起改，並重產預覽圖。
- 卡片版面是「說法 → 判定 → 事實」，窄螢幕與字級特大以上改單欄。
