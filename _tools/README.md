# _tools

Standing audit scripts for this site (no npm/build step, just stdlib + Playwright).

- `healthcheck.py` — walks every `.html` file in the repo, checks internal
  links/img srcs resolve, flags image domains outside the known CDN allowlist
  (and specifically flags `cdn11.bigcommerce.com` hotlinks as a post-cutover
  404 risk), flags empty `alt` text, and validates every JSON-LD block parses.
  Run with `python3 -I _tools/healthcheck.py` from the repo root.
- `visual_check.py` — serves the repo with `python3 -m http.server`, then
  drives each of the 8 pages with Playwright at desktop (1280x900) and mobile
  (390x844) viewports: checks HTTP status, horizontal overflow, console
  errors, and (mobile only) that the `.nav-toggle` opens `#site-nav`. Start
  a local server on port 8923 first, then run with
  `python3 -I _tools/visual_check.py`.

Both tools are read-only / non-destructive. CDN-hosted hero/gallery images
(hakkai.com, cdn.shopify.com, aquascapesupply.co) will fail to load and throw
console errors in a sandboxed/egress-blocked environment — that's expected
and not a real bug; only flag new/different console errors beyond those
known CDN failures.
