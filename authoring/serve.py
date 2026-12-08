#!/usr/bin/env python3
"""本機預覽伺服器：照 GitHub Pages 的方式解析網址，站內連結不帶 .html 也能開。

  /about          → about.html
  /en/            → en/index.html
  /articles/foo   → articles/foo.html
  找不到的網址     → 回 404 並顯示網站自己的 404.html

用法：python3 authoring/serve.py [埠號]（預設 8000），從 repo 根目錄服務。只用標準函式庫。
"""
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent


class Handler(SimpleHTTPRequestHandler):
    def send_head(self):
        parts = urlsplit(self.path)
        rel = unquote(parts.path).lstrip("/")
        target = ROOT / rel
        if rel and not rel.endswith("/") and not target.is_file() and (ROOT / f"{rel}.html").is_file():
            # GitHub Pages：/about 直接回 about.html（不轉址）；/articles 有同名資料夾時也優先回 articles.html
            self.path = f"/{rel}.html" + (f"?{parts.query}" if parts.query else "")
        elif not target.exists() or (target.is_dir() and not (target / "index.html").is_file()):
            return self.not_found()
        return super().send_head()

    def not_found(self):
        body = (ROOT / "404.html").read_bytes()
        self.send_response(404)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        from io import BytesIO
        return BytesIO(body)


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(ROOT)))
    print(f"預覽：http://localhost:{port}/（Ctrl-C 結束）")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
