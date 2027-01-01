# 工作流程

> 這份文件說明各項維護工作的細節，不需要用 Claude 也能照著做。第一次接手請先讀[網站維護手冊](MAINTENANCE.md)，裡面有網站全貌、定期維護、外部服務、故障排除與交接。給 AI agent（Claude Code、Gemini、Copilot、Cursor 等）讀的版本是 `AGENTS.md` 與它的分冊 `authoring/agents/*.md`，內容與本檔重疊；**改規則時兩邊與維護手冊要同步改**。

採 **trunk-based development**：`main` 永遠可部署（推到 `main` 即自動上線 asdtw.org），**日常內容（文章、行動紀錄、文案）直接 commit 到 `main` 並推送；結構性變更在短命分支完成，經 PR 與 CI 通過後 squash merge。**

結構性變更指：`assets/css/`、`assets/js/`、`authoring/`（`og/manifest.json` 與 `og/custom/` 除外）、`.githooks/`、`.github/`、`CNAME`、`LICENSE`、`README.md`、`AGENTS.md`／`CLAUDE.md`／`CONTRIBUTING.md`、三語 `accessibility.html`（隱私說明）。判斷規則在 `authoring/structural.sh`，hooks 與 `ship.sh` 共用，要改規則改這一處。

直推 `main` 就是上線，沒有 CI 緩衝；所以推送前 pre-commit 與 pre-push 都會跑 `check.py`，commit 訊息仍須符合約定式 commit。壞了就 `git revert` 新增還原 commit（不 force push）。

## 1. 分支

| 前綴 | 用途 | 範例 |
|---|---|---|
| `content/` | 文字、行動紀錄、文章 | `content/actions-2026-pride` |
| `feat/` | 新功能或新頁面 | `feat/faq-page` |
| `fix/` | 錯誤修正 | `fix/nav-focus-ring` |
| `a11y/` | 無障礙改善（commit type 用 `fix` 或 `feat`，scope 用 `a11y`） | `a11y/larger-touch-targets` |
| `style/` `refactor/` | 外觀、重構（不改行為） | `style/hero-spacing` |
| `docs/` `chore/` `ci/` | 文件、雜項、自動化 | `docs/update-claude-md` |

- 從最新的 `main` 開分支，存活不超過幾天；分支名只用小寫英數與連字號。
- 結構性變更不直接在 `main` 提交或推送（本機 hook 會擋；GitHub 端的分支保護對站長帳號可繞過，所以主要靠本機 hook）。日常內容可以直接在 `main` 上提交，不必開分支。

## 2. Commit 訊息（約定式 commit）

```
type(scope): 描述
```

- **type**：`feat` `fix` `content` `docs` `style` `refactor` `perf` `chore` `ci` `revert`
- **scope**（選填）：`home` `about` `actions` `articles` `article` `a11y` `design` `seo` `authoring` `ci`
- 描述 72 字內、不加句號；說明「為什麼」比「改了什麼」重要。
- 破壞性變更在 type 後加 `!`。

```
content(actions): 新增 2026 臺灣同志遊行紀錄
fix(a11y): 修正高對比模式下按鈕焦點框不明顯
```

## 3. 日常流程

### 一鍵發布（建議）

```bash
bash authoring/ship.sh "content(actions): 新增某某行動紀錄"
```

在 `main` 上執行時自動判斷：只有日常內容 → 檢查 → commit → 直接推 `main`；含結構性變更 → 開分支 → commit → push → 開 PR → CI 通過後自動 squash merge；最後同步本機。**兩條路徑執行後都會直接上線**；只想開 PR 給人審查時請用下面的手動流程。`--direct` 強制直推（遇結構性變更會拒絕），`--pr` 強制走 PR。

- `ship.sh` 會 `git add -A`，工作區所有未提交的變更（包含別人直接改的文案）都會一起進這個 PR。執行前先 `git status`，確認都是要一起發布的。
- 如果同樣的變更已經在另一個流程合併過，`ship.sh` 會回報「沒有任何變更可以發布」（PR 路徑會留下一個空分支），用 `git switch main && git branch -d <分支>` 清掉即可。

### 手動流程

日常內容直推：在 `main` 上 `git pull`、修改、`git add -A && git commit`、`git push`（hook 會擋結構性變更）。以下是結構性變更的 PR 流程：

```bash
git switch main && git pull
git switch -c content/<名稱>
# 修改、預覽（python3 authoring/serve.py 8000；網址不帶 .html，不能用 python3 -m http.server）
git add -A && git commit        # hook 會更新 sitemap、跑 check.py、驗證 commit 格式
git push
gh pr create --fill && gh pr merge --auto --squash
bash authoring/sync.sh
```

- **一個 PR（或一次直推）做一件事**。PR 標題就是 `main` 上的 commit 訊息，必須符合約定式 commit。
- 還原用 `git revert` 開 PR，不改歷史；`main` 不得 force push 或 rebase。
- pre-commit 會執行 `build-members.py`，在本機向 Discord 取得人數，更新首頁與關於頁的「逾 N 位」（往下取整到十位數，見第 9 節）。為了不讓人數在十位邊界晃動時污染無關的 PR，只有即時人數 ≥ N + 11 才往上、≤ N − 5 才往下，其餘維持原數字；關於頁的年月只在數字改寫時更新。連不上 Discord 只警告，不擋提交。
- pre-commit 也會更新 sitemap 日期，這些變更會跟著進 commit。提交後用 `git show --stat` 看一下，跟這次工作無關的變更請拆到另一個 PR。

### PR 與 main 衝突時

文章列表、上下篇、首頁最新文章、社員數、`feed.xml`、`sitemap.xml` 都是產物（見第 9 節），兩個 PR 同時新增文章時，後合併的那個幾乎一定會在這些地方衝突。這時在 PR 分支上執行：

```bash
python3 authoring/resolve-generated.py
git push
```

