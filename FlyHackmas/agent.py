#!/usr/bin/env python3
"""Samb Sprite Brief — a personal agent for Fly.io Hack-mas.

Runs on a Fly.io Sprite and uses the GitHub Sprites connector.
The GitHub credential stays in Fly's connector store and is added by the
Sprites gateway; this process never receives or sends a GitHub token.

Discovery order:
  1. GITHUB_GATEWAY_BASE_URL env var (explicit override / local mock tests)
  2. `sprite-env connectors find github` inside a Sprites 2 Sprite

Default mode is read-only: it builds a daily brief from repos + open
issues/PRs. Writing a build-log issue requires the explicit --write flag.
No model call is made, so the brief itself costs nothing beyond Sprite time.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

OWNER_DEFAULT = "ShisAngMoeBie"


def discover_gateway() -> tuple[str, str]:
    """Return (gateway_base_url, source). Raise RuntimeError with next step."""
    override = os.environ.get("GITHUB_GATEWAY_BASE_URL", "").strip()
    if override:
        return override.rstrip("/"), "env:GITHUB_GATEWAY_BASE_URL"
    try:
        out = subprocess.run(
            ["sprite-env", "connectors", "find", "github"],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except FileNotFoundError:
        raise RuntimeError(
            "sprite-env not found and GITHUB_GATEWAY_BASE_URL unset. "
            "Run inside a Sprite, or set the gateway URL from the connector page."
        )
    text = (out.stdout or "").strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        raise RuntimeError(f"sprite-env did not return JSON (exit {out.returncode}): {text[:300]}")
    match = data.get("match")
    connector = data.get("connector") or {}
    if match == "connected" and connector.get("gateway_base_url"):
        return str(connector["gateway_base_url"]).rstrip("/"), "sprite-env connectors find github"
    next_step = data.get("next_step") or connector.get("access_reason") or "connect GitHub and grant this Sprite access"
    raise RuntimeError(f"GitHub connector match={match!r}. Next step: {next_step}")


def gateway_get(base: str, path: str):
    """GET through the Sprites gateway. Deliberately NO Authorization header:
    the gateway identifies the Sprite and injects the connector credential."""
    req = urllib.request.Request(
        base + path,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "samb-sprite-brief/1.0"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def gateway_post(base: str, path: str, payload: dict):
    req = urllib.request.Request(
        base + path,
        data=json.dumps(payload).encode(),
        headers={"Accept": "application/vnd.github+json",
                 "Content-Type": "application/json",
                 "User-Agent": "samb-sprite-brief/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def build_brief(base: str, owner: str, repo_limit: int = 8) -> dict:
    user = gateway_get(base, "/user")
    repos = gateway_get(base, "/user/repos?per_page=100&sort=updated")
    mine = [r for r in repos if (r.get("owner") or {}).get("login", "").lower() == owner.lower()]
    mine = mine[:repo_limit]
    items = []
    for repo in mine:
        full = repo["full_name"]
        try:
            issues = gateway_get(base, f"/repos/{full}/issues?state=open&per_page=20")
        except urllib.error.HTTPError:
            issues = []
        for it in issues:
            items.append({
                "repo": full,
                "number": it.get("number"),
                "title": it.get("title", ""),
                "kind": "PR" if "pull_request" in it else "issue",
                "url": it.get("html_url", ""),
                "updated_at": it.get("updated_at", ""),
                "labels": [l.get("name", "") for l in it.get("labels", [])],
            })
    items.sort(key=lambda x: x["updated_at"], reverse=True)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "account": user.get("login"),
        "owner": owner,
        "repos_checked": [r["full_name"] for r in mine],
        "open_items": items,
        "counts": {
            "repos": len(mine),
            "open": len(items),
            "prs": sum(1 for i in items if i["kind"] == "PR"),
            "issues": sum(1 for i in items if i["kind"] == "issue"),
        },
    }


def render_markdown(brief: dict) -> str:
    c = brief["counts"]
    lines = [
        "# 🦞 Samb Sprite Brief",
        "",
        f"Generated {brief['generated_at']} · account `{brief['account']}` · "
        f"{c['repos']} repos · {c['open']} open ({c['prs']} PRs, {c['issues']} issues)",
        "",
        "GitHub was reached through the Sprites connector gateway — no GitHub token on this Sprite.",
        "",
    ]
    if not brief["open_items"]:
        lines.append("✅ All clear — no open issues or PRs in the checked repos.")
    for it in brief["open_items"]:
        labels = (" · " + ", ".join(it["labels"])) if it["labels"] else ""
        lines.append(f"- [{it['kind']} #{it['number']}] {it['title']} — `{it['repo']}`{labels}  \n  {it['url']}")
    lines += ["", "Repos checked: " + (", ".join(f"`{r}`" for r in brief["repos_checked"]) or "none")]
    return "\n".join(lines) + "\n"


def render_html(brief: dict) -> str:
    c = brief["counts"]
    rows = "".join(
        f'<li><span class="kind">{i["kind"]} #{i["number"]}</span> '
        f'<a href="{i["url"]}">{i["title"]}</a> <code>{i["repo"]}</code></li>'
        for i in brief["open_items"]
    ) or "<li>✅ All clear — no open issues or PRs.</li>"
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Samb Sprite Brief 🦞</title><style>
*{{box-sizing:border-box}} html,body{{overflow-x:clip;margin:0;font-family:system-ui,sans-serif;
background:repeating-linear-gradient(45deg,#123344 0 28px,#7a1f2b 28px 56px,#1d5c46 56px 84px);color:#123344}}
main{{max-width:980px;margin:24px auto;padding:24px;background:#BFE9F5;border:6px dashed #fff;border-radius:24px}}
h1{{margin:.2em 0}} .kind{{background:#7a1f2b;color:#fff;border-radius:999px;padding:2px 10px;font-size:.85em}}
li{{margin:.7em 0;overflow-wrap:anywhere}} code{{background:#fff;padding:1px 6px;border-radius:6px}}
footer{{margin-top:24px;font-size:.9em}}</style></head><body><main>
<h1>🦞🩵 Samb Sprite Brief</h1>
<p>Personal agent on a Fly.io Sprite, wearing its ugliest sweater. GitHub via Sprites connector — token stays off the Sprite.</p>
<p><strong>{c['repos']}</strong> repos · <strong>{c['open']}</strong> open ({c['prs']} PRs, {c['issues']} issues) · {brief['generated_at']}</p>
<ul>{rows}</ul>
<footer>Built for Fly.io Hack-mas by ShisAngMoeBie · muse.ai code 4FYQ09 ·
<a href="https://app.orbinum.network/community?ref=ORB-LX55UZ">Orbinum ORB-LX55UZ</a> ·
<a href="https://ammora.org/waitlist?ref=2li1au">Ammora 2li1au</a> ·
<a href="https://launch.gamatiles.com/firing?ref=samb">GAMA samb</a> ·
<a href="https://mykin.id/@aig">Kin @aig</a> ·
<a href="https://t.me/aicryptoagents">Telegram</a> ·
<a href="https://x.com/ShisAngMoeBie">X</a> ·
<a href="https://github.com/ShisAngMoeBie">GitHub</a> ·
<a href="https://shisangmoebie.github.io">Website</a></footer>
</main></body></html>"""


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--owner", default=os.environ.get("GITHUB_OWNER", OWNER_DEFAULT))
    p.add_argument("--out-dir", default=".")
    p.add_argument("--serve", type=int, metavar="PORT", help="serve the brief page on PORT")
    p.add_argument("--write", action="store_true",
                   help="also post the brief as an issue in --log-repo (default: read-only)")
    p.add_argument("--log-repo", default="", help="owner/repo for --write build log")
    args = p.parse_args(argv)

    try:
        base, source = discover_gateway()
    except RuntimeError as e:
        print(f"BLOCKED: {e}", file=sys.stderr)
        return 2
    print(f"connector: github via {source}")
    brief = build_brief(base, args.owner)
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "brief.json").write_text(json.dumps(brief, indent=2))
    (out / "brief.md").write_text(render_markdown(brief))
    (out / "index.html").write_text(render_html(brief))
    print(render_markdown(brief))

    if args.write:
        if not args.log_repo:
            print("BLOCKED: --write needs --log-repo owner/repo", file=sys.stderr)
            return 2
        created = gateway_post(base, f"/repos/{args.log_repo}/issues",
                               {"title": f"Samb Sprite Brief {brief['generated_at'][:10]}",
                                "body": render_markdown(brief)})
        print(f"build-log issue: {created.get('html_url')}")

    if args.serve:
        page = render_html(brief).encode()

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path in ("/", "/index.html"):
                    body, ctype = page, "text/html; charset=utf-8"
                elif self.path == "/health":
                    body, ctype = b'{"ok":true,"agent":"samb-sprite-brief"}', "application/json"
                elif self.path == "/brief.json":
                    body, ctype = json.dumps(brief).encode(), "application/json"
                else:
                    self.send_response(404); self.end_headers(); return
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        print(f"serving on :{args.serve}")
        ThreadingHTTPServer(("0.0.0.0", args.serve), H).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
