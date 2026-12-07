#!/usr/bin/env python3
"""Social Digest — daily pull + site build.

Stdlib only, no API keys. Reads watchlist.yaml, tries Instagram's public
web_profile_info endpoint per account, and renders a static site into docs/.

Honesty rule (same as the Virality Tracker): if Meta refuses the request,
the day's coverage says BLOCKED/FAILED with the reason. Nothing is invented,
proxied, or back-filled.
"""
import html
import json
import os
import re
import sys
import time
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(ROOT, "docs")
STATE = os.path.join(ROOT, "state")
TZ = ZoneInfo("America/Los_Angeles")
IG_APP_ID = "936619743392459"
UAS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
]
ARTIFACT_HINTS = ("github.com", "arxiv.org", "alphaxiv.org", "nature.com",
                  "reuters.com", "huggingface.co", "substack.com", ".pdf")


def load_watchlist(path):
    """Minimal parser for the known watchlist.yaml shape."""
    out, current = {}, None
    for raw in open(path, encoding="utf-8"):
        line = raw.rstrip("\n")
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.match(r"^([a-z_]+):\s*(\[\])?\s*$", line)
        if m:
            current = m.group(1)
            out[current] = []
            continue
        m = re.match(r"^\s+-\s+(\S+)\s*$", line)
        if m and current:
            out[current].append(m.group(1))
    return out