腳本會合併最新的 `main`，自動解決只牽涉產物的衝突（`data/articles.json` 與分享圖 manifest 以文章為單位合併），重建產物、跑 `check.py`，通過後 commit。真正的內容衝突（例如兩邊改了同一段文字、同一篇文章）會列出來，手動解決並 `git add` 後再執行一次即可。腳本不會 rebase、force push 或 push。

## 4. 新增一場行動紀錄

1. 在 `main` 上 `git pull`（日常內容不必開分支）
2. 在 `actions.html`、`en/actions.html`、`ja/actions.html` 的時間軸 `<ol class="timeline">` **最上方**（新到舊）複製一個 `<li>`，三語使用相同 `id`（如 `tywd-2026`），改標籤（線下聚會、技術支援等）、標題、`<time datetime>` 與說明。**地點等沒有提供的資訊不要寫，也不要自己推測。**
   - 頁面上的月曆由 `assets/js/actions-calendar.js` 讀每筆的 `<time datetime>` 自動產生（有起訖兩個 `<time>` 時中間每一天都算），不必另外維護；沒有 JavaScript 時不顯示月曆，時間軸照常列出。
3. 標題上方的「共 N 場」（`N Actions`／`全N件`）要同步 +1。
4. 三語首頁（`index.html`、`en/index.html`、`ja/index.html`）「最近的行動」固定列最新 3 場，每筆連到對應語系的 `actions.html#<id>`；新的放最上面，最舊的那筆移出首頁。
5. 先預覽確認，再 `bash authoring/ship.sh "content(actions): 新增〈行動名稱〉紀錄"`

## 4.2 公開每月帳目

帳目公開頁（三語 `finances.html`）每月一張卡片，**只改 `data/finances.json`**，頁面由 `build-lists.py` 產生。完整格式、記帳規則（秘書處墊款、歸還、其他資產）與隱私守則在 [`authoring/finances.md`](authoring/finances.md)，給維護者與 Code Agent 共用。

1. 在 `main` 上 `git pull`，於 `data/finances.json` 最後面新增一個月；`opening` 等於上個月的月底現金與秘書處墊款。
2. `python3 authoring/build-lists.py`，再 `python3 authoring/check.py`（月份不連續、期初對不上、類別錯誤都會擋下）。登錄 12 月後會自動多一張全年結算卡片。
3. 預覽三語 `finances.html`，展開明細逐筆對照，再 `bash authoring/ship.sh "content(finance): 公開 2026 年 11 月帳目"`。

**不寫個人贊助者姓名、帳號或代墊者姓名；沒有提供的數字不要推算。**

## 4.3 更新外籍移工事實查核專區

三語 `migrant-fact-check.html` 把愛聯說各集與立委質詢查核裡關於外籍移工的說法，整理成一條一條的卡片。新的一集或新的查核文章有移工相關的說法時：

1. 同一則說法已經有卡片的，只在「常見於」補上發言者與日期（連到新文章的段落），結論有變才改判定與說明；新的說法加一張卡片，放進對應主題，`id` 用英文 kebab-case，三語相同。新卡片還要寫：
   - `data-title="……？"`（接在 `data-verdict` 後面）：專屬頁 `<title>` 用的短標題，寫成問句，後面會自動接上判定，例如「移工懷孕月領 3.9 萬？錯誤」。兩段要能連起來讀而不失真；字數上限在 `authoring/claims_lib.py` 的 `SHORT_TITLE_MAX`。
   - `</details>` 後面的 `<p class="claim-permalink">`：連到這條說法的專屬頁，照既有卡片的寫法。
   - 「常見於」出現新的發言者時，先在 `authoring/claims_lib.py` 的 `SPEAKERS` 登錄三語名稱（專屬頁的 `ClaimReview` 結構化資料會用到）；日期不是 2026 年的寫成 `2027/1/3`。
2. 數字、判定與來源照原文，不另做查核；判定用頁面「方法與利益揭露」裡的對照表換成六級之一，`<p class="verdict verdict-…">` 的 class 要和卡片的 `data-verdict` 一致。
3. 原文更正時本頁跟著改。改完更新頁首的最後更新日期與條數，三語一起改，新文章開頭加上連到本頁的 `.note`。
4. 每條說法都有專屬頁 `fact-check/<id>.html`（與 `en/`、`ja/` 版），連結預覽圖就是這條說法的結果圖。專屬頁由 `python3 authoring/build-claims.py`、預覽圖由 `python3 authoring/build-og.py --claims`（需要本機 Chrome）從專區頁的卡片產生，提交時 pre-commit 會自動執行並把產物帶進 commit；**專屬頁是產物，不要手改**，要改內容就改專區頁的卡片。卡片上的「分享」按鈕只複製專屬頁的網址，「下載圖片」在讀者的瀏覽器畫直式分享圖，都不必另外產圖；改完可在本機預覽按「下載圖片」看圖，或打開 `assets/img/fact-check/<id>.jpg` 看預覽圖。
5. 執行 `python3 authoring/check.py`：它會檢查主題與判定代號，以及三語的條目是否一致。頁面是日常內容，直推 `main`（`content(fact-check): …`）。

## 4.1 發表文章

文章頁第一次由 Markdown 原稿產生，**上架後以 HTML 為準**：原稿不進 repo，也不要求保存或同步。改已上架的文章（內容、分類、定製版型）直接改 `articles/<slug>.html` 與譯文頁，各語系一起改；標題、摘要、分類、標籤、閱讀時間、更新日期等欄位同步改 `data/articles.json`，之後執行 `build-og.py`（標題或分類有變時，並更新頁面裡分享圖網址的 `?v=` 版本）、`build-lists.py`、`build-feed.py`、`check.py`。單篇需要互動或特殊樣式時，程式放 `assets/js/`、樣式放 `style.css`（走 PR），不寫行內 `<script>`／`<style>`。

