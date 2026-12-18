# Phase 2.5.2 — Idle animations (Poem Formation)

**Model:** Opus · **Effort:** high
**Depends on:** 2.5.1 (posable horse, baked sprite, per-render poses) — closed 2026-11-10
**Status:** ✅ **CLOSED 2026-12-18 — live (#141, #144) and all five live holds passed** (`sessions/2026-12-18-phase-2.5.2-close.md`). Spec 2026-12-18. **Build step 1 done 2026-12-18** (harness Idle mode, idle bake,
`static/horse-idle.js`; see *Build notes* at the end). **Design check passed the same day**
with the starting knobs and shift table. **Step 3 (app wiring) done 2026-12-18**
(`sessions/2026-12-18-phase-2.5.2-app-wiring.md`); deployed and live-tested the same day.
**Umbrella:** `spec/phase-2.5-horse-animation-overview.md` (amended the same day)

---

## What this phase is

On a Fancy poem permalink, the horses stay where the poem puts them, in the random
poses 2.5.1 gives them, and every so often one of them does something: swishes its
tail, dips its head to graze, or shifts its weight onto a different hoof. There's no
walking and no change to the layout. The poem always reads.

This is **Poem Formation**, the first of the two animation modes Clover described
(2026-12-18):

> **Poem Formation:** horses stand like they do now with randomized placements and
> idle animations but no walking, just occasional tail swishes and leg position
> changes and head dips to graze.
>
> **Roam Free:** horses are freed to wander randomly around the page with basic
> collision avoidance, pausing to graze or hang out randomly. If it is switched back
> to Poem Formation, they find their way back to their original position.

Roam Free is 2.5.3. Clover: "We can build just the idles for now."

### The pivot (named 2026-12-18)

Until today 2.5.2 was "the walk cycle", with horses animating in place. Clover's
picture has no in-place walking: only roaming horses walk. So:

- **2.5.2 becomes idle animations.** The walk cycle moves to 2.5.3, where it has
  somewhere to go.
- **Moving with the walk to 2.5.3:** the bob toggle and the name riding the bob
  (both decided 2026-09-14, still stand), the 16-frame walk bake (pinned and
  unpinned), the walk frame-swap and frame-rate questions, walk page-weight gating,
  the Roam Free button, and the auto-release after reading.
- **Superseded:** the overview's control strip (Hold Your Horses / Set Horses Loose /
  Return to Poem Formation, plus Graze / Walk / Trot gait buttons). It becomes one
  Formation ↔ Roam Free button at the top of the page, in 2.5.3. Gaits are parked
  there, not dropped.

## Scope

**In:**
- Three idles: **tail swish**, **graze dip**, **weight shift**.
- The posing harness gets an **Idle** mode: it previews idles at true chip size and
  bakes their in-between frames.
- `static/horse-idle.js`, the scheduler that plays baked idles on random horses.
- The **Horse Animations** setting: on by default in Fancy, saved like view mode,
  shown as a sub-choice under Fancy in the View menu and on the profile page.
- **Poem permalink pages only.**
- Famous shimmer hides on a horse while it's moving, and comes back when it settles.

**Out:**
- Walking, wandering, the Roam Free button, auto-release (2.5.3).
- Animation anywhere but `/poem/<code>`: pastures, grids, profile bios, featured,
  browse and the queue keep 2.5.1's static poses.
