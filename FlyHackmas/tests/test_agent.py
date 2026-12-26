#!/usr/bin/env python3
"""E2E test with a local mock Sprites gateway. No real credential anywhere."""
import json, os, subprocess, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
seen_auth = []

class Mock(BaseHTTPRequestHandler):
    def do_GET(self):
        seen_auth.append(self.headers.get("Authorization"))
        routes = {
            "/user": {"login": "ShisAngMoeBie"},
            "/user/repos?per_page=100&sort=updated": [
                {"full_name": "ShisAngMoeBie/samb-sprite-brief", "owner": {"login": "ShisAngMoeBie"}},
                {"full_name": "other/skip-me", "owner": {"login": "other"}},
            ],
            "/repos/ShisAngMoeBie/samb-sprite-brief/issues?state=open&per_page=20": [
                {"number": 7, "title": "Ship Hack-mas demo", "html_url": "https://github.com/ShisAngMoeBie/samb-sprite-brief/issues/7",
                 "updated_at": "2026-12-26T02:00:00Z", "labels": [{"name": "hackmas"}]},
                {"number": 8, "title": "Sweater polish", "html_url": "https://github.com/ShisAngMoeBie/samb-sprite-brief/pull/8",
                 "updated_at": "2026-12-26T03:00:00Z", "labels": [], "pull_request": {}},
            ],
        }
        body = json.dumps(routes.get(self.path, {})).encode()
        self.send_response(200 if self.path in routes else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass

def main():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    env = {**os.environ, "GITHUB_GATEWAY_BASE_URL": f"http://127.0.0.1:{srv.server_port}"}
    out = ROOT / "test-output"
    r = subprocess.run([sys.executable, str(ROOT / "agent.py"), "--out-dir", str(out)],
                       capture_output=True, text=True, env=env, timeout=60)
    print(r.stdout); print(r.stderr, file=sys.stderr)
    assert r.returncode == 0, r.returncode
    brief = json.loads((out / "brief.json").read_text())
    assert brief["account"] == "ShisAngMoeBie"
    assert brief["counts"] == {"repos": 1, "open": 2, "prs": 1, "issues": 1}, brief["counts"]
    assert brief["open_items"][0]["number"] == 8  # newest first
    assert all(a is None for a in seen_auth), f"Authorization leaked: {seen_auth}"
    html = (out / "index.html").read_text()
    for needle in ["Samb Sprite Brief", "viewport", "ORB-LX55UZ", "2li1au", "Ship Hack-mas demo"]:
        assert needle in html, needle
    assert "token" not in (out / "brief.md").read_text().lower().split("no github token")[0][-50:]
    # blocked path: no gateway, no sprite-env
    env2 = {k: v for k, v in os.environ.items() if k != "GITHUB_GATEWAY_BASE_URL"}
    env2["PATH"] = "/usr/bin:/bin"
    r2 = subprocess.run([sys.executable, str(ROOT / "agent.py")], capture_output=True, text=True, env=env2, timeout=60)
    if "sprite-env" not in r2.stderr:  # only meaningful off-Sprite
        assert r2.returncode == 2 and "BLOCKED" in r2.stderr, (r2.returncode, r2.stderr)
    print("PASS 6/6: brief, counts, ordering, no-auth-header, html+referrals, blocked-path")
    srv.shutdown()

if __name__ == "__main__":
    main()
