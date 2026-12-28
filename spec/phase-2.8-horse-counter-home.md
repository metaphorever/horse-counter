# Phase 2.8 — Horse counter, moved home

**Model:** Opus · **Effort:** high *(data move, live posting to Tumblr, and a hand-over from the old site)*
**Status:** Specced 2026-12-27. Build steps 1 (#159) and 2 (#161) are live. Clover has made the product decisions below and
ok'd the design ("Your specs look good").
**Ships:** Clover counts, queues and manages submissions entirely on poet.horse, and the PythonAnywhere copy
becomes a redirect.

## What changes, in short

- Visitors: same counter, same "submit for review". They reach it from the footer of counted Tumblr posts, not from
  the site menu.
- Clover: count a post, press **Queue on Tumblr**, and the page is ready for the next one.
- Submissions stay on the list until they have really been posted, and posted or rejected ones can be seen again.

## Decisions

| Decision | Who |
|---|---|
| The footer link goes to the counting tool. There is no page per count: counted posts live only on Tumblr | Claude proposed, Clover confirmed |
| The post format stays as it is: horses link straight to Pedigree Query, and the footer has the only link to poet.horse | Clover |
| New footer wording (below) | Clover |
| Tumblr's own queue. Set times come after the move | Clover (Claude had proposed adding set times now) |
| Visitors can only count and submit. Admins also get Tumblr queue and post now on the count result, and schedule once it exists | Clover |
| Count, queue and be ready for the next one, without moving between pages | Clover |
| Dashboard numbers instead of a view of the Tumblr queue: queued, scheduled, and days of runway | Clover (Claude had proposed a queue view) |
| Waiting count on the Admin menu; warning on repeats | Claude proposed, Clover confirmed |
| No bulk actions | Claude proposed; Clover didn't pick it |
| Not in the public menu; Clerk admin; Clover approves everything | Clover (2026-12-27, earlier session) |
| History with "put back in pending"; items leave the list only once posted | Claude proposed; told to Clover as included, no objection |
| Table design, import, saved counts lasting 7 days, button names, order of retirement | Claude proposed, Clover ok'd (2026-12-27) |

## What the code does today

Checked against master at `982fe72`. The ROADMAP's list was right, with two corrections and some additions.

**Corrections**
- The Tumblr callback isn't a live problem. Only the *fallback* in `config.py` points at PythonAnywhere.
  `DEPLOYMENT.md` lists the server setting as `https://poet.horse/callback`, and posting to Tumblr works.
- `/submissions` is linked from the counter page for admins, but not from the Admin menu or the admin page links.

**Not on the list**
1. **"Review & post" drops submissions.** `approve_submission()` marks the item approved when the review page *opens*.
   Close the tab, or wait past the hour, and it is gone from the list without having been posted.
2. **A damaged file is wiped.** `read_json_file()` returns an empty list if it can't read the file, and the next save
   writes that empty list back. `drafts.json` has the same problem, and the same two-worker overwriting.
3. **The Tumblr connection can drop in one worker.** Each of the two workers keeps its own copy of the login. Tumblr
   issues a new refresh token at each refresh, but the other worker never re-reads the file. If Tumblr retires the old
   one, that worker shows "not connected" until a restart. *Read from the code, not seen happening.*
4. **Quick-post skips the automatic tags** (`image`, `text post`, …) that the review page ticks.
5. **Chains lose their wording.** Every submission says "This post contains", even when it is several posts.
6. **"Back to counter" and "Cancel" go to `/`**, which is now Featured.
7. Pasted text needs cleaning before it is shown. This is step 1 and ships by itself.

## Design

### Visitors: `/count`

- Counting and submitting work as now, signed in or not.
- Take `/count` out of the main menu (`base.html`) and the sitemap (`_SITEMAP_PAGES`). The "back to the counter"
  links on the sign-out and coming-soon pages go to Featured instead.
- Search engines are not blocked from it; it just isn't advertised.
- If a count has expired, keep the visitor's link or text in the box so they can press the button again.

### Admins: `/count`

Under the count result, in place of today's attribution box, admins get the review form right there:

- Count text, extra text and footer, filled in; tags with the automatic ones ticked; optional attribution. The
  tags are visible, the text fields folded away, since most posts need only tags.
- Buttons: **Queue on Tumblr** (main), **Post now**, **Save as Tumblr draft**, **Send to Submissions**. "Queue" on its
  own could mean Tumblr's queue or ours, so the names say which. A **Schedule** button joins them later.
- After a successful send, the same page comes back with an empty box, the cursor in it, the same tab open, and a line
  like "✓ Queued on Tumblr: 12 horses, @some-blog".
- If Tumblr refuses, the page stays as it was with every edit kept, and shows the reason.
- The **Reply** tab stays, with the same buttons.

This is an ordinary page load each time, not a script-driven page: simpler to maintain, and just as quick to use.

### Admins: `/submissions`

- Linked as **Submissions** in the Admin menu and `admin_nav.html`, with the number waiting. The Admin menu's own
  badge becomes unread feedback plus waiting submissions.
- Three views: **Pending**, **Posted**, **Rejected**.
- Pending items open the same review form as `/count`, in place, with the same buttons plus **Reject**. The separate
  review page goes away.
- Posted and rejected items show date, what was done, and a preview, with **Put back in pending** and **Delete**.
- **Repeat warning**, on this page and on an admin's count result: "Posted 3 March", "Rejected…" or "Already
  pending", with a link to the earlier one. It matches the same Tumblr post, or the same text reached through a
  different reblog. It warns and never blocks. It knows nothing about posts made from PythonAnywhere.

**As built (step 3, 2026-12-28):** the credit has its own two boxes, and the "Submitted by" line and its tags are
added at sending, so changing the name changes both. Buttons work with the review folded away and still send any
edits. Pressing Enter in a text box doesn't send. Both pages post to `/count/send`. Reject no longer asks, because it
can be undone; Delete does. *Claude's calls.*

### Dashboard numbers

At the top of `/submissions`, and in small type beside the Tumblr status on `/count`:
**N queued · N scheduled · about N days of runway**.

Tumblr's API documents no queue count and no way to read the posts-per-day setting. So:

- Walk `/posts/queue` (20 at a time, at most 1,000 posts, so at most 50 calls) and count. A post whose `queued_state` is
  `scheduled` counts as scheduled.
- **Runway = the last queued post's planned time, minus now**, if Tumblr returns planned times
  (`scheduled_publish_time`).
- If not, Clover types the blog's posts per day once, and runway is queued ÷ that number.
- Fetched after the page has loaded, so a slow Tumblr doesn't hold it up. Kept for 10 minutes, with a refresh link.
  If Tumblr doesn't answer, show the last numbers and their age.

**Settled by the check on the server (2026-12-28):** 185 posts, and every one has `queued_state` and
`scheduled_publish_time`, so Clover types nothing. `blog/info` also has a `queue` number, but it counts queued and
scheduled together. **Runway ignores scheduled posts:** the last of the 185 is planned for 25 December 2027, about a
year out, while the queue itself is much shorter.

**As built** (`tumblr_queue.py`): `blog/info` first, then the queue pages five at a time, so a worker isn't held for
long. If any page fails, the last full numbers stay, with their age. A post queued from here adds one straight away.

> ~~**Uncertain:**~~ Settled above. Was: whether `/posts/queue` returns `queued_state` and `scheduled_publish_time`; the docs describe them for
> single posts only · a read-only check on the server in step 4 settles it.

### The post footer

`POST_SUFFIX` becomes, in Clover's words:

> Posts are selected by humans, processed automatically and queued to post. Click the links for more information
> about each horse. You can submit a link or text to be counted to my ask box or via DM or submit it via
> [the counter on poet.horse](https://www.poet.horse/count)

Still in `<p><small>`. Poem cross-posts have their own footer and don't change. Posts already in the Tumblr queue keep
the old one.

`www.poet.horse/count` loads (checked 2026-12-27). Sign-ins are kept separately for `www` and plain `poet.horse`,
so Clover will look signed out after following this link. Visitors won't notice.

### Storage

One new table, `counter_posts`, replaces both `submissions.json` and `drafts.json`. It can't be called `submissions`:
that table holds poems.

| Column | Holds |
|---|---|
| `id` | random text id, as now (old ids carry over) |
| `status` | `draft` → `pending` → `sending` → `posted`, or `rejected` |
| `type`, `post_data_json`, `linked_html`, `stats_json`, `famous_tags_json`, `horse_count` | the count, as now |
| `edits_json` | edited text and tags, so a failed send loses nothing |
| `source_post_id`, `text_hash` | for the repeat warning |
| `is_admin`, `submitter_name`, `submitter_tumblr` | who sent it |
| `created_at`, `submitted_at`, `sending_at`, `resolved_at` | times (`sending_at` added in step 2: when the send started) |
| `tumblr_action`, `tumblr_post_id` | queue, post or draft, and Tumblr's id for it. `opened` = an old `approved` item (added in step 2) |

- **Expiry.** A count nobody sends is a `draft` and is deleted after **7 days** (now 1 hour). Pending, posted
  and rejected items never expire.
- **No double posts.** Sending first claims the row (`UPDATE … SET status='sending' WHERE id=? AND status IN
  ('draft','pending')`) and goes ahead only if that changed a row. A refusal puts it back. A row stuck in `sending`
  for 5 minutes shows in Pending marked "may have posted: check Tumblr". The same goes for a send that gets no clear
  answer (a timeout or a Tumblr server error): it is not a refusal, so it isn't put straight back (added in step 2).
- **One send function**, used by `/count` and `/submissions`, builds the text and tags. It replaces the three
  near-copies in `/queue`, `/submissions/approve` and `/submissions/post`, which fixes items 4 and 5 above.
- `submit_post()` stays: poem cross-posting uses it too.

*What this commits us to:* counted posts, rejected ones included, stay in the database until deleted. What gets harder:
going back to the JSON files after new submissions arrive. The kept backup covers only what came before.

### Moving the old submissions

Runs by itself when the site starts after the deploy; Clover types nothing.

1. No `submissions.json`: do nothing.
2. Can't be read: **leave it alone**, log it, and show a warning on `/submissions`. Never treat it as empty.
3. Otherwise add every item in one transaction, skipping ids already there, so two workers starting together is safe.
   Old HTML is cleaned on the way in, keeping only the tags the counter makes.
4. Check that every id is in the table, then rename the file to `submissions.json.imported`. Keep it until the phase
   closes. Never delete it automatically.

Old `approved` items are ambiguous (item 1). They import under Posted, labelled "opened for review, may not have been
posted", with **Put back in pending**. Counts in progress in `drafts.json` are not carried over; anyone mid-count
counts again.

### Tumblr connection

- Before refreshing, take a file lock and re-read `tumblr_tokens.json`. If the other worker has already refreshed, use
  that. Write to a temporary file and swap it in.
- A worker that thinks it is disconnected re-reads the file before saying so.
- **Added while building (2026-12-28):** a timeout or outage no longer counts as being disconnected; only a clear no from
  Tumblr does. Before, one bad moment lasted until a restart. A request answered "login expired" is retried once,
  not forever.
- The fallback callback in `config.py` becomes `https://poet.horse/callback`, and messages stop mentioning
  PythonAnywhere.

## Build order

One PR per step. Each is tried locally with Tumblr calls faked; nothing posts for real until Clover's live test.

1. ✅ **Clean pasted text** (live 2026-12-27, #159). Escape post text when building the count, and clean items already saved. Small, ships first
   and alone.
2. ✅ **Storage** (live 2026-12-28, #161). The table, the import, the claim, the one send function. Screens look the same. Test the import on
   a normal file, an empty one, a damaged one, and with two starts at once.
3. ✅ **Screens** (live 2026-12-28, #163). Admin count page, submissions page with history, waiting count, repeat warning, footer, menus, sitemap.
   Remove `/queue`, `/submissions/approve`, `/submissions/post` and `review.html`.
4. ✅ **Tumblr** (live 2026-12-28: connection fix #164, numbers #165). The connection fix, then the read-only queue check (Clover runs one command on the server; it prints field
   names and counts, no post text), then the dashboard numbers.
5. 🟡 **Clover's live test**, below. 1–7 passed 2026-12-28; 8 is due 2026-12-29.
6. **Retire PythonAnywhere**, below. 2.8 closes after this.

## Clover's live test

On poet.horse, signed in, after step 4:

1. The main menu has no Count Horses. **Admin → Submissions** is there, and items that were waiting before still are.
2. Count a post and press **Queue on Tumblr**. The page is ready for the next one; count and queue a second. Both
   are in Tumblr's queue, with the right tags and the new footer.
3. In a private window, open the counter from the footer link, count something, submit it. There are no posting
   buttons. The number on the Admin menu goes up.
4. Open that submission, change the text, close the tab. It is still in Pending. Then queue it: it moves to Posted.
5. Reject another, find it under Rejected, put it back.
6. Count the post from test 2 again. The repeat warning appears.
7. The queued and runway numbers match what Tumblr shows.
8. Come back the next day: Tumblr is still connected.

## Retiring PythonAnywhere

Do these in order. The old copy keeps working until step 5, so there is a way back.

| # | Step | Who |
|---|---|---|
| 1 | Live test passed, and about a week of normal use only on poet.horse | **Clover** |
| 2 | Check the old copy's submissions are still empty (Clover keeps them empty) | **Clover** |
| 3 | In Tumblr's app settings, check `https://poet.horse/callback` is the callback address | **Clover** |
| 4 | Change the grass picture in `tumblr-theme.html` to poet.horse (Claude); paste it into the blog's theme, after checking the live theme has no newer edits. Update any pinned post, blog description or ask page that links to the old counter | **Clover** pastes; Claude prepares |
| 5 | Swap the old site for a small redirect: `/` and `/count` → the new counter, anything else → the same address on poet.horse. Temporary redirect at first | Claude writes it; **Clover** installs it on PythonAnywhere |
| 6 | Check the blog's grass and a few old links | **Clover** |
| 7 | After a quiet week, make the redirect permanent. Delete the old copy's Tumblr login file and keys | **Clover** |
| 8 | Let the PythonAnywhere account lapse when Clover is ready. The redirect stops with it | **Clover** |

**Don't press "remove app" for the horse counter in Tumblr's settings.** If both copies share one Tumblr app, as
seems likely, that disconnects poet.horse too.

**No hard deadline** (Clover, 2026-12-27): the PythonAnywhere expiry can be extended indefinitely, but only by hand, so
keep extending it until step 8.

`tools/bulk_delete.py` also defaults to the old address. Fix that in step 3 of the build.

## Not in 2.8

- **Set times ("Post at…").** After the move. Tumblr documents `publish_on` only for its newer posting method, and not
  for the one we use, so start with a test on a private post. The send function takes an action, so this adds a button
  rather than a redesign.
- A page per count, bulk actions, reordering Tumblr's queue from here.
- Facebook posting and sign-in.
- The site-wide rate limits (ROADMAP → Bugs). `/submit` allows 10 a minute for everyone together; worth doing if the
  footer link brings a crowd.
