/* Phase 2.5.3 — Roam Free (Fancy poem permalinks only).
 *
 * The horses can leave the poem and wander the page: they walk with the baked
 * walk cycle, steer round the page's boxes, and stop now and then to stand
 * about (horse-idle.js plays its idles on a paused horse, graze included).
 * Poem Formation sends every horse home to its own slot. Pressing the button of
 * the mode you're already in skips the walking: a fresh shuffle, or everyone home.
 *
 *   - a chip never leaves its place in the DOM: it moves by CSS transform away
 *     from its home slot, so the page never reflows and DOM order (screen
 *     readers, copy, export) never changes;
 *   - the walk frames and the manifest come from templates/_horse_walk_sprite.html,
 *     which the posing harness bakes (prototypes/horse-posing-harness.html,
 *     "Bake walk sprite…"). This script only changes which sprite group a chip's
 *     <use> layers point at, and moves the chip by the ground speed the baker
 *     worked out, so the hooves don't slide (except going home, which hurries);
 *   - the page's boxes come from a small obstacle map (ObstacleMap below) with a
 *     plain "list of rectangles" interface, so a later pathfinder can reuse it;
 *   - steering: wander (biased horizontal) + pushes away from edges, boxes and
 *     other horses; going home, a pull toward the slot that slides along a box's
 *     edge when one is in the way; a fade-home safety net behind that;
 *   - the Poem Formation | Roam Free control is made here (no JS, no control),
 *     with a quiet countdown: the horses are let out releaseWait seconds after
 *     the poem's last horse has been on screen, unless the reader clicks the
 *     control first or the script tag carries data-autoroam="off";
 *   - reduced motion: no roaming and no control; switched on mid-visit, every
 *     horse snaps home;
 *   - depth: a horse lower on the page is nearer, so it's drawn in front. Each
 *     horse's z-index is its own y, kept inside the poem body's stacking context
 *     (.hz-field) so the numbers never compete with the nav menu or the popover;
 *   - tilt: a walking horse leans to match the slope it's walking, up to tiltMax
 *     degrees, and levels out before it turns round, stops or gets home;
 *   - each walk sends hz-idle-start / hz-idle-end on the chip, like an idle, so
 *     horse-shimmer.js hides the famous band while a horse walks.
 *
 * The harness drives this same file (window.HZ_ROAM_MANUAL = true, then
 * hzRoam.init({ arena: … })), so what is approved there is what ships.
 */
