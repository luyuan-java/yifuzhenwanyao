#!/usr/bin/env python3
"""
《一符镇万妖》5 个 WebGL 客户端本地静态服务与 5 开同屏控制台：
- 端口 18090：5 开同屏联机控制台（上3下2网格）+ 5 个独立客户端入口 + /healthz
- 端口 18091..18095：分别托管 yifuzhenwanyao-client/Builds/WebGL（独立 Origin，五英雄不撞号）
仅使用 Python 标准库与仓库相对路径。
"""
import argparse
import functools
import http.server
import json
import mimetypes
import os
import signal
import socketserver
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_BUILD_DIR = ROOT / "yifuzhenwanyao-client" / "Builds" / "WebGL"

CLIENT_SLOTS = [
    {"slot": 1, "port_offset": 1, "name": "清风道童1号", "hero": "hero_daotong", "role": "房主 · 青云飞剑"},
    {"slot": 2, "port_offset": 2, "name": "药王灵医2号", "hero": "hero_lingyi", "role": "队友 · 回春灵葫"},
    {"slot": 3, "port_offset": 3, "name": "玄霆雷修3号", "hero": "hero_leixiu", "role": "队友 · 九霄天雷"},
    {"slot": 4, "port_offset": 4, "name": "赤焰符师4号", "hero": "hero_huofu", "role": "队友 · 三昧火符"},
    {"slot": 5, "port_offset": 5, "name": "玉衡剑侠5号", "hero": "hero_jianxia", "role": "队友 · 八卦旋镖"},
]


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class WebGLClientHandler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {
        **http.server.SimpleHTTPRequestHandler.extensions_map,
        ".wasm": "application/wasm",
        ".js": "application/javascript; charset=utf-8",
        ".mjs": "application/javascript; charset=utf-8",
        ".data": "application/octet-stream",
        ".symbols.json": "application/json; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".png": "image/png",
        ".svg": "image/svg+xml",
    }

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
        self.send_header("Access-Control-Allow-Origin", "*")
        path = self.path.split("?", 1)[0]
        if path.endswith(".gz"):
            self.send_header("Content-Encoding", "gzip")
        elif path.endswith(".br"):
            self.send_header("Content-Encoding", "br")
        super().end_headers()

    def guess_type(self, path):
        clean = path
        if clean.endswith(".gz"):
            clean = clean[:-3]
        elif clean.endswith(".br"):
            clean = clean[:-3]
        if clean.endswith(".wasm"):
            return "application/wasm"
        if clean.endswith(".js"):
            return "application/javascript; charset=utf-8"
        if clean.endswith(".data"):
            return "application/octet-stream"
        guessed, _ = mimetypes.guess_type(clean)
        return guessed or super().guess_type(clean)

    def log_message(self, fmt, *args):
        # 仅保留错误日志，避免 4 客户端并行刷屏
        if args and len(args) >= 2 and str(args[1]).startswith(("4", "5")):
            super().log_message(fmt, *args)


