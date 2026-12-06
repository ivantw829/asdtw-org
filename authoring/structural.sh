#!/usr/bin/env bash
# 從標準輸入讀檔案路徑（一行一個），只印出「結構性變更」的路徑。
# 結構性變更必須走 PR；其餘（文章、行動紀錄、文案、社員數、產物、分享圖）可直接推 main。
# 供 .githooks/pre-commit、.githooks/pre-push、authoring/ship.sh 共用；規則改這裡，並同步 AGENTS.md／CONTRIBUTING.md。
#   結構性：assets/css、assets/js、authoring/（內容用的 og/manifest.json 與 og/custom/ 除外）、
#           .githooks、.github、CNAME、LICENSE、README、AGENTS／CLAUDE／CONTRIBUTING、三語隱私說明（accessibility.html）
grep -E '^(assets/(css|js)/|authoring/|\.githooks/|\.github/|CNAME$|LICENSE$|README\.md$|AGENTS\.md$|CLAUDE\.md$|CONTRIBUTING\.md$|(en/|ja/)?accessibility\.html$)' \
  | grep -Ev '^authoring/og/(manifest\.json$|custom/)' || true
