# Phase 2.5.3 — Roam Free

**Model:** Opus · **Effort:** high
**Depends on:** 2.5.2 (idle animations, `horse-idle.js`, the Horse Animations setting), closed 2026-12-18
**Status:** ✅ **CLOSED 2026-12-27 — live (#148, #149) and all six live holds passed** (`sessions/2026-12-27-phase-2.5.3-close.md`). Spec 2026-12-18 (`sessions/2026-12-18-phase-2.5.3-spec.md`). Build step 1 done 2026-12-18; design check passed and app wiring live 2026-12-20 (build notes at the end).
**Umbrella:** `spec/phase-2.5-horse-animation-overview.md`

---

## What this phase is

On a Fancy poem permalink, the horses can leave the poem and wander the page. They
walk with the walk cycle, steer around the page's boxes, and stop now and then to
graze or stand about. Switching back to Poem Formation sends every horse home to its
own spot, and the poem reads again.

This is the second of Clover's two modes (2026-12-18):

> **Roam Free:** horses are freed to wander randomly around the page with basic
> collision avoidance, pausing to graze or hang out randomly. If it is switched back
> to Poem Formation, they find their way back to their original position.

Every poem still loads in Formation (2.5.2). A control shows which mode the page is in
and lets the reader switch. If nobody touches it, the horses are let out a minute after
the reader reaches the end of the poem.

## Decisions from the spec session

| Decision | Provenance |
|---|---|
| **The horses roam the whole page,** not just the poem's area. They steer around the title, tags box, footer and nav. | *Clover decision.* Claude recommended the poem's area. Clover: "More work up front but since we are doing more complicated pathfinding later it's good to put in the ground work now." |
| **Bob on:** only the pinned walk is baked (stance hooves on the ground, the body bobs). There's no bob toggle in 2.5.3. The name rides the bob smoothly (decided 2026-09-14). | *Clover decision,* after Claude pushed back on the toggle (its reason was reading the poem while horses walked in place, and roaming scrambles the poem anyway). Clover: "try with bob on for now since horses are moving anyway, we can revise if it looks bad." |
| **Auto-release:** once the last horse in the poem has been on screen, wait one minute, then let them out. | *Clover decision* ("a 'finished reading' signal"). |
| **The control is there from page load.** It shows the current mode and has a very quiet countdown to release. It sits in the empty space on the right of the public tags box. | *Clover decision:* "a simple non-distracting animation to count down the release, very subtle, nothing flashy." This replaces "a button at the top of the page". |
| **A "Roam after reading" setting on the profile page** turns auto-release on or off for the account. The control on the permalink is for that page load only. | *Clover decision.* Claude recommended page-only for now. Clover: "We can have a setting for it on the user page, the button on the permalink page should be for that page load only." |
| **Clicking a roaming horse** stops it and opens its horse popover. | *Clover decision.* The popover (`_horse_popover.html`) already opens on a chip click, so the chip links aren't in the way. |
| **Walk only.** Going home, horses hurry: they move faster than their legs. The trot is added later, only if hurrying looks wrong. | *Claude proposed, Clover confirmed:* "Let's see how it looks for hurry home and then we can add the trot if it is needed." |
| **Small calls:** the control is added by the script (so no-JS readers never see a dead control); with reduced motion there's no roaming and no control; a poem with no tags still gets the box, holding only the control; paused horses play the 2.5.2 idles; the countdown runs only while the tab is in front. | *Claude proposed,* Clover: "your small calls all sound good" (**ok**). |

---

## Scope

**In:**
- The walk cycle: 16 frames, pinned (with the bob), baked by the harness.
- `static/horse-roam.js`: the roaming controller (wander, steering, pauses, going home,
  the control, auto-release).
- The page's obstacle map: the boxes horses steer around. It is built as its own small
  piece so that later pathfinding (the carrot toy) can reuse it.
- The Formation ↔ Roam Free control in the tags box, with the countdown.
- The **Roam after reading** setting on the profile page.
- Clicking a roaming horse parks it and opens its popover.
- A small API on `horse-idle.js` so it never idles a walking horse.
- **Fancy poem permalinks only**, as in 2.5.2.

**Out:**
- **The trot.** Follow-up only if hurrying home looks wrong at the design check or
  live.
- The bob toggle and the unpinned walk.
- Route-planning. Horses steer; they don't plan. The carrot toy stays deferred.
- Parade mode (ROADMAP backlog).
- Roaming anywhere but `/poem/<code>`.
- Any change to the static pose pool, the idles, the spacing knobs or Plain/Reader.

---

## The walk

**Baking.** The harness's Walk mode already solves a pinned lateral-sequence 4-beat
walk (near hind → near fore → far hind → far fore) at 16 frames. 2.5.3 adds **Bake walk
sprite…**, which writes a new generated file, **`templates/_horse_walk_sprite.html`**:
- 16 frame groups per leg layer (`hz-wk-<frame>-<leg>`, same nested-`rotate()` markup
  as 2.5.1 and 2.5.2);
- the walk head: the Relaxed rung with the harness's head nod, baked per frame
  (`hz-wh-<frame>`);
- a JSON manifest (`<script type="application/json" id="hz-walk-manifest">`) holding,
  per frame, the **bob** (px at chip scale) and the tail (the four drawn tails cycle,
  as in the harness's "swish" option), plus the walk's **ground speed**, the
  start/stop tables (below) and the roam knobs.
- The baker refuses a frame that breaks a joint limit or leaves a stance hoof more than
  1.5u off the ground (2.5.1's tolerance).

**Separate file,** so re-baking the idles never touches the walk and vice versa. Same
include gate as the idle sprite. Estimate 15–25KB raw, a few KB gzipped; record the real
size at build.

**Bob and the name.** Each frame sets `--bob` and `--wbob` on the chip, exactly as the
harness's Walking herd row does (`.hz` and `.hz-word` both read them). The name rides
the bob smoothly.

**Ground speed.** A walking horse travels exactly as far as its stance hooves push, so
its feet don't slide. The baker computes this from stride, duty factor and cycle time,
and the runtime moves the horse that far each frame. At the harness's current settings
that's about **30–40 px/s** at chip size (an estimate; the baker reports the real value).

**Hurry.** Going home, a horse moves `hurry` × its walk speed with the same leg frames,
so its feet slide. `hurry` is a knob picked by eye at the design check. If no value
looks right, that's the trigger for the trot follow-up.

**Starting and stopping.** A horse goes from standing to walking, and back, by a
straight frame swap, in the "charming jank" register 2.5.2 settled on:
- **Start:** the baker records, for each pool stance, the walk frame whose legs are
  closest to it (`startFrom`). The head first walks the 2.5.2 head ladder to Relaxed.
- **Stop:** a horse stops only on a frame listed in `stopTo`, which maps the walk's
  best few frames to the nearest pool stance. So it may walk up to a few more frames
  before it stands.
- Every stop ends in a pool pose, so the horse is a 2.5.1 horse again and the idles can
  take over.

**Facing.** A horse faces the way it walks. It turns by flipping `.rev` (the name never
mirrors; only the `.hz` flips). It turns only after its sideways direction has changed
for a short while, so it doesn't flicker on a near-vertical heading.

**Frame swap and rate.** The same mechanism as the idles: the script sets `href` on the
chip's `<use>` layers, which repaints in WebKit (verified in 2.5.2). It runs at the
walk's frame rate: 16 frames over the cycle, about 12–15fps, picked at the design check.
SMIL and CSS keyframes stay ruled out for the reasons in the 2.5.2 spec.

---

## Roaming (`static/horse-roam.js`)

A small, dependency-free script in the style of `horse-idle.js`, included with it.

### How a horse leaves its spot
Each chip stays where it is in the DOM. Roaming moves it with a CSS `transform:
translate()` away from its home slot. So:
- the page never reflows: the poem's empty slots keep their space;
- going home means walking back to translate (0, 0);
- the DOM order, and so screen readers and copy/export, never changes;
- print resets the transform (in `print.css`), so a roaming page prints in formation.

### Where a horse can go
- **The arena** is the page's grass: the document width, from under the nav to the
  bottom of the page, less an edge margin.
- **Obstacles** are the page's boxes: the nav, the title and attribution block
  (`.poem-view-head`), the tags box, the footer, and the horse popover while it's open.
  Each is a rectangle with some padding.
- **The poem's own area is open ground** while horses roam. Its slots are empty.
- **The obstacle map** reads these rectangles from the page and rebuilds them on resize
  (`ResizeObserver`) and when a box changes size (the admin tag editor opening). It's a
  separate piece of the script with a plain "list of rectangles" interface, so that the
  carrot toy's pathfinder can use it later.

### Steering
Each walking horse's heading comes from a few pushes added together:
- **wander:** a slowly drifting random heading, biased to the horizontal. A side-view
  horse walking straight up the screen looks like it's sliding;
- **edges and boxes:** a push away from anything it's getting close to;
- **other horses:** a gentle push apart, so names pile up less (a knob; zero means
  they walk through each other);
- **going home:** a pull toward its own slot.

When a box is directly between a horse and home, it **slides along the box's edge**
instead of pushing straight into it. Every box is a plain rectangle, so sliding along
it always gets a horse round. This is why no route planner is needed for the trip home.

**Safety net.** A horse that isn't home within a time limit fades out and fades back in
at its slot. This catches cases nobody foresaw. It's not meant to fire normally, and the
local checks count how often it does.

### What a roaming horse does
Each horse cycles: **walk** for a random while → **pause** for a random while → walk
again, with a fresh heading.
- While paused, the horse is a standing horse, so `horse-idle.js` may play an idle on
  it, graze included. That's Clover's "pausing to graze or hang out".
- **At most `maxWalking` horses walk at once.** The rest stay paused until a slot frees
  up. This caps the frame work on long poems.
- **Horses off screen** keep moving in position, but their leg frames don't change until
  they're back in view.

### Going home
On switching to Formation:
- every horse turns for home and walks at `hurry` speed, steering as above;
- on arrival it snaps to its slot, stops on a pool pose and turns to face the way it
  faced when the page loaded;
- once all are home, the page is Formation again and the idles run as in 2.5.2.

### Clicking a horse
- **In Roam Free:** the horse stops at once (on its next `stopTo` frame), and the popover
  opens below it as usual. The open popover is an obstacle, so other horses go around
  it. The horse walks on a few seconds after the popover closes.
- **In Formation:** unchanged from today.

### Tab hidden, reduced motion
- A hidden tab pauses everything, as in 2.5.2. The countdown stops too.
- **Reduced motion switched on mid-visit:** every horse snaps home at once, with no
  walking, and the control goes away.

---

## The control

- **Where:** the empty space on the right of the public tags box (`.poem-view-tags`). A
  poem with no public tags gets the same box, inserted by the script after the poem,
  holding only the control. On a narrow
  screen, where the box has no spare width, it sits on its own row at the top of the
  box. Check this live on a phone.
- **What:** a two-part switch, **Poem Formation | Roam Free**, with the current one
  marked like the View menu's current mode. It shows which mode the page is in, and
  clicking the other part switches.
- **Countdown:** before auto-release, the Roam Free half fills very slowly with a faint
  tint over the minute. There's no number and nothing pulses, and it starts only once the
  last horse has been on screen. Picked by eye at the design check.
- **Added by the script.** No JS or reduced motion: no control. Animations off: no
  control, as there's no script.
- Keyboard: the switch is two real buttons, with `aria-pressed` on the current one.

## Auto-release

- **The trigger:** the last chip of the poem in DOM order. The first time it comes on
  screen, the countdown starts.
- **The wait:** 60 seconds of the tab being in front (a knob). It doesn't reset if the
  reader scrolls back up: they've reached the end.
- **At zero,** the horses are let out.
- **Any click on the control cancels auto-release** for that page view. After that, the
  mode only changes when the reader changes it.
- A poem short enough to fit on screen releases a minute after load. That's the earlier
  "a minute with the whole poem on screen".
- **With Roam after reading off** (below), there's no countdown and no auto-release.
  The control still works.

## The Roam after reading setting

| | |
|---|---|
| Values | **on** (horses are let out after reading) · **off** (poems stay in Formation unless the reader switches) |
| Default | **On.** Signed-out readers always get on. |
| Where | **Profile → Display mode only,** as a sub-option under Horse Animations, shown when Fancy and Horse Animations are both on. Not in the View menu. |
| Account pref | `horse_autoroam` (bool), in `_USER_PREF_WRITES` |
| Cookie | **None.** The profile page is signed-in only, so the account pref is enough. *Claude's call* (rule 13); add a cookie later only if signed-out readers need it. |
| Setting it | a new optional `roam` form input (`on` / `off`) on `/set-view-mode`, beside `anim`, so it stays a plain form post |
| Template global | `horse_autoroam` (bool), from `inject_globals()` |
| Runtime | `base.html` puts `data-autoroam="off"` on the roam script's tag when it's off; `horse-roam.js` then skips the countdown. |

The control on the permalink never changes the setting. It's for that page load only.

---

## How it sits with the rest

- **The Horse Animations setting (2.5.2):** off means no idles, no roaming and no
  control. Roam after reading (above) only decides whether the horses are let out by
  themselves.
- **Reduced motion:** no roaming, no control. Switched on mid-visit: snap home (above).
- **The idles:** `horse-idle.js` gains `suspend(chip)` and `resume(chip)`. A suspended
  chip is never picked for an idle. If it's mid-idle, the idle finishes first, so it's
  in a pool pose. `horse-roam.js` suspends a horse before it walks, and resumes it when
  the horse stops. The two scripts each keep their own frame timer; each runs only while
  it has a horse to move.
- **The famous shimmer:** hidden while a horse walks. `horse-roam.js` sends the same
  `hz-idle-start` / `hz-idle-end` events, so `horse-shimmer.js` doesn't change: it hides
  the band on start and rebuilds the mask on end.
- **No JS and print:** static 2.5.1 poses in formation, as today.

---

## Tune knobs

Picked by eye in the harness and baked into the walk manifest (read live by the
runtime, like the idle knobs):
- walk frame rate (cycle time), stride, lifts (the existing Walk sliders)
- `hurry` (going-home speed multiple)
- walk and pause lengths (random ranges)
- `maxWalking`
- wander drift, horizontal bias
- edge, box and horse-to-horse push, box padding
- turn delay
- release wait (start at 60s)
- the safety-net time limit

---

## Verification

**Local, before the PR:**
- **Harness:** the walk bakes with no refusals; the baker reports the ground speed; the
  Roam mode below plays wander, pauses, avoidance, going home and clicking.
- **Playwright, WebKit and Chromium, a real permalink from the dev server:**
  - horses leave their slots and their frames change; the page height and the poem
    layout don't change;
  - no horse's box overlaps an obstacle by more than a few px, sampled over a minute;
  - never more than `maxWalking` horses walking at once;
  - after Formation, every horse is home and in a pool pose, and how many needed the
    safety net (expect 0);
  - auto-release fires about 60s after the last chip shows, and not before it shows;
    clicking the control first cancels it;
  - clicking a roaming horse stops it and opens the popover;
  - famous chips: the band hides while walking and lines up after;
  - no page errors; no horizontal scrollbar.
- Reduced motion: no control, no roaming. JS off: static poem, no control. Animations
  off and every non-permalink page: no walk sprite or roam script in the HTML.
- Roam after reading off (signed in): no countdown and no release after a minute; the
  control still switches; the profile shows the choice; signed-out readers get on.
- A long poem (50+ horses): frame time stays reasonable in both engines.
- `py_compile` and a JS parse. There's no test suite (`spec/technical.md`).

**Testing holds, Clover on poet.horse after deploy:**
1. **Roam Free on a Fancy permalink in Chrome, Safari on Mac and Safari on iPhone**
   (Reduce Motion off on the iPhone for this). Do the horses wander, steer round the
   boxes, and stop to graze or stand about? Does the walk with the bob look right at
   chip size?
2. **Back to Formation:** do they all come home, and does hurrying look all right, or
   does it need the trot?
3. **Auto-release:** read to the end of a poem and wait. Are they let out about a
   minute later? Is the countdown noticeable but quiet? Does clicking the control first
   stop it from happening?
4. **Click a roaming horse:** does it stop and open its popover, and walk on after you
   close it?
5. **A long poem on the iPhone:** smooth enough? Where does the control sit?
6. **Reduce Motion on, and No Animations:** no control, nothing roams.
7. **A famous horse** walking: no band while it walks, and the band is right when it
   stops.
8. **Roam after reading off** on your profile: do poems now stay in Formation, with the
   control still working? Does it follow you to another device?

## Build order

1. **Harness** (Claude):
   - **Bake walk sprite…** from Walk mode, with the start/stop tables and ground speed;
   - a **Roam** mode: a mock permalink at true chip size (nav, title block, a poem, a
     tags box, a footer) running the real `horse-roam.js` and `horse-idle.js`, with
     knob sliders, the control, a shortened release wait for previewing, and Copy
     settings.
   The scripts are written as the production runtime from the start.
2. **Design check** (Clover, in the harness): the walk with the bob, the speed, hurry
   home (or the trot follow-up), the wander feel, the pauses, steering round the boxes,
   the control and countdown. This is the gate before any app code.
3. **App wiring** (Claude): the walk sprite include and `horse-roam.js` behind the 2.5.2
   gate; the control in the tags box (and the script-made box for poems with no tags); the
   `suspend`/`resume` API in `horse-idle.js`; the Roam after reading setting (pref,
   `roam` input, global, profile sub-option); the print reset; CSS for the control and
   the roaming chips.
4. **Local verification** as above → PR → deploy → Clover's live test.

## Files touched

- `prototypes/horse-posing-harness.html`: walk bake, start/stop tables, ground speed,
  Roam mode.
- `templates/_horse_walk_sprite.html` **(new, generated):** walk frames + manifest.
- `static/horse-roam.js` **(new):** the roaming controller, obstacle map, control and
  auto-release.
- `static/horse-idle.js`: `suspend` / `resume`.
- `templates/base.html`: the walk sprite and roam script includes, behind the same
  gate as the idle ones; `data-autoroam`.
- `templates/profile_edit.html`: the Roam after reading sub-option.
- `app.py`: the `horse_autoroam` pref, the `roam` input on `/set-view-mode`, the
  `horse_autoroam` template global.
- `static/style.css`: the control, the countdown tint, roaming chips (stacking, no
  horizontal overflow).
- `static/print.css`: reset the roam transform.
- **Untouched:** `_horse_sprite.html`, `_horse_idle_sprite.html` (unless re-baked),
  `horse-shimmer.js`, `horse_pose.py`, `poem.html` (the script places the control),
  Plain and Reader,
  every non-permalink page.

## Open questions

1. ~~**Should "Poem Formation" stick across poems?**~~ **Resolved in the spec session:**
   the control is for that page load only, and a profile setting turns auto-release
   off for readers who want the idles without the roaming (Clover).
2. **Hurry or trot,** settled at the design check and the live test (above).
3. **Where the control sits on a phone,** checked live.

## Uncertainty flags

- **Uncertain:** whether 50+ horses swapping frames and moving at once stay smooth on a
  phone, given each chip's drop-shadow re-rasterises when it changes · the local long-poem
  check in both engines, then Clover's iPhone test. `maxWalking` and keeping off-screen
  legs still are the levers.
- **Uncertain:** whether sliding along boxes gets every horse home in practice · the
  local overlap and safety-net counts.
- **Uncertain:** whether 30–40 px/s reads as charmingly slow or as dull on a wide
  screen · the design check. The walk's speed follows from the stride, so speeding it
  up means a longer stride or a faster cycle, picked by eye.
- **Uncertain:** the start/stop frame swaps may look like jumps · the design check.
  Fallback: bake short start/stop sequences, as the idles' weight shifts do.

---

## Build notes — step 1 (2026-12-18)

Log: `sessions/2026-12-18-phase-2.5.3-build-step-1.md`. Within the spec; recorded here so
step 3 builds on the same facts.

- **Bake:** "Bake walk sprite…" in the harness, or headless with `#bake-walk=<art>.svg`. It
  bakes the Walk tab's walk (`ui.walk`), always pinned and always with the Relaxed head and
  nod. The roam knob defaults are the harness's `ROAM` table; Roam mode's Copy settings gives
  back both. The first bake is **25,157 bytes raw, 2,678 gzipped**.
- **Ids:** `hz-wk-<frame>-<leg>` (leg = `ff` / `hf` / `hn` / `fn`, the same layers and markup
  as `hz-st-*`) and `hz-wh-<frame>` (the walk head). Frames 0–15.
- **Manifest keys:**
  - `walk` holds `frames`, `cycle`, `fps`, `step` (px a frame at chip size), `speed` (px/s),
    and the Walk sliders, for the record;
  - `knobs` is read live by the runtime;
  - `frames` holds `{bob, tail}` per frame (bob in px);
  - `startFrom` maps stance → frame;
  - `stopTo` maps frame → stance;
  - `nearest` gives every frame's nearest stance, for snaps;
  - `ladderTo` is `"relaxed"`, and `tails.rest` is `"hang"`.
- **Ground speed: 38.1 px/s** (2.62px a frame at 14.5fps), from stride / (duty × frames).
  The hooves don't slide: measured on walking horses, a median of 2.621px a frame.
- **Stops:** frames 2, 5, 10 and 13. Each swap moves the hooves about 8px apiece. That's this
  spec's start/stop uncertainty, for the design check.
- **`LIMITS.fore` fetlock is now [−100, 32]** (was 30). The pinned walk's mid-stance wants
  31.1°; Walk mode had been clamping it.
- **Runtime API:** `window.hzRoam`, with `init(opts)`, `stop`, `release`, `formation`,
  `ObstacleMap`, `obstacles()`, `mode`, `knobs`, `manifest`, `state`, `horses` and `perf`.
  - `init` options: `arena` (element or selector; default the whole page), `obstacles`
    (selector), `chips` (default `.poem-view-body .poem-horse`), `autoroam` (default: the
    script tag's `data-autoroam`), `force`, `knobs`.
  - It starts by itself on `body.view-fancy` unless `window.HZ_ROAM_MANUAL` is set.
  - The default obstacles: `.site-nav-bar, .poem-view-head, .poem-view-tags,
    .poem-view-footer, .site-footer-bar, #horse-popover`.
- **`ObstacleMap`:** `rects()` returns `{x1, y1, x2, y2, el}` in document px, `arena()` returns
  the walkable area, and `onChange(fn)`, `refresh()` and `destroy()` manage updates. A
  ResizeObserver and a MutationObserver on the boxes, plus window resize, rebuild it, so the
  popover counts only while it's open. Nothing in it knows about horses.
- **`horse-idle.js`:** `suspend(chip, cb)` (cb runs once any idle in progress has finished)
  and `resume(chip)` (re-reads `data-pose`).
- **Going home isn't capped by `maxWalking`.** Every horse turns for home, as specced.
- **Step 3 CSS:**
  - the harness block marked "copy these to static/style.css at step 3": roaming chips'
    z-index, and the control and its countdown fill, which floats top-right in the tags box
    and gets its own row at ≤520px;
  - production's `.hz` transform must add `var(--bob, 0px)` (both facings);
  - `.hz-word`'s `TUNE HERE` transform must add `var(--wbob, 0px)`;
  - print resets the chip `transform`.
- **Narrow screens:** where the boxes span the page (a phone), horses can't pass them and roam
  only in the poem's area. Nobody gets stuck (checked at 375px).
- **Frame cost, 60 horses:** about 1.9ms per walk frame in Chromium (mostly the style recalc
  from the `href` / `--bob` writes) and about 0.15ms in WebKit. All 60 going home: about
  3.9ms in Chromium. No frame gap over 50ms in either engine.

## Build notes — design check, round 1 (2026-12-19)

Clover checked Roam mode. Bob, speed, start/stop, wander, steering and the control are fine as
they are (the wander and the control with "still need to test more"). Changes:

| Change | Provenance |
|---|---|
| **Horses keep clear of each other:** `horsePush` 0.5 → 3 (the slider's old maximum; it now goes to 6). | *Clover decision* |
| **Going home at walking speed:** `hurry` 2 → 1. Hooves don't slide, so **the trot isn't needed** (open question 2). | *Clover decision* |
| **Depth:** a horse lower on the page is drawn in front. `z-index` = the horse's own y. | *Clover proposed, Claude approved* |
| **Tilt:** a walking horse leans to match the slope it's walking, name included, up to `tiltMax` (15°). It levels out before it turns, stops or gets home. | *Clover proposed, to judge by eye;* the 15° cap is Claude's call |

- **Depth numbers stay local.** The script puts `.hz-field` on `.poem-view-body`, which makes it a
  stacking context at `z-index: 3`, so a y of 2,000 never covers the nav menu or the popover.
  It replaces the `.poem-horse.hz-roaming { z-index: 3 }` rule. Copy it to `style.css` at step 3.
- **Print (step 3):** reset the inline `z-index` as well as the transform.
- **Going home, horses only nudge each other** (`GO_PUSH` 0.5, whatever `horsePush` is). At 3 the
  push beats the pull home (1.5) and a crowd jams.
- **Bug fixed:** a long line's end slots can sit past the edge margin (14px in the 60-horse mock).
  At `hurry` 2 the last steps jumped the gap; at 1 those horses never got home and the safety net
  faded 7–8 of 60. A horse going home may now walk as far as its own slot.
- **The safety net** (`homeLimit`, 25s) is now spare time on top of the walk itself, so a long
  walk isn't mistaken for a stuck horse.
- **Time to get home:** 24 horses, 8–10s. 60 horses soon after release, about 9s. 60 horses
  scattered over an 1,800px page (the worst case), 32–38s, half of them within 12–16s. Fades: 0.
- **Checked in Chromium and WebKit:** no box overlap, tilted boxes included; depth order right in
  every sample; the cap holds; everyone home, level and in a pool pose; parking, the popover and
  Reduce Motion work; no page errors. Frame cost about the same as before.
- **The harness opens with the site's art** (2026-12-19). It used to open with the old template
  unless that browser had loaded the art before, and Roam mode then showed bare barrels that
  didn't move (found by Clover). `prototypes/horse-embed-art.py` builds the art in; run it with
  `--write` after changing the art. Art that can't roam now says so on the page.
- ~~**Still open:** Clover's second look~~ Done 2026-12-20, below.

### Round 2 and app wiring (2026-12-20)

Clover's second look: the tilt is "very goofy but perfect". Three changes came out of it.

- **No more walking backwards** (found by Clover). A horse kept its old facing for up to
  `turnDelay` after its heading flipped. Now it stops, levels out, flips, and only then moves.
  `turnDelay` is the minimum time between turns.
- **Idles about 25% more often** (*Clover decision*): `gapMin` 8 → 6.5, `gapMax` 25 → 20,
  `maxMoving` 3 → 4. Simulated: +22% per horse on a 24-horse poem, +30% on a 60-horse one.
- **A second press is instant** (*Clover decision*). Roam Free again shuffles every horse to a
  random clear spot and they roam from there. Poem Formation again puts every horse straight in
  its slot. The buttons' tooltips say so.

App wiring (step 3), and what real pages turned up:

- **More boxes to steer round:** the first-visit view strip, the two fences, the admin toolbar,
  the report form and flash messages. The harness's mock page has none of these.
- **Horses stuck on the way home** (Claude's bug, found in testing). Below the poem the boxes sit
  too close together to walk between, and a horse down there hovered at a corner until the safety
  net faded it home. `homeTarget()` now counts boxes that close as one, skips corners too near the
  page's edge, and picks the corner with the shortest whole walk home.
- **Roam after reading** is an account setting only (`horse_autoroam`, on by default). Signed-out
  readers always get auto-release.
- **Checked on local pages, Chromium and WebKit:** no box overlap; depth right; the cap holds;
  nothing added to Plain, Reader, No Animations or any other page; Reduce Motion and JS off stay
  static; no sideways scroll at 375px; print clean; auto-release at 60s, cancelled by a press.
- **Time to get home** on those pages: 24 horses, 18–33s from a shuffle; 60 horses, 42–51s. No
  fades in the final runs.
- **Still open:** Clover's check on the live site.