def build_portal_html(host: str, base_port: int, api_url: str, ws_url: str) -> str:
    cards = []
    urls = []
    for item in CLIENT_SLOTS:
        port = base_port + item["port_offset"]
        url = f"http://{host}:{port}/?slot={item['slot']}&hero={item['hero']}&api={api_url}&ws={ws_url}"
        urls.append(url)
        cards.append(
            f"""
            <section class="pane">
              <header class="pane-head">
                <span class="badge">P{item['slot']} · {item['name']}</span>
                <span class="role">{item['role']}</span>
                <a class="ext" href="{url}" target="_blank" rel="noopener">独立窗口打开 ↗</a>
              </header>
              <iframe src="{url}" allow="autoplay; fullscreen" loading="eager"></iframe>
            </section>
            """
        )
    urls_json = json.dumps(urls, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>一符镇万妖 · 5开 WebGL 五人联机控制台</title>
  <style>
    * {{ box-sizing: border-box; }}
    html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; background: #1e2d26; color: #f6eed8; font-family: "Microsoft YaHei", "PingFang SC", sans-serif; }}
    .topbar {{
      height: 46px; padding: 0 14px; display: flex; align-items: center; justify-content: space-between; gap: 12px;
      background: linear-gradient(90deg, #1b362d, #2b4a3e); border-bottom: 1px solid #c99d4a;
      font-size: 13px;
    }}
    .title {{ font-weight: 700; color: #ffe7a8; white-space: nowrap; }}
    .steps {{ color: #e8e2ce; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
    .actions {{ display: flex; gap: 8px; flex-shrink: 0; }}
    .btn {{
      border: 1px solid #d9ab52; background: #b83b2a; color: #fff7e2; border-radius: 6px;
      padding: 5px 10px; font-size: 12px; cursor: pointer; text-decoration: none;
    }}
    .btn:hover {{ background: #cf4633; }}
    .grid {{
      display: grid; grid-template-columns: repeat(6, 1fr); grid-template-rows: 1fr 1fr;
      gap: 6px; padding: 6px; width: 100%; height: calc(100% - 46px);
    }}
    .pane {{
      grid-column: span 2;
      display: flex; flex-direction: column; border: 1px solid #8c6d38; border-radius: 6px;
      overflow: hidden; background: #ece4ca; min-height: 0;
    }}
    .pane:nth-child(4), .pane:nth-child(5) {{ grid-column: span 3; }}
    .pane-head {{
      height: 30px; padding: 0 10px; display: flex; align-items: center; gap: 8px;
      background: #243b32; border-bottom: 1px solid #6e5932; font-size: 12px; flex-shrink: 0;
    }}
    .badge {{ font-weight: 700; color: #ffd982; }}
    .role {{ color: #cde0d6; }}
    .ext {{ margin-left: auto; color: #ffdfa0; text-decoration: none; }}
    .ext:hover {{ text-decoration: underline; }}
    iframe {{ flex: 1; width: 100%; height: 100%; border: 0; background: #ece4ca; }}
  </style>
</head>
<body>
  <div class="topbar">
    <div class="title">一符镇万妖 · 5 WebGL 客户端联机台</div>
    <div class="steps">① P1 点【创建开黑房间】 → ② P2~P5 点【公开开黑房 → 一键加入】 → ③ P1 点【立即开战】，5 人五英雄自动同局开黑（WASD 移动 / 空格大招 / 支持一键快速匹配）</div>
    <div class="actions">
      <button class="btn" onclick="openAll()">分5个标签页打开</button>
    </div>
  </div>
  <main class="grid">
    {''.join(cards)}
  </main>
  <script>
    const CLIENT_URLS = {urls_json};
    function openAll() {{
      CLIENT_URLS.forEach(u => window.open(u, '_blank', 'noopener'));
    }}
  </script>
</body>
</html>
"""


def make_portal_handler(host: str, base_port: int, build_dir: Path, api_url: str, ws_url: str):
    portal_bytes = build_portal_html(host, base_port, api_url, ws_url).encode("utf-8")

    class PortalHandler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path == "/healthz":
                clients = [
                    {
                        "slot": item["slot"],
                        "name": item["name"],
                        "hero": item["hero"],
                        "url": f"http://{host}:{base_port + item['port_offset']}/?slot={item['slot']}&hero={item['hero']}&api={api_url}&ws={ws_url}",
                    }
                    for item in CLIENT_SLOTS
                ]
                payload = json.dumps(
                    {
                        "ok": True,
                        "portalUrl": f"http://{host}:{base_port}/",
                        "buildReady": (build_dir / "index.html").is_file(),
                        "buildDir": str(build_dir),
                        "clients": clients,
                    },
                    ensure_ascii=False,
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)
                return

            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(portal_bytes)))
            self.end_headers()
            self.wfile.write(portal_bytes)

        def log_message(self, fmt, *args):
            if args and len(args) >= 2 and str(args[1]).startswith(("4", "5")):
                super().log_message(fmt, *args)

    return PortalHandler


def main():
    parser = argparse.ArgumentParser(description="Serve 5 isolated WebGL clients + 5-pane portal.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--base-port", type=int, default=18090, help="Portal port; clients bind base+1..base+5")
    parser.add_argument("--build-dir", default=str(DEFAULT_BUILD_DIR))
    parser.add_argument("--api-url", default="http://127.0.0.1:18081")
    parser.add_argument("--ws-url", default="ws://127.0.0.1:18082")
    args = parser.parse_args()

    build_dir = Path(args.build_dir).resolve()
    if not (build_dir / "index.html").is_file():
        print(f"ERROR: WebGL build not found at {build_dir / 'index.html'}", file=sys.stderr)
        return 2

    servers = []
    portal_srv = ThreadingHTTPServer(
        (args.host, args.base_port),
        make_portal_handler(args.host, args.base_port, build_dir, args.api_url, args.ws_url),
    )
    servers.append(portal_srv)

    client_handler = functools.partial(WebGLClientHandler, directory=str(build_dir))
    for item in CLIENT_SLOTS:
        port = args.base_port + item["port_offset"]
        servers.append(ThreadingHTTPServer((args.host, port), client_handler))

    stop_event = threading.Event()

    def handle_stop(signum, frame):
        stop_event.set()
        for s in servers:
            threading.Thread(target=s.shutdown, daemon=True).start()

    signal.signal(signal.SIGINT, handle_stop)
    signal.signal(signal.SIGTERM, handle_stop)

    threads = []
    for s in servers:
        t = threading.Thread(target=s.serve_forever, daemon=True)
        t.start()
        threads.append(t)

    print(f"Portal (5-Player Grid): http://{args.host}:{args.base_port}/", flush=True)
    for item in CLIENT_SLOTS:
        port = args.base_port + item["port_offset"]
        print(
            f"Client {item['slot']} ({item['name']}): http://{args.host}:{port}/?slot={item['slot']}&hero={item['hero']}&api={args.api_url}&ws={args.ws_url}",
            flush=True,
        )

    try:
        while not stop_event.is_set():
            stop_event.wait(0.5)
    finally:
        for s in servers:
            s.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
