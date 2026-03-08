#!/usr/bin/env python3
from __future__ import annotations

import html
import json
import os
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen


BACKEND_URL = os.getenv("MAYA_BACKEND_URL", "http://127.0.0.1:8000/api/v1/interactions")
LISTEN_HOST = os.getenv("MAYA_DECOY_HOST", "127.0.0.1")
LISTEN_PORT = int(os.getenv("MAYA_DECOY_PORT", "8090"))


def is_suspicious(value: str) -> bool:
    lower = value.lower()
    patterns = [
        "' or 1=1",
        "union select",
        "../",
        "etc/passwd",
        "<script",
        "wget ",
        "curl ",
        "nc ",
        "xp_cmdshell",
    ]
    return any(pattern in lower for pattern in patterns)


def build_interaction(method: str, path: str, query: dict[str, list[str]], body: dict[str, list[str]]) -> str:
    summary = [f"{method} {path}"]
    if query:
        summary.append(f"query={urlencode(query, doseq=True)}")
    if body:
        summary.append(f"body={urlencode(body, doseq=True)}")
    joined = " ".join(summary)
    if is_suspicious(joined):
        return f"{joined} | suspicious_input_detected"
    return joined


def send_to_backend(source: str, command: str, session_hint: str | None) -> dict:
    payload = {
        "service": "webapp",
        "source": source,
        "command": command,
        "session_hint": session_hint,
    }
    req = Request(
        BACKEND_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(req, timeout=4) as resp:
        return json.loads(resp.read().decode("utf-8"))


def page(title: str, body: str, banner: str = "") -> str:
    return f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    :root {{
      --bg: #0e141b;
      --panel: #141d27;
      --line: #2c3949;
      --text: #e5edf7;
      --muted: #9cb0c7;
      --accent: #4ed0c5;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Segoe UI", sans-serif;
      background: radial-gradient(circle at 80% -10%, #21324b, transparent 30%), var(--bg);
      color: var(--text);
      padding: 1rem;
    }}
    .card {{
      max-width: 900px;
      margin: 0 auto;
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 10px;
      padding: 1rem;
    }}
    .muted {{ color: var(--muted); }}
    .banner {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 0.5rem 0.7rem;
      background: #101720;
      margin-bottom: 1rem;
      font-size: 0.9rem;
    }}
    input, button {{
      padding: 0.5rem 0.65rem;
      border-radius: 8px;
      border: 1px solid var(--line);
      background: #0f161f;
      color: var(--text);
      margin-right: 0.35rem;
      margin-bottom: 0.35rem;
    }}
    button {{ cursor: pointer; }}
    code {{ color: var(--accent); }}
  </style>
</head>
<body>
  <div class="card">
    <h1>{html.escape(title)}</h1>
    {f'<div class="banner">{banner}</div>' if banner else ''}
    {body}
  </div>
</body>
</html>"""


class DecoyHandler(BaseHTTPRequestHandler):
    server_version = "MAYA-Decoy-Web/1.0"

    def _cookie_session_hint(self) -> str | None:
        raw = self.headers.get("Cookie", "")
        if not raw:
            return None
        jar = SimpleCookie()
        jar.load(raw)
        morsel = jar.get("MAYA-SID")
        return morsel.value if morsel else None

    def _emit(self, status: int, content: str, session_id: str | None) -> None:
        body = content.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        if session_id:
            self.send_header("Set-Cookie", f"MAYA-SID={session_id}; Path=/; SameSite=Lax")
        self.end_headers()
        self.wfile.write(body)

    def _telemetry(self, method: str, path: str, query: dict[str, list[str]], form: dict[str, list[str]]) -> dict | None:
        source = f"{self.client_address[0]}:{self.client_address[1]}"
        cmd = build_interaction(method, path, query, form)
        try:
            return send_to_backend(source=source, command=cmd, session_hint=self._cookie_session_hint())
        except Exception:
            return None

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        query = parse_qs(parsed.query)
        telemetry = self._telemetry("GET", parsed.path, query, {})
        banner = (
            f"session={telemetry['session_id']} | behavior={telemetry['behavior']} | "
            f"stage={telemetry['stage']} | action={telemetry['recommended_action']}"
            if telemetry
            else "telemetry backend unavailable"
        )

        if parsed.path == "/":
            body = """
            <p class="muted">Internal CRM portal (decoy). This target is intentionally fake for controlled testing.</p>
            <form method="POST" action="/login">
              <input name="username" placeholder="username">
              <input type="password" name="password" placeholder="password">
              <button type="submit">Sign in</button>
            </form>
            <form method="GET" action="/search">
              <input name="q" placeholder="search customers">
              <button type="submit">Search</button>
            </form>
            <p><a href="/admin">Admin panel</a> · <a href="/export?file=Q1.csv">Export</a></p>
            <p class="muted">Try attacking with payloads in <code>q</code>, <code>username</code>, or <code>file</code>.</p>
            """
            self._emit(HTTPStatus.OK, page("MAYA Decoy CRM", body, banner), telemetry["session_id"] if telemetry else None)
            return

        if parsed.path == "/search":
            q = html.escape((query.get("q") or [""])[0])
            body = f"""
            <p>Search requested for: <code>{q}</code></p>
            <p class="muted">No matching records found.</p>
            <p><a href="/">Back</a></p>
            """
            self._emit(HTTPStatus.OK, page("CRM Search", body, banner), telemetry["session_id"] if telemetry else None)
            return

        if parsed.path == "/admin":
            body = """
            <p>Access denied. Role mismatch.</p>
            <p class="muted">Audit event recorded.</p>
            <p><a href="/">Back</a></p>
            """
            self._emit(HTTPStatus.FORBIDDEN, page("Admin Panel", body, banner), telemetry["session_id"] if telemetry else None)
            return

        if parsed.path == "/export":
            file_name = html.escape((query.get("file") or ["report.csv"])[0])
            body = f"""
            <p>Export queued for <code>{file_name}</code>.</p>
            <p class="muted">Download token will be sent to the operator mailbox.</p>
            <p><a href="/">Back</a></p>
            """
            self._emit(HTTPStatus.OK, page("Export Queue", body, banner), telemetry["session_id"] if telemetry else None)
            return

        self._emit(HTTPStatus.NOT_FOUND, page("Not Found", "<p>Unknown route.</p>", banner), telemetry["session_id"] if telemetry else None)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        raw_len = int(self.headers.get("Content-Length", "0"))
        payload = self.rfile.read(min(raw_len, 8192)).decode("utf-8", errors="ignore")
        form = parse_qs(payload)
        telemetry = self._telemetry("POST", parsed.path, {}, form)
        banner = (
            f"session={telemetry['session_id']} | behavior={telemetry['behavior']} | "
            f"stage={telemetry['stage']} | action={telemetry['recommended_action']}"
            if telemetry
            else "telemetry backend unavailable"
        )

        if parsed.path == "/login":
            username = html.escape((form.get("username") or [""])[0])
            body = f"""
            <p>Login failed for user <code>{username}</code>.</p>
            <p class="muted">Invalid credentials or restricted account.</p>
            <p><a href="/">Back</a></p>
            """
            self._emit(HTTPStatus.UNAUTHORIZED, page("Authentication Failed", body, banner), telemetry["session_id"] if telemetry else None)
            return

        self._emit(HTTPStatus.NOT_FOUND, page("Not Found", "<p>Unknown POST route.</p>", banner), telemetry["session_id"] if telemetry else None)

    def log_message(self, fmt: str, *args) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer((LISTEN_HOST, LISTEN_PORT), DecoyHandler)
    print(f"MAYA decoy website listening on http://{LISTEN_HOST}:{LISTEN_PORT}")
    print(f"Telemetry backend: {BACKEND_URL}")
    server.serve_forever()


if __name__ == "__main__":
    main()
