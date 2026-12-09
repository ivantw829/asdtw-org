# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

本專案所有 AI coding agent 的共用規範在 `AGENTS.md`，由下一行匯入；**專案規則只改 `AGENTS.md`**，這裡只放 Claude Code 專用的事項。

@AGENTS.md

## Claude Code 專用

- 預覽工具請用 `.claude/launch.json` 的 `site` 設定（埠號 8765）。
- `.claude/`（含預覽用的 `launch.json`）已被 `.gitignore` 排除，不會進 repo。
- 日常內容（文章、行動紀錄、文案）在主資料夾的 `main` 上直接 `ship.sh` 即可直推，不必開 worktree；以下 worktree 相關事項只適用結構性變更（走 PR）。
- 在 `.claude/worktrees/` 的 worktree 工作時，分支名是 `claude/…`；用 `ship.sh` 發布前先 `git branch -m <type>/<名稱>`，讓分支前綴對應約定式 commit 的 type。`ship.sh` 最後的 `sync.sh` 會因 `main` 已被主資料夾佔用而出現 `fatal: 'main' is already used by worktree`：此時 PR 已合併，可以忽略，之後到主資料夾執行 `bash authoring/sync.sh` 即可。
- 8765 埠被其他 worktree 的預覽佔用時，改用 `launch.json` 的 `site-alt`（8766）。
- 要預覽某個 worktree 的內容時，用 `launch.json` 的 `worktree` 設定（8767）：它執行 `.claude/worktrees/_current/authoring/serve.py`，而 `serve.py` 以腳本實際所在的 repo 為根目錄，所以先 `ln -sfn <worktree 絕對路徑> .claude/worktrees/_current` 把 `_current` 指向要預覽的 worktree，再啟動預覽。
- 工作區有站長未提交的修改、只想提交自己這次的變更時，不能用互動式的 `git add -p`：以 `git show HEAD:<檔案>` 為底套上自己的修改，經 `git hash-object -w --stdin` 寫成 blob，再用 `git update-index --cacheinfo 100644,<blob>,<檔案>` 放進暫存區；提交前用 `git diff --cached` 確認只有自己的變更。站長的修改在別的檔案、不在自己要改的檔案裡時，直接 `git commit -m "…" -- <檔案…>` 只提交列出的檔案即可；但 pre-commit 的 `build-og.py` 會 `git add -A` 分享圖相關檔案，提交後仍要用 `git show --stat` 確認。
- 在預覽瀏覽器檢查 SVG 等圖片的修改時，重新整理頁面仍會顯示快取的舊圖；要在圖片網址加查詢參數（例如 `?v=<時間戳>`）才會載入新版。`style.css` 也一樣：改完 CSS 後重新整理仍可能套用舊樣式，用 `javascript_tool` 把頁面 `<link rel="stylesheet">` 的 `href` 改成 `/assets/css/style.css?v=<時間戳>` 再檢查。
- Bash 的 `cd` 只有在工作目錄範圍內才會延續到下一次呼叫；在主資料夾與 `.claude/worktrees/` 之間切換時常會留在原處，導致在錯的分支 commit。跨 worktree 的指令一律用絕對路徑或 `git -C <路徑>`，commit 前先 `git branch --show-current` 確認。
- 主資料夾有站長未提交的修改、而 PR 要以最新的 `origin/main` 為底時：`git diff HEAD -- <檔案…> > patch` 匯出自己的變更，`git worktree add -b <type>/<名稱> .claude/worktrees/<名稱> origin/main` 開新 worktree，`git apply patch` 後在那裡重跑產物腳本（`build-shared.py` 等）並 commit，主資料夾完全不動。要拆成兩個 PR 時各開一個 worktree，用 `git merge-tree --write-tree <分支A> <分支B>` 確認合併不衝突。
- 日常內容要直推 `main`，但主資料夾的產物檔（`data/articles.json`、`authoring/og/manifest.json` 等）有站長未提交的修改時：`git worktree add --detach <暫存路徑> origin/main` 開一個暫時的 worktree，在那裡修改、重跑產物腳本並 commit，用 `git push origin HEAD:main` 推送，再 `git worktree remove` 刪掉。回主資料夾同步時 `git pull --ff-only` 會被這些檔案擋下：先 `git diff -- <檔案…> > patch` 存下站長的修改、`git checkout -- <檔案…>` 還原、`git pull --ff-only`，再 `git apply --3way patch` 套回，最後 `git restore --staged <檔案…>` 讓它維持未暫存。
- 以站長帳號推 `main` 時，遠端會印出「Bypassed rule violations for refs/heads/main … Changes must be made through a pull request」：這是 admin 繞過分支保護的正常提示，推送已經成功，不是錯誤。
- 本環境的 shell 沒有設定 `LANG`，`.githooks/commit-msg` 的「描述 72 字」實際是 72 位元組：中文一字 3 位元組，commit 標題的描述大約只能寫 24 個中文字，超過會被 hook 拒絕（CI 的 `pr-title` 不限長度）。
