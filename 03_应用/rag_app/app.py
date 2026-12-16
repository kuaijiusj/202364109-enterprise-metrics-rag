#!/usr/bin/env python3
"""本地离线问答服务：python3 app.py --port 8000。"""
from __future__ import annotations

import argparse
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from rag_engine import RagEngine

HERE = Path(__file__).resolve().parent
ENGINE = RagEngine("v2")


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path in {"/", "/index.html"}:
            self._send(200, (HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        elif path == "/api/health":
            self._send(200, json.dumps({"status": "ok", "cards": len(ENGINE.cards), "version": ENGINE.version}).encode(), "application/json; charset=utf-8")
        elif path == "/demo/results":
            self._send(200, (HERE / "demo_results.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, b"Not Found", "text/plain; charset=utf-8")

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/ask":
            self._send(404, b"Not Found", "text/plain; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            question = str(payload.get("question", ""))
            start = time.perf_counter()
            result = ENGINE.ask(question)
            result["elapsed_ms"] = round((time.perf_counter() - start) * 1000, 2)
            self._send(200, json.dumps(result, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")
        except Exception as exc:  # 友好错误提示，避免服务崩溃。
            self._send(500, json.dumps({"type": "error", "text": f"服务异常：{exc}"}, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def log_message(self, fmt: str, *args: object) -> None:
        print(f"[{self.log_date_time_string()}] {fmt % args}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"指标口径RAG问答助手已启动：http://{args.host}:{args.port} （Ctrl+C停止）")
    server.serve_forever()


if __name__ == "__main__":
    main()
