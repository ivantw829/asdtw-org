# 發布、Git 與 CI

本檔是 `AGENTS.md` 的分冊。commit、發布、開 PR、解衝突，或 hook 與 CI 出錯時讀這份。對應 `CONTRIBUTING.md` 第 1、2、3、11、12 節。

**沒有被要求就不要 commit、push 或開 PR。**

## 選擇路徑

| 使用者的要求 | 做法 |
|---|---|
| 只要 commit | `git add <檔案>`、`git commit`，不推送 |
| 要開 PR 給人看 | 開分支、commit、`git push`、`gh pr create`，不設定自動合併 |
| 要發布、上線 | `bash authoring/ship.sh "type(scope): 描述"` |

`ship.sh` 兩條路徑都會**直接上線**：

- 在 `main` 上、只有日常內容：commit 後直接推 `main`。
- 含結構性變更，或在功能分支上：開分支、commit、推送、開 PR，CI 通過後自動 squash merge，最後執行 `sync.sh`。等待上限 5 分鐘，逾時會列出 CI 狀態並以失敗結束，PR 仍可能在之後自動合併。
- `--direct` 強制直推，遇到結構性變更會拒絕。`--pr` 強制走 PR。
- 第二個參數可以指定分支名。環境變數 `CO_AUTHOR` 是共同作者，`PR_BODY` 是 PR 內文。

**`ship.sh` 會 `git add -A`**，工作區所有未提交的變更都會一起發布，包含站長直接改的文案。執行前先看 `git status`，有不屬於這次工作的變更時改用手動流程。回報「沒有任何變更可以發布」代表同樣的變更已經合併過，若留下空分支，用 `git switch main && git branch -d <分支>` 清掉。

## Commit 與分支

格式是約定式 commit：`type(scope): 描述`，破壞性變更在 type 後加 `!`。

- type：`feat` `fix` `content` `docs` `style` `refactor` `perf` `chore` `ci` `revert`
- 常用 scope：`home` `about` `actions` `articles` `article` `a11y` `design` `seo` `authoring` `ci` `finance` `fact-check` `og`
- 描述不加句號，說明「為什麼」比「改了什麼」重要。
- `commit-msg` hook 限制描述 72 字。環境沒有設定 `LANG` 時會以位元組計算，中文大約只能寫 24 字，超過會被拒絕。PR 標題不限長度，但格式相同。
- 分支名是 `<type>/<英數與連字號>`，無障礙改善可用 `a11y/`（commit type 仍用 `fix` 或 `feat`）。從最新的 `main` 開分支。
- 採 squash merge，PR 標題就是 `main` 上的 commit 訊息。
- 提交信箱使用 GitHub noreply 位址。

## Hooks 會做什麼

每個 clone 要啟用一次：`git config core.hooksPath .githooks`。

**pre-commit**

1. 在 `main` 上拒絕結構性變更。
2. 更新社員數、文章列表、訂閱源、查核專屬頁與 sitemap，並加入這次 commit。片段檔、文章資料或查核卡片有變更時，另外同步共用區塊或重產分享圖。
3. 執行 `check.py`，失敗就擋下。

**commit-msg** 檢查訊息格式。**pre-push** 推 `main` 時拒絕結構性變更，並再跑一次 `check.py`。

因為 hook 會加入檔案，提交後要用 `git show --stat` 檢查。社員數或 sitemap 日期的變更若與這次工作無關，告知使用者，必要時拆開。

`ALLOW_MAIN_COMMIT=1` 與 `ALLOW_MAIN_PUSH=1` 只能在網站壞掉、需要立刻修復，而且站長同意時使用，事後補 PR 或 issue 說明。不要用 `--no-verify` 略過檢查。

## CI

`.github/workflows/ci.yml` 有三項工作：

| 工作 | 內容 | 擋合併 |
|---|---|---|
| `check` | `python3 authoring/check.py` | 是 |
| `pr-title` | PR 標題符合約定式 commit | 是 |
| `a11y` | axe-core 瀏覽器實測，見 `accessibility.md` | 否，試行中 |

`main` 的分支保護要求 PR 分支包含最新的 `main`。站長帳號可以繞過保護，直推日常內容時遠端會印出「Bypassed rule violations for refs/heads/main」，這是正常提示，推送已經成功。

## PR 與 main 衝突

兩個 PR 同時新增文章時，列表、feed、sitemap 幾乎一定會衝突。在 PR 分支上、工作區乾淨時執行：

```bash
python3 authoring/resolve-generated.py
git push
```

腳本會合併最新的 `main`、解決產物的衝突、重建、跑 `check.py`，通過後 commit，不會 rebase 或 push。真正的內容衝突會列出來，手動解決並 `git add` 後再執行一次。不要手改產物裡的衝突標記。

## 還原

用 `git revert` 新增一個 commit，不改歷史。日常內容可以直推，結構性變更走 PR。`main` 不得 force push 或 rebase。

## 排程公開

文章的 `publishAt` 到期後由 `.github/workflows/publish-scheduled.yml` 推上 `main`，做法見 `articles.md`。因此 `main` 可能在工作途中前進，推送前先 `git fetch`。

- 本 repo 的 GitHub `schedule` 事件自 2026-12-11 起才開始觸發，而且每隔數小時才執行一次，只能當備援。主要由站長 Mac 上的 launchd 定時器每 15 分鐘檢查，有到期文章才以 `workflow_dispatch` 觸發，Mac 關機或睡眠時不會執行。
- 需要 repo secret `PUBLISH_TOKEN`（站長的 fine-grained PAT，只授權本 repo，Contents: Read and write）。`GITHUB_TOKEN` 推不上受保護的 `main`，也不會觸發 CI 與 Pages 部署。token 由站長建立與更換，agent 不要經手。
