# -*- coding: utf-8 -*-
"""
Web Bug / Web Beacon 本地实验服务器
用途：只在 Windows 本机 127.0.0.1 上演示 1x1 像素请求、脚本化像素、Beacon API、请求头记录、检测与阻断。
运行：python app.py
访问：http://127.0.0.1:8000
"""

from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
from datetime import datetime
from pathlib import Path
import csv
import base64
import html
import json

HOST = "127.0.0.1"   # 只监听本机，避免被局域网其他设备访问
PORT = 8000

ROOT = Path(__file__).resolve().parent
LOG_PATH = ROOT / "logs" / "webbug_logs.csv"
LOG_PATH.parent.mkdir(exist_ok=True)

CSV_FIELDS = [
    "time_local",
    "client_ip",
    "method",
    "path",
    "query_string",
    "case",
    "campaign",
    "uid",
    "event",
    "transport",
    "page",
    "viewport",
    "screen",
    "language",
    "timezone",
    "payload_json",
    "content_type",
    "sec_fetch_mode",
    "sec_fetch_dest",
    "sec_fetch_site",
    "referer",
    "user_agent",
    "cookie",
    "accept",
]

# 透明 1x1 GIF。真实 Web Bug 常用极小透明图片；本实验只返回本地测试图片。
TRANSPARENT_GIF_1X1 = base64.b64decode(
    "R0lGODlhAQABAPAAAP///wAAACH5BAAAAAAALAAAAAABAAEAAAICRAEAOw=="
)


