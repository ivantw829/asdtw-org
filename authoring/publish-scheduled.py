#!/usr/bin/env python3
"""公開到期的排程文章（只用標準函式庫，由 GitHub Actions 的 publish-scheduled.yml 執行，見該檔開頭的觸發說明）。

排程文章是 data/articles.json 裡同時有 `draft: true` 與 `publishAt: "YYYY-MM-DDTHH:MM"`（臺灣時間）的文章。
頁面先以草稿上線（noindex、不進列表／sitemap／feed）；publishAt 到了之後，本程式：
  1. 從 JSON 移除 draft 與 publishAt；
  2. 原文與各譯文頁的 robots 改成 index，並移除 md2article.py 產生的草稿提示；
  3. 依序執行 build-lists.py、build-feed.py、build-sitemap.py、check.py（失敗時以非零結束，workflow 不會推送）。
分享圖的雜湊不含 draft，不必重產；也不連 Discord 更新社員數。沒有到期的文章時不改任何檔案。
最後一行印出 PUBLISHED=<slug,…>（沒有則為空），給 workflow 寫 commit 訊息。

用法：python3 authoring/publish-scheduled.py [--dry-run] [--now YYYY-MM-DDTHH:MM]
  --dry-run  只列出排程文章與狀態，不改檔案
  --now      以指定的臺灣時間代替現在時間（測試用）
"""
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import articles_lib as L  # noqa: E402
import i18n as I  # noqa: E402

ROBOTS_DRAFT = '<meta name="robots" content="noindex,follow">'
ROBOTS_PUBLIC = '<meta name="robots" content="index,follow,max-image-preview:large">'
BUILD = ("build-lists.py", "build-feed.py", "build-sitemap.py", "check.py")


def die(msg: str) -> None:
    print(f"✗ {msg}", file=sys.stderr)
    sys.exit(1)


def draft_note(loc: str) -> str:
    """md2article.py 寫進草稿頁的提示區塊（連同結尾換行）。"""
    return f'      <div class="note">\n        <p>{I.LOCALES[loc]["article"]["draft"]}</p>\n      </div>\n'


def publish_page(slug: str, loc: str) -> tuple[Path, str]:
    """回傳改成公開後的頁面內容（先全部算好、確認無誤才寫檔）。"""
    path = L.ROOT / L.article_rel(slug, loc)
    if not path.exists():
        die(f"找不到 {path.relative_to(L.ROOT)}")
    text = path.read_text(encoding="utf-8")
    note = draft_note(loc)
    where = path.relative_to(L.ROOT)
    if text.count(ROBOTS_DRAFT) != 1:
        die(f"{where}：找不到草稿的 robots meta（{ROBOTS_DRAFT}），請手動處理")
    if text.count(note) != 1:
        die(f"{where}：找不到 md2article.py 產生的草稿提示區塊（文字被改過？），請手動處理")
    return path, text.replace(ROBOTS_DRAFT, ROBOTS_PUBLIC).replace(note, "")


def main() -> None:
    args = sys.argv[1:]
    dry = "--dry-run" in args
    now = datetime.now(L.TW)
    if "--now" in args:
        i = args.index("--now")
        v = args[i + 1] if i + 1 < len(args) else ""
        if not L.PUBLISH_AT_RE.fullmatch(v):
            die("--now 格式必須是 YYYY-MM-DDTHH:MM（臺灣時間）")
        now = L.publish_at({"publishAt": v})
    data = L.load_articles()
    scheduled = sorted((a for a in data if a.get("publishAt")), key=lambda a: a["publishAt"])
    print(f"現在時間：{now:%Y-%m-%d %H:%M}（臺灣）")
    if not scheduled:
        print("沒有排程中的文章。")
    due = []
    for a in scheduled:
        if not a.get("draft"):
            die(f"{a['slug']}：有 publishAt 卻不是 draft，請先修正 data/articles.json")
        if L.is_due(a, now):
            due.append(a)
            print(f"  到期　{a['publishAt']}　{a['slug']}")
        else:
            left = L.publish_at(a) - now
            h, m = divmod(int(left.total_seconds()) // 60, 60)
            print(f"  排程中 {a['publishAt']}　{a['slug']}（還有 {h // 24} 天 {h % 24} 小時 {m} 分）")
    if not due:
        if scheduled:
            print("沒有到期的文章。")
        print("PUBLISHED=")
        return
    if dry:
        print("（--dry-run：不改檔案）")
        print("PUBLISHED=")
        return
    pages = [publish_page(a["slug"], loc) for a in due for loc in (L.DEFAULT_LOCALE, *L.translations(a))]
    for path, text in pages:
        path.write_text(text, encoding="utf-8")
    for a in due:
        a.pop("draft", None)
        a.pop("publishAt", None)
    L.save_articles(data)
    for script in BUILD:
        r = subprocess.run([sys.executable, str(L.ROOT / "authoring" / script)], cwd=L.ROOT)
        if r.returncode:
            die(f"{script} 失敗，請檢查上方訊息")
    print(f"✓ 已公開 {len(due)} 篇：{'、'.join(a['slug'] for a in due)}")
    print("PUBLISHED=" + ",".join(a["slug"] for a in due))


if __name__ == "__main__":
    main()