1. 照 `authoring/article-sample.md` 的格式寫原稿（想先看版型，可在本機對它跑 md2article，看完刪掉產出的頁面與 JSON 那一筆，不要提交）（frontmatter：`title`、`slug`、`date`、`category`、`tags`、`summary`、`lead`，選填 `author`、`action`、`updated`、`draft`、`publishAt`；共同作者的 `author` 用「、」分隔，例如 `author: 福爾摩沙自閉大公社、筆名`，寫中文站名代表以社群名義共同署名）。分類只有「行動記事、社群公告、議題觀點、技術教學」；副標籤先看 `data/articles.json` 已有哪些，意思相近就沿用。
2. `python3 authoring/md2article.py 原稿.md --images 圖片資料夾`：產生 `articles/<slug>.html`、登錄 `data/articles.json`、轉 webp、產分享圖（需 Chrome）、更新列表／上下篇／訂閱源／sitemap，最後跑 `check.py`。目標頁面已存在時腳本會停止；只有還沒手改過的頁面（例如草稿轉正式）才加 `--force` 用原稿覆蓋。
3. 本機預覽 `/articles/<slug>` 與 `/articles`，確認後 `bash authoring/ship.sh "content(article): 新增〈標題〉"`。

- 作者可用筆名，沒填就是社群名義；未經本人同意不寫社員的真名。
- 選舉、開票這類數據文章可用視覺化區塊：行內 `{{國民黨}}`（政黨色點）與 `{{當選}}`／`{{未定}}`／`{{未當選}}`（狀態標籤），區塊 `[[數字卡]]`、`[[席次：標題]]`、`[[縣市圖：標題]]`、`[[對決：縣市｜開票進度]]`、`[[候選人]]`，格式寫在 `md2article.py` 開頭。政黨色票是 `style.css` 的 `--party-*`（五組配色都要有，高對比改用框線樣式區分），新政黨要同時登錄 `md2article.py` 的 `PARTIES` 與色票。色塊只是輔助，政黨與狀態一定也要有文字。
- 每篇文章（含譯文）頂端都有小的「分享」按鈕，按下即複製本文連結（報讀器另會念出「複製本文連結」）：`md2article.py` 產生頁面時自動加上（`i18n.share_html()`，介面文字在 `i18n.py` 的 `share_copy`／`share_copy_sr`／`share_done`／`share_fail`），由 `assets/js/share.js` 把該頁的 canonical 網址寫進讀者的剪貼簿，不連外也不存資料；沒有 JavaScript 時按鈕不顯示。`check.py` 會驗證每篇文章頁都有。
- 需要內嵌頭像框合成器的文章可用 `[[頭像框合成器]]`：`md2article.py` 會產生無 JS 提示框與預設 `hidden` 的合成器區塊（介面文字在 `i18n.py` 的 `avatar_frame`），並在該頁以 defer 載入 `assets/js/avatar-frame.js`，全程在訪客瀏覽器本機 `<canvas>` 合成、不連外也不存資料；訂閱源會自動移除互動表單、保留提示框。
- 需要內嵌社員證產生器的文章可用 `[[社員證產生器]]`，做法與頭像框合成器相同：介面文字在 `i18n.py` 的 `member_card`（配色名稱沿用 `avatar_frame` 的 `color_*`），程式是 `assets/js/member-card.js`，讀者自填名字、編號、入社日並選照片，在本機 `<canvas>` 畫成 1712×1080 的 PNG，不連外也不存資料。名字上限 12 字、編號上限 16 字（程式裡的 `NAME_MAX`、`NO_MAX`），介面上刻意不提示，超過就輸入不進去；不要改用 `maxlength`，它會切斷注音組字，也會把表情符號算成好幾個字。改卡片設計時，文章裡的九色示意圖（`assets/img/articles/member-card/card-colors.webp`）與分享圖用的兩張範例卡片（`authoring/og/custom/member-card*.webp`）要一起重產。
- 圖片寫成 `![替代文字](檔名 "圖說")`，替代文字不超過 75 個中文字（英文 150 字元）；需要更詳細的描述時，在下一行寫 `[[圖片完整說明：……]]`，會收合在圖片下方。連結一律寫成 `[描述文字](網址)`，不要直接貼網址。
- 表格要有標題（`<caption>`，只給報讀器讀，同時是捲動區域的名稱）：預設用表格上方最近的標題；表格上方沒有標題，或同一篇有兩張表格會同名時，在表格的上一行寫 `[[表格：標題]]`，否則 `md2article.py` 會停止。第一欄每格都有內容且互不重複時，自動成為列標題（`<th scope="row">`）；判斷不對時寫 `[[表格：標題｜列標題：無]]` 或 `｜列標題：3`（第幾欄）。腳本會印出每張表格的判定。欄標題每一格都要有文字，左上角那格也不能留白。
- 參考資料寫在最後的 `## 參考資料` 下面，用清單列出：「1. 」開頭是編號清單，「- 」開頭是項目符號清單。項目多時用 `### 分組名稱` 分組，每組下面接自己的清單；清單後面的一般文字（例如「本文由…協助撰寫。」）會接在清單下方。分組下面沒有清單，或一般文字後面又接清單時，`md2article.py` 會停止，多半是分組名稱忘了加 `###`。改已上架文章的參考資料時直接改 HTML：分組名稱用 `<h3>`，項目用 `<ol>`／`<ul>` 裡的 `<li>`。
- 外文書名、期刊名、判決名要用斜體時，原稿寫成 `*斜體*`（中文稿的書名、片名仍用《》），頁面上會變成 `<i>`；中文、日文稿裡只有英文字母的片段自動加上 `lang="en"`，螢幕閱讀器才會用英文發音；法文、德文等其他外語請在產生的 HTML 改成正確的 `lang`。圖說、表格標題與 frontmatter 是純文字，不轉粗體與斜體。`trans*`、`5*3` 或註記用的單獨星號會照原樣顯示；要顯示的星號剛好成對時（例如同一段有兩個註記），改用全形「＊」。改已上架的文章時直接在 HTML 寫 `<i lang="en">…</i>`（英文頁只寫 `<i>`），不要用 `<cite>`，它是引言出處專用，會自成一行。
- 現場照片可以放，但人臉與其他可辨識個人的特徵必須先模糊處理，並附替代文字與圖說；不放社員截圖。說明用的圖重畫成示意圖，圖說標明「示意圖」，圖中資訊在正文也要有文字。
- 文章列表、上下篇、相關文章與首頁「最新文章」都由腳本產生（見第 9 節），不要手改。列表頁全部文章由新到舊排列，卡片標示分類；文章頁的分類標籤連到列表頁並預先篩選該分類（`/articles?category=<代號>`，`check.py` 會驗證）。列表前有分類篩選按鈕（也由 `build-lists.py` 產生，只列有文章的分類），由 `assets/js/article-filter.js` 啟用：沒有 JavaScript 時按鈕不顯示、列出全部文章；篩選結果會告知報讀器，所選分類保留在網址 `?category=<代號>`。新增分類時，要在 `articles_lib.py` 的 `CATEGORY_KEYS` 加英數代號、在 `i18n.py` 的 `categories` 加譯名。`articles.html` 公開（index）時導覽必須有「文章」，反之亦然，`check.py` 會驗證。
- **相關文章**：文章頁留言區上方最多列三篇，依共同標籤自動挑選（越少文章用的標籤分數越高，「行動」「法律」這類太籠統的標籤不算，清單在 `articles_lib.py` 的 `RELATED_GENERIC_TAGS`），同一場行動的文章另外加分；沒有相關的就不顯示。譯文頁只列有該語系譯文的文章。挑得不好時，在 `data/articles.json` 那篇加 `"related": ["slug-1", "slug-2"]`（最多三個，會完全取代自動結果；空陣列 `[]` 表示不顯示），再執行 `build-lists.py`。例如系列文章要互相連結，就用這個欄位指定。
- 草稿（`draft: true`）不會出現在列表、sitemap 與訂閱源，但知道網址的人看得到，不要放敏感內容。
- **排程公開**：frontmatter 寫 `publishAt: 2026-12-20T09:00`（臺灣時間，日期要與 `date` 相同），頁面會以草稿上線（noindex、不進列表／首頁／上下篇／sitemap／訂閱源），`data/articles.json` 記下 `publishAt`。產生後照常手改 HTML、用 `ship.sh` 直推。時間到了，GitHub Actions 的「排程公開文章」（`.github/workflows/publish-scheduled.yml`）會執行 `authoring/publish-scheduled.py`。本 repo 的 GitHub 排程會延遲數小時才觸發，所以主要由站長 Mac 上的 launchd 定時器每 15 分鐘檢查，有到期文章才以手動執行（workflow_dispatch）觸發；Mac 關機或睡眠時，由 GitHub 排程或 Mac 醒來後的下一次檢查補上，急著公開就到 Actions →「排程公開文章」→ Run workflow。這支腳本會移除 `draft` 與 `publishAt`、把原文與譯文頁改成 index 並刪掉草稿提示、重建列表／訂閱源／sitemap、跑 `check.py`，以 `content(articles): 排程公開 <slug>` 推上 `main`。之後本機記得 `bash authoring/sync.sh`。
  - 草稿提示的文字不要手改，腳本靠它辨認要刪的區塊；找不到時會停止，不會亂刪。
  - 想看狀態：`python3 authoring/publish-scheduled.py --dry-run`。想立刻公開：在本機執行 `python3 authoring/publish-scheduled.py --now <publishAt 的時間>` 再 `ship.sh`（若不是排定的那一天公開，`date` 與頁面裡的日期要另外改）。想延後：同步改 `publishAt`、`date` 與頁面裡的日期再直推。
  - 一次性設定：站長在 GitHub 建立 fine-grained personal access token（只授權 `ivantw829/asdtw-org`，權限 Contents: Read and write），存成 repo secret `PUBLISH_TOKEN`。`main` 有分支保護，內建的 `GITHUB_TOKEN` 推不上去，它推的 commit 也不會觸發 CI 與 Pages 部署。PAT 最長一年要續期；過期時 workflow 會失敗並寄信通知。設定或換新 token 後，到 Actions →「排程公開文章」→ Run workflow 手動執行一次，會用 `git push --dry-run` 驗證寫入權限（不會推送任何東西）。