def ensure_csv_header():
    """Create a UTF-8 BOM CSV log file if missing or incompatible with current fields."""
    if not LOG_PATH.exists() or LOG_PATH.stat().st_size == 0:
        with LOG_PATH.open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
            writer.writeheader()
        return

    # If an older experiment log exists, migrate it so new fields can be displayed safely.
    with LOG_PATH.open("r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        existing_fields = reader.fieldnames or []
        if existing_fields == CSV_FIELDS:
            return
        rows = list(reader)
    with LOG_PATH.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for old in rows:
            writer.writerow({field: old.get(field, "") for field in CSV_FIELDS})


def _first(qs, name):
    return ",".join(qs.get(name, [""]))


def append_log(handler, parsed, payload_json=""):
    qs = parse_qs(parsed.query)
    # /beacon may send JSON. Log it compactly and also surface common fields for easy screenshots.
    payload = {}
    if payload_json:
        try:
            payload = json.loads(payload_json)
        except Exception:
            payload = {}

    def field(name):
        return _first(qs, name) or str(payload.get(name, ""))

    row = {
        "time_local": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "client_ip": handler.client_address[0],
        "method": handler.command,
        "path": parsed.path,
        "query_string": parsed.query,
        "case": field("case"),
        "campaign": field("campaign"),
        "uid": field("uid"),
        "event": field("event"),
        "transport": field("transport"),
        "page": field("page"),
        "viewport": field("viewport"),
        "screen": field("screen"),
        "language": field("language"),
        "timezone": field("timezone"),
        "payload_json": payload_json,
        "content_type": handler.headers.get("Content-Type", ""),
        "sec_fetch_mode": handler.headers.get("Sec-Fetch-Mode", ""),
        "sec_fetch_dest": handler.headers.get("Sec-Fetch-Dest", ""),
        "sec_fetch_site": handler.headers.get("Sec-Fetch-Site", ""),
        "referer": handler.headers.get("Referer", ""),
        "user_agent": handler.headers.get("User-Agent", ""),
        "cookie": handler.headers.get("Cookie", ""),
        "accept": handler.headers.get("Accept", ""),
    }
    ensure_csv_header()
    with LOG_PATH.open("a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writerow(row)
    print("[WEBBUG LOG]", json.dumps(row, ensure_ascii=False))


def read_logs(limit=200):
    ensure_csv_header()
    with LOG_PATH.open("r", newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    return rows[-limit:]


def page_template(title, body):
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", Arial, sans-serif; line-height: 1.6; max-width: 1080px; margin: 32px auto; padding: 0 20px; }}
    code, pre {{ background: #f5f5f5; padding: 2px 5px; border-radius: 4px; }}
    pre {{ padding: 12px; overflow-x: auto; }}
    table {{ border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 13px; }}
    th, td {{ border: 1px solid #ddd; padding: 8px; vertical-align: top; word-break: break-all; }}
    th {{ background: #f2f2f2; position: sticky; top: 0; }}
    .card {{ border: 1px solid #ddd; padding: 16px; border-radius: 8px; margin: 16px 0; background: #fff; }}
    .notice {{ background: #fff8e1; border-left: 4px solid #f0b429; padding: 12px; }}
    .ok {{ background: #eaf7ea; border-left: 4px solid #3ca63c; padding: 12px; }}
    .danger {{ background: #fdecec; border-left: 4px solid #d33; padding: 12px; }}
    a.button, button {{ display:inline-block; padding:8px 12px; margin:4px 4px 4px 0; background:#eee; color:#111; text-decoration:none; border-radius:6px; border:1px solid #ccc; cursor:pointer; }}
    img.visible-demo {{ width: 120px; height: 80px; border: 1px solid #999; }}
    .muted {{ color:#555; font-size: 14px; }}
  </style>
</head>
<body>
{body}
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    server_version = "LocalWebBugLab/1.1"

    def send_html(self, title, body, status=200, extra_headers=None):
        data = page_template(title, body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def send_js(self, js_text):
        data = js_text.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/javascript; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, obj):
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path in ["/", "/index.html"]:
            body = """
<h1>Web Bug / Web Beacon 本地实验平台</h1>
<div class="notice">
  <strong>安全边界：</strong>本服务器默认只监听 <code>127.0.0.1</code>，所有日志只来自你自己的浏览器测试请求。
  请不要把本实验用于真实用户追踪、真实邮件追踪或任何未经授权的环境。
</div>
<div class="card">
  <h2>实验入口</h2>
  <a class="button" href="/clean.html">1. 对照页面：无 Web Bug</a>
  <a class="button" href="/webbug.html">2. Web Bug 页面：隐藏 1×1 图片</a>
  <a class="button" href="/set_cookie">3. 设置测试 Cookie 后访问 Web Bug</a>
  <a class="button" href="/email_simulation.html">4. HTML 邮件模拟页面</a>
  <a class="button" href="/scripted_pixel.html">5. 新型脚本化像素模拟</a>
  <a class="button" href="/logs.html">6. 查看服务器日志</a>
  <a class="button" href="/clear_logs">清空日志</a>
</div>
<div class="card">
  <h2>本实验要证明什么</h2>
  <ol>
    <li>网页中不可见的 1×1 图片也会触发 HTTP 请求。</li>
    <li>HTML 邮件中的远程图片与网页像素追踪具有相同基础机制。</li>
    <li>JavaScript 可以动态创建像素请求，也可以通过 Beacon API 发送异步上报。</li>
    <li>浏览器开发者工具 Network 面板和 Request Blocking 可用于检测与阻断这类请求。</li>
  </ol>
</div>
"""
            self.send_html("Web Bug 本地实验平台", body)
            return

        if parsed.path == "/clean.html":
            body = """
<h1>对照页面：无 Web Bug</h1>
<p>这个页面没有嵌入隐藏像素。打开开发者工具 Network 面板后刷新页面，对比它和 Web Bug 页面产生的请求差异。</p>
<p><a href="/">返回首页</a> | <a href="/webbug.html">进入 Web Bug 页面</a> | <a href="/logs.html">查看日志</a></p>
"""
            self.send_html("对照页面", body)
            return

        if parsed.path == "/webbug.html":
            body = """
<h1>实验页面：隐藏的 1×1 Web Bug</h1>
<p>页面正文看起来很正常，但页面底部嵌入了一个 <code>width=1 height=1</code> 的透明图片。</p>
<p>打开开发者工具 Network 面板并刷新页面，你会看到浏览器请求了 <code>/pixel.gif?case=webpage&amp;campaign=final-report-demo&amp;uid=demo-user-001</code>。</p>

<!-- 这就是本地演示用 Web Bug：透明、极小、带 URL 参数。 -->
<img src="/pixel.gif?case=webpage&campaign=final-report-demo&uid=demo-user-001"
     width="1" height="1" alt=""
     style="width:1px;height:1px;opacity:0;position:absolute;left:-9999px;">

<p><a href="/">返回首页</a> | <a href="/logs.html">查看服务器日志</a></p>
"""
            self.send_html("Web Bug 页面", body)
            return

        if parsed.path == "/email_simulation.html":
            body = """
<h1>HTML 邮件模拟页面：远程图片打开率追踪原理</h1>
<p>这个页面模拟 HTML 邮件里的远程 1×1 图片。现实邮件中，用户一打开邮件，邮件客户端若自动加载远程图片，就可能向服务器发送请求。</p>
<div class="card">
  <p><strong>模拟邮件正文：</strong></p>
  <p>您好，这是一封模拟的 HTML 邮件。这里有一张肉眼几乎看不见的远程图片。</p>
  <img src="/pixel.gif?case=email-simulation&campaign=mail-open-demo&uid=local-test-only"
       width="1" height="1" alt=""
       style="width:1px;height:1px;opacity:0;">
</div>
<p><a href="/">返回首页</a> | <a href="/scripted_pixel.html">进入脚本化像素实验</a> | <a href="/logs.html">查看服务器日志</a></p>
"""
            self.send_html("HTML 邮件模拟", body)
            return

        if parsed.path == "/scripted_pixel.html":
            body = """
<h1>4.5 新型脚本化像素模拟：动态 Image 与 Beacon API</h1>
<div class="notice">
  本页面仍只在 <code>127.0.0.1</code> 本机运行，用于说明 Web Bug 的当代扩展形态：像素请求不一定写死在 HTML 中，也可能由 JavaScript 在页面加载或点击事件发生时动态生成。
</div>
<div class="card">
  <h2>实验说明</h2>
  <ol>
    <li>页面加载完成后，脚本会动态创建一个 <code>Image(1,1)</code>，请求 <code>/scripted-pixel.gif</code>。</li>
    <li>点击按钮会用 <code>navigator.sendBeacon()</code> 向 <code>/beacon</code> 发送一次 POST 上报。</li>
    <li>打开 DevTools → Network，可观察 <code>scripted-pixel.gif</code> 和 <code>/beacon</code> 请求。</li>
  </ol>
  <button onclick="triggerScriptedPixel('button-click')">手动触发动态 Image 像素</button>
  <button onclick="sendBeaconEvent('button-beacon')">点击触发 Beacon API 上报</button>
  <a class="button" href="/logs.html">查看服务器日志</a>
</div>

<script src="/scripted_pixel.js"></script>
"""
            self.send_html("新型脚本化像素模拟", body)
            return

        if parsed.path == "/scripted_pixel.js":
            js = r"""
(function () {
  function commonParams(eventName, transport) {
    const params = new URLSearchParams();
    params.set('case', 'scripted-pixel');
    params.set('campaign', 'scripted-demo');
    params.set('uid', 'local-script-user-001');
    params.set('event', eventName);
    params.set('transport', transport);
    params.set('page', location.pathname);
    params.set('viewport', window.innerWidth + 'x' + window.innerHeight);
    params.set('screen', window.screen.width + 'x' + window.screen.height);
    params.set('language', navigator.language || 'unknown');
    try {
      params.set('timezone', Intl.DateTimeFormat().resolvedOptions().timeZone || 'unknown');
    } catch (e) {
      params.set('timezone', 'unknown');
    }
    params.set('ts', Date.now().toString());
    return params;
  }

  window.triggerScriptedPixel = function (eventName) {
    const params = commonParams(eventName || 'page-load', 'dynamic-image');
    const img = new Image(1, 1);
    img.alt = '';
    img.width = 1;
    img.height = 1;
    img.style.cssText = 'width:1px;height:1px;opacity:0;position:absolute;left:-9999px;top:-9999px;';
    img.src = '/scripted-pixel.gif?' + params.toString();
    document.body.appendChild(img);
  };

  window.sendBeaconEvent = function (eventName) {
    const params = commonParams(eventName || 'manual-beacon', 'sendBeacon');
    const payload = {};
    params.forEach(function (value, key) { payload[key] = value; });
    const blob = new Blob([JSON.stringify(payload)], {type: 'application/json'});
    if (navigator.sendBeacon) {
      navigator.sendBeacon('/beacon?case=scripted-pixel&transport=sendBeacon&event=' + encodeURIComponent(payload.event), blob);
    } else {
      fetch('/beacon?case=scripted-pixel&transport=fetch-keepalive&event=' + encodeURIComponent(payload.event), {
        method: 'POST',
        body: JSON.stringify(payload),
        headers: {'Content-Type': 'application/json'},
        keepalive: true
      });
    }
  };

  window.addEventListener('load', function () {
    window.triggerScriptedPixel('page-load');
  });
})();
"""
            self.send_js(js)
            return

        if parsed.path == "/set_cookie":
            headers = {"Set-Cookie": "webbug_demo_id=local_cookie_001; Path=/; SameSite=Lax"}
            body = """
<h1>已设置本地测试 Cookie</h1>
<p>服务器已向浏览器设置一个测试 Cookie：<code>webbug_demo_id=local_cookie_001</code>。</p>
<p>现在请点击下面按钮进入 Web Bug 页面，然后查看 <code>/logs.html</code>。你会看到日志中的 Cookie 字段出现了这个值。</p>
<p><a class="button" href="/webbug.html">进入 Web Bug 页面</a> <a class="button" href="/logs.html">查看日志</a></p>
"""
            self.send_html("设置 Cookie", body, extra_headers=headers)
            return

        if parsed.path == "/logs.html":
            rows = read_logs()
            if not rows:
                table = "<p>暂无 Web Bug 请求日志。请先访问 <a href='/webbug.html'>Web Bug 页面</a> 或 <a href='/scripted_pixel.html'>脚本化像素实验</a>。</p>"
            else:
                header = "".join(f"<th>{html.escape(k)}</th>" for k in CSV_FIELDS)
                body_rows = []
                for row in reversed(rows):
                    cells = "".join(f"<td>{html.escape(row.get(k, ''))}</td>" for k in CSV_FIELDS)
                    body_rows.append(f"<tr>{cells}</tr>")
                table = f"<div style='overflow-x:auto'><table><thead><tr>{header}</tr></thead><tbody>{''.join(body_rows)}</tbody></table></div>"
            body = f"""
<h1>服务器记录到的 Web Bug 请求日志</h1>
<p>日志文件位置：<code>{html.escape(str(LOG_PATH))}</code></p>
<p>
  <a class="button" href="/">返回首页</a>
  <a class="button" href="/download_logs">下载 CSV 日志</a>
  <a class="button" href="/clear_logs">清空日志</a>
</p>
{table}
"""
            self.send_html("Web Bug 日志", body)
            return

        if parsed.path == "/download_logs":
            ensure_csv_header()
            data = LOG_PATH.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="webbug_logs.csv"')
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return

        if parsed.path == "/clear_logs":
            if LOG_PATH.exists():
                LOG_PATH.unlink()
            ensure_csv_header()
            body = """
<h1>日志已清空</h1>
<p><a href="/">返回首页</a> | <a href="/webbug.html">重新访问 Web Bug 页面</a> | <a href="/scripted_pixel.html">脚本化像素实验</a> | <a href="/logs.html">查看日志</a></p>
"""
            self.send_html("日志已清空", body)
            return

        if parsed.path in ["/pixel.gif", "/scripted-pixel.gif"]:
            append_log(self, parsed)
            self.send_response(200)
            self.send_header("Content-Type", "image/gif")
            self.send_header("Content-Length", str(len(TRANSPARENT_GIF_1X1)))
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
            self.send_header("Pragma", "no-cache")
            self.end_headers()
            self.wfile.write(TRANSPARENT_GIF_1X1)
            return

        self.send_html("404", f"<h1>404 Not Found</h1><p>路径不存在：<code>{html.escape(parsed.path)}</code></p>", status=404)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/beacon":
            length = int(self.headers.get("Content-Length", "0") or "0")
            raw = self.rfile.read(length) if length > 0 else b""
            payload_json = raw.decode("utf-8", errors="replace")
            append_log(self, parsed, payload_json=payload_json)
            self.send_json({"ok": True, "logged": True})
            return
        self.send_html("404", f"<h1>404 Not Found</h1><p>路径不存在：<code>{html.escape(parsed.path)}</code></p>", status=404)

    def log_message(self, fmt, *args):
        print("%s - - [%s] %s" % (self.address_string(), self.log_date_time_string(), fmt % args))


def main():
    ensure_csv_header()
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("=" * 70)
    print("Web Bug 本地实验服务器已启动")
    print(f"访问地址：http://{HOST}:{PORT}")
    print(f"日志文件：{LOG_PATH}")
    print("新增实验：/scripted_pixel.html、/scripted-pixel.gif、/beacon")
    print("按 Ctrl+C 停止服务器")
    print("=" * 70)
    server.serve_forever()


if __name__ == "__main__":
    main()
