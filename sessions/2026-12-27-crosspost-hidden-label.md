# Session — 2026-12-27 — Cross-post page: hidden label, pictures on click

```
Model:                Opus 5.6
Effort:               not confirmed at open
Uncertainty flagging: standard
Git:                  claude/crosspost-hidden-label (local, not pushed)
Open holds:           the real Bluesky post from 2.7 step 4
```

## Done
- Hidden poems carry a red label on Admin -> Cross-post, and Crosspost asks first. *Clover's idea; the question is
  Claude's proposal.* They stay in the queue on purpose (*Clover*).
- A hidden poem no longer says its picture is on the way.
- A hidden poem's posts leave out the link to its page, on Bluesky and Tumblr (*Clover*). Bluesky gets text and
  hashtags with no link box. Links to the horses, the author and the rest of poet.horse stay on Tumblr.
- Pictures load one at a time, on "Show Bluesky picture" (*Clover*: the page was loading dozens on every visit). A
  second click opens the full size.

## Tested (locally, Chromium and WebKit)
- No picture requested on load; a click loads only that one. Cancel posts nothing, OK posts the text version, and a
  visible poem isn't asked about. Firefox wasn't tested (not installed here).
- Hidden poems: no poem link on either site. Visible and unhidden poems keep theirs. Nothing was really posted.

## Next
Clover's real Bluesky post, then close Phase 2.7.