- Idles beyond the three above. "Stretch" (Clover's 2026-09-14 list) is logged in
  ROADMAP for later.
- Any change to the poem layout, chip size, spacing knobs or the static pose pool.
- Plain, Reader, the editor and the counter.

---

## The idles

Every idle **starts and ends on a pose from the 2.5.1 standing pool.** So a horse is
always in a valid pose between idles, idles can follow one another in any order, and
a horse that never idles is exactly today's horse.

### Tail swish
- Steps through the four tails Clover drew: hang → swish-fwd → hang → swish-back →
  hang, one to three times, then back to the tail it started on.
- Needs **no new baking.** The four tail symbols are already in the sprite.
- Each position is held for a frame or two (a tune knob).

### Graze dip
- The head lowers to the grass, nibbles a few times, and comes back up. It returns to
  a head picked from the pool's head weights, which may differ from the one it left.
- **Head ladder:** the baker makes one ordered sequence of head frames,
  alert → relaxed → low → graze, with in-betweens interpolated in neck and poll
  angle between each rung. The four rungs are the 2.5.1 heads. Any head change walks
  the ladder from one rung to another, so one ladder covers going down, coming up and
  any head-height change.
- **Nibble:** two or three extra frames at the graze rung with the poll rotated a few
  degrees each way.
- The baker refuses any frame where the muzzle goes below the ground line.

### Weight shift
- The horse lifts one hoof, carries it in a low arc and sets it down, landing in a
  different stance from the pool.
- **Shift table:** the harness lists the stance pairs that get a transition. It starts
  with every pair that differs in one or two legs, and Clover prunes it by eye. When
  two legs differ, they move one after the other, never together.
- **The lifted hoof** follows an arc from its old ground position to its new one, with
  the leg solved by the harness's existing IK. The other three hooves stay on the
  ground, and the body doesn't move.
- Only the moving leg's group gets new frames. The still legs keep using their
  stance's existing groups.
- The baker refuses a frame that breaks a joint limit or puts a resting hoof more than
  1.5u off the ground (2.5.1's bake tolerance).

---

## Baking (harness Idle mode)

`prototypes/horse-posing-harness.html` stays the one place art is previewed and baked
(2.5.1's build amendment).

- **New Idle mode:** a herd row at true 26px with production CSS, with idles playing.
  Buttons trigger each idle on demand, and there are sliders for the tune knobs below.
- **The preview runs the real `static/horse-idle.js`,** loaded from the repo by
  relative path. What Clover approves in the harness is what ships.
- **Bake** writes the idle frames to a second generated file,
  **`templates/_horse_idle_sprite.html`**, beside `_horse_sprite.html`. It holds:
  - the head ladder, nibble and weight-shift frame groups (the same nested-`rotate()`
    `<use>` markup as 2.5.1);
  - a JSON manifest in `<script type="application/json" id="hz-idle-manifest">`: the
    sequences per idle, the ladder rungs, the shift table, and the tune-knob values.
- **The sprite is a separate file** so every page that doesn't animate keeps 2.5.1's
  weight. Estimate: about 16 head frames (~3KB) plus about 12 shifts × 5 frames of one
  leg (~20KB) ≈ 25KB raw, ~7KB gzipped. Record the real size at build.
- `_horse_sprite.html` is untouched unless the art changes.

### Tune knobs
These are picked by eye in the harness and baked into the manifest, not ruled here:
- frame rate (start at 12fps)
- the mean gap between one horse's idles (start at around 8–25s, random)
- how many horses may move at once (start at 3)
- how often each idle comes up relative to the others
- tail hold frames
- head-ladder in-between count
- nibble angle and count
- lift height and frames per hoof move

---

## Runtime (`static/horse-idle.js`)

A small, dependency-free script in the style of `horse-shimmer.js`.

**When it runs:** it's included only when the page is a poem permalink in Fancy with
Horse Animations on. It bails at once if any of these hold:
- `prefers-reduced-motion: reduce`
- the idle sprite or manifest is missing
- there are no chips

**Reading each horse's pose:** `horse_svg(h)` gains `data-pose="<stance> <head> <tail>"`
on its `<svg class="hz">`. The script reads it instead of parsing `href`s.

**Scheduling:**
- An `IntersectionObserver` keeps the set of chips on screen. Only those idle.
- Each on-screen horse gets a random next-idle time drawn from the gap knob.
- When a horse's time comes and fewer than the cap are moving, it picks an idle from
  the weights. A weight shift uses only shifts the table has from its current stance.
  If the cap is full, the horse waits a little and tries again.
- A frame timer runs at the frame rate **only while at least one horse is moving.**
  With nothing moving, the page does no animation work at all.
- Each frame sets `href` on just the chip's `<use>` layers that change (legs
  `-ff/-hf/-hn/-fn`, tail, head). At the end the chip's `data-pose` is updated to the
  new pool pose.
- Hidden tabs throttle timers anyway, and on `visibilitychange` the scheduler pauses.
- If reduced motion switches on mid-visit, no new idles start, and moving horses
  finish where they are.

**Why a script.** Clover confirmed this in their own words: "A script is good with a
random prebaked animation, fallback to static poses for reduced motion or no JS cases."
- Idles are occasional and random per horse, which is what a script does well.
- Animating anything inside the shared sprite `<defs>` would move every horse in
  lockstep.
- A CSS loop on each chip repeats on a fixed cycle and looks mechanical.
- SMIL failed to repaint in WebKit in 2.5.1.
- Because only a few horses move at once, the per-chip drop-shadow re-rasterising that
  threatened a walking herd is a non-issue.

**No JS, reduced motion, print:** the horses stand in their server-rendered 2.5.1
poses, exactly as today. Print already hides `.hz`.

### Famous shimmer
**Clover, 2026-12-18:** the shimmer may hide while a horse is moving and show again
when it's parked.
- The idle script dispatches `hz-idle-start` and `hz-idle-end` events on the chip.
- `horse-shimmer.js` listens: on start it hides that chip's `.hz-shine`; on end it
  rebuilds the mask from the chip's current `<use>` refs (the existing `maskParts`)
  and shows it again.
- The shimmer script never needs to know about idles, and its mask is never stale for
  more than one idle.

---

## The Horse Animations setting

| | |
|---|---|
| Values | **Horse Animations** (on) · **No Animations** (off) |
| Default | **On**, for Fancy. *Clover decision, 2026-12-18.* |
| Cookie | `horse_anim` = `on` / `off`, one year, `SameSite=Lax`, like `view_mode` |
| Account pref | `horse_animations` (bool), in `_USER_PREF_WRITES` |
| Resolution | signed-in pref → cookie → default on (same order as `resolve_view()`) |
| Template global | `horse_anim` (bool), from `inject_globals()` |

- **Setting it:** `/set-view-mode` takes a new optional `anim` form input (`on` /
  `off`), handled beside `mode`, so it stays a plain no-JS form post that mirrors to
  the account.
- **View menu:** when Fancy is the current mode, two indented options sit under Fancy:
  "No Animations" and "Horse Animations", with the current one marked like the modes.
  They're hidden in Plain and Reader, where nothing animates. This is the overview's
  View-menu tree.
- **Profile page:** the same two sub-options under the Display mode section.
- **First-run picker:** unchanged.
- **Reduced motion** overrides the setting without changing it (1.12: reduced motion
  suppresses within a mode, it doesn't switch modes). The menu still shows the saved
  choice.
- **Gating** happens in `base.html` (or `poem.html`): the idle sprite and the script
  are included only when `view_mode == 'fancy' and horse_anim and request.endpoint ==
  'poem_permalink'`. `/random` redirects to the permalink, so it's covered.

---

## Verification

**Local, before the PR:**
- **Harness:** every shift-table edge and the full head ladder bake with no refusals,
  and Idle mode plays all three idles on a herd at 26px.
- **Playwright, WebKit and Chromium, a real permalink from the dev server:**
  - frames change on idling chips (the 2.5.1 WebKit lesson: check that `href` swaps
    repaint, don't assume it);
  - no more than the cap are moving at once;
  - chips off screen never change;
  - after an idle, each chip's refs are a valid pool pose;
  - there are no page errors.
- Reduced-motion emulation: no idles. JS disabled: static poses.
- Famous chips: the band is hidden during an idle and lines up with the new pose after.
- Animations off, and all non-permalink pages: no idle sprite or script in the HTML.
- `py_compile` and a JS parse. There's no test suite (`spec/technical.md`).

**Testing holds, Clover on poet.horse after deploy:**
1. **Fancy poem permalink in Chrome, Safari on Mac and Safari on iPhone.** Turn Reduce
   Motion off on the iPhone for this; it's on there normally. Do horses now and then
   swish, graze and shift weight? Does it read as alive without pulling your eye off
   the words?
2. **No Animations** in the View menu: do the horses stop, and does it stay off on
   another poem and after a reload? Signed in, does it follow you to another device?
3. **Reduce Motion back on:** do the horses stand still while the menu still says
   Horse Animations?
4. **A famous horse:** does its band disappear while it moves and come back on the new
   pose, with no stripe outside the horse?
5. **A pasture, a profile and featured:** horses still static, as before?

## Build order

1. **Harness Idle mode + bake + `horse-idle.js`** (Claude). The script is written as
   the production runtime from the start, and the harness drives it.
2. **Design check** (Clover, in the harness): the idles' look, the shift-table pruning
   and the tune knobs. This is the gate before any app code, the same discipline as
   2.5.1's sprint.
3. **App wiring** (Claude):
   - the setting (resolve, route, pref, View menu, profile);
   - `data-pose` in `horse_svg()`;
   - permalink gating and the includes;
   - the shimmer events.
4. **Local verification** as above → PR → deploy → Clover's live test.

## Files touched

- `prototypes/horse-posing-harness.html`: Idle mode, ladder and shift solving, bake
  of the idle sprite.
- `templates/_horse_idle_sprite.html` **(new, generated)**: idle frames + manifest.
- `static/horse-idle.js` **(new)**: the scheduler.
- `static/horse-shimmer.js`: listens for `hz-idle-start` / `hz-idle-end`.
- `templates/macros.html`: `data-pose` on `horse_svg()`.
- `templates/base.html`: View-menu sub-options; conditional includes.
- `templates/profile_edit.html`: the Display mode sub-options.
- `app.py`: `resolve_horse_anim()`, the `anim` input on `/set-view-mode`, the
  `horse_animations` pref, the `horse_anim` template global.
- `static/style.css`: menu sub-option styling.
- **Untouched:** `_horse_sprite.html` (unless art changes), `horse_pose.py`, Plain and
  Reader, the editor, the counter, `pasture.html`, the spacing knobs.

## Open questions

1. **Tail swish by swapping whole drawings** may look jumpy, since the four tails differ
   a lot. *Resolve in the harness.* Fallback: a small CSS rotation on the chip's own
   tail `<use>` (per chip, so no lockstep), which needs a `transform-origin` check in
   Safari. **Resolved at the design check (2026-12-18): keep the swap.** Clover, after
   watching the idles in the harness: “These are cute. The frame rate is a little chunky but I think it’s charming like that.” The fallback isn't needed.
2. **Shift table size:** how many stance pairs before the extra frames stop adding
   anything. *Clover prunes at the design check.* **Settled for now (2026-12-18):** the
   starting three pairs stand, so Parked out, Gathered and Mid-step horses don't shift.
   Adding 3–4-leg pairs later is a harness tick plus a re-bake.

## Uncertainty flags

- **Uncertain:** whether WebKit repaints `<use href>` swaps reliably at 12fps across
  many chips · Playwright WebKit at build, then Clover's Safari live test.
- **Uncertain:** whether every shift-table pair solves cleanly (hoof clearance, joint
  limits) with the current art · the baker's refusals at build. Pairs that won't solve
  get dropped from the table, not forced.

---

## Build notes — step 1 (2026-12-18)

Log: `sessions/2026-12-18-phase-2.5.2-build-step-1.md`. Within the spec; recorded here
so step 3 builds on the same facts.

- **Bake:** "Bake idle sprite…" in the harness, or headless with `#bake-idle=<art>.svg`.
  The tables are `LADDER`, `SHIFTS` and `IDLE`; the harness's Copy settings gives them
  back after tuning. The first bake is 9.6KB raw, 1.8KB gzipped.
- **Ids:** `hz-hi-<n>` (ladder in-betweens; the rungs reuse `hz-hd-*`), `hz-nb-<n>`
  (nibble), `hz-mv<m>-<k>` (one leg layer, hoof in the air). Shift sequences end on the
  target stance's own `hz-st-<stance>-<leg>` group.
- **Manifest keys:** `knobs` (read live by the runtime), `bake` (the frame knobs, for the
  record), `tails`, `ladder`, `rungs`, `nibble`, and `shifts` (keyed
  `"<from>><to>"`, e.g. `"square>rest-near-hind"`, each a list of `{leg, frames}` steps, one hoof at a time).
- **The pool's weights come from `_horse_sprite.html`** (`data-weight`), as the server
  reads them, and aren't duplicated in the manifest.
- **Runtime API:** `window.hzIdle` (`init`, `stop`, `play`, `setPose`, `knobs`, `state`).
  The harness sets `window.HZ_IDLE_MANUAL` and drives it. On the site it starts by
  itself, and only on `body.view-fancy`.
- **Reduced motion switched on mid-visit:** a horse already moving completes its idle,
  so that it ends in a pool pose; no new idles start.
- **Shift table:** with the current stances only 3 pairs differ in one or two legs, so
  Parked out, Gathered and Mid-step have no shifts. All 12 other pairs solve, one hoof
  at a time, and are offered in the harness unticked. Clover decides at the design
  check (open question 2).
- **WebKit repaint:** verified in Playwright WebKit by pixel comparison. Frames change
  mid-idle, and a settled chip matches a freshly built one.