(function () {
  'use strict';

  var SCRIPT = document.currentScript;
  var LAYERS = { ff: /-ff$/, hf: /-hf$/, hn: /-hn$/, fn: /-fn$/, tl: /^#hz-tl-/, hd: /^#hz-hd-/ };
  var LEGS = ['ff', 'hf', 'hn', 'fn'];
  // The page's boxes. The popover only counts while it's open (a hidden one measures 0×0).
  var OBSTACLES = '.site-nav-bar, .mode-firstrun, .fence, .admin-poem-toolbar, .report-form-wrap, .flash, .poem-view-head, .poem-view-tags, .poem-view-footer, .site-footer-bar, #horse-popover';
  var TURN = 12;      // px: this near a box's corner counts as round it (tighter, and horses hover at the corner)
  var GO_PUSH = 0.5;  // the most horses push each other apart on the way home (the pull home is 1.5)
  // Used only when the manifest leaves a knob out. Distances are px at chip size.
  var DEFAULTS = {
    hurry: 1, walkMin: 4, walkMax: 10, pauseMin: 3, pauseMax: 12, maxWalking: 6,
    wander: 0.07, hBias: 0.6, edgePush: 1, boxPush: 1.4, horsePush: 3, boxPad: 10, tiltMax: 15,
    turnDelay: 0.5, releaseWait: 60, homeLimit: 25, parkResume: 3,
    reachX: 50, reachUp: 40, reachDown: 34, range: 48, edgeMargin: 4
  };

  var mql = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var M = null, K = null, IM = null, horses = [], fields = [], map = null, opts = {};
  var mode = 'formation', live = false, paused = false, force = false;
  var frameTimer = 0, inFrame = false, nextFrameAt = 0, wakeTimer = 0, hiddenAt = 0, faded = 0;
  var ctl = null, ctlBox = null, ctlBoxMade = false, fillEl = null;
  var cd = { autoroam: true, started: false, elapsed: 0, last: 0, timer: 0, cancelled: false, done: false };
  var lastIO = null, popMO = null, popover = null;
  var perf = { frames: 0, ms: 0, max: 0 };  // script time in the frame loop, for checks

  function now() { return performance.now(); }
  function rand(a, b) { return a + Math.random() * (b - a); }
  function clamp(v, a, b) { return Math.min(b, Math.max(a, v)); }
  function wrapPi(a) { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; }
  function emit(h, name, detail) {
    try { h.chip.dispatchEvent(new CustomEvent(name, { bubbles: true, detail: detail })); } catch (e) { /* old browser */ }
  }
  function readJSON(id) {
    var el = document.getElementById(id);
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }
  function knobs(over) {
    var k = {}, src = [DEFAULTS, (M && M.knobs) || {}, over || {}];
    for (var s = 0; s < src.length; s++) for (var key in src[s]) if (Object.prototype.hasOwnProperty.call(src[s], key)) k[key] = src[s][key];
    return k;
  }

  // ── The obstacle map ─────────────────────────────────────────────────────────
  // The page's boxes as plain rectangles in document px ({x1, y1, x2, y2, el}),
  // plus the arena (the grass horses may walk on). Rebuilt when the window or a
  // box changes size, or the popover opens, moves or closes. Nothing here knows
  // about horses: a pathfinder can take rects() and arena() as they are.
  function docRect(el) {
    var r = el.getBoundingClientRect(), sx = window.pageXOffset, sy = window.pageYOffset;
    return { x1: r.left + sx, y1: r.top + sy, x2: r.right + sx, y2: r.bottom + sy };
  }
  function ObstacleMap(o) {
    o = o || {};
    var sel = o.selector || OBSTACLES, arenaEl = o.arena || null, rects = [], arena = null, fns = [];
    var ro = null, mo = null, queued = 0, watched = [];
    function measure() {
      var out = [], els = document.querySelectorAll(sel);
      for (var i = 0; i < els.length; i++) {
        var r = docRect(els[i]);
        if (r.x2 - r.x1 < 1 || r.y2 - r.y1 < 1) continue;  // hidden (the closed popover)
        r.el = els[i];
        out.push(r);
      }
      rects = out;
      if (arenaEl) arena = docRect(arenaEl);
      else {
        var de = document.documentElement;
        arena = { x1: 0, y1: 0, x2: de.clientWidth, y2: Math.max(de.scrollHeight, document.body ? document.body.scrollHeight : 0) };
      }
      watch(els);
    }
    function watch(els) {  // keep the observers on the boxes that exist now
      if (!ro && !mo) return;
      for (var i = 0; i < els.length; i++) {
        if (watched.indexOf(els[i]) >= 0) continue;
        watched.push(els[i]);
        if (ro) ro.observe(els[i]);
        if (mo) mo.observe(els[i], { attributes: true, attributeFilter: ['hidden', 'style', 'open', 'class'] });
      }
    }
    function refresh() {
      queued = 0;
      measure();
      for (var i = 0; i < fns.length; i++) fns[i](api);
    }
    function soon() { if (!queued) queued = requestAnimationFrame(refresh); }
    var api = {
      rects: function () { return rects; },
      arena: function () { return arena; },
      refresh: refresh,
      onChange: function (fn) { fns.push(fn); },
      destroy: function () {
        if (ro) ro.disconnect(); if (mo) mo.disconnect();
        ro = mo = null; watched = []; fns = [];
        window.removeEventListener('resize', soon);
        if (queued) cancelAnimationFrame(queued);
      }
    };
    if ('ResizeObserver' in window) {
      ro = new ResizeObserver(soon);
      ro.observe(arenaEl || document.body);
    }
    if ('MutationObserver' in window) mo = new MutationObserver(soon);
    window.addEventListener('resize', soon);
    measure();
    return api;
  }

  // ── Horses ───────────────────────────────────────────────────────────────────
  function adopt(chip) {
    var svg = chip.querySelector('.hz');
    if (!svg) return null;
    var p = (svg.getAttribute('data-pose') || '').split(/\s+/);
    if (p.length !== 3) return null;
    var uses = svg.querySelectorAll('use'), L = {};
    for (var i = 0; i < uses.length; i++) {
      var href = uses[i].getAttribute('href') || uses[i].getAttribute('xlink:href') || '';
      for (var k in LAYERS) if (!L[k] && LAYERS[k].test(href)) L[k] = uses[i];
    }
    for (k in LAYERS) if (!L[k]) return null;
    var rev = chip.classList.contains('rev');
    return {
      chip: chip, svg: svg, L: L, pose: { stance: p[0], head: p[1], tail: p[2] },
      rev0: rev, rev: rev, shineRev: rev,
      home: null, x: 0, y: 0, ox: 0, oy: 0, z: null, tilt: 0, deg: 0,
      state: 'home', next: null, until: 0, f: 0, shown: -1, seq: null, si: 0, waitIdle: false,
      dx: rev ? 1 : -1, dy: 0, theta: rev ? 0 : Math.PI, turnedAt: 0,
      stopping: false, parkOnStop: false, arriving: 0, goT0: 0, goLimit: 0
    };
  }
  function measureHome(h) {
    // the rect's centre holds while a horse is tilted (it turns about its centre), but its size doesn't
    var r = docRect(h.chip), w = h.chip.offsetWidth, ht = h.chip.offsetHeight;
    h.home = { x: (r.x1 + r.x2) / 2 - h.ox, y: (r.y1 + r.y2) / 2 - h.oy, w: w, h: ht };
    if (h.state === 'home') { h.x = h.home.x; h.y = h.home.y; }
  }
  function setLayer(h, layer, id) { h.L[layer].setAttribute('href', '#' + id); }
  function place(h) {
    var ox = Math.round(h.x - h.home.x), oy = Math.round(h.y - h.home.y);
    var deg = Math.round(h.tilt * 2) / 2 * (h.rev ? -1 : 1);  // head up = positive tilt, whichever way it faces
    if (mode === 'roam' || h.z !== null) setDepth(h);
    if (ox === h.ox && oy === h.oy && deg === h.deg) return;
    h.ox = ox; h.oy = oy; h.deg = deg;
    h.chip.style.transform = (ox || oy ? 'translate(' + ox + 'px,' + oy + 'px)' : '') + (deg ? ' rotate(' + deg + 'deg)' : '');
  }
  // Lower on the page = nearer = in front. Every horse gets one once any are out
  // (those still in formation too); ties fall back to DOM order, as in formation.
  function setDepth(h) {
    var z = Math.max(1, Math.round(h.y));
    if (z !== h.z) { h.z = z; h.chip.style.zIndex = z; }
  }
  function clearDepth(h) { h.z = null; h.chip.style.zIndex = ''; }
  // Ease the tilt toward the slope just walked (mx, my: the step it really took, so a
  // horse sliding along a box stays level). level: about to turn, stop or get home.
  function lean(h, mx, my, level) {
    var want = 0;
    if (!level && K.tiltMax > 0 && (mx || my)) want = clamp(Math.atan2(-my, Math.abs(mx)) * 180 / Math.PI, -K.tiltMax, K.tiltMax);
    h.tilt += (want - h.tilt) * (h.turning ? 0.5 : 0.25);
    if (!want && Math.abs(h.tilt) < 0.25) h.tilt = 0;
  }
  function setRev(h, v) {
    if (h.rev === v) return;
    h.rev = v;
    h.chip.classList.toggle('rev', v);
  }
  function facing(h) { return h.rev ? 1 : -1; }
  function visible(h) {
    var sy = window.pageYOffset, sx = window.pageXOffset;
    return h.y + h.home.h / 2 + K.reachDown > sy && h.y - h.home.h / 2 - K.reachUp < sy + window.innerHeight &&
           h.x + h.home.w / 2 + K.reachX > sx && h.x - h.home.w / 2 - K.reachX < sx + window.innerWidth;
  }
  // One walk frame: four legs, the nodding head, the tail, and the body bob.
  function showFrame(h) {
    var f = h.f, fr = M.frames[f];
    for (var i = 0; i < LEGS.length; i++) setLayer(h, LEGS[i], 'hz-wk-' + f + '-' + LEGS[i]);
    setLayer(h, 'hd', 'hz-wh-' + f);
    if (fr && fr.tail) setLayer(h, 'tl', 'hz-tl-' + fr.tail);
    var bob = (fr && fr.bob) ? fr.bob + 'px' : '0px';
    h.chip.style.setProperty('--bob', bob);
    h.chip.style.setProperty('--wbob', bob);
    h.shown = f;
  }
  // Stand in a pool pose: a 2.5.1 horse again, so the idles can take over.
  function standIn(h, stance, head, tail) {
    for (var i = 0; i < LEGS.length; i++) setLayer(h, LEGS[i], 'hz-st-' + stance + '-' + LEGS[i]);
    setLayer(h, 'hd', 'hz-hd-' + head);
    setLayer(h, 'tl', 'hz-tl-' + tail);
    h.chip.style.removeProperty('--bob');
    h.chip.style.removeProperty('--wbob');
    h.pose = { stance: stance, head: head, tail: tail };
    h.svg.setAttribute('data-pose', stance + ' ' + head + ' ' + tail);
    h.shown = -1;
  }
  function moving(h) { return h.state === 'start' || h.state === 'walk' || h.state === 'go'; }
  function walkingCount() {
    var n = 0;
    for (var i = 0; i < horses.length; i++) if (horses[i].state === 'start' || horses[i].state === 'walk') n++;
    return n;
  }

  // ── Starting and stopping ───────────────────────────────────────────────────
  // Start: idles finish first (horse-idle.js suspend), the head walks the 2.5.2
  // head ladder to Relaxed, then the legs swap to the walk frame nearest the stance.
  function begin(h, next) {
    h.state = 'start'; h.next = next; h.waitIdle = true; h.seq = null; h.si = 0;
    h.stopping = false; h.parkOnStop = false; h.arriving = 0;
    var go = function () {
      if (h.state !== 'start' || !h.waitIdle) return;
      h.waitIdle = false;
      var p = (h.svg.getAttribute('data-pose') || '').split(/\s+/);
      if (p.length === 3) h.pose = { stance: p[0], head: p[1], tail: p[2] };
      h.seq = ladderTo(h.pose.head);
      emit(h, 'hz-idle-start', { kind: 'walk', from: h.pose, frames: 0 });
      runFrames();
    };
    if (window.hzIdle && window.hzIdle.suspend) window.hzIdle.suspend(h.chip, go);
    else go();
  }
  function ladderTo(head) {
    var to = M.ladderTo || 'relaxed';
    if (head === to) return [];
    if (!IM || !IM.ladder || !IM.rungs || IM.rungs[head] == null || IM.rungs[to] == null) return ['hz-hd-' + to];
    var a = IM.rungs[head], b = IM.rungs[to], s = b > a ? 1 : -1, out = [];
    for (var i = a + s; i !== b + s; i += s) out.push(IM.ladder[i]);
    return out;
  }
  function startWalking(h) {
    var st = M.startFrom && M.startFrom[h.pose.stance];
    h.f = st == null ? 0 : st;
    h.state = h.next || 'walk';
    h.next = null;
    h.chip.classList.add('hz-roaming');
    if (h.state === 'walk') {
      h.until = now() + rand(K.walkMin, Math.max(K.walkMin, K.walkMax)) * 1000;
      // mostly set off the way it faces, so it doesn't turn round on the spot
      var fwd = Math.random() < 0.75 ? (h.rev ? 0 : Math.PI) : (h.rev ? Math.PI : 0);
      h.theta = fwd + rand(-0.45, 0.45);
      h.dx = Math.cos(h.theta); h.dy = Math.sin(h.theta);
    } else {
      setOffHome(h);
      var T = homeTarget(h), tl = Math.hypot(T.x - h.x, T.y - h.y) || 1;
      h.dx = (T.x - h.x) / tl; h.dy = (T.y - h.y) / tl;
    }
    if (Math.abs(h.dx) > 0.2) setRev(h, h.dx > 0);  // turn with the first step, not after it
    h.turnedAt = now();
    showFrame(h);
  }
  // homeLimit is spare time on top of the walk itself, so a long page isn't mistaken for being stuck.
  function setOffHome(h) {
    h.goT0 = now();
    h.goLimit = (K.homeLimit + 1.5 * Math.hypot(h.home.x - h.x, h.home.y - h.y) / (M.walk.step * M.walk.fps * K.hurry)) * 1000;
  }
  // Stop in a pool pose (stopTo's stance for walk stops; nearest for snaps).
  function stopAt(h, stance) {
    standIn(h, stance, M.ladderTo || 'relaxed', (M.tails && M.tails.rest) || 'hang');
    dropShine(h);
    emit(h, 'hz-idle-end', { kind: 'walk', pose: h.pose });
    if (window.hzIdle && window.hzIdle.resume) window.hzIdle.resume(h.chip);
  }
  // The famous band is mirrored for the facing it was built with. When that has changed,
  // remove it: horse-shimmer.js builds a fresh one on the next hz-idle-end.
  function dropShine(h) {
    if (h.rev === h.shineRev) return false;
    var shine = h.chip.querySelector('.hz-shine');
    if (shine) shine.parentNode.removeChild(shine);
    h.shineRev = h.rev;
    return !!shine;
  }
  // Whatever it's doing, stand it still and level in a pool pose, facing rev. For jumps.
  function settle(h, rev) {
    var st = h.shown >= 0 ? nearestStance(h) : h.pose.stance;
    // a horse showing walk or head-ladder frames needs a pool pose; one standing keeps its own
    var frames = (h.state === 'start' && !h.waitIdle) || h.state === 'walk' || h.state === 'go' || h.state === 'fade';
    h.chip.style.opacity = ''; h.chip.style.transition = '';
    h.tilt = 0; h.turning = h.stopping = h.parkOnStop = h.prio = h.waitIdle = false; h.arriving = 0;
    setRev(h, rev);
    if (frames) stopAt(h, st);
    else {
      if (dropShine(h)) emit(h, 'hz-idle-end', { kind: 'walk', pose: h.pose });
      if (h.state === 'start' && window.hzIdle && window.hzIdle.resume) window.hzIdle.resume(h.chip);
    }
  }
  function nearestStance(h) {
    return (M.nearest && M.nearest[h.f]) || h.pose.stance;
  }
  function arriveHome(h, stance) {
    h.x = h.home.x; h.y = h.home.y; h.tilt = 0; h.turning = false;
    place(h);
    h.chip.classList.remove('hz-roaming');
    setRev(h, h.rev0);
    h.state = 'home'; h.arriving = 0; h.stopping = false;
    stopAt(h, stance);
  }
  // A walking horse stops only on a stopTo frame; set stopping and it walks on to the next one.
  function stopTo(f) { return M.stopTo ? M.stopTo[f] : null; }
  function framesToStop(f) {
    for (var k = 1; k <= M.frames.length; k++) if (stopTo((f + k) % M.frames.length)) return k;
    return 1;
  }

  // ── Steering ─────────────────────────────────────────────────────────────────
  function sq(v) { return v * v; }
  function footprint(h, x, y) {
    return { x1: x - h.home.w / 2 - K.reachX, x2: x + h.home.w / 2 + K.reachX,
             y1: y - h.home.h / 2 - K.reachUp, y2: y + h.home.h / 2 + K.reachDown };
  }
  function boxOf(h, x, y, pad) {
    return { x1: x - h.home.w / 2 - pad, x2: x + h.home.w / 2 + pad, y1: y - h.home.h / 2 - pad, y2: y + h.home.h / 2 + pad };
  }
  function overlaps(a, b) { return a.x1 < b.x2 && a.x2 > b.x1 && a.y1 < b.y2 && a.y2 > b.y1; }
  function inside(x, y, r) { return x > r.x1 && x < r.x2 && y > r.y1 && y < r.y2; }
  // Where the segment p→q first enters rect r (0..1), or -1.
  function segHit(px, py, qx, qy, r) {
    var t0 = 0, t1 = 1, dx = qx - px, dy = qy - py, p = [-dx, dx, -dy, dy], q = [px - r.x1, r.x2 - px, py - r.y1, r.y2 - py];
    for (var i = 0; i < 4; i++) {
      if (p[i] === 0) { if (q[i] <= 0) return -1; continue; }
      var t = q[i] / p[i];
      if (p[i] < 0) { if (t > t1) return -1; if (t > t0) t0 = t; }
      else { if (t < t0) return -1; if (t < t1) t1 = t; }
    }
    return t0 < t1 ? t0 : -1;
  }
  // Going home: the slot, or, if a box is in the way, the corner of that box that
  // makes the shortest trip home. Walking to the corner slides the horse along
  // the box's edge; once round it, the slot is in sight. Boxes too close together to
  // walk between count as one, so every obstacle is a rectangle with a way round it;
  // no route planner needed.
  function homeTarget(h) {
    var R = map.rects(), ex = h.home.w / 2 + K.boxPad / 2, ey = h.home.h / 2 + K.boxPad / 2, best = null, tmin = 2, i, j, r;
    var inflated = [], A = map.arena(), hw = h.home.w / 2 + K.reachX + K.edgeMargin;
    for (i = 0; i < R.length; i++) {
      r = { x1: R[i].x1 - ex, x2: R[i].x2 + ex, y1: R[i].y1 - ey, y2: R[i].y2 + ey };
      for (j = 0; j < inflated.length; j++) {
        var q = inflated[j];
        if (!overlaps(r, q)) continue;
        r = { x1: Math.min(r.x1, q.x1), x2: Math.max(r.x2, q.x2), y1: Math.min(r.y1, q.y1), y2: Math.max(r.y2, q.y2) };
        inflated.splice(j, 1); j = -1;  // it grew: check the rest again
      }
      inflated.push(r);
    }
    for (i = 0; i < inflated.length; i++) {
      r = inflated[i];
      if (inside(h.x, h.y, r) || inside(h.home.x, h.home.y, r)) continue;
      var t = segHit(h.x, h.y, h.home.x, h.home.y, r);
      if (t >= 0 && t < tmin) { tmin = t; best = r; }
    }
    if (!best) return { x: h.home.x, y: h.home.y };
    // the corners in order round the box, each with the length of the walk home from it
    var m = TURN + 2, pick = null, cost = Infinity, close = Math.max(TURN, M.walk.step * K.hurry * 1.5);
    var cs = [[best.x1 - m, best.y1 - m], [best.x2 + m, best.y1 - m], [best.x2 + m, best.y2 + m], [best.x1 - m, best.y2 + m]].map(function (c) {
      var ok = c[0] >= A.x1 + hw && c[0] <= A.x2 - hw;                // far enough from the page's edge to walk to
      for (j = 0; j < inflated.length && ok; j++) if (inflated[j] !== best && inside(c[0], c[1], inflated[j])) ok = false;
      return { x: c[0], y: c[1], ok: ok, home: ok && segHit(c[0], c[1], h.home.x, h.home.y, best) < 0 ? Math.hypot(h.home.x - c[0], h.home.y - c[1]) : Infinity };
    });
    for (i = 0; i < 8; i++) {  // a corner that can't see the slot goes by way of the next one round
      var a = cs[i % 4], n1 = cs[(i + 1) % 4], n3 = cs[(i + 3) % 4];
      if (a.ok) a.home = Math.min(a.home, n1.home + Math.hypot(a.x - n1.x, a.y - n1.y), n3.home + Math.hypot(a.x - n3.x, a.y - n3.y));
    }
    for (i = 0; i < 4; i++) {
      var d = Math.hypot(cs[i].x - h.x, cs[i].y - h.y);
      if (!cs[i].ok || d < close || segHit(h.x, h.y, cs[i].x, cs[i].y, best) >= 0) continue;  // at it already, or it's hidden behind the box
      if (d + cs[i].home < cost) { cost = d + cs[i].home; pick = cs[i]; }
    }
    return pick || { x: h.home.x, y: h.home.y };
  }
  function steer(h, going) {
    var A = map.arena(), R = map.rects(), fp = footprint(h, h.x, h.y), rg = K.range, fx = 0, fy = 0, i, d;
    var distHome = Math.hypot(h.home.x - h.x, h.home.y - h.y);
    var near = going ? clamp(distHome / (rg * 2), 0, 1) : 1;  // the slot itself is fine ground: ease off near it
    // the arena's edges
    var m = K.edgeMargin, ep = K.edgePush * near, e;
    if ((e = fp.x1 - (A.x1 + m)) < rg) fx += ep * sq((rg - e) / rg);
    if ((e = (A.x2 - m) - fp.x2) < rg) fx -= ep * sq((rg - e) / rg);
    if ((e = fp.y1 - (A.y1 + m)) < rg) fy += ep * sq((rg - e) / rg);
    if ((e = (A.y2 - m) - fp.y2) < rg) fy -= ep * sq((rg - e) / rg);
    // boxes
    for (i = 0; i < R.length; i++) {
      var b = { x1: R[i].x1 - K.boxPad, x2: R[i].x2 + K.boxPad, y1: R[i].y1 - K.boxPad, y2: R[i].y2 + K.boxPad };
      var gx = fp.x1 > b.x2 ? fp.x1 - b.x2 : (fp.x2 < b.x1 ? fp.x2 - b.x1 : 0);
      var gy = fp.y1 > b.y2 ? fp.y1 - b.y2 : (fp.y2 < b.y1 ? fp.y2 - b.y1 : 0);
      d = Math.hypot(gx, gy);
      var push = K.boxPush * near * (going ? 0.4 : 1);
      if (d === 0) {  // already in its padding: out the short way
        var ox = Math.min(fp.x2 - b.x1, b.x2 - fp.x1), oy = Math.min(fp.y2 - b.y1, b.y2 - fp.y1);
        if (ox < oy) fx += (h.x < (b.x1 + b.x2) / 2 ? -1 : 1) * push * 1.5;
        else fy += (h.y < (b.y1 + b.y2) / 2 ? -1 : 1) * push * 1.5;
      } else if (d < rg) {
        var s = push * sq((rg - d) / rg);
        fx += gx / d * s; fy += gy / d * s;
      }
    }
    // other horses (not those standing in formation)
    // Going home, only a nudge: at full strength it beats the pull home and a crowd jams.
    var hp = going ? Math.min(K.horsePush, GO_PUSH) : K.horsePush;
    if (hp > 0) {
      var me = boxOf(h, h.x, h.y, 0), hr = 24;
      for (i = 0; i < horses.length; i++) {
        var o = horses[i];
        if (o === h || o.state === 'home') continue;
        var ob = boxOf(o, o.x, o.y, 0);
        var hx = me.x1 > ob.x2 ? me.x1 - ob.x2 : (me.x2 < ob.x1 ? me.x2 - ob.x1 : 0);
        var hy = me.y1 > ob.y2 ? me.y1 - ob.y2 : (me.y2 < ob.y1 ? me.y2 - ob.y1 : 0);
        d = Math.hypot(hx, hy);
        if (d >= hr) continue;
        var w = hp * near * (1 - d / hr);
        if (d === 0) { var cx = h.x - o.x, cy = h.y - o.y, cl = Math.hypot(cx, cy) || 1; fx += cx / cl * w; fy += cy / cl * w; }
        else { fx += hx / d * w; fy += hy / d * w; }
      }
    }
    if (going) {
      var T = homeTarget(h), tx = T.x - h.x, ty = T.y - h.y, tl = Math.hypot(tx, ty) || 1;
      fx += tx / tl * 1.5; fy += ty / tl * 1.5;
    } else {
      // wander: a slowly drifting heading, held near the horizontal (a side-view
      // horse walking straight up the screen looks like it's sliding)
      h.theta = wrapPi(h.theta + rand(-1, 1) * K.wander - K.hBias * 0.05 * Math.sin(2 * h.theta));
      fx += Math.cos(h.theta); fy += Math.sin(h.theta) * (1 - 0.5 * K.hBias);
    }
    var fl = Math.hypot(fx, fy);
    if (fl > 1e-6) {
      var k = going ? 0.5 : 0.35;
      var nx = h.dx * (1 - k) + fx / fl * k, ny = h.dy * (1 - k) + fy / fl * k, nl = Math.hypot(nx, ny) || 1;
      h.dx = nx / nl; h.dy = ny / nl;
    }
    // after a push turns it, the wander heading follows, so it doesn't lean on the wall
    if (!going) h.theta = wrapPi(h.theta + wrapPi(Math.atan2(h.dy, h.dx) - h.theta) * 0.15);
  }
  // Take a step, without walking into a box (slide along it instead) or off the arena.
  // It never moves against its facing: until it has turned, only up or down.
  function stepTo(h, len) {
    var nx = h.x + (h.dx * facing(h) > 0 ? h.dx * len : 0), ny = h.y + h.dy * len, A = map.arena(), R = map.rects();
    var hw = h.home.w / 2 + K.reachX + K.edgeMargin;
    var lo = A.x1 + hw, hi = A.x2 - hw, top = A.y1 + h.home.h / 2 + K.reachUp + K.edgeMargin, bot = A.y2 - h.home.h / 2 - K.reachDown - K.edgeMargin;
    if (h.state === 'go') {  // a long line's end slots can sit past these edges: let it reach its own
      lo = Math.min(lo, h.home.x); hi = Math.max(hi, h.home.x); top = Math.min(top, h.home.y); bot = Math.max(bot, h.home.y);
    }
    // never further out of the arena than it already is
    if (nx < lo) nx = Math.max(nx, Math.min(h.x, lo));
    if (nx > hi) nx = Math.min(nx, Math.max(h.x, hi));
    if (ny < top) ny = Math.max(ny, Math.min(h.y, top));
    if (ny > bot) ny = Math.min(ny, Math.max(h.y, bot));
    var was = boxOf(h, h.x, h.y, 2), tries = [[nx, ny], [nx, h.y], [h.x, ny]];
    for (var t = 0; t < tries.length; t++) {
      var nb = boxOf(h, tries[t][0], tries[t][1], 2), ok = true;
      for (var i = 0; i < R.length; i++) if (overlaps(nb, R[i]) && !overlaps(was, R[i])) { ok = false; break; }
      if (ok) { h.x = tries[t][0]; h.y = tries[t][1]; return; }
    }
  }

  // ── The frame loop (only while a horse is walking) ──────────────────────────
  function advance(h, t) {
    var N = M.frames.length;
    if (h.state === 'start') {
      if (h.waitIdle) return;
      if (h.seq && h.si < h.seq.length) { setLayer(h, 'hd', h.seq[h.si++]); return; }
      startWalking(h);
      return;
    }
    h.f = (h.f + 1) % N;
    var going = h.state === 'go', px = h.x, py = h.y;
    if (going && !h.arriving) {
      var dist = Math.hypot(h.home.x - h.x, h.home.y - h.y), k = framesToStop(h.f - 1);
      if (dist <= k * M.walk.step * K.hurry + 0.5) {
        h.arriving = k;
        if (Math.abs(h.home.x - h.x) > 2) setRev(h, h.home.x > h.x);
      }
      else if (t - h.goT0 > h.goLimit) { fadeHome(h); return; }
    }
    if (h.arriving) {  // the last few frames: straight to the slot, landing on a stopTo frame
      var r = h.arriving--, ax = h.home.x - h.x, ay = h.home.y - h.y;
      h.x += ax / r; h.y += ay / r;
      if (!h.arriving) { arriveHome(h, stopTo(h.f) || nearestStance(h)); return; }
    } else {
      steer(h, going);
      stepTo(h, M.walk.step * (going ? K.hurry : 1));
    }
    // turn to face the way it's heading: level out (a few frames), then flip. Not again
    // within turnDelay, so a near-vertical heading doesn't make it flicker.
    h.turning = !h.arriving && h.dx * facing(h) < (h.x === px && h.y === py ? 0 : -0.2) && t - h.turnedAt >= K.turnDelay * 1000;
    var closing = going && Math.hypot(h.home.x - h.x, h.home.y - h.y) < M.walk.step * K.hurry * 12;
    lean(h, h.x - px, h.y - py, h.turning || h.arriving || closing || (h.state === 'walk' && (h.stopping || t >= h.until - 400)));
    if (h.turning && Math.abs(h.tilt) < 3) { setRev(h, !h.rev); h.turnedAt = t; h.turning = false; }
    place(h);
    // off-screen horses keep moving, but their legs wait until they're back in view
    if (visible(h)) showFrame(h);
    if (h.state === 'walk' && (h.stopping || t >= h.until)) {
      h.stopping = true;
      var st = stopTo(h.f);
      if (st && Math.abs(h.tilt) < 4) {  // nearly level: the last few degrees go with the frame swap
        h.tilt = 0; h.turning = false; place(h);
        stopAt(h, st);
        if (h.parkOnStop) { h.state = 'park'; h.prio = true; h.until = popoverOpen() ? Infinity : t + K.parkResume * 1000; }
        else { h.state = 'pause'; h.until = t + rand(K.pauseMin, Math.max(K.pauseMin, K.pauseMax)) * 1000; }
        h.stopping = false; h.parkOnStop = false;
      }
    }
  }
  // The safety net: a horse that isn't home in time fades out and back in at its slot.
  function fadeHome(h) {
    faded++;
    h.state = 'fade';
    var c = h.chip, st = nearestStance(h);
    c.style.transition = 'opacity .35s';
    c.style.opacity = '0';
    setTimeout(function () {
      if (h.state !== 'fade') { c.style.opacity = ''; c.style.transition = ''; return; }  // snapped home meanwhile
      arriveHome(h, st);
      if (mode === 'roam') pauseAgain(h, 0.5);
      c.style.opacity = '';
      setTimeout(function () { c.style.transition = ''; }, 400);
    }, 360);
  }
  function pauseAgain(h, maxWait) {
    h.state = 'pause';
    h.until = now() + rand(0.2, maxWait) * 1000;
  }
  function runFrames() {
    if (frameTimer || inFrame || paused || !live) return;  // inFrame: a horse starting mid-frame mustn't start a second loop
    var any = false;
    for (var i = 0; i < horses.length; i++) if (moving(horses[i]) && !horses[i].waitIdle) { any = true; break; }
    if (!any) return;
    nextFrameAt = now();
    frameTimer = setTimeout(frame, 0);
  }
  function frame() {
    frameTimer = 0;
    if (paused || !live) return;
    var t = now(), any = false;
    inFrame = true;
    try {
      for (var i = 0; i < horses.length; i++) {
        var h = horses[i];
        if (!moving(h)) continue;
        advance(h, t);
      }
      wake();  // may start horses (begin), which only count from the next frame
    } finally { inFrame = false; }
    for (i = 0; i < horses.length; i++) if (moving(horses[i]) && !horses[i].waitIdle) { any = true; break; }
    var spent = now() - t;
    perf.frames++; perf.ms += spent; if (spent > perf.max) perf.max = spent;
    if (!any) return;
    nextFrameAt += 1000 / Math.max(1, M.walk.fps);
    var d = nextFrameAt - now();
    if (d < -250) { nextFrameAt = now(); d = 0; }  // fell far behind (a stalled tab): don't race to catch up
    frameTimer = setTimeout(frame, Math.max(0, d));
  }
  // Paused horses set off again when their pause is up and fewer than maxWalking are walking.
  function wake() {
    clearTimeout(wakeTimer); wakeTimer = 0;
    if (!live || paused || mode !== 'roam') return;
    var t = now(), due = [], soonest = Infinity, i, h;
    for (i = 0; i < horses.length; i++) {
      h = horses[i];
      if (h.state !== 'pause' && h.state !== 'park') continue;
      if (h.until <= t) due.push(h); else soonest = Math.min(soonest, h.until);
    }
    // first due, first out; a horse that was parked for the popover goes first, so it walks on soon after
    due.sort(function (a, b) { return (b.prio ? 1 : 0) - (a.prio ? 1 : 0) || a.until - b.until; });
    var room = K.maxWalking - walkingCount();
    for (i = 0; i < due.length; i++) {
      h = due[i];
      if (room > 0) { room--; h.state = 'pause'; h.prio = false; begin(h, 'walk'); }
      // the cap is full: it keeps its place in the queue (first due, first out). A slot frees when
      // a walk ends, and the frame loop calls wake() every frame; this timer is only a fallback.
      else soonest = Math.min(soonest, t + 500);
    }
    if (soonest < Infinity) wakeTimer = setTimeout(wake, Math.max(40, soonest - t));
  }

  // ── Modes ────────────────────────────────────────────────────────────────────
  // Asking for the mode it's already in skips the walking: Roam Free again scatters
  // the horses at random, Poem Formation again puts everyone home at once.
  function release() {
    if (!live) return;
    if (mode === 'roam') { scatter(); return; }
    mode = 'roam';
    markControl();
    if (cd.started && !cd.done) endCountdown();  // they're out: nothing left to count down to
    var t = now();
    for (var i = 0; i < horses.length; i++) {
      var h = horses[i];
      setDepth(h);
      if (h.state === 'home') { h.state = 'pause'; h.until = t + rand(0.2, 3) * 1000; }
      else if (h.state === 'go') { h.state = 'walk'; h.arriving = 0; h.until = t + rand(K.walkMin, Math.max(K.walkMin, K.walkMax)) * 1000; }
      else if (h.state === 'start') h.next = 'walk';
    }
    wake();
  }
  function formation() {
    if (!live) return;
    if (mode === 'formation') { snapHome(); return; }
    mode = 'formation';
    markControl();
    clearTimeout(wakeTimer); wakeTimer = 0;
    for (var i = 0; i < horses.length; i++) {
      var h = horses[i];
      if (h.state === 'pause' || h.state === 'park') {
        if (Math.hypot(h.home.x - h.x, h.home.y - h.y) < 1) {  // never left its slot
          h.state = 'home'; h.x = h.home.x; h.y = h.home.y; place(h); h.chip.classList.remove('hz-roaming'); setRev(h, h.rev0); continue;
        }
        begin(h, 'go');
      } else if (h.state === 'walk') { h.state = 'go'; h.stopping = false; h.parkOnStop = false; setOffHome(h); }
      else if (h.state === 'start') h.next = 'go';
    }
    runFrames();
  }
  // Every horse to a random spot: clear of the boxes, as far from the others as a few tries find.
  function scatter() {
    var A = map.arena(), R = map.rects(), t = now(), done = [], i, j;
    for (i = 0; i < horses.length; i++) {
      var h = horses[i], best = null, score = -Infinity;
      var hw = h.home.w / 2 + K.reachX + K.edgeMargin, lo = A.x1 + hw, hi = A.x2 - hw;
      var top = A.y1 + h.home.h / 2 + K.reachUp + K.edgeMargin, bot = A.y2 - h.home.h / 2 - K.reachDown - K.edgeMargin;
      var pass = h.home.w + K.reachX + K.edgeMargin + K.boxPad / 2 + TURN + 4;  // the gap it needs beside a box
      if (hi < lo) lo = hi = (A.x1 + A.x2) / 2;
      for (var n = 0; n < 40 && score < 20; n++) {
        var x = rand(lo, hi), y = rand(top, bot), fp = footprint(h, x, y), ok = true, gap = Infinity;
        for (j = 0; j < R.length && ok; j++) {
          if (overlaps(fp, R[j])) ok = false;
          // a box too wide to walk round (phones): stay on the home side of it
          else if (R[j].x1 - A.x1 < pass && A.x2 - R[j].x2 < pass && (y < R[j].y1) !== (h.home.y < R[j].y1)) ok = false;
        }
        if (!ok) continue;
        for (j = 0; j < done.length; j++) {
          var o = done[j];
          gap = Math.min(gap, Math.max(Math.abs(x - o.x) - (h.home.w + o.home.w) / 2 - K.reachX, Math.abs(y - o.y) - K.reachUp - K.reachDown));
        }
        if (gap > score) { score = gap; best = { x: x, y: y }; }
      }
      settle(h, Math.random() < 0.5);
      if (best) { h.x = best.x; h.y = best.y; }
      h.chip.classList.add('hz-roaming');
      place(h);
      h.state = 'pause'; h.until = t + rand(0.2, 3) * 1000;
      done.push(h);
    }
    wake();
  }
  // Poem Formation pressed again, reduced motion switched on, or stop(): every horse home at once.
  function snapHome() {
    for (var i = 0; i < horses.length; i++) {
      var h = horses[i];
      if (h.state === 'home') continue;
      settle(h, h.rev0);
      h.x = h.home.x; h.y = h.home.y; place(h);
      h.chip.classList.remove('hz-roaming'); h.state = 'home';
    }
  }

  // ── The control: Poem Formation | Roam Free, in the tags box ───────────────
  function buildControl() {
    ctlBox = document.querySelector('.poem-view-tags:not(.poem-admin-tags)');
    ctlBoxMade = false;
    if (!ctlBox) {  // a poem with no public tags still gets the box, holding only the control
      var body = document.querySelector('.poem-view-body');
      if (!body || !body.parentNode) return;
      ctlBox = document.createElement('section');
      ctlBox.className = 'poem-view-tags hz-roam-box';
      ctlBox.setAttribute('aria-label', 'Horses');
      body.parentNode.insertBefore(ctlBox, body.nextSibling);
      ctlBoxMade = true;
    }
    ctl = document.createElement('div');
    ctl.className = 'hz-roam-ctl';
    ctl.setAttribute('role', 'group');
    ctl.setAttribute('aria-label', 'Horses');
    ctl.innerHTML =
      '<button type="button" class="hz-roam-opt" data-roam="formation">Poem Formation</button>' +
      '<button type="button" class="hz-roam-opt" data-roam="roam"><span class="hz-roam-fill" aria-hidden="true"></span>' +
      '<span class="hz-roam-label">Roam Free</span></button>';
    ctlBox.insertBefore(ctl, ctlBox.firstChild);
    ctlBox.classList.add('hz-has-roam');
    fillEl = ctl.querySelector('.hz-roam-fill');
    ctl.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('[data-roam]') : null;
      if (!b) return;
      cancelCountdown();  // any click on the control: the reader decides from here on
      if (b.getAttribute('data-roam') === 'roam') release(); else formation();
    });
    markControl();
  }
  function markControl() {
    if (!ctl) return;
    var bs = ctl.querySelectorAll('[data-roam]');
    for (var i = 0; i < bs.length; i++) {
      var on = bs[i].getAttribute('data-roam') === mode;
      bs[i].setAttribute('aria-pressed', on ? 'true' : 'false');
      bs[i].classList.toggle('hz-roam-current', on);
      bs[i].title = !on ? '' : mode === 'roam' ? 'Press again to shuffle the horses' : 'Press again to jump every horse into place';
    }
  }
  function removeControl() {
    if (ctl && ctl.parentNode) ctl.parentNode.removeChild(ctl);
    if (ctlBox) {
      if (ctlBoxMade && ctlBox.parentNode) ctlBox.parentNode.removeChild(ctlBox);
      else ctlBox.classList.remove('hz-has-roam');
    }
    ctl = ctlBox = fillEl = null; ctlBoxMade = false;
  }

  // ── Auto-release: releaseWait seconds (tab in front) after the last horse shows ──
  function watchLastHorse() {
    if (!cd.autoroam || !horses.length) return;
    var last = horses[horses.length - 1].chip;
    if (!('IntersectionObserver' in window)) { startCountdown(); return; }
    lastIO = new IntersectionObserver(function (entries) {
      for (var i = 0; i < entries.length; i++) if (entries[i].isIntersecting) { startCountdown(); break; }
    }, { threshold: 0.5 });
    lastIO.observe(last);
  }
  function startCountdown() {
    if (lastIO) { lastIO.disconnect(); lastIO = null; }
    if (cd.started || cd.cancelled || !cd.autoroam || !live || mode === 'roam') return;
    cd.started = true; cd.last = now();
    tickCountdown();
  }
  function tickCountdown() {
    clearTimeout(cd.timer); cd.timer = 0;
    if (!cd.started || cd.cancelled || cd.done || !live) return;
    var t = now();
    if (!paused) cd.elapsed += t - cd.last;  // only while the tab is in front
    cd.last = t;
    var total = Math.max(1, K.releaseWait * 1000), u = clamp(cd.elapsed / total, 0, 1);
    if (fillEl) fillEl.style.transform = 'scaleX(' + u.toFixed(4) + ')';
    if (u >= 1) { release(); return; }
    if (!paused) cd.timer = setTimeout(tickCountdown, 500);
  }
  function endCountdown() {
    cd.done = true;
    clearTimeout(cd.timer); cd.timer = 0;
    if (fillEl) { fillEl.style.transition = 'opacity .8s'; fillEl.style.opacity = '0'; }
  }
  function cancelCountdown() {
    cd.cancelled = true;
    clearTimeout(cd.timer); cd.timer = 0;
    if (lastIO) { lastIO.disconnect(); lastIO = null; }
    if (fillEl) { fillEl.style.transition = 'opacity .4s'; fillEl.style.opacity = '0'; }
  }

  // ── Clicking a roaming horse: it stops and its popover opens (the popover's own script) ──
  function popoverOpen() { return !!(popover && !popover.hidden); }
  function onClick(e) {
    if (!live || mode !== 'roam') return;
    var chip = e.target && e.target.closest ? e.target.closest('.poem-horse') : null, h = chip && chip._hzRoam;
    if (!h) return;
    var t = now();
    for (var i = 0; i < horses.length; i++) {  // the horse parked before walks on a little later
      var o = horses[i];
      if (o !== h && o.state === 'park') { o.until = t + K.parkResume * 1000; o.prio = true; }
      if (o !== h && o.parkOnStop) o.parkOnStop = false;
    }
    if (h.state === 'walk') { h.stopping = true; h.parkOnStop = true; }
    else if (h.state === 'start') { h.next = 'walk'; h.parkOnStop = true; h.stopping = true; }
    else if (h.state === 'pause' || h.state === 'park') { h.state = 'park'; h.prio = true; h.until = popover ? Infinity : t + K.parkResume * 1000; }
    // the popover opens in its own click handler, after this one; if it doesn't, the park times out
    setTimeout(function () {
      if (h.state === 'park' && h.until === Infinity && !popoverOpen()) { h.until = now() + K.parkResume * 1000; h.prio = true; wake(); }
    }, 300);
    wake();
  }
  function onPopoverChange() {
    if (popoverOpen()) return;
    var t = now();
    for (var i = 0; i < horses.length; i++) if (horses[i].state === 'park' && horses[i].until === Infinity) { horses[i].until = t + K.parkResume * 1000; horses[i].prio = true; }
    wake();
  }

  // ── Tab hidden, reduced motion ──────────────────────────────────────────────
  function onVisibility() {
    if (!live) return;
    if (document.hidden) {
      paused = true; hiddenAt = now();
      clearTimeout(frameTimer); clearTimeout(wakeTimer); clearTimeout(cd.timer); frameTimer = wakeTimer = cd.timer = 0;
    } else if (paused) {
      paused = false;
      var d = now() - hiddenAt;
      for (var i = 0; i < horses.length; i++) {
        var h = horses[i];
        if (h.until && h.until !== Infinity) h.until += d;
        if (h.goT0) h.goT0 += d;
      }
      cd.last = now();
      runFrames(); wake(); tickCountdown();
    }
  }
  function onMotionPref() {
    if (!live || force || !mql.matches) return;
    stop();  // every horse home at once, no walking, and the control goes
  }

  // ── Public ───────────────────────────────────────────────────────────────────
  function stop() {
    clearTimeout(frameTimer); clearTimeout(wakeTimer); clearTimeout(cd.timer); frameTimer = wakeTimer = cd.timer = 0;
    if (live) snapHome();
    for (var i = 0; i < horses.length; i++) { horses[i].chip._hzRoam = null; horses[i].chip.classList.remove('hz-roaming'); clearDepth(horses[i]); }
    for (i = 0; i < fields.length; i++) fields[i].classList.remove('hz-field');
    fields = [];
    if (lastIO) { lastIO.disconnect(); lastIO = null; }
    if (popMO) { popMO.disconnect(); popMO = null; }
    if (map) { map.destroy(); map = null; }
    removeControl();
    document.removeEventListener('click', onClick, true);
    horses = []; live = false; paused = false; mode = 'formation'; faded = 0;
    cd = { autoroam: true, started: false, elapsed: 0, last: 0, timer: 0, cancelled: false, done: false };
  }
  // opts.force: run even with reduced motion (harness preview only); opts.knobs: overrides;
  // opts.arena: the element horses roam in (default: the whole page); opts.autoroam: false = no auto-release
  // (default: the script tag's data-autoroam); opts.chips: which chips roam.
  function init(o) {
    stop();
    opts = o || {};
    force = !!opts.force;
    if (!force && mql && mql.matches) return false;
    if (!document.body || !document.body.classList.contains('view-fancy')) return false;
    M = readJSON('hz-walk-manifest');
    if (!M || !M.frames || !M.frames.length || !M.walk || !document.querySelector('.horse-sprite')) return false;
    IM = readJSON('hz-idle-manifest');
    K = knobs(opts.knobs);
    var chips = document.querySelectorAll(opts.chips || '.poem-view-body .poem-horse');
    for (var i = 0; i < chips.length; i++) {
      var h = adopt(chips[i]);
      if (!h) continue;
      chips[i]._hzRoam = h;
      horses.push(h);
      var field = chips[i].closest('.poem-view-body');
      if (field && fields.indexOf(field) < 0) { fields.push(field); field.classList.add('hz-field'); }
    }
    if (!horses.length) return false;
    cd.autoroam = opts.autoroam != null ? !!opts.autoroam : !(SCRIPT && SCRIPT.getAttribute('data-autoroam') === 'off');
    buildControl();  // before the map: a script-made tags box is a box too
    var arenaEl = typeof opts.arena === 'string' ? document.querySelector(opts.arena) : opts.arena;
    map = ObstacleMap({ arena: arenaEl || null, selector: opts.obstacles });
    for (i = 0; i < horses.length; i++) measureHome(horses[i]);
    map.onChange(function () { for (var j = 0; j < horses.length; j++) { measureHome(horses[j]); if (horses[j].z !== null) setDepth(horses[j]); } });
    popover = document.getElementById('horse-popover');
    if (popover && 'MutationObserver' in window) {
      popMO = new MutationObserver(onPopoverChange);
      popMO.observe(popover, { attributes: true, attributeFilter: ['hidden'] });
    }
    document.addEventListener('click', onClick, true);
    live = true; mode = 'formation';
    paused = !!document.hidden; hiddenAt = now();
    watchLastHorse();
    return true;
  }

  document.addEventListener('visibilitychange', onVisibility);
  if (mql) {
    if (mql.addEventListener) mql.addEventListener('change', onMotionPref);
    else if (mql.addListener) mql.addListener(onMotionPref);
  }

  window.hzRoam = {
    init: init, stop: stop, release: release, formation: formation,
    ObstacleMap: ObstacleMap,
    obstacles: function () { return map; },
    mode: function () { return mode; },
    knobs: function () { return K; },
    manifest: function () { return M; },
    state: function () {
      var c = { home: 0, pause: 0, park: 0, start: 0, walk: 0, go: 0, fade: 0 };
      for (var i = 0; i < horses.length; i++) c[horses[i].state]++;
      return { live: live, mode: mode, paused: paused, horses: horses.length, walking: c.start + c.walk, going: c.go, states: c, faded: faded,
               countdown: { autoroam: cd.autoroam, started: cd.started, elapsed: cd.elapsed, cancelled: cd.cancelled, done: cd.done } };
    },
    horses: function () { return horses; },
    perf: function (reset) { var p = { frames: perf.frames, ms: perf.ms, max: perf.max }; if (reset) perf = { frames: 0, ms: 0, max: 0 }; return p; }
  };

  if (!window.HZ_ROAM_MANUAL) {
    var go = function () { try { init(); } catch (e) { /* never break the page for a flourish */ } };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go);
    else go();
  }
})();