- **譯文（英／日文版）**：原文上架後，另寫一份原稿，frontmatter 加 `lang: en` 或 `lang: ja`，`slug` 與原文相同，只填 `title`、`tags`（逐一翻譯，數量與原文相同）、`summary`、`lead`，選填 `readingTime`、`updated`；日期、分類、作者、行動沿用原文。`## 參考資料` 依語系寫成 `## References`／`## 参考資料`，`[[目錄]]`、`[[提示框：…]]` 照用中文寫法。選舉視覺化區塊裡的政黨、狀態（`{{國民黨}}`、`{{當選}}`、清單的政黨欄與狀態欄）與 `[[縣市圖]]` 的縣市欄也照寫中文代號，頁面上會換成 `authoring/i18n.py` 的 `LOCALES[…]["viz"]` 譯名；標題、姓名、選區等其他欄位寫譯文。同樣用 `md2article.py` 產生 `en/articles/<slug>.html`／`ja/articles/<slug>.html`，登錄在原文的 `translations` 欄位；頁首會註明是譯文並連回原文、以原文為準。英／日文列表、上下篇、語言切換器與 hreflang 都會自動連到譯文。譯文分享圖用 `authoring/og/article-card-i18n.html` 產生（`assets/img/og/<語系>/<slug>.jpg`），與中文分享圖分開，改它不會讓中文分享圖重產。訂閱源只收中文原文。
- 刊在其他網站的文章，在 `data/articles.json` 登錄 `externalUrl`（必須是 `https://`）與 `externalSite`，只會出現在列表，不能有站內文章頁或 `translations`。
- 原文改過後，譯文頁也要跟著改。用 `--force` 重產原文時，`md2article.py` 會保留 `translations` 並提醒。
- 〈中文區神經多樣自我倡議者名錄〉（`neurodiverse-advocates-list`）的原稿由 `python3 scripts/build_directory.py 回應檔.ods -o neurodiverse-advocates-list.md` 從登錄表的回應檔（.ods、.csv、.xlsx）產生，名單依名稱排序，只列同意公開的登錄者，再交給 `md2article.py`。這篇已上架，平常增修直接改 HTML；只有要整份重建時才用腳本產生原稿並以 `--force` 覆蓋，會蓋掉手改的內容。
- 刪除文章：刪掉 `articles/<slug>.html`（與譯文頁）和 `data/articles.json` 那一筆，再跑 `python3 authoring/build-og.py --articles`、`build-lists.py`、`build-feed.py`、`build-sitemap.py`。

