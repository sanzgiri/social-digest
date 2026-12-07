# Status — PARKED (Dec 6, 2026)

This project is parked by decision of the owner on Dec 6, 2026:

- The GitHub Actions daily workflow is **disabled** (paused). Re-enable with
  `gh workflow enable daily.yml` or from the repo's Actions tab.
- The Muse scheduled pull that used to feed the chat digest was **removed**
  the same day. Nothing runs daily right now.
- The site and this repo stay up as-is. The last build is Dec 6, 2026.

## What exists

- `run_daily.py` — stdlib-only collector + site renderer (no API keys)
- `watchlist.yaml` — the watchlist (Instagram: @0xSojalSec, @vaibhavsisinty, @raycfu)
- `docs/` — the published GitHub Pages site, `data/<date>.json` per day
- `.github/workflows/daily.yml` — the (disabled) daily Actions workflow

## The core problem: Instagram blocks datacenter pulls

Verified Dec 6, 2026, three ways (local machine, and the first Actions run):

- `web_profile_info` returns **HTTP 429** from datacenter IPs.
- The logged-out profile page is an empty shell — 200 OK, zero posts.
- So the Actions build honestly reports all three accounts **BLOCKED** and
  publishes a coverage-only page. Nothing is invented or proxied.

The browser-based pull (a real browser reading the logged-out profile grid)
works most days, with occasional login-wall days that clear on their own
(e.g. wall on Dec 2, 2026, cleared Dec 3).

## Which route gets which sites

**Work from anywhere (plain HTTP, no browser — including GitHub Actions):**
YouTube (per-channel RSS), Bluesky (public API), Mastodon (public
timelines), GitHub (events/releases), Reddit (Arctic Shift archive),
Substack/blogs (RSS).

**Browser route only (the "Hybrid": a Muse job pulls with a real browser
and pushes the day's JSON to this repo):**
Instagram (works most days; login-wall days reported BLOCKED) and Threads
(public profiles are readable logged-out in a browser — verified Dec 2026 —
but there is no script-callable endpoint; Threads content also differs from
the same accounts' Instagram posts).

**Self-hosted runner on the owner's Mac (the same Python collector, run
locally):** Instagram is *maybe* — a residential IP should dodge the 429,
but a script is not a browser (no session/cookies) and Meta may still
demand a login; unproven until tested on the Mac. It becomes reliable only
if the runner drives a real browser, which is a bigger build. Threads: no
(stable endpoint does not exist). Advantage: no Muse tokens after setup;
the Mac must be awake at run time.

**Neither route:**
- **Facebook** — blocked by a Meta Account conflict: the watched FB profile
  sits in a different Meta Account than the reading session. CrowdTangle
  shut down Aug 2024; the Content Library is application-only. This is an
  account-side fix, not a tooling fix.
- **X** — API paywalled. **TikTok** — research API is application-only;
  unofficial endpoints are fragile. **LinkedIn** — no public feed exists.

## How to resume

1. Pick a route (Hybrid for reliability on Instagram + Threads; Mac runner
   to eliminate Muse from the loop).
2. Re-enable the workflow if the Actions route is wanted:
   `gh workflow enable daily.yml --repo sanzgiri/social-digest`
3. To add the always-feasible channels (YouTube/Bluesky/Mastodon/GitHub/
   Reddit/Substack), extend `run_daily.py` — they need no browser and work
   under every route above.