def fetch_profile(username):
    """Return (status, detail, posts). posts: list of dicts."""
    url = f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}"
    last_err = None
    for attempt in range(2):
        req = urllib.request.Request(url, headers={
            "User-Agent": UAS[attempt % len(UAS)],
            "x-ig-app-id": IG_APP_ID,
            "Referer": f"https://www.instagram.com/{username}/",
            "Accept": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8"))
            user = (data.get("data") or {}).get("user")
            if not user:
                return "FAILED", "profile response had no user object", []
            edges = ((user.get("edge_owner_to_timeline_media") or {}).get("edges")) or []
            posts = []
            for e in edges[:12]:
                n = e.get("node") or {}
                caps = ((n.get("edge_media_to_caption") or {}).get("edges")) or []
                caption = (caps[0].get("node") or {}).get("text", "") if caps else ""
                posts.append({
                    "shortcode": n.get("shortcode", ""),
                    "url": f"https://www.instagram.com/p/{n.get('shortcode','')}/",
                    "taken_at": n.get("taken_at_timestamp", 0),
                    "caption": caption,
                    "likes": (n.get("edge_liked_by") or {}).get("count"),
                    "comments": (n.get("edge_media_to_comment") or {}).get("count"),
                    "views": n.get("video_view_count"),
                    "is_video": bool(n.get("is_video")),
                    "image": n.get("display_url", ""),
                })
            return "OK", f"{len(posts)} posts pulled", posts
        except urllib.error.HTTPError as ex:
            last_err = ex
            if ex.code == 429:
                time.sleep(15 * (attempt + 1))
                continue
            if ex.code == 404:
                return "FAILED", "profile not found (HTTP 404)", []
            return "BLOCKED", f"Meta refused the request (HTTP {ex.code})", []
        except Exception as ex:  # network, JSON, timeout
            last_err = ex
            time.sleep(5)
    if isinstance(last_err, urllib.error.HTTPError) and last_err.code == 429:
        return ("BLOCKED",
                "Meta rate-limited the request (HTTP 429) — Instagram serves no "
                "public logged-out feed to datacenter IPs", [])
    return "FAILED", f"request failed: {last_err}", []


def artifact_links(caption):
    links = re.findall(r"https?://[^\s)\]]+", caption or "")
    bare = re.findall(r"(?<![\w/.-])((?:github\.com|arxiv\.org|huggingface\.co)/[^\s)\]]+)", caption or "")
    links += ["https://" + b for b in bare]
    seen, out = set(), []
    for l in links:
        l = l.rstrip(".,;")
        if l not in seen and "instagram.com" not in l:
            seen.add(l)
            out.append(l)
    return out


def esc(s):
    return html.escape(s or "", quote=True)


def render(day, coverage, accounts, out_path, is_today):
    rows = []
    for c in coverage:
        rows.append(f"<tr><td>{esc(c['platform'])}</td><td><b>{esc(c['status'])}</b></td><td>{esc(c['detail'])}</td></tr>")
    sections = []
    for acc in accounts:
        cards = []
        for p in acc["posts"]:
            when = datetime.fromtimestamp(p["taken_at"], TZ).strftime("%b %d") if p["taken_at"] else ""
            arts = artifact_links(p["caption"])
            primary = arts[0] if arts else p["url"]
            primary_label = "Open the linked artifact" if arts else "Open the post"
            metrics = []
            if p["likes"] is not None: metrics.append(f"{p['likes']:,} likes")
            if p["comments"] is not None: metrics.append(f"{p['comments']:,} comments")
            if p["views"] is not None: metrics.append(f"{p['views']:,} views")
            new_badge = ' <span class="new">NEW</span>' if p.get("is_new") else ""
            img = (f'<img src="{esc(p["image"])}" alt="" loading="lazy" '
                   f'onerror="this.style.display=\'none\'">') if p["image"] else ""
            cap = esc((p["caption"] or "").strip().replace("\n", " ")[:280])
            cards.append(f"""<article class="card">{img}<div class="body">
<p class="meta">@{esc(acc['username'])} · {when}{new_badge}</p>
<p class="cap">{cap}</p>
<p class="why">{esc(' · '.join(metrics))}</p>
<p><a href="{esc(primary)}">{primary_label}</a></p></div></article>""")
        body = "\n".join(cards) if cards else '<p class="none">No posts pulled today — see coverage above.</p>'
        sections.append(f"<h2>@{esc(acc['username'])}</h2>\n{body}")
    title = "Social Digest" + ("" if is_today else f" — {day}")
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>
body{{font-family:system-ui,-apple-system,sans-serif;background:#111;color:#eee;max-width:880px;margin:0 auto;padding:20px}}
a{{color:#7ab8ff}} .card{{background:#1b1b1f;border-radius:12px;margin:14px 0;overflow:hidden}}
.card img{{width:100%;aspect-ratio:16/10;object-fit:contain;background:#000;display:block}}
.card .body{{padding:12px 16px}} .meta{{color:#999;font-size:.85em;margin:0}}
.cap{{margin:.5em 0}} .why{{color:#bbb;font-size:.9em}} .new{{color:#7dff9a;font-weight:700}}
table{{border-collapse:collapse;width:100%}} td{{border-bottom:1px solid #333;padding:6px 8px;vertical-align:top}}
.none{{color:#999}} footer{{color:#888;font-size:.85em;margin-top:32px}}
</style></head><body>
<header><h1>Social Digest</h1>
<p>{esc(day)} · Instagram watchlist digest — artifact links first, no hype.
<a href="index.html">Today</a> · <a href="#notes">Notes &amp; limits</a></p></header>
<h2>Coverage</h2>
<table>{''.join(rows)}</table>
{''.join(sections)}
<h2 id="notes">Notes &amp; limits</h2>
<footer>
<p><b>Instagram only.</b> This digest follows the Instagram accounts in
<code>watchlist.yaml</code>. Instagram has no official public feed for
logged-out readers; the collector asks Meta's public web endpoint and
reports BLOCKED on any day Meta refuses (rate limit / login wall) instead of
inventing or proxying data.</p>
<p><b>Facebook — not covered.</b> Meta shut down CrowdTangle in Aug 2024;
the Content Library is application-only, and profile/Page reads need an
authenticated session in the same Meta Account as the watched profiles.
No public anonymous surface exists, so Facebook is reported as not covered
rather than filled with scraped data.</p>
<p><b>Threads — not covered yet.</b> Public Threads profiles are readable
logged-out in a browser, but there is no stable public endpoint a scheduled
job can call, and Threads content differs from the same accounts' Instagram
posts. Revisit if a reliable surface appears.</p>
<p><b>Link rule.</b> When a post's caption names an artifact (repo, paper,
announcement), the card links that artifact; otherwise it links the post.</p>
</footer></body></html>"""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(page)


def main():
    today = datetime.now(TZ).strftime("%Y-%m-%d")
    watch = load_watchlist(os.path.join(ROOT, "watchlist.yaml"))
    os.makedirs(STATE, exist_ok=True)
    seen_path = os.path.join(STATE, "seen.json")
    seen = set()
    if os.path.exists(seen_path):
        seen = set(json.load(open(seen_path)))
    coverage, accounts = [], []
    for username in watch.get("instagram", []):
        status, detail, posts = fetch_profile(username)
        for p in posts:
            p["is_new"] = p["shortcode"] not in seen
            seen.add(p["shortcode"])
        accounts.append({"username": username, "status": status, "posts": posts})
        coverage.append({"platform": f"Instagram @{username}", "status": status, "detail": detail})
    coverage.append({"platform": "Facebook", "status": "NOT COVERED",
                     "detail": "No public logged-out surface exists post-CrowdTangle; see Notes."})
    coverage.append({"platform": "Threads", "status": "NOT COVERED",
                     "detail": "Readable logged-out in a browser; no stable endpoint for a scheduled job; see Notes."})
    day_data = {"date": today, "generated_at": datetime.now(timezone.utc).isoformat(),
                "coverage": coverage, "accounts": accounts}
    os.makedirs(os.path.join(DOCS, "data"), exist_ok=True)
    with open(os.path.join(DOCS, "data", f"{today}.json"), "w", encoding="utf-8") as f:
        json.dump(day_data, f, indent=1, ensure_ascii=False)
    render(today, coverage, accounts, os.path.join(DOCS, "index.html"), True)
    render(today, coverage, accounts, os.path.join(DOCS, "days", today, "index.html"), False)
    with open(seen_path, "w", encoding="utf-8") as f:
        json.dump(sorted(seen)[-2000:], f)
    print(f"{today}: " + "; ".join(f"{c['platform']}={c['status']}" for c in coverage))
    return 0


if __name__ == "__main__":
    sys.exit(main())