## 5. 無障礙規範（嚴格實施，CI 強制）

`authoring/check.py` 會擋下以下任一項：

- 頁面缺少對應語系的 `<html lang>`（`zh-Hant-TW`／`en`／`ja`）、`<main>`、`<nav aria-label>`、跳到主要內容連結；`<h1>` 不是恰好一個；標題跳級。
- 色票文字對比低於 7:1（AAA），或介面元件低於 3:1；兩份深色或高對比色票不一致；高對比的元件規則（`:root[data-theme="high"] …`）沒有對應的系統版（`prefers-contrast: more`）。
- `font-size` 使用 px；`style=`、`<style>`、行內事件、行內 `<script>`、外部 CSS／JS（唯一例外：文章頁以 defer 載入的 `assets/js/comments.js`，它再載入 giscus 留言；另允許文章頁載入本機 `share.js`（頂端的「分享」按鈕，複製本文連結）、列表頁載入本機 `article-filter.js`、名錄頁載入本機 `directory-filter.js`、移工查核專區載入本機 `fact-check-filter.js`、`fact-check-card.js` 與 `fact-check-share.js`（每條說法的分享與下載圖片；說法專屬頁只載入後兩者）、行動紀錄頁載入本機 `actions-calendar.js`、含合成器的文章頁載入本機 `avatar-frame.js`、含社員證產生器的文章頁載入本機 `member-card.js`）。
- `<img>` 沒有 `alt`，或 `alt` 超過 75 個中文字（英文頁 150 字元，數位部檢測 HM1110103E）：替代文字只寫摘要，詳細描述放在 `</figure>` 後的 `<details class="figure-desc">`（文章原稿寫在圖片下一行的 `[[圖片完整說明：……]]`）。
- `<table>` 沒有非空的 `<caption>` 或欄標題 `<th scope="col">`（文章原稿在表格上一行寫 `[[表格：標題]]`），或有欄標題是空白的（左上角那格也要寫）。
- `<ol>`／`<ul>` 裡沒有 `<li>`，或參考資料的項目寫成以「- 」開頭的 `<p class="sources-note">`（WCAG 1.3.1）：看起來像清單，螢幕閱讀器卻讀不出清單，也不知道有幾項。項目要寫成 `<li>`，分組名稱寫成 `<h3>`。
- 頁面上直接顯示成對的 Markdown 星號（`*斜體*`、`**粗體**`；`<pre>`、`<code>` 裡的不算）：斜體寫成 `<i>`，粗體寫成 `<strong>`；要顯示星號本身時改用全形「＊」。
- `<button>` 沒有 `type`；連結文字空白或只有「點此」「更多」；連結文字直接是網址（數位部檢測 GN1240401E，參考資料請把標題做成連結，原稿寫成 `[描述文字](網址)`，`md2article.py` 遇到裸網址會停止）。
- 頁面（404 除外）沒有恰好一組定位點快速鍵 `accesskey` U（上方功能區塊，頁首片段檔開頭）、C（中央內容區塊，頁首片段檔結尾）、Z（下方功能區塊，頁尾片段檔開頭）。按法與全站架構寫在三語網站導覽 `sitemap.html`（數位部檢測 GN1240500E），頁尾有連結。
- `<title>` 與其他頁面重複；`aria-labelledby`／`aria-describedby`／`aria-controls`／`<label for>` 指向不存在的 id；表單控制項沒有 `<label>`；標籤沒有正確巢狀或關閉、屬性重複（WCAG 4.1.1）。
- 同一頁有文字相同、目的不同的連結，或有兩個以上同名的 `<summary>`：在裡面加 `<span class="visually-hidden">補充</span>` 讓名稱不同（文章原稿的連結寫成 `[文字](網址 "補充")`；同篇有多個「圖片完整說明」時 `md2article.py` 會自動補上「第 N 張圖」）。
- 另開新視窗的連結沒有 `rel="noopener"`，或連結結尾沒有放在 `<span class="visually-hidden">` 裡的該語系另開提示（「（另開新視窗）」／`(opens in a new tab)`／「（新しいタブで開きます）」）。畫面上這段文字由 CSS 換成另開新視窗的圖示，螢幕閱讀器仍會讀出來；Markdown 原稿與 `build-lists.py` 會自動加，手寫 HTML 要自己加。英文的提示前面還要有不換行空格，放在 span 外，寫成 `連結文字&nbsp;<span class="visually-hidden">(opens in a new tab)</span>`：用普通空格時，參考資料裡連結後面的引號、逗號會單獨掉到下一行；省略空格時，連結文字和提示會連在一起。這個空格 `check.py` 不檢查，靠人工注意。
- 頁首／頁尾／閱讀設定（含頂部右側語言切換器）與 `authoring/partials/{zh,en,ja}/` 不一致（只改片段檔，再執行 `python3 authoring/build-shared.py`）；各語系公開頁導覽沒有恰好一個 `aria-current="page"`，或語言切換器沒有恰好一個 `aria-current="true"`。
- 中文或日文頁面的純英文標籤（如 `<p class="eyebrow">ABOUT</p>`）沒有標 `lang="en"`。其他內文中的外語片段也要標 `lang`（專有名詞、人名與網址除外），這部分靠人工注意。
- 內文出現與頁面 `<html lang>` 相同的 `lang`（數位部 Freego 檢測碼 HM2310200C 會判為不合規）；語言切換器中目前語言的連結只標 `hreflang`。
- 站內連結或錨點指向不存在的目標；sitemap 缺頁。
- 加入 `<video>` `<audio>` `<iframe>` 等多媒體：必須先補上字幕／文字稿規範與更新 `check.py`。

