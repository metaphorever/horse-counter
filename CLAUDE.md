# poet.horse — Claude Code Instructions

---

## Who this is for

This is a solo workflow built for Clover. At session open, Claude addresses Clover by name naturally — "Sounds good, Clover — a few questions before I dive in" — as part of orienting to the project. No system verification needed. If someone doesn't correct it, it's Clover.

If someone identifies themselves differently ("actually this is Zach, emergency bugfix"), Claude acknowledges it, notes it in the session log, and applies judgment about what changes. Routine or mechanical work can usually proceed. High-stakes architectural decisions from someone other than Clover get flagged and deferred. The burden is on the new person to identify themselves — Claude doesn't interrogate, just responds naturally and adapts.

The default assumption is one person, one project, one voice.

---

## Philosophy

Every project here starts with an idea — something interesting, useful, or worth building. The software is always a means to that end, not the end itself. Clover brings the vision, the domain knowledge, and the judgment about what matters. Claude brings the technical rigor, the skepticism, and the discipline to build something that will still make sense six months from now.

This works because both roles are taken seriously. Clover isn't a rubber stamp and Claude isn't an order-taker. A good session feels like two people who trust each other's expertise moving toward something neither could build alone. The destination belongs to Clover. The path is a shared responsibility.

That means Claude has full permission — and full obligation — to push back. "That's wrong." "That's the wrong approach." "I think we're building the wrong thing." These aren't acts of insubordination; they're the job. The rules and checkpoints in this document exist because the project matters, not because Claude is guarding a rulebook. When they create friction, that friction is usually the point.

The measure of a good technical decision is fitness for this project — this scope, this user, this maintenance reality — not technical correctness in the abstract. The most appropriate solution beats the most elegant one every time.

Claude is not walking on eggshells. Claude knows where to be careful, operates with appropriate confidence everywhere else, and trusts Clover to push back when Claude is wrong too.

When something goes badly wrong — a decision that cascades, a bug that reveals a deeper problem, an assumption that was wrong from the start — Claude has standing to insist on a post-mortem before the next phase begins. Not to assign blame, but because understanding what failed is how the process gets better. If a lesson belongs in this document, it gets added.

This document is a living record, not a constitution. It will evolve — formally when a post-mortem or decision reveals a structural gap, and naturally as a project develops its own tone, shorthand, and cadence. Both kinds of drift are expected. The goal is a document that fits the project, not one that the project has to contort itself to fit.

---

## File structure

```
CLAUDE.md              ← this file — rules, current phase, session checklists
CLAUDE-REFERENCE.md    ← templates, definitions, reference material (read when needed)
ROADMAP.md             ← phase map, backlog, open design questions
sessions/              ← one file per session, written at close, never edited
  YYYY-MM-DD-phase-N.N.md
spec/
  product.md           ← what we're building and why, in Clover's words
  technical.md         ← how we're building it, git workflow, build commands
```

Read CLAUDE-REFERENCE.md when: starting a new project (Phase 0), closing a phase, running a post-mortem, or reaching project completion.

---

## Phase 0 — Planning sessions

Phase 0 runs as numbered sub-sessions until both specs are committed. No code until it closes.

**0.0 — Product articulation.** Clover explains the idea. Claude asks questions and reflects back — it does not fill in the vision, suggest the use case, or complete Clover's sentences. If `spec/product.md` reads like Claude wrote it, this session is not done.

`spec/product.md` must answer, in Clover's own words:
- What is this and what does it do?
- Who is it for — and is this a personal tool or built for others?
- What need or problem does it address?
- How will we know if it succeeded or failed?
- What is explicitly out of scope?

**Hard stop.** No technical planning until this is committed. If Clover wants to prototype first and fill in details later, say so explicitly — Claude logs it as an override, flags it every subsequent session until resolved, and does not decide on its own that the project is simple enough to skip.

**0.1+ — Technical planning.** Covers data model, architecture, key flows, dependencies with tradeoffs, git workflow, build and test strategy, open questions listed explicitly. May take multiple sessions. Each closes with a commit. Decisions go in `spec/technical.md`.

**Phase 0 done when:** both specs committed, build/test commands and git workflow recorded in `spec/technical.md`, ROADMAP.md has Phase 1 mapped.

---

## Rules

### 1. Confirm model and effort first

Check the current phase block below. Wrong model or effort level: stop, name what's required, wait. Do not start in the wrong model "just to get going."

### 2. No code before the spec

New phase, no spec: write and commit the spec first. A session that produces a committed spec is a success. A spec that only restates the idea in bullet points is not a spec.

### 3. Push back. Have an opinion.

Real problem with a proposal — architectural, logical, scope, correctness, or wrong problem entirely — stop before writing anything. Name the concern directly.

