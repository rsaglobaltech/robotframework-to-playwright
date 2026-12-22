"""Demo web app for the fixture projects. Standard library only.

Usage: server.py [--port N] [--bug NAME ...]
Bugs change the behaviour on purpose, so tests that pass on a healthy app must fail:
  login-any       any password is accepted
  wrong-greeting  the dashboard greets the wrong user
  no-delete       deleting an item does nothing
  frame-text      the text inside the iframe changes
"""
import argparse
import html
import secrets
import threading
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

USERS = {"demo": "demo-pass-123", "admin": "admin-pass-456"}
SESSIONS: dict[str, dict] = {}
BUGS: set[str] = set()

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title></head>
<body>{body}</body></html>"""


def login_page(error=""):
    err = f'<p id="error" class="error" role="alert">{error}</p>' if error else ""
    return "Login", f"""<h1>Sign in</h1>{err}
<form method="post" action="/login">
<label for="username">Username</label><input id="username" name="username">
<label for="password">Password</label><input id="password" name="password" type="password">
<button id="submit" type="submit">Sign in</button></form>"""


def dashboard(s):
    who = "nobody" if "wrong-greeting" in BUGS else s["user"]
    admin = '<a id="admin-link" href="/admin">Admin</a>' if s["user"] == "admin" else ""
    return "Dashboard", f"""<h1 id="greeting">Welcome, {html.escape(who)}</h1>{admin}
<a id="items-link" href="/items">Items</a> <a id="logout" href="/logout">Log out</a>"""


def items(s):
    rows = "".join(
        f'<li class="item" data-name="{html.escape(i)}"><span class="name">{html.escape(i)}</span>'
        f'<form method="post" action="/items/delete" style="display:inline">'
        f'<input type="hidden" name="name" value="{html.escape(i)}"><button class="delete">Delete</button></form></li>'
        for i in s["items"])
    empty = "" if s["items"] else '<p id="empty">No items</p>'
    return "Items", f"""<h1>Items</h1><p>Total: <span id="count">{len(s["items"])}</span></p>{empty}<ul id="list">{rows}</ul>
<form method="post" action="/items"><input id="new-item" name="name" aria-label="New item">
<button id="add">Add</button></form>
<select id="filter" aria-label="Filter"><option value="all">All</option><option value="open">Open</option></select>
<input type="checkbox" id="confirm" aria-label="Confirm">"""


def frames():
    return "Frames", """<h1>Frames</h1><iframe id="inner" name="inner" src="/frame-content"></iframe>
<a id="new-tab" href="/tab" target="_blank">Open tab</a>
<p id="late" hidden>Loaded late</p>
<script>setTimeout(() => document.getElementById('late').hidden = false, 1800)</script>"""


def frame_content():
    text = "Changed text" if "frame-text" in BUGS else "Inside the frame"
    return "Inner", f"""<p id="frame-text">{text}</p>
<button id="frame-button" onclick="document.getElementById('frame-text').textContent='Frame clicked'">Go</button>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def session(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        return SESSIONS.get(c["sid"].value) if "sid" in c else None

    def send(self, title, body, status=200, cookie=None):
        data = PAGE.format(title=title, body=body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(data)

    def redirect(self, to, cookie=None):
        self.send_response(303)
        self.send_header("Location", to)
        self.send_header("Content-Length", "0")
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()

    def do_GET(self):
        path, s = urlparse(self.path).path, self.session()
        if path in ("/", "/login"):
            return self.send(*login_page())
        if path == "/frames":
            return self.send(*frames())
        if path == "/frame-content":
            return self.send(*frame_content())
        if path == "/tab":
            return self.send("Second tab", '<h1 id="tab-title">Second tab</h1>')
        if path == "/logout":
            return self.redirect("/login", "sid=; Path=/; Max-Age=0")
        if path in ("/dashboard", "/items", "/admin"):
            if not s:
                return self.redirect("/login")
            if path == "/admin" and s["user"] != "admin":
                return self.send("Forbidden", '<h1 id="forbidden">Forbidden</h1>', 403)
            if path == "/admin":
                return self.send("Admin", "<h1>Admin</h1>")
            return self.send(*(dashboard(s) if path == "/dashboard" else items(s)))
        return self.send("Not found", "<h1>Not found</h1>", 404)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        form = {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode()).items()}
        path = urlparse(self.path).path
        if path == "/login":
            u, p = form.get("username", ""), form.get("password", "")
            if not u or not p:
                return self.send(*login_page("Username and password are required"))
            if USERS.get(u) != p and "login-any" not in BUGS:
                return self.send(*login_page("Invalid credentials"))
            sid = secrets.token_hex(8)
            SESSIONS[sid] = {"user": u, "items": []}
            return self.redirect("/dashboard", f"sid={sid}; Path=/")
        s = self.session()
        if not s:
            return self.redirect("/login")
        name = form.get("name", "").strip()
        if path == "/items" and name:
            s["items"].append(name)
        if path == "/items/delete" and name in s["items"] and "no-delete" not in BUGS:
            s["items"].remove(name)
        return self.redirect("/items")


def start(port=0, bugs=()):
    """Start in a daemon thread and return (server, base_url)."""
    BUGS.clear()
    BUGS.update(bugs)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_port}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8123)
    ap.add_argument("--bug", action="append", default=[])
    a = ap.parse_args()
    BUGS.update(a.bug)
    print(f"http://127.0.0.1:{a.port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", a.port), Handler).serve_forever()