文章原稿中文字相同、目的不同的連結（例如參考資料裡好幾個「全文」「PubMed」），寫成 `[全文](網址 "Fazel 等（2009）")`：引號裡的補充只給螢幕閱讀器讀（WCAG 2.4.9），畫面不變。

點擊範圍至少 44px 見方（WCAG 2.5.5）：句子中的內文連結不受此限；手寫頁面中獨立成段的連結要加 `class="link-standalone"`，文章由 `md2article.py` 自動處理。這項目前沒有自動檢查。

CI 另有 `a11y` 工作（`.github/a11y/scan.cjs`）：以 axe-core 在瀏覽器實測代表頁面 × 七種狀態（淺色、深色、高對比、系統深色、系統高對比、320px 寬的字級「大」與「最大」），並斷言 320px 寬不出現水平捲軸、頁面不連到 giscus 以外的外部主機。檢測工具只裝在 CI 的暫存目錄，不進 repo、不上線；目前是試行，結果不擋合併。本機要跑時：`npm install --no-save --prefix /tmp/a11y playwright-core@<版本> @axe-core/playwright@<版本>`（版本見 `.github/workflows/ci.yml`），起 `python3 authoring/serve.py 8000` 後執行 `NODE_PATH=/tmp/a11y/node_modules node .github/a11y/scan.cjs`。新增頁面類型或互動元件時，把代表頁面加進 `scan.cjs` 的 `PAGES`。

自動檢查無法取代人工測試。涉及互動的變更，請在 PR 勾選：鍵盤走完整頁、字級最大與高對比下不破版；有條件時用 VoiceOver 或 NVDA 讀過。

## 6. Meta／SEO 規範（CI 強制）

- 每頁需有 canonical、`robots`（404 為 `noindex`）、50～160 字的 description、OG／Twitter 圖（`twitter:card` 為 `summary_large_image`）與 favicon／apple-touch-icon。
- 網址不帶 `.html`：站內連結、canonical、og:url、hreflang 一律寫 `/about`、`/articles/<slug>`，首頁寫 `/`、`/en/`（檔案仍是 `.html`，GitHub Pages 會自動對應；`check.py` 會擋下帶 `.html` 的站內連結）。
- 首頁需有 Organization＋WebSite JSON-LD，內頁需有 BreadcrumbList（最後一項須等於 canonical）。事實查核說法專屬頁另有 ClaimReview（由 `build-claims.py` 產生；判定為「意見」的不放，專區頁也不放，同一條說法只出現在它的專屬頁）。刻意不放 Event（行動沒有街道地址）；JSON-LD 不得出現所屬團體名稱或舊信箱。
- 改站名、標語或分享圖設計後執行 `python3 authoring/build-og.py`（需 Chrome）並提交 `assets/img/` 的產物；`og.jpg` 必須是 1200×630、小於 300KB。
- 文章頁的分享圖是 `assets/img/og/<slug>.jpg`（`authoring/og/article-card.html` 產生），標題或分類改了會被判定過期，`check.py` 會提示重產。個別文章需要專屬分享圖時，在 `authoring/og/custom/<slug>.html` 放一份 1200×630 的範本（內容寫死、不帶參數），`build-og.py` 會改用它產生原文的分享圖，改範本同樣會被判定過期；譯文的專屬範本放在 `authoring/og/custom/<語系>/<slug>.html`（例如 `custom/en/`），沒有就用通用範本。改專屬範本或 `article-card-i18n.html` 後要手動執行 `python3 authoring/build-og.py --articles`，pre-commit 只在 `data/articles.json` 或 `article-card.html` 有變更時自動執行。

## 7. 隱私與內容守則

以下是站長明確做過的決定，大多數 CI 擋不到，修改文案前請先讀完。

