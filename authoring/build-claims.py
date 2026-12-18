#!/usr/bin/env python3
"""從三語 migrant-fact-check.html 的說法卡片，產生每條說法的專屬頁 fact-check/<id>.html（與 en/、ja/ 版）。

專屬頁是產物：不要手改，改專區頁的卡片後重跑本程式（pre-commit 會自動執行）。專區頁刪掉的說法，專屬頁也會刪掉。
每頁的連結預覽圖（og:image）由 python3 authoring/build-og.py --claims 產生，需要本機 Chrome。
用法：python3 authoring/build-claims.py [--check]   （--check 只檢查是否最新，過期回傳 1）
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claims_lib as CL  # noqa: E402
import i18n as I  # noqa: E402

ROOT = CL.ROOT


def main() -> None:
    check = "--check" in sys.argv
    want = CL.render_all()
    stale = []
    for p, text in want.items():
        if not p.exists() or p.read_text(encoding="utf-8") != text:
            stale.append(p)
            if not check:
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
                print(p.relative_to(ROOT).as_posix())
    extra = [p for loc in I.LOCALE_ORDER for p in sorted(CL.page_dir(loc).glob("*.html")) if p not in want]
    for p in extra:
        if not check:
            p.unlink()
            print(p.relative_to(ROOT).as_posix())
    if check and (stale or extra):
        names = [p.relative_to(ROOT).as_posix() for p in stale + extra]
        print(f"事實查核專屬頁與專區頁不一致（{len(names)} 頁，例如 {'、'.join(names[:3])}）："
              "請執行 python3 authoring/build-claims.py（專屬頁是產物，不要手改）", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
