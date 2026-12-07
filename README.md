# Social Digest

A daily digest of a small hand-picked watchlist — the public posts of a few
accounts worth following, reduced to the artifacts they point at (repos,
papers, announcements), with hype and duplicates dropped.

**Site:** GitHub Pages (from `docs/`). **Collector:** `run_daily.py`,
Python stdlib only, no API keys. **Schedule:** GitHub Actions, daily 12:00 UTC.
Edit `watchlist.yaml` to change who is followed.

## Why Instagram only

The watchlist lives on Instagram today: `@0xSojalSec`, `@vaibhavsisinty`,
`@raycfu`.

- **Instagram** has no official public feed for logged-out readers. The
  collector asks Meta's public web endpoint (`web_profile_info`) and reports
  the day honestly: OK when Meta serves it, **BLOCKED** when Meta refuses
  (HTTP 429 rate limits and login walls are common from datacenter IPs, which
  is what GitHub Actions runs on). Blocked days show no posts rather than
  invented or proxied data.
- **Facebook — not covered.** The original watchlist carried 11 Facebook
  profile URLs. Meta shut down CrowdTangle in Aug 2024; the Content Library
  is application-only; and profile/Page reads require an authenticated
  session in the same Meta Account as the watched profiles. There is no
  public anonymous surface to pull from.
- **Threads — not covered yet.** Public Threads profiles are readable
  logged-out in a browser (verified Dec 2026), but there is no stable public
  endpoint a scheduled job can call, and Threads content differs from the
  same accounts' Instagram posts.

## Channels that could be added

Feasible with public, no-login surfaces a scheduled job can call:

- **YouTube** — every channel publishes an official RSS feed. Reliable.
- **Bluesky** — public API, no auth required for reads. Reliable.
- **Mastodon** — public account timelines per instance, no auth. Reliable.
- **GitHub** — public events / release feeds for users and repos. Reliable.
- **Reddit** — the Arctic Shift archive covers subreddits and authors
  (scores lag; Reddit's own RSS ended Nov 13, 2026).
- **Substack / blogs** — RSS. Reliable.

Not feasible without paid or application-only access: **X** (API paywalled),
**TikTok** (research API is application-only; unofficial endpoints are
fragile), **LinkedIn** (no public feed), **Facebook** (above).

## Layout

- `run_daily.py` — collector + site renderer
- `watchlist.yaml` — who is followed
- `docs/` — the published site (`index.html`, `days/<date>/`, `data/<date>.json`)
- `state/seen.json` — shortcodes already shown (drives the NEW badge)