- **現場照片的人臉必須模糊處理，不列社員名單。** 這是社群的決定，用來保護身心障礙者與性別少數社員；不放社員的私訊或 Discord 截圖。
- **網站上不得出現「捍衛全台學權行動」**（社群所屬的團體），包括 JSON-LD；活動只寫社群自己的參與。唯一例外：〈站出來！爭取家務移工合理薪資與休假權益〉（`articles/migrant-care-workers-rally.html` 及譯文頁）的聲援單位名單與圖卡，比照其他聲援團體列名，不註明與社群的關係。
- **綱領文字**（首頁定位句與四點主張、`positions.html`「我們的立場」全文）由站長定稿，**一字不改照登**，包括標點；只能為版面斷行，不要改寫、刪減或新增句子。
- **社群秩序原文**（`about.html#order`）是「管理員依本社群的綱領維持秩序。當社員的言行讓其他社員，特別是障礙者與性少數，無法安心參與時，管理員會介入處理，必要時可將其移出社群。」不要改寫成其他規則。
- **歡迎對象的措辭是「當事人優先」**：歡迎各種程度的身心障礙者、任何性別與性傾向的人；健全者與異性戀者可以加入，但以當事人的需求為優先。不要寫成「不歡迎」。
- 網站不列出創辦人（關於頁、頁尾、首頁文案與 JSON-LD 都不寫），也不另外寫簡介；文章署名不在此限。
- **授權**：網站原始碼採 MIT（`LICENSE`）；文章採 CC BY-NC-ND 4.0，著作權屬作者（社群名義的文章屬社群）；綱領、標誌、品牌素材與各頁文案保留所有權利，所有繪師皆不接受 AI 二次創作。範圍寫在 README「授權」、頁尾（三語 `authoring/partials/*/footer.html`）與投稿指引「文章的授權」，改授權時三處一起改，並取得已刊出文章作者的同意。
- **不要編造事實**（日期、人數、經歷、無障礙測試結果）。沒有提供就留空或詢問站長。無障礙聲明不得宣稱已通過認證或實機測試，除非真的做過。
- 說明社群設計（例如身分組）時，用**重畫的示意圖**，不用站長或社員的截圖。示意圖不得出現真實社員的選擇、頭像或政黨名稱，圖說要標明「示意圖」，圖中的資訊在正文也要有同樣內容的文字。關於頁的身分組示意圖依區塊拆分為六張、三語各一（`assets/img/roles/<區塊>{,-en,-ja}.svg`，含通知偏好、神經多樣性、精神障礙、性別認同、性取向、浪漫傾向；「想查看的頻道」與「臺灣政黨傾向」不畫進示意圖；通知偏好只畫選項名，其餘五區含各選項說明文字，性別認同／性取向／浪漫傾向附旗幟圖示）。
- 排版：全形標點，中文與英數之間加半形空格，引號用「」；語氣認真正式，一律使用繁體中文。
- 不提交：金鑰、私人信件、社員的全名與聯絡方式、可辨識的未成年人資訊。已提交的敏感內容即使刪除仍留在歷史裡，提交前請確認。
- 不使用 Cookie、分析或追蹤碼，不載入外部字體與腳本；若要新增，須先更新「隱私說明」。目前唯一的例外是文章頁的 giscus 留言（留言存放在本 repo 的 GitHub Discussions「文章留言」分類，原文與譯文以 slug 共用一串），已寫進三語的隱私說明。讀者捲動到留言區附近（或焦點移進留言區、網址直接指向留言區）時才向 giscus 連線，只讀文章不會連線；隱私說明如此揭露，`check.py` 會驗證 `comments.js` 仍是延後載入。文章頁留言區的說明只放一句提醒並連到隱私說明，外加 giscus 載入不了時可用的 GitHub Discussions 後備連結，隱私內容不在文章頁另寫。
- 提交信箱使用 GitHub noreply 位址。

## 8. 設計與品牌

