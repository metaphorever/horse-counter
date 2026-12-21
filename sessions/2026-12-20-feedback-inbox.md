# Session — 2026-12-20 — Feedback fix: no public issues, inbox actions, spam trap

```
Model:                Opus 5.5
Effort:               low (side session started by the 2.5.3 session; CLAUDE.md asked for high, flagged here)
Uncertainty flagging: standard
Git:                  claude/feedback-inbox, cut from origin/master at aa85624 (#149)
Open holds:           2.5.3 Roam Free live test (6 holds in sessions/2026-12-20-phase-2.5.3-app-wiring.md)
```

Started from the 2.5.3 session as a side session. Clover OK'd this work on 2026-12-19, to be
built once Roam Free was live (it went live 2026-12-20 in #149). Scope is the two ROADMAP Bugs
entries "The feedback form publishes contact info" and "Feedback spam".

## What changed
- **No automatic GitHub issues.** `feedback()` in `app.py` now only stores the message. Nothing
  leaves the site unless an admin asks. The repo is public, and the form promises contact info
  is "Never shared".
- **Inbox actions on `/admin/feedback`**, one route `admin_feedback_action` (POST
  `/admin/feedback/<id>/<action>`):
  - **Mark read** (as before).
  - **Open GitHub issue**: the message text plus a one-line footer, nothing else. No contact,
    user agent, account or date. A confirm box warns that the message goes public, so Clover
    checks the message itself for anything private. It also marks the message read. It won't
    open a second issue for the same message.
  - **Spam**: moves the message to the Spam filter.
  - **Not spam** (Spam filter only): moves it back to Unread.
  - **Delete**: removes the row for good, after a confirm box.
- **Filters:** Unread / All / **Spam**. Spam is kept out of Unread and All.
- **Spam trap** (no CAPTCHA):
  - A hidden `website` field, placed off-screen rather than `display:none` because some bots
    skip hidden inputs. People never see or fill it.
  - A minimum fill time of 3 seconds (`FEEDBACK_MIN_SECONDS`). The form carries a signed
    timestamp (`ft`, `itsdangerous.TimestampSigner`, which ships with Flask, salted with the
    app's `SECRET_KEY`).
  - Reasons stored: `honeypot`, `too-fast`, `no-token` (a post with no valid timestamp, e.g. a
    bot posting straight to the URL), or `admin` (marked by hand).
  - A trapped message is **stored**, shown under Spam with the reason, and the sender sees the
    normal thank-you, so bots learn nothing.
  - On a validation error (an empty message, say) the form keeps its first timestamp, so fixing
    the message doesn't restart the clock.
  - **Complexity justification** for signing: a plain timestamp could be set to any old time by
    a bot written for this site. Signing costs three lines and no new dependency.
- **Notification:** the unread count already showed on the admin sub-nav's Feedback link. It
  now also shows on the main nav's **Admin** menu and on a new **Feedback** item in that menu,
  so it's visible from any page. The count leaves out spam, so trapped bots don't light it up.
- **Schema:** one new column, `feedback.spam_reason TEXT` (NULL = not spam). Added by
  `_COLUMN_MIGRATIONS` in `db/seed.py`, which runs at startup. On the live DB this is a single
  `ALTER TABLE ... ADD COLUMN` of a nullable column: SQLite only updates the table definition,
  no rows are rewritten, and it is skipped once the column exists. Also in `db/schema.sql` for
  fresh databases.
- **Phone layout:** the feedback table now uses the Reports page's card layout on narrow
  screens. Fixed an old CSS ordering bug in passing: the base `.admin-actions` rule (no
  wrapping) came after the phone rule and beat it, so action buttons ran off the screen. That
  also affected Reports.

## Verified locally
On a copy of the local test DB (old schema, so the migration ran for real):
- Flask test client, with GitHub calls stubbed:
  - A normal submission after 3s is stored as not spam, with no GitHub call.
  - A submission under 3s is flagged `too-fast`; a filled trap field `honeypot`; no token or a
    forged token `no-token`. Every one shows the thank-you.
  - Spam stays out of Unread and All and appears under Spam with its reason.
  - The badge shows on the admin sub-nav and twice in the main nav (Admin and Feedback).
  - The issue body is the message plus the footer only: no contact, user agent or account.
  - A second issue for the same message is refused.
  - Spam → Not spam → back in Unread; Delete; a deleted id; an unknown action; a bad filter
    value.
  - The migration runs twice without error.
- Playwright Chromium and WebKit, real form fill with a 3s pause: stored as not spam. The trap
  field sits at x = −10000, and Tab skips it.
- Playwright Chromium, admin at 1280px and 390px: screenshots of Unread, Spam and the nav
  menu. Spam, Delete (confirm box) and Open GitHub issue (confirm box) were clicked through,
  and the badge clears once the message is read. No horizontal scroll on the phone.

Not verified: a real GitHub issue (needs the VPS's `GITHUB_TOKEN`), and the live server.

## Decisions
- *Claude's call:* a trapped message is stored and shown under Spam, never dropped (the
  task said so), and the bot gets the normal thank-you.
- *Claude's call:* **Not spam** puts a message back in Unread, so a real message the trap
  caught still gets read.
- *Claude's call:* opening an issue marks the message read. Issues keep the `bug-report`
  label.
- *Claude's call:* 3 seconds minimum. Nobody writes a real report that fast; a paste-and-send
  might. If one is caught, it's under Spam, not lost.

## Noticed, not fixed (ROADMAP)
- In Fancy, the feedback form's labels ("What happened?", "Contact info") are dark brown on
  the grass and hard to read. Pre-existing, unrelated to this change.
- The 20-per-hour limit on `/feedback` is shared by the whole site (the known rate-limit bug):
  one spammer can block real senders for an hour.

## Testing holds (live, for Clover)
1. After deploy, the site loads and `/admin/feedback` opens (the new column was added).
2. Signed out, ideally on your phone: send a message after a normal pause. It shows under
   **Unread**, the count shows on the **Admin** menu and its **Feedback** item, and **no**
   new issue appears on GitHub.
3. Send one in under 3 seconds (paste, then send at once). You see the thank-you; it shows
   under **Spam** as "too fast" and isn't counted.
4. **Not spam** on that one: it goes back to Unread.
5. **Open GitHub issue** on a test message: the issue has the message and the footer line
   only, with no contact or browser. Then delete the issue on GitHub.
6. **Delete** a message: it's gone.
7. Over the next weeks: if spam lands in Unread, not Spam, that's the trigger for Cloudflare
   Turnstile.

Questions Claude will ask: Did a normal message land in Unread with no GitHub issue? Did the
quick one land in Spam? Did the GitHub issue carry only the message?

## Next
Clover's live test of these holds (and the 2.5.3 holds), then close 2.5.3.
