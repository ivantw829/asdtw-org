#!/usr/bin/env bash
# 一鍵發布，依變更內容自動選路徑：
#   · 在 main 上、且只有非結構性變更（文章、行動紀錄、文案等）→ 檢查 → commit → 直接推 main（立即上線）
#   · 含結構性變更（見 authoring/structural.sh）或在功能分支上 → 開分支 → commit → push → 開 PR → CI 通過後自動 squash merge
# 用法：bash authoring/ship.sh [--direct|--pr] "type(scope): 描述" [分支名]
#   --direct：強制直推 main（含結構性變更時拒絕）；--pr：強制走 PR。
# 環境變數：CO_AUTHOR（提交共同作者）、PR_BODY（PR 內文）
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

mode=auto
case "${1:-}" in
  --direct) mode=direct; shift ;;
  --pr) mode=pr; shift ;;
esac
msg="${1:?用法：bash authoring/ship.sh [--direct|--pr] \"type(scope): 描述\" [分支名]}"
pattern='^(feat|fix|content|docs|style|refactor|perf|chore|ci|revert)(\([a-z0-9-]+\))?!?: .+'
printf '%s' "$msg" | grep -Eq "$pattern" || { echo "✗ 訊息不符合約定式 commit：$msg" >&2; exit 1; }
type="${msg%%[(:!]*}"

commit_staged() {
  if [ -n "${CO_AUTHOR:-}" ]; then
    git commit -q -m "$msg" -m "Co-Authored-By: $CO_AUTHOR"
  else
    git commit -q -m "$msg"
  fi
}

git fetch -q origin
branch=$(git branch --show-current)

if [ "$branch" = "main" ]; then
  # 先快轉到最新 main（工作區有未提交的變更時，只在不衝突時成功）
  git merge -q --ff-only origin/main || { echo "✗ main 無法快轉到 origin/main，請先處理（git status）。" >&2; exit 1; }
  git add -A
  structural=$(git diff --cached --name-only | bash authoring/structural.sh)
  if [ "$mode" = auto ]; then
    if [ -n "$structural" ]; then mode=pr; else mode=direct; fi
  fi
  if [ "$mode" = direct ] && [ -n "$structural" ]; then
    echo "✗ 含結構性變更，不能直接推 main，請用 --pr：" >&2
    echo "$structural" | sed 's/^/    /' >&2
    exit 1
  fi
  if [ "$mode" = direct ]; then
    if git diff --cached --quiet; then echo "✗ 沒有任何變更可以發布。" >&2; exit 1; fi
    commit_staged
    git push -q origin main
    echo "✓ 已直接推上 main（$(git rev-parse --short HEAD)），GitHub Pages 部署中。"
    bash authoring/sync.sh
    exit 0
  fi
  branch="${2:-$type/$(date +%Y%m%d-%H%M%S)}"
  git switch -q -c "$branch"
else
  [ "$mode" = direct ] && { echo "✗ --direct 只能在 main 上使用。" >&2; exit 1; }
  git add -A
fi

if ! git diff --cached --quiet; then
  commit_staged
elif [ -z "$(git log origin/main..HEAD --oneline)" ]; then
  echo "✗ 沒有任何變更可以發布。" >&2
  exit 1
fi

git push -q -u origin "$branch"
if ! gh pr view "$branch" >/dev/null 2>&1; then
  gh pr create --base main --head "$branch" --title "$msg" --body "${PR_BODY:-由 authoring/ship.sh 建立}" >/dev/null
fi
url=$(gh pr view "$branch" --json url --jq .url)
echo "PR：$url"

# CI 通過後由 GitHub 自動 squash merge 並刪除遠端分支
gh pr merge "$branch" --auto --squash --delete-branch >/dev/null 2>&1 || true

echo "等待 CI 與合併…（最多 5 分鐘）"
state=""
for _ in $(seq 1 60); do
  state=$(gh pr view "$branch" --json state --jq .state)
  [ "$state" = "MERGED" ] && break
  [ "$state" = "CLOSED" ] && { echo "✗ PR 被關閉" >&2; exit 1; }
  sleep 5
done
if [ "$state" != "MERGED" ]; then
  echo "⚠ 5 分鐘內尚未合併，請查看：$url（gh pr checks $branch）" >&2
  gh pr checks "$branch" || true
  exit 1
fi
echo "✓ 已合併"
bash authoring/sync.sh