- 視覺沿用 [me.asdtw.org](https://me.asdtw.org/)（奶白紙張、琥珀黃、青綠、襯線標題、膠囊導覽），但灰字與琥珀褐文字色已加深到 AAA 對比，**不要換回個人站的原色票**。字體只用系統字體，不載入 Google Fonts（隱私）。
- **色票只在 `assets/css/style.css` 頂端的 token**。深色與高對比各有兩份（`[data-theme=…]` 按鈕版與 media query 系統版），改色時兩處要一起改。互動元件的外框用 `--border`，`--line` 只用於裝飾。
- 首頁主視覺是設計師交付的三個 SVG（`assets/img/hero-light/dark/high.svg`），依配色以 CSS 背景圖載入，字級調到「特大」以上時隱藏。換圖須符合規格：只用指定色票、viewBox `0 0 600 800`、小於 50KB、不得有 text、漸層或濾鏡（`check.py` 會驗證）。
- 品牌素材在 `assets/img/brand/` 與 `assets/img/frames/`：`lockup-dark.svg`／`lockup-light.svg` 用於頁尾（淺色配色用 dark，深色與高對比用 light）。彩虹版 `lockup-rainbow.svg`（淺色用）與 `lockup-rainbow-clear.svg`（深色、高對比用）**只能放在 `.badge-pride` 內**，目前僅用於行動紀錄頁。404 的品牌橫幅 `.err-banner` 用 `banner-coral.svg`（淺色）、`banner-dark.svg`（深色與高對比），滑鼠滑過時淡入 `banner-rainbow.svg`。`frames/ring.svg`、`frames/strip.svg`、`frames/band.svg` 是頭像框的三種版型（開口環、字帶、環加字帶）彩虹版，`frames/solid/` 是各版型的八種單色版，供頭像框合成器繪製。
- 裝飾性元素一律 `aria-hidden="true"`；**頁首站名維持真文字**，不要改成圖片。
- 網站圖示（`assets/img/favicon.svg`、`apple-touch-icon.png`、`icon-192.png`、根目錄 `favicon.ico`）來自品牌識別交件，不由腳本產生。`favicon.ico` 必須含 16／32／48 三種尺寸；換圖示時這些檔案一起換。
- 網站可以安裝到手機主畫面（PWA）：三語各有一份 `manifest.webmanifest`（根目錄、`en/`、`ja/`），每頁 `<head>` 以 `<link rel="manifest">` 指向該語系的那份。主畫面圖示用炭灰底的彩虹馬卡龍版（`assets/img/app-icon-*.png`，其中 maskable 版外圍多留邊，Android 裁成圓形時才不擠），只用在 manifest，不取代分頁圖示；啟動畫面底色（`background_color`）也用同一個炭灰 `#3a3a3c`。改站名、`theme-color` 或主畫面圖示時要一起改。安裝方式寫在公告文章〈官網可以加到手機主畫面了〉（`articles/install-to-home-screen.html`），改名稱、圖示或安裝行為時要一併更新該文。網站刻意不加 service worker，不在訪客裝置上快取內容，所以網頁更新後，安裝的使用者也會立刻看到新版；要加離線快取，得先改三語的隱私說明。`check.py` 會驗證。
- 品牌原始檔（含設計規格書）在 repo 之外，色票與使用規範以規格書為準；需要時向站長索取。

## 9. 哪些內容是自動產生的

以下區塊由腳本寫進 HTML 的註解標記之間，**不要手改標記之間的內容**（會被覆寫，`check.py` 也會報錯）：

| 內容 | 唯一來源 | 腳本 | 何時自動執行 |
|---|---|---|---|
| 頁首、頁尾、閱讀設定（`<!--shared:…-->`） | `authoring/partials/` | `build-shared.py` | 片段檔有變更時由 pre-commit 執行 |
| 文章列表、上下篇、相關文章、首頁最新文章（`<!--lists:…-->` 等） | `data/articles.json` | `build-lists.py` | pre-commit |
| 帳目公開的月份卡片與目前狀況（`<!--lists:finance…-->`） | `data/finances.json`（格式見 `authoring/finances.md`） | `build-lists.py` | pre-commit |
| 訂閱源 `feed.xml`（含全文） | `data/articles.json`＋`articles/*.html` | `build-feed.py` | pre-commit |
| `sitemap.xml` | 各頁的 robots 設定 | `build-sitemap.py` | pre-commit |
| 社員數「逾 N 位」（`<!--members:…-->`） | Discord 邀請連結 | `build-members.py` | pre-commit（連不上只警告） |
| 分享圖 `og.jpg`、`assets/img/og/<slug>.jpg` | `authoring/og/*.html` | `build-og.py`（需要 Chrome 與 macOS） | 文章有變更時由 pre-commit 執行 |
| 事實查核說法專屬頁 `[en/\|ja/]fact-check/<id>.html` | 三語 `migrant-fact-check.html` 的卡片 | `build-claims.py` | pre-commit |
| 說法專屬頁的預覽圖 `assets/img/fact-check/[<語系>/]<id>.jpg`（雜湊在 `data/fact-check-og.json`） | 同上＋`assets/js/fact-check-card.js`、`authoring/og/claim-card.html` | `build-og.py --claims`（需要 Chrome 與 macOS） | 專區頁或繪圖程式有變更時由 pre-commit 執行 |

- `build-shared.py`、`build-lists.py`、`build-feed.py`、`build-claims.py` 都有 `--check`，可以單獨確認某一類產物是不是最新。
- **社員數只能在本機取得後靜態寫入，不要改成在訪客端用 JS 呼叫 Discord API**：那樣會讓訪客的瀏覽器連到 Discord，違反隱私說明（見 PR #16）。
- 改站名、標語或分享卡設計（`authoring/og/card.html`）後，要手動執行 `python3 authoring/build-og.py` 並提交產物。

## 10. 新增頁面（與多語系）

本站採純靜態子目錄多語系：繁體中文為預設（根目錄 `/`）、英文在 `/en/`、日文在 `/ja/`；文章頁原文在 `/articles/*.html`，有譯文的另有 `/en/articles/*.html`、`/ja/articles/*.html`（見 4.1「譯文」）；英／日文文章列表頁有譯文就連到譯文，沒有就連向原語言文章頁。多語系共用設定在 `authoring/i18n.py`。

1. 在根目錄、`en/`、`ja/` 各複製既有頁面，保留 `<head>`（canonical、og:url、四條 `hreflang` 寫完整網址，網域以 `CNAME` 為準）與三組 `<!--shared:…-->` 標記。
2. 保留切頁轉場需要的 `<link rel="expect" href="#page-end" blocking="render">` 和 `</footer>` 後的 `<span id="page-end" hidden></span>`，少了切頁會閃白。
3. 若為主要導覽頁面，在 `authoring/partials/{zh,en,ja}/header.html` 的導覽各加一項，並在 `authoring/i18n.py` 的 `NAV_PAGES` 登錄；不放進頂部主要導覽的常設公開頁（例如 `faq.html`、`directory.html`、`glossary.html`、`migrant-fact-check.html`、`collaborate.html`、`anti-fraud.html`、`finances.html`、`sitemap.html`）只登錄在 `PUBLIC_PAGES`，並放入 `authoring/partials/{zh,en,ja}/footer.html` 分欄頁尾；三語網站導覽頁（`sitemap.html`）的「網站架構」清單也要加一項。
4. 新增的是專題時，在 `authoring/i18n.py` 三語的 `topics` 各加一項（頁面檔名、標題、簡介、標籤），再執行 `python3 authoring/build-lists.py`：文章列表頁的分類篩選「專題」就會列出，不必加進主要導覽。
5. 執行 `python3 authoring/build-shared.py` 和 `python3 authoring/build-sitemap.py`，再跑 `check.py`。

### 贊助跳轉頁

`oen/`（每月定期定額）與 `oen-link/`（單次贊助）是 noindex 的跳轉頁，連到 `asdtw.oen.tw`，不使用共用的頁首頁尾，`check.py` 也不檢查。改金額、方案或回饋時，三語 `sponsor.html`、這兩頁的 description 與各自的 `og.jpg` 要一起改。

### Discord 跳轉頁

`discord/` 與 `dc/` 是 noindex 的跳轉頁，連到 Discord 邀請連結，各有自己的 `og.jpg`，`check.py` 也不檢查。更換邀請連結時，這兩頁要和全站其他頁面的連結一起改。

## 11. 初次設定（只需做一次）

```bash
git config core.hooksPath .githooks
git config commit.template .gitmessage
git config pull.ff only && git config push.autoSetupRemote true && git config fetch.prune true
```

GitHub 端（CI 已在 main 跑過一次後）：`bash authoring/setup-github.sh`（squash only、自動刪分支、保護 main）。

## 12. 緊急情況

日常內容已可直推 `main`；`ALLOW_MAIN_COMMIT=1` / `ALLOW_MAIN_PUSH=1` 只用來略過「結構性變更要走 PR」的限制（網站壞掉要立刻修 CSS／JS 時），事後補 PR 或 issue 說明。
