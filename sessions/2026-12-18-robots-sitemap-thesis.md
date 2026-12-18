# 2026-12-18 — robots.txt, sitemap, hosted thesis, terms line

```
Model:                Opus 5.5
Effort:               not visible to Claude
Uncertainty flagging: standard
Git:                  claude/poet-horse-robots-txt-6a0da1, level with origin/master at 7e891c5
Open holds:           none new from prior sessions
```

Ops work outside the phase plan. Clover is hosting a family member's old
static site (her "howard thesis") on poet.horse. She sent a robots.txt, and
the site had none.

## Shipped (this PR)
- **`/robots.txt`** (`static/robots.txt`, served by a route; Apache proxies
  every path to gunicorn, so a root-level file isn't served on its own).
  - Clover's stance: AI *training* crawlers are kept off the whole site, and
    search engines plus AI *search* and user-triggered fetchers may read
    published poems. The thesis is closed to everyone.
  - Training crawlers and opt-out tokens get their own group with
    `Disallow: /`: GPTBot, ClaudeBot, anthropic-ai, CCBot, Bytespider,
    meta-externalagent, cohere-training-data-crawler, AI2Bot,
    Google-Extended, Applebot-Extended.
  - Every other crawler falls through to `*`, with `Crawl-delay: 30`. That
    group blocks the thesis, account/profile/admin/auth pages, and the loop
    traps (`/browse?` filter combinations, `/pasture/more`, `/random`,
    `/poetry?`).
  - Her file's per-bot groups were folded in. A crawler obeys only its most
    specific group, so separate groups would each have needed the full list.
    Her file also had `Disallow: /` for Google-Extended/Applebot-Extended,
    which now applies site-wide, as Clover wants.
- **`/sitemap.xml`**: the key public pages plus every published poem
  (`/p/<code>`, lastmod = edited_at or published_at). Hidden poems are
  excluded. Added because blocking `/browse?` cuts off pagination, and
  `/feed.xml` holds only the newest 50.
- **`/howardthesis/`** serves files from `HOWARDTHESIS_DIR` (default
  `hosted/howard_thesis/`, gitignored).
  - Folders serve their `index.html`; a folder without a trailing slash gets a
    301 so relative links resolve; there are no directory listings.
  - Every response carries `X-Robots-Tag: noindex, nofollow, noarchive,
    noimageindex`. Path traversal returns 404 (`safe_join`).
  - Upload steps are in DEPLOYMENT.md "Manual files not in git".
- **Terms §3**: Clover's sentence, that posted poems may be crawled or archived
  by bots outside the operator's control. Last-updated date moved to December
  2026.

## Checks
- No test suite exists (spec/technical.md). Smoke-tested with Flask's test
  client on a throwaway DB, with the thesis zip extracted locally:
  - robots and sitemap returned 200 with the right content types, and a hidden
    poem was left out of the sitemap.
  - Thesis index, JPG and MP3 returned 200 with the noindex header. The
    no-slash folder redirect worked; a folder without an index, `..`
    traversal, and a missing file each returned 404.
- Link check of the thesis HTML found no case mismatches and no root-absolute
  links, so it works under a subpath on case-sensitive Linux. Some links were
  already broken in the original (`file:/` paths from the author's machine,
  a few missing pages), and Flash/Director content won't play in modern
  browsers; both are unchanged by hosting.

## Testing holds (live, after deploy + SFTP upload)
- `https://poet.horse/robots.txt` and `/sitemap.xml` load. Cloudflare caches
  `.txt`, so purge it if an old copy shows up.
- `https://poet.horse/howardthesis/` loads, internal links, images and audio
  work, and devtools shows `X-Robots-Tag` on responses.
- `/terms` shows the new sentence.
- Optional: submit the sitemap in Google Search Console and Bing Webmaster Tools.

## Found, not fixed
- Tag links on poem pages use `?tag=` while Browse reads `tags`, so tag clicks
  don't filter. Logged in ROADMAP Bugs.
