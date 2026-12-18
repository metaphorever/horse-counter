# 2026-12-18 — /howardthesis no-slash redirect fix (named override)

```
Model:                Opus 5.5
Effort:               not visible to Claude
Uncertainty flagging: standard
Git:                  claude/howardthesis-noslash, from origin/master at 908a421 (PR #142 merged)
Open holds:           thesis browser check (pages, images, audio) from 2026-12-18-robots-sitemap-thesis.md
```

**Override:** new code after the session log was committed (session close
checklist, step 3). Clover approved it in so many words ("Fix it now"),
2026-12-18.

**Claude error, caught by live testing.** After #142 deployed,
`https://poet.horse/howardthesis` (no trailing slash) redirected to
`https://127.0.0.1:8765/howardthesis/`. With only `/howardthesis/` defined,
Werkzeug answered the bare path with its own strict-slash 308, and that
redirect builds an absolute URL from the Host header. Apache proxies without
`ProxyPreserveHost`, so the Host Flask sees is the internal one. The local
smoke test missed it because the test client's host is `localhost`.
Subfolder redirects were fine: they go through `redirect()` with a path, and
Werkzeug keeps that Location relative.

**Fix:** an explicit `/howardthesis` route returns `redirect('/howardthesis/', 301)`.
Tested with the client's base URL set to `127.0.0.1:8765`: the bare path gives a
301 to `/howardthesis/`.

**Lesson worth keeping:** any Werkzeug-generated absolute URL (strict-slash
redirects, `url_for(..., _external=True)`) will carry the internal host behind
this proxy. When testing redirects locally, set the test client's base URL to
`http://127.0.0.1:8765` so it sees what production sees.
