"""Render Web Service 용 서버: pygbag 이 만든 build/web 폴더를 그대로 서빙합니다.
Render 설정 (Web Service / Python):
  Build Command: pip install -r requirements.txt && python -m pygbag --build .
  Start Command: python web_server.py
"""
import functools
import os
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "build", "web")
if not os.path.isdir(ROOT):
    sys.exit("build/web 폴더가 없습니다. Build Command 에서 `python -m pygbag --build .` 가 성공했는지 확인하세요.")


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      ".wasm": "application/wasm", ".js": "text/javascript", ".apk": "application/octet-stream"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


port = int(os.environ.get("PORT", "8000"))
print("serving %s on 0.0.0.0:%d" % (ROOT, port), flush=True)
ThreadingHTTPServer(("0.0.0.0", port), functools.partial(Handler, directory=ROOT)).serve_forever()
