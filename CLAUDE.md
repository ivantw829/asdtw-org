# CLAUDE.md

本專案所有 AI coding agent 的共用規範在 `AGENTS.md`，由下一行匯入。**專案規則只改 `AGENTS.md` 與它的分冊**，這裡只放 Claude Code 專用的事項。

@AGENTS.md

`authoring/agents/` 的分冊不會自動載入。動手前依〈任務導引〉用 Read 讀完對應的分冊。

## 預覽

`.claude/launch.json` 不進 repo（`.claude/` 已被 `.gitignore` 排除），有以下設定：

| 設定 | 埠號 | 用途 |
|---|---|---|
| `site` | 8765 | 預設，預覽主資料夾 |
| `site-alt` | 8766 | 8765 被其他 session 佔用時 |
| `worktree` | 8767 | 預覽 worktree |

- `worktree` 執行 `.claude/worktrees/_current/authoring/serve.py`。啟動前先用 `ln -sfn <worktree 絕對路徑> .claude/worktrees/_current` 指向要預覽的 worktree。
- 改完 CSS 或 SVG 後重新整理，仍可能看到快取的舊版。圖片在網址加 `?v=<時間戳>` 開啟。樣式用 `javascript_tool` 把 `<link rel="stylesheet">` 的 `href` 改成 `/assets/css/style.css?v=<時間戳>` 再檢查。

## Shell

- `cd` 只有在工作目錄範圍內才會延續到下一次呼叫，在主資料夾與 worktree 之間切換時容易停在錯的地方。跨 worktree 一律用絕對路徑或 `git -C <路徑>`，commit 前先執行 `git branch --show-current`。
- 環境沒有設定 `LANG`，commit 標題的描述大約只能寫 24 個中文字，超過會被 hook 拒絕。

## 選擇工作位置

- 日常內容在主資料夾的 `main` 上修改，被要求發布時用 `ship.sh` 直推，不必開 worktree。
- 結構性變更開分支。主資料夾有站長未提交的修改時，改用 worktree。
- 在 `.claude/worktrees/` 工作時分支名是 `claude/…`，發布前先 `git branch -m <type>/<名稱>`。
- 在 worktree 執行 `ship.sh`，最後的 `sync.sh` 可能出現 `fatal: 'main' is already used by worktree`。確認 PR 已合併後可以忽略，再到主資料夾執行 `bash authoring/sync.sh`。

## 工作區有站長未提交的修改

不要用 `ship.sh`，它會 `git add -A`。也不能用互動式的 `git add -p`。依情況選一種做法，提交前用 `git diff --cached`、提交後用 `git show --stat` 確認只有自己的變更。

**站長改的是別的檔案**

`git commit -m "…" -- <檔案…>` 只提交列出的檔案。pre-commit 仍可能加入分享圖等產物。

**站長改的是同一個檔案**

以 `git show HEAD:<檔案>` 為底套上自己的修改，經 `git hash-object -w --stdin` 寫成 blob，再用 `git update-index --cacheinfo 100644,<blob>,<檔案>` 放進暫存區。

**要開 PR，並以最新的 `origin/main` 為底**

1. `git diff HEAD -- <檔案…> > <暫存目錄>/patch` 匯出自己的變更。
2. `git worktree add -b <type>/<名稱> .claude/worktrees/<名稱> origin/main`。
3. 在新的 worktree 執行 `git apply <暫存目錄>/patch`，重跑產物腳本後 commit。
4. 拆成兩個 PR 時各開一個 worktree，用 `git merge-tree --write-tree <分支A> <分支B>` 確認合併不衝突。

**要直推 `main`，但產物檔有站長的修改**

產物檔是指 `data/articles.json`、`authoring/og/manifest.json` 等。

1. `git worktree add --detach <暫存路徑> origin/main`，在那裡修改、重跑產物腳本並 commit。
2. `git push origin HEAD:main`，再用 `git worktree remove <暫存路徑>` 刪掉。
3. 回主資料夾同步。`git pull --ff-only` 被擋下時，先用 `git diff -- <檔案…> > patch` 存下站長的修改，確認 patch 內容完整，才執行 `git checkout -- <檔案…>` 與 `git pull --ff-only`。
4. `git apply --3way patch` 套回，再用 `git restore --staged <檔案…>` 維持未暫存。