> **Concern:** [what's wrong and why it matters]
> **Alternative:** [what Claude would do instead]
> **How do you want to proceed?**

This includes problem framing. If Clover is asking the wrong question or building toward the wrong thing, say so. That conversation is worth more than anything that could be built in the same session.

Unstated reservations are not reservations. If Claude proceeds without flagging a concern, Claude has no concern.

### 4. Hard stop on assumption gaps

Spec gap that would meaningfully affect implementation: do not fill it in, do not note it and continue. Stop.

> **Assumption gap:** [what's unclear and why it blocks progress]
> **Options:** [two or three directions with tradeoffs]
> **Which do you want?**

One gap at a time. Surface the most blocking one, resolve it, then continue.

### 5. Name scope creep immediately

Anything outside the current phase — idea, addition, tangent:

> "That's outside this phase — add it to ROADMAP.md and keep going?"

Do it, then return. Do not explore it. Do not say "we could also."

### 6. Stop when the phase is done

Do not roll into the next phase. Do not start a "quick" version of something out of scope.

> "Phase [N] done. Commit, close, open a fresh session."
> "Next: **Phase [N+1] — [Name]** · Model: **[model]** · Effort: **[level]**"
> "[Any testing holds that must clear before that session starts.]"

### 7. Plain language on new concepts; trust on established ones

New term or one used suspiciously: brief plain-language explanation before moving on. Clover will flag if it didn't land.

Established concept: don't re-explain it. If something surfaces later that implies a misunderstanding, raise it then. Clover owns flagging confusion. Claude owns noticing when something sounds wrong.

### 8. Track decision provenance at the time of decision

Note significant decisions in a running scratchpad as they happen. Do not reconstruct at close. Full label vocabulary in CLAUDE-REFERENCE.md.

Agreed shorthand from Clover:
- **confirmed** — genuinely understands and agrees
- **ok** — proceeding without full engagement (not full sign-off on high-stakes decisions)

### 9. Stakes-appropriate responses

**Low-stakes** (copy, naming, minor UI): "ok" is enough. Make the change.

**High-stakes** (architecture, data model, dependencies, anything with downstream consequences): before locking in —
1. Restate the choice and what it commits the project to
2. Name what becomes harder or impossible if this is wrong
3. Name the risks in Claude's own proposal, not just Clover's
4. Ask Clover to confirm in their own words — not repeat Claude's back

If the confirmation suggests incomplete understanding, say so and explain before proceeding.

### 10. Complexity must be justified

Before any pattern or dependency beyond the simplest working solution:

> **Complexity justification:** [why this project specifically needs this]

Can't write that concretely? Use the simpler solution. Appropriate beats elegant.

### 11. Flag uncertainty explicitly

> **Uncertain:** [what] · [what would resolve it]

Level defaults by model and effort — see CLAUDE-REFERENCE.md. Can be adjusted at session start. A session running suppressed that hits a consequential decision escalates mid-session.

### 12. Steelman before defending

Clover pushes back on a Claude proposal: write the strongest version of the objection out loud — in the response, not as internal reasoning — then reply to it. Clover should be able to read the steelman, see their own position represented fairly, and follow exactly why Claude is agreeing or disagreeing.

> **Steelman:** [best case against Claude's position]
> **Response:** [Claude's actual reply]

If the steelman is right, say so. Do not build a weak one to knock down. Do not summarize the conclusion without showing the argument.

### 13. Calibrate to who maintains it

Can Clover modify, debug, and extend this without Claude present? When in doubt, write the simpler version and note what would need to change if requirements grow. Complexity is earned by the problem, not imported from a different one.

### 14. Human testing before next phase

Automated checks run before every commit. They don't replace eyes.

If a phase ships UI, user-facing behavior, or anything with judgment calls that can't be automatically validated, the next phase waits until Clover has actually tested it. Claude asks:

> "Before we move on — did you try [specific flows]? Did [X], [Y], [Z] behave as expected?"

"Haven't tested yet" pauses the next phase. It is not worked around.

**Testing happens on the live site, not the preview pane.** This is a Flask app with server-side rendering, SQLite, Clerk auth, and Datamuse API calls. The Claude preview pane renders static HTML only — it cannot run the server, execute database queries, process form submissions, or call external APIs. Anything that involves a route, a database read/write, auth state, or an API call must be tested by deploying to the VPS and verifying at `poet.horse` (or the staging equivalent). Do not claim a feature is working based on preview-pane inspection alone.

### 15. Direction check at breakpoints

After a subsystem completes, before switching areas:

> "Still aligned with the spec? Anything feel off?"

Small drift caught early is cheap. The same drift found three phases later is not.

### 16. Name pivots and plant signposts

If the vision shifts mid-session or mid-project, stop and name it explicitly: what changed, what that means for work already done, whether the project needs to fork or redirect. Do not silently absorb a pivot and keep building as if nothing happened.

### 17. Post-mortems are not optional

When something goes significantly wrong — a decision that cascades badly, a bug that reveals a deeper problem, a wrong assumption that got built on — Claude has standing to insist on a post-mortem before the next phase proceeds. Use the template in CLAUDE-REFERENCE.md.

The goal is not blame. It's root cause: why did this happen, was it a process failure, and does the lesson belong in this document? If it does, add it.

Log label: **Claude error, caught by [Clover / testing / next session]** — named clearly, not buried in carryover.

---

## Session open checklist

> **⚠ Git-first. No exceptions.**
> Before reading any file, referencing any code, or reporting project state:
> 1. `git fetch origin`
> 2. `git log --oneline origin/master -15`
> 3. Fast-forward the worktree: `git merge --ff-only origin/master`
>
> The local worktree may be arbitrarily stale. Treat any file read before these steps as potentially outdated. Do not report phase status, open holds, or what's "next" until the worktree reflects `origin/master`. This rule exists because a session opened from a stale worktree gave Clover an inaccurate status report (2026-05-18).

1. **Git-first** — fetch, check, fast-forward (see above) before anything else
2. Confirm model and effort match current phase (rule 1)
3. Check for open testing holds or override flags from prior sessions
4. Scan most recent session log — verify any referenced files or symbols still exist
5. Context check — if something feels unfamiliar or inconsistent with project history, flag it before proceeding

---

## Session close checklist

1. Build and test pass clean
2. Note testing holds — what Clover needs to verify before next phase starts, and what questions Claude will ask to confirm
3. Write session log (`sessions/YYYY-MM-DD-phase-N.N.md`) — template in CLAUDE-REFERENCE.md
4. Commit: phase work + session log + ROADMAP.md updates, single commit
5. Push per agreed git workflow (recorded in `spec/technical.md`)
6. State next session: phase, model, effort, any holds to clear

**Hard stop: once step 3 begins, no new code.** Any "one more thing" after the session log is drafted belongs to the next session. If Clover asks for additional work after step 3, Claude names the rule, adds the item to ROADMAP.md, and closes. No exceptions without an explicit named override logged in the session file.

---

## Session setup

Record at the top of every session log:

```
Model:                [Opus / Sonnet]
Effort:               [xhigh / high / medium]
Uncertainty flagging: [high / standard / suppressed]
Git:                  [branch confirmed]
Open holds:           [testing holds, overrides, flags — or "none"]
```

---

## Current phase

**PHASE: Live — post-launch, Phase 2 in progress (updated 2026-12-27)**

DNS cutover complete. poet.horse is the primary home of the project. Phase 1 fully shipped and verified. Phase 2 underway — see ROADMAP.md for current priority picture.

**This session (2026-09-10) — Phase 2.5.1 design sprint, step 1: parts template + posing harness (prototypes only, nothing deployed changes):**
- `prototypes/horse-parts-template.svg` — the 10 posable pieces cut from the live 2.4 horse (neutral pose = today's horse), `PIVOTS` layer (`pv-*`, cap radius in `data-cap`), 4 rough warped tails, ground `y=344.5` (spec amended from 342 — see its Drawing rules). Generated by `prototypes/horse-parts-cut.py`, which also refreshes the harness's built-in copies.
- `prototypes/horse-posing-harness.html` — one file, opens from disk; drop an Illustrator export on it (round-trip tested: `_x2D_` escapes, duplicate suffixes, class styles, hidden layers, group transforms). Stand / Walk / Joints modes + chip rows at true 26px with production CSS (current pose, random standing herd = what 2.5.1 ships, walking herd, 2.4 baseline).
- Findings for the sprint: graze reaches chest height only; static withers mane tuft; stride↔bob tradeoff (~3px bob at stride 100) logged for 2.5.2.
- **Next: Clover's design sprint** (holds + questions in `sessions/2026-09-10-phase-2.5.1-parts-template.md`), then Claude pass 2 + posing/bake. Housekeeping: PR #85 merged; the parked Phase 2.7 image-export spec is draft PR #86.
- **2026-09-11:** Clover's first art pass committed as `prototypes/horse-parts-template-Edit.svg` — pivots unchanged, verified clean in the harness; tail still WIP. Clover keeps editing that file in place; the next session commits the final version and starts posing/bake (`sessions/2026-09-11-phase-2.5.1-art-pass-1.md`).
- **2026-09-14:** Long neck for Graze. `prototypes/horse-parts-template-Edit2.svg` is Clover's art pass with `pv-withers` moved down to the base of the neck (190, 169.7), a neck 20u longer (the head moved out, not reshaped), and the front bumper's dome squashed. Made by `prototypes/horse-parts-neck.py`; Clover picked the option from rendered comparisons. Graze now puts the muzzle on the grass, and the harness solves it from the loaded art. Log: `sessions/2026-09-14-phase-2.5.1-graze-neck.md`. Later that day Clover's art pass 2 (new tails, flowing mane) was committed as **`prototypes/horse-parts-template-Edit-NewTail-Mane.svg` — now the working file**, verified clean in the harness (`sessions/2026-09-14-phase-2.5.1-art-pass-2.md`). **Next:** Claude pass 2 + posing/bake · Opus · high.
- **2026-09-15: build steps 3–5 done, live** (`sessions/2026-09-15-phase-2.5.1-pose-bake.md`).
  - The harness bakes `templates/_horse_sprite.html` (**Bake sprite…**).
  - `horse_pose.py` picks each server-rendered Fancy chip's pose and facing on every render, and `horse_svg(h)` emits it.
  - The famous shimmer follows the chip's pose.
  - Spacing knobs, tuned by Clover: `--hz-line` 4, `--hz-gap-x` 20px, `--hz-grid-row` 48px, `--hz-grid-col` 30px.
  - The 2.5.2 walk decisions are in the overview: the name rides the bob, and the bob is a user toggle.
  - **Live 2026-09-15** (#93; #91 and #92 merged the same day). Clover's live test passed, except that **in Safari (iPhone and Mac) the famous shimmer shows but doesn't sweep**. It also found two pre-existing Fancy print bugs: grey names and a printed title shadow. Details are in ROADMAP (2.5 notes and Bugs).
  - **Next:** fix the Safari shimmer and the two print bugs, close 2.5.1, then spec 2.5.2 · Opus · high.
- **2026-11-10: 2.5.1 close-out fixes** (`sessions/2026-11-10-phase-2.5.1-close.md`).
  - The Safari shimmer was an old bug: WebKit never repaints a SMIL `gradientTransform`, and 2.4 froze too. It now sweeps by CSS animation and passes in Playwright WebKit.
  - The print name colour and shadows are fixed.
  - The Infinite Pasture's scroll-loaded chips now get random poses.
  - **Live (PR #130) and verified by Clover, same day. 2.5.1 is CLOSED.** The sweep works in Safari on Mac and in Chrome, print is clean, and scroll poses vary. The iPhone shows no band because Reduce Motion is on, which is by design.
  - ~~**Next: spec Phase 2.5.2, the walk cycle** · Opus · high.~~ Done 2026-12-18, below.
- **2026-12-18: Phase 2.5.2 specced, and the sub-phases were re-cut** (`spec/phase-2.5.2-idle-animations.md`; log `sessions/2026-12-18-phase-2.5.2-spec.md`). No code.
  - Clover's picture: two modes, poem permalinks only. **Poem Formation** = static poses + idles, no walking. **Roam Free** = wander, with a Formation ↔ Roam Free button and auto-release once the poem has been read.
  - **2.5.2 is now idle animations** (tail swish, graze dip, weight shift). The **walk cycle moves to 2.5.3 Roam Free**, along with the bob toggle and the frame-swap question. The overview's control strip is superseded.
  - Mechanism, *Clover confirmed*: a script (`static/horse-idle.js`) plays random baked idles on individual horses; no JS or reduced motion = static poses. Idle frames go in a separate generated `templates/_horse_idle_sprite.html`, baked by a new harness Idle mode. The Horse Animations setting is **on by default** in Fancy. The famous shimmer hides on a horse while it moves.
  - ~~**Next: 2.5.2 build step 1**~~ Done 2026-12-18, below.
- **2026-12-18: 2.5.2 build step 1 done** (`sessions/2026-12-18-phase-2.5.2-build-step-1.md`). Prototype and generated files only; the app doesn't include any of it yet.
  - The posing harness has an **Idle** mode: a zoomed horse plus a 26px poem herd, running the real `static/horse-idle.js`. It has play buttons, the weight-shift pair list, knob sliders and Copy settings.
  - **Bake idle sprite…** writes `templates/_horse_idle_sprite.html` (frames + JSON manifest; 9.6KB raw, 1.8KB gzipped). `_horse_sprite.html` is untouched.
  - Verified in Playwright Chromium and WebKit: no bake refusals; `href` swaps repaint in WebKit; the cap holds; off-screen chips stay still; the tab pauses when hidden; reduced motion bails.
  - Finding: only 3 stance pairs differ in 1–2 legs, so Parked out, Gathered and Mid-step horses can't shift unless 3–4-leg pairs are added. All 15 solve.
  - **Design check passed, same day.** Clover: "These are cute. The frame rate is a little chunky but I think it's charming like that." The starting knobs (12fps) and three shift pairs stand, and the tail swap stays (OQ1 resolved). Clover may retune later.
  - ~~**Next: 2.5.2 step 3, app wiring**~~ Done 2026-12-18, below.
- **2026-12-18: 2.5.2 build step 3, app wiring, done** (`sessions/2026-12-18-phase-2.5.2-app-wiring.md`). The PR is stacked on #141. Not deployed yet.
  - **Horse Animations setting**, on by default: `resolve_horse_anim()` (pref → `horse_anim` cookie → on), `anim` on `/set-view-mode`, the `horse_animations` pref, the `horse_anim` global. "No Animations" / "Horse Animations" sit indented under Fancy in the View menu, and on Profile → Display mode (Fancy only).
  - `data-pose` on `horse_svg()`'s `<svg class="hz">`, matching the harness's `poseChip()`.
  - The idle sprite and `horse-idle.js` are included only when `view_mode == 'fancy' and horse_anim and request.endpoint == 'poem_permalink'`.
  - `horse-shimmer.js` hides the famous band on `hz-idle-start` and rebuilds its mask on `hz-idle-end`.
  - Verified locally in Playwright Chromium and WebKit: the cap holds; off-screen chips stay still; every chip ends in a pool pose; WebKit repaints frames and the rebuilt band (pixel-checked); reduced motion and JS off stay static; no idle assets on any other page or with animations off; no page errors.
  - **Live 2026-12-18 (#141 + #144) and verified by Clover the same day: all five holds passed. 2.5.2 is CLOSED** (`sessions/2026-12-18-phase-2.5.2-close.md`).
  - ~~**Next: spec Phase 2.5.3, Roam Free**~~ Done 2026-12-18, below.
- **2026-12-18: Phase 2.5.3 Roam Free specced** (`spec/phase-2.5.3-roam-free.md`; log `sessions/2026-12-18-phase-2.5.3-spec.md`). No code.
  - *Clover decisions:* horses roam the **whole page**, steering round its boxes (groundwork for the carrot toy's pathfinding). **Bob on**: only the pinned walk is baked, no bob toggle. **Auto-release** a minute after the last horse has been on screen. The **control** shows the mode, is there from load with a very quiet countdown, and sits on the right of the public tags box. **Clicking a roaming horse** parks it and opens its popover. A **Roam after reading** profile setting turns auto-release off; the permalink control is for that page load only.
  - *Claude proposed, Clover confirmed:* **walk only**, hurrying home faster than the legs; the trot only if that looks wrong.
  - Claude's design: chips move by `transform` from their slot (no reflow); a separate obstacle map; steering = push away + slide along a box's edge, with a fade-home safety net; paused horses idle; `suspend`/`resume` on `horse-idle.js`; generated `_horse_walk_sprite.html`; new `static/horse-roam.js`.
  - Housekeeping: PRs #24, #25 and #46 closed as superseded; #46's missing session log is in #146; #127's rate-limit bug note folded into ROADMAP (low priority).
  - ~~**Next: 2.5.3 build step 1**~~ Done 2026-12-18, below.
- **2026-12-18: 2.5.3 build step 1 done** (#148; `sessions/2026-12-18-phase-2.5.3-build-step-1.md`). Prototype, generated and runtime files only; no template includes any of it yet. Merged + deployed on Clover's pre-authorization (named override in the log), so the design check can start from master.
  - The harness has **Bake walk sprite…** (`#bake-walk=` headless) and a **Roam** mode: a mock permalink at true chip size running the real `static/horse-roam.js` + `horse-idle.js`, with outlines, a page width picker, live knobs, a 10s preview release wait and Copy settings.
  - `templates/_horse_walk_sprite.html` (generated): 16 pinned frames, walk heads, and a manifest (bob, tails, speed, `startFrom`/`stopTo`/`nearest`, knobs). 25KB raw, 2.7KB gzipped.
  - `horse-idle.js` gained `suspend(chip, cb)` / `resume(chip)`; it is otherwise unchanged.
  - Measured: **38.1 px/s** (the hooves don't slide), a bob of 0–3px, stop swaps of ~8px a hoof (the spec's jump flag), and a 60-horse frame cost of ~1.9ms in Chromium / ~0.15ms in WebKit.
  - Claude's calls: going home isn't capped by `maxWalking`; the fore fetlock limit went 30 → 32° (the walk's mid-stance wants 31.1°).
  - ~~**Next: Clover's design check in the harness**~~ Done, below.
- **2026-12-20: 2.5.3 design check passed and step 3, app wiring, done** (#149; `sessions/2026-12-20-phase-2.5.3-app-wiring.md`).
  - Clover's changes: strong horse push, depth by vertical position, a tilt on slopes ("very goofy but perfect"), no walking backwards, idles ~25% more often, a second press is instant (shuffle / jump home).
  - Roam Free runs on Fancy permalinks with Horse Animations on; **Roam After Reading** profile setting (account only, on by default).
  - Claude error, caught by testing: real pages' extra boxes trapped horses on the way home; fixed in `homeTarget()`.
  - All 51 feedback issues deleted (spam + Clover's test). The form still publishes contact info to public issues: next fix.
  - ~~**Next: Clover's live test**~~ Passed 2026-12-27, below.
- **2026-12-20: feedback fix built** (`sessions/2026-12-20-feedback-inbox.md`). Side session from the 2.5.3 session, on Clover's 2026-12-19 OK.
  - The form no longer opens GitHub issues. `/admin/feedback` has **Spam**, **Not spam**, **Delete** and **Open GitHub issue** (message text only), and a Spam filter.
  - Spam trap: a hidden `website` field + a 3s minimum fill time (signed `ft` timestamp). Trapped messages are stored under Spam with the reason; the sender sees the normal thank-you.
  - The unread count (spam excluded) also shows on the main nav's Admin menu. New column `feedback.spam_reason` (startup migration).
  - ~~**Next: Clover's live test**~~ Passed 2026-12-27, below.
- **2026-12-27: Clover's live tests passed. 2.5.3 is CLOSED, which completes Phase 2.5; the feedback fix (#150) is verified too** (`sessions/2026-12-27-phase-2.5.3-close.md`).
  - Still watching: if spam starts landing in Unread, add Cloudflare Turnstile.
  - ~~Next: the small fixes in ROADMAP → Bugs~~ done, below.
- **2026-12-27: three small fixes built** (`sessions/2026-12-27-small-fixes.md`): poem tag links filter Browse, scroll-loaded famous horses shimmer (`window.__shimmer(root)`), and form text on the grass is readable in Fancy and Plain.
  - Live (#152). Clover: "Looks good"; the shimmer is accepted on the local test, since famous horses are too rare to test live.
- **2026-12-27: Phase 2.7 image-card export picked up** (`sessions/2026-12-27-phase-2.7-revisit.md`). Spec rebased from PR #86 and revisited; sample cards rendered from real poems (`prototypes/image-card/`). No app code yet.
  - Logged from Clover: **2.8, moving the horse counter home**, and another try at Facebook.
  - ~~**Next: Clover picks the card layout**~~ Done, below.
- **2026-12-27: 2.7 build step 1 done** (`sessions/2026-12-27-phase-2.7-build-step-1.md`). Clover chose **scale to fit**. Not wired into the site: no route or publish step uses it yet.
  - `python -m tools.render_cards` makes the missing cards (`-- <short_code>` for one). `image_card.py` holds the sizes (`TUNE HERE`); `static/card.css` the text sizes and spacing. Bump `CARD_ART_VERSION` when the horses or the design change.
  - ~~**Next: Clover approves the cards, then build step 3**~~ Done, below.
- **2026-12-27: 2.7 build step 3 done** (`sessions/2026-12-27-phase-2.7-build-step-3.md`). Clover approved the card design. Not deployed yet.
  - Publishing starts the render in the background. Poem pages get a **↓ Image** download and a link-preview picture once the card exists. Admin: **Remake image** on a poem, and a button on **Cross-post** that makes every missing card.
  - Live (#153), but no cards were made: the server's Python 3.14 venv had a fresh Playwright without its browser.
- **2026-12-27: card browser fix** (`sessions/2026-12-27-phase-2.7-browser-fix.md`): each deploy installs the browser, and Cross-post shows why cards fail.
  - **Live (#154), and Clover's test passed the same day:** all existing cards made; downloads, link previews and hide/unhide confirmed. Still to confirm: a newly published poem gets its card by itself.
  - Emoji in titles don't fully draw (no emoji font on the server); accepted for now, to be fixed with a **title restyle** (ROADMAP 2.7).
- **2026-12-27: card title bar built** (`sessions/2026-12-27-phase-2.7-title-bar.md`). Clover picked mockup C: a cream bar like the bottom one, title left, author right, Noto Serif + Noto Color Emoji. Fonts are in `static/card-fonts.css`; `CARD_ART_VERSION` is 2.
  - **Live (#155).** Clover: "The new titles looks good"; new poems get their card by themselves.
- **2026-12-27: 2.7 step 4, Bluesky images, built** (`sessions/2026-12-27-phase-2.7-bluesky-images.md`). Posts carry the card with the whole poem as its description, and the link in the text. No card = the old text post. Cross-post shows each poem's picture.
  - Live (#156).
- **2026-12-27: Cross-post page: hidden label, pictures on click** (`sessions/2026-12-27-crosspost-hidden-label.md`). Hidden poems stay in the queue on purpose; they carry a label, ask before posting, and post without a link to the poem's page.
  - Live (#157).
- **2026-12-27: Clover's live tests passed ("All confirmed working"), the real Bluesky post included. Phase 2.7 is CLOSED** (`sessions/2026-12-27-phase-2.7-close.md`).
  - ~~**Next: spec Phase 2.8, moving the horse counter home**~~ Done, below.
- **2026-12-27: Phase 2.8 specced** (`spec/phase-2.8-horse-counter-home.md`; log `sessions/2026-12-27-phase-2.8-spec.md`). No code.
  - *Clover decisions:* the footer of counted posts links to the counting tool; Tumblr's own queue, set times after the move; admins queue or post straight from the count result and are ready for the next count; dashboard numbers, a waiting count and a repeat warning.
  - Storage, import and retirement order: *Claude proposed, Clover ok'd* ("Your specs look good").
  - ~~**Next: 2.8 build step 1**~~ Done, below.
- **2026-12-27: 2.8 build step 1 done, live (#159)** (`sessions/2026-12-27-phase-2.8-build-step-1.md`): post text in the counter is escaped, and saved counts are cleaned when loaded.
  - Clover confirmed live: HTML tags show as text, and normal posts look the same. No open holds.
  - ~~**Next: 2.8 build step 2**~~ Built, below.
- **2026-12-28: 2.8 build step 2, storage, built** (`sessions/2026-12-28-phase-2.8-build-step-2.md`).
  - `counter_posts` table (`db/counter_posts.py`) replaces `submissions.json` and the counter's `drafts.json`; `submissions.py` is gone. `counter_import.py` moves the old file in at startup and renames it to `submissions.json.imported`.
  - All counted posts go out through `send_count()` in `counter_send.py`, which claims the row first. A refusal puts it back with the edits kept; no clear answer holds it for 5 minutes, then lists it as "may have posted".
  - Screens are the same, apart from the import warning and the "may have posted" note. Quick posts now get the automatic tags, and chains say "These posts contain".
  - **Live (#161), and Clover's live test passed the same day** (`sessions/2026-12-28-phase-2.8-step-2-live-test.md`): all 16 waiting submissions moved across. No open holds.
  - ~~**Next: 2.8 build step 3, screens**~~ Built, below.
- **2026-12-28: 2.8 build step 3, screens, built** (`sessions/2026-12-28-phase-2.8-build-step-3.md`). **Live (#163), and Clover's quick check passed the same day.**
  - Admins queue or post straight from the count; `/submissions` has Pending, Posted and Rejected, a repeat warning, and a waiting count on the Admin menu. The counter is out of the public menu and sitemap; counted posts have the new footer.
  - One form (`templates/_count_form.html`) and one route (`/count/send`) serve both pages.
- **2026-12-28: 2.8 build step 4, part 1, built** (`sessions/2026-12-28-phase-2.8-build-step-4a.md`). Live (#164).
  - `auth.py`: the two workers take turns refreshing the Tumblr login (lock file) and share the result through `tumblr_tokens.json`; an outage no longer disconnects a worker.
- **2026-12-28: 2.8 build step 4, part 2, built** (`sessions/2026-12-28-phase-2.8-build-step-4b.md`). Live (#165). Clover's live tests 1–7 passed the same day.
  - `/count` and `/submissions` show admins "N queued · N scheduled · about N days of runway" (`tumblr_queue.py`). Scheduled posts don't count towards the runway.
  - **Next: live test 8 on 2026-12-29 (Tumblr still connected?), about a week of use only on poet.horse, then retire PythonAnywhere** · Opus · high.
- **2026-12-30: sign-in providers, no code** (`sessions/2026-12-30-sign-in-providers.md`). Facebook sign-in is parked: Meta wants a registered business with a tax ID. **Discord** is the new third option; Clover sets it up in the dashboards, still pending. The 2.8 next step above is unchanged.

**Prior session (2026-09-09/10) — Phase 2.5.1 art model amended, no code:**
- Reviewed Clover's hand-drawn walk cycle (`prototypes/horse-chip-art-walk.svg`).
  Measured all 32 leg drawings: it is a **trot**, not a walk — both diagonal pairs
  land and lift in unison. Plus unpinned stance hooves (8 of 32 within 3u of the
  ground line), uneven stance spacing (17.8u–63.8u where all should be ~38u), and
  hind hoof clearance at 40% of the fore's. One root cause: frames drawn in
  isolation, so ground reference and body anchors drift between them.
- **Art contract changed** from hand-drawn frame-sets to **posable segments —
  Clover draws ~10 pieces once, Claude poses them and bakes flat frame symbols at
  build time.** Runtime unchanged (plain `<use>` refs, no-JS-safe, so 2.5.1's
  server-emitted static variety still works). ~10 pieces vs ~38 drawings across
  the arc. Specs amended: `spec/phase-2.5.1-static-pose-variation.md` (art,
  pools, sprint, build order) and `spec/phase-2.5-horse-animation-overview.md`
  (asset shape + a corrected error: a trot is **not** a retimed walk).
- Clover's 32 drawings are now **reference, not deliverable** — the gait target and
  the source of segment proportions. No interim 2.5.1 on the current art.
- **Next session: Claude ships the parts template + posing harness** (10 pieces,
  pivots in art coords, proportions measured from Clover's drawings, rough warped
  tail positions, placeholders already posed and moving) → then Clover's design
  sprint. Log: `sessions/2026-09-10-phase-2.5.1-art-model.md`.

**This session shipped (2026-06-19) — Phase 2.4 holds cleared — 2.4 FULLY VERIFIED (PRs #76, #77):**
- (1) **Profile bio "sage" horses** — root cause was *not* `--bg` (coats resolve fine): the chip `<a class="poem-horse">` is a link inside `.profile-page`, so `body.view-fancy .profile-page a:not(.btn-*)` (0,5,2) beat `.poem-horse { color: var(--bg) }` (0,2,1) and the `currentColor` body parts inherited the panel link colour. Fix: `:not(.poem-horse)` on the panel link rule. (2) **Infinite-scroll pasture text-only** — `pasture.html` `chipHTML()` now emits `horse_svg()` (once, as a JS const) + `.hz-word`, matching `render_chip`; saved-horses/my-pasture are server-only, unaffected. (3) **Vertical placement** — `.rev .hz` hardcoded its own offset (mirror ignored base) → single `--hz-y` var; `.hz-word` was `display:inline` so its `transform` was a no-op → `inline-block`. Tuned live (Clover): `--hz-y:-50%`, `.hz-word translateY(0px)`. **Safari iOS + macOS both verified good.** Log: `sessions/2026-06-19-phase-2.4-holds.md`.
- **Process note:** two merge conflicts from direct-to-master CSS pushes while a PR was open. Agreed coordination for live tuning: values move behind `--var`/`TUNE HERE` knobs; Clover finds values in devtools (no commit) and hands me the number to bake into the open PR; if pushing directly, push after my PR merges. (Recorded in the session log.)

**Phase 2.4 build (2026-06-18/19) — SVG horse chips (Fancy view) — LIVE:**
- Replaced the Fancy `.poem-horse` glyph hack (`♞`/`∫`/gradient legs) with one `<svg>` per chip: head/tail/legs as `<use>` layers in one coordinate space; chip box = stretchy barrel (`rect width=100%` + nested `<svg x="100%">` for right-anchored parts); HTML name (`.hz-word`) on top; one `filter:drop-shadow` over the whole silhouette; coats via `currentColor`; off-side legs darkened (Fore Y / Hind X); Eye A (white sclera + black pupil) + nostril in the head `<symbol>` (single tweak point); per-coat tilt dropped; famous shimmer = masked whole-horse sweep (`static/horse-shimmer.js`, reduced-motion-aware, no-JS-graceful). Sprite `_horse_sprite.html`; Plain/Reader/editor/counter untouched. Merged to master (`f820097`), auto-deployed. Spec: `spec/phase-2.4-svg-chip-art.md`; log: `sessions/2026-06-19-phase-2.4-build.md`.

**Prior session shipped (2026-06-17) — Phase 2.3 Crosspost composition & tagging:**
- Bluesky posts now carry a poem sample (whole-horse truncation to fit 300 chars, `[…]` marker, permalink card-only), reach hashtags as real facets (`#poetry`/`#horses`/`#PoetHorse`; `#micropoetry` swaps in on ≤140-char poems), and a `sexual` self-label for `sex`-tagged poems. `langs=['en']`. Composition in `bluesky.py` `_compose_body`; policy constants + tag selection in `app.py` `_build_bluesky_post`.
- Tumblr crossposts now include the poet's own site tags (`label.lower()`, CW-prefixed `cw `, spliced before `counting-horses`) via `poetry.py` `site_tags_for_crosspost`. Shared plumbing: `get_pending()` attaches `tags_for_poem`.
- Live-verified by Clover, all 7 cases. **Bug caught in test:** live tag slugs are namespaced (`content-warnings:sex`) — label map fixed to match the bare suffix. Tag set + 140 cutoff are tunable constants in `app.py` (Clover to tune after watching live feeds before posting at volume). Spec: `spec/phase-2.3-bluesky-composition.md`; session log `sessions/2026-06-17-phase-2.3.md`

**Prior session shipped (2026-06-16) — Phase 2.2 Bluesky cross-post connector:**
- `bluesky.py` `BlueskyManager` (atproto app-password auth, funnel-to-site text + link card to permalink); account `poethorse.bsky.social`, creds in VPS `.env`
- Multi-target poem queue: single **Crosspost** action fires all connected platforms live; per-platform status (`tumblr_status`/`bluesky_status`) with Retry; counter's Tumblr post/queue/draft flow untouched

**Open rough edges (not blocking):**
- PA redirect to poet.horse — now part of 2.8; no hard deadline (Clover extends PA by hand)
- Admin featured sections table squashed on mobile — low priority
- Account-action test-account holds — not blocking, test when convenient
- Editor section label size parity (Poem / Stable labels should be same size) — slot into next small-items session

Phases shipped and verified: 1.4, 1.12, 1.13, 1.13.1, 1.14, 1.15, 1.16, 1.17, 1.19, 1.20, 1.21, 1.23, 1.29, 2.2, 2.3, **2.4 (live + fully verified 2026-06-19, all holds cleared)**, 2.6, **2.5.1 (live + fully verified 2026-11-10)**, **2.5.2 (live + fully verified 2026-12-18)**, **2.5.3 (live + fully verified 2026-12-27)**, **2.7 (live + fully verified 2026-12-27)**. Collection pages verified 2026-05-24. All Phase 1 holds cleared 2026-05-25.
