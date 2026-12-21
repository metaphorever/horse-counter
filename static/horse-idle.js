/* Phase 2.5.2 — idle animations, "Poem Formation" (Fancy poem permalinks only).
 *
 * Every so often one horse swishes its tail, dips its head to graze, or shifts
 * its weight onto another hoof. Each idle is a short run of baked frames: this
 * script only changes which sprite group a chip's <use> layers point at. The
 * frames and the manifest come from templates/_horse_idle_sprite.html, which the
 * posing harness bakes (prototypes/horse-posing-harness.html, Idle mode); the
 * poses a horse can rest in come from templates/_horse_sprite.html (data-pool /
 * data-weight), the same pool the server picks from.
 *
 * Every idle starts and ends on a standing-pool pose, so between idles a horse is
 * exactly a 2.5.1 horse. No JS, reduced motion or print: the server-rendered
 * static poses stand as they are.
 *
 *   - only horses on screen idle (IntersectionObserver), at most knobs.maxMoving
 *     at once;
 *   - the frame timer runs only while a horse is moving, and stops while the tab
 *     is hidden;
 *   - each chip gets hz-idle-start / hz-idle-end events (horse-shimmer.js hides
 *     and rebuilds the famous band on them);
 *   - suspend(chip) / resume(chip) (2.5.3): horse-roam.js takes a horse while it
 *     walks; a suspended horse is never idled.
 *
 * The harness drives this same file (window.HZ_IDLE_MANUAL = true, then
 * hzIdle.init()), so what is approved there is what ships.
 */
(function () {
  'use strict';

  // Which <use> is which layer, read once from horse_svg()'s markup (macros.html).
  var LAYERS = { ff: /-ff$/, hf: /-hf$/, hn: /-hn$/, fn: /-fn$/, tl: /^#hz-tl-/, hd: /^#hz-hd-/ };
  var LEGS = ['ff', 'hf', 'hn', 'fn'];
  // Used only when the manifest leaves a knob out.
  var DEFAULTS = {
    fps: 12, gapMin: 6.5, gapMax: 20, maxMoving: 4, weights: { tail: 5, graze: 2, shift: 3 },
    tailHold: 2, swishMax: 3, nibbles: 3, grazeLinger: 6, stepPause: 3
  };

  var mql = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
  var M = null, K = null, POOL = null, horses = [], moving = 0, io = null;
  var wakeTimer = 0, frameTimer = 0, nextFrameAt = 0, hiddenAt = 0;
  var live = false, paused = false, stopped = false, force = false;

  function now() { return performance.now(); }
  function rand(a, b) { return a + Math.random() * (b - a); }
  function pick(w) {
    var keys = Object.keys(w), total = 0, i;
    for (i = 0; i < keys.length; i++) total += Math.max(0, +w[keys[i]] || 0);
    if (!total) return null;
    var r = Math.random() * total;
    for (i = 0; i < keys.length; i++) if ((r -= Math.max(0, +w[keys[i]] || 0)) < 0) return keys[i];
    return keys[keys.length - 1];
  }
  function emit(h, name, detail) {
    try { h.chip.dispatchEvent(new CustomEvent(name, { bubbles: true, detail: detail })); } catch (e) { /* old browser */ }
  }
  function poseText(p) { return p.stance + ' ' + p.head + ' ' + p.tail; }

  function readManifest() {
    var el = document.getElementById('hz-idle-manifest');
    if (!el) return null;
    try { return JSON.parse(el.textContent); } catch (e) { return null; }
  }
  // The standing pool, as the server sees it: <g id="hz-st-square" data-pool="stance" data-weight="2">
  function readPool() {
    var pool = { stance: {}, head: {}, tail: {} };
    var gs = document.querySelectorAll('.horse-sprite [data-pool]');
    for (var i = 0; i < gs.length; i++) {
      var kind = gs[i].getAttribute('data-pool');
      if (pool[kind]) pool[kind][gs[i].id.replace(/^hz-(st|hd|tl)-/, '')] = parseFloat(gs[i].getAttribute('data-weight')) || 0;
    }
    return pool;
  }
  function knobs(over) {
    var k = {}, src = [DEFAULTS, (M && M.knobs) || {}, over || {}];
    for (var s = 0; s < src.length; s++) for (var key in src[s]) if (Object.prototype.hasOwnProperty.call(src[s], key)) k[key] = src[s][key];
    k.weights = {};
    for (s = 0; s < src.length; s++) if (src[s].weights) for (key in src[s].weights) k.weights[key] = src[s].weights[key];
    return k;
  }

  function adopt(chip) {
    var svg = chip.querySelector('.hz');
    if (!svg) return null;
    var p = (svg.getAttribute('data-pose') || '').split(/\s+/);
    if (p.length !== 3 || !(p[0] in POOL.stance) || !(p[1] in POOL.head) || !(p[2] in POOL.tail)) return null;
    var uses = svg.querySelectorAll('use'), L = {};
    for (var i = 0; i < uses.length; i++) {
      var href = uses[i].getAttribute('href') || uses[i].getAttribute('xlink:href') || '';
      for (var k in LAYERS) if (!L[k] && LAYERS[k].test(href)) L[k] = uses[i];
    }
    for (k in LAYERS) if (!L[k]) return null;
    return { chip: chip, svg: svg, L: L, pose: { stance: p[0], head: p[1], tail: p[2] },
             visible: !io, next: 0, seq: null, i: 0, kind: null, to: null, from: null };
  }

  function setLayer(h, layer, id) { h.L[layer].setAttribute('href', '#' + id); }
  function applyPose(h, p) {
    for (var i = 0; i < LEGS.length; i++) setLayer(h, LEGS[i], 'hz-st-' + p.stance + '-' + LEGS[i]);
    setLayer(h, 'hd', 'hz-hd-' + p.head);
    setLayer(h, 'tl', 'hz-tl-' + p.tail);
    h.pose = { stance: p.stance, head: p.head, tail: p.tail };
    h.svg.setAttribute('data-pose', poseText(h.pose));
  }

  // ── Sequences: arrays of frames; a frame is {layer: sprite id} or null (hold) ──
  function frame(layer, id) { var f = {}; f[layer] = id; return f; }
  function hold(out, n) { for (var i = 0; i < n; i++) out.push(null); }

  function tailSeq(h) {
    var T = M.tails || { rest: 'hang', fwd: 'swish-fwd', back: 'swish-back' };
    var from = h.pose.tail, order = Math.random() < 0.5 ? [T.fwd, T.rest, T.back, T.rest] : [T.back, T.rest, T.fwd, T.rest];
    var pos = [], out = [], n = 1 + Math.floor(Math.random() * Math.max(1, K.swishMax));
    if (from !== T.rest) pos.push(T.rest);
    for (var i = 0; i < n; i++) pos.push.apply(pos, order);
    if (from !== T.rest) pos.push(from);
    for (i = 0; i < pos.length; i++) { out.push(frame('tl', 'hz-tl-' + pos[i])); hold(out, K.tailHold - 1); }
    return { seq: out, to: { stance: h.pose.stance, head: h.pose.head, tail: from } };
  }

  function grazeSeq(h) {
    var R = M.rungs, lad = M.ladder, nb = M.nibble || [];
    var a = R[h.pose.head], g = R.graze;
    if (a == null || g == null) return null;
    var to = pick(POOL.head);
    if (to == null || R[to] == null) to = h.pose.head;
    var out = [];
    function walk(x, y) { var s = y > x ? 1 : -1; for (var i = x + s; i !== y + s; i += s) out.push(frame('hd', lad[i])); }
    walk(a, g);
    hold(out, Math.round(K.grazeLinger / 2));
    var n = 1 + Math.floor(Math.random() * Math.max(1, K.nibbles));
    for (var i = 0; i < n && nb.length; i++) {
      for (var j = 0; j < nb.length; j++) { out.push(frame('hd', nb[j])); out.push(frame('hd', lad[g])); }
    }
    hold(out, K.grazeLinger);
    walk(g, R[to]);
    if (!out.length) return null;
    return { seq: out, to: { stance: h.pose.stance, head: to, tail: h.pose.tail } };
  }

  function shiftSeq(h, want) {
    var S = M.shifts || {}, options = {}, key;
    for (key in S) {
      var ab = key.split('>');
      if (ab[0] === h.pose.stance && (!want || ab[1] === want)) options[ab[1]] = want ? 1 : (POOL.stance[ab[1]] || 0);
    }
    var to = pick(options);
    if (!to) return null;
    var steps = S[h.pose.stance + '>' + to], out = [];
    for (var s = 0; s < steps.length; s++) {
      if (s) hold(out, K.stepPause);
      for (var k = 0; k < steps[s].frames.length; k++) out.push(frame(steps[s].leg, steps[s].frames[k]));
    }
    return { seq: out, to: { stance: to, head: h.pose.head, tail: h.pose.tail } };
  }

  var BUILD = { tail: tailSeq, graze: grazeSeq, shift: function (h, o) { return shiftSeq(h, o && o.to); } };

  function start(h, kind, opts) {
    var b = BUILD[kind] && BUILD[kind](h, opts);
    if (!b && kind !== 'tail') { kind = 'tail'; b = tailSeq(h); }  // e.g. no shift from this stance
    if (!b || !b.seq.length) return false;
    h.seq = b.seq; h.i = 0; h.kind = kind; h.to = b.to; h.from = h.pose;
    moving++;
    emit(h, 'hz-idle-start', { kind: kind, from: h.from, to: h.to, frames: h.seq.length });
    runFrames();
    return true;
  }
  function finish(h) {
    var kind = h.kind, from = h.from;
    applyPose(h, h.to);  // the last frame already shows it; this also writes data-pose
    h.seq = null; h.kind = null; h.to = null; h.from = null;
    moving--;
    schedule(h);
    emit(h, 'hz-idle-end', { kind: kind, from: from, pose: h.pose });
    if (h.suspended && h.onFree) { var cb = h.onFree; h.onFree = null; cb(); }  // horse-roam.js was waiting
  }

  // ── Timing ──────────────────────────────────────────────────────────────────
  function schedule(h, first) {
    h.next = now() + (first ? rand(1, K.gapMax) : rand(K.gapMin, Math.max(K.gapMin, K.gapMax))) * 1000;
  }
  function wake() {
    clearTimeout(wakeTimer); wakeTimer = 0;
    if (!live || paused) return;
    var t = now(), soonest = Infinity;
    for (var i = 0; i < horses.length; i++) {
      var h = horses[i];
      if (h.seq || !h.visible || h.suspended) continue;
      if (!h.next) schedule(h, true);
      if (h.next <= t && !stopped) {
        if (moving >= K.maxMoving) h.next = t + rand(1000, 3000);
        else if (start(h, pick(K.weights) || 'tail')) continue;
        else schedule(h);
      }
      soonest = Math.min(soonest, h.next);
    }
    if (soonest < Infinity && !stopped) wakeTimer = setTimeout(wake, Math.max(40, soonest - t));
  }
  function runFrames() {
    if (frameTimer || paused || !moving) return;
    nextFrameAt = now();
    frameTimer = setTimeout(step, 0);
  }
  function step() {
    frameTimer = 0;
    if (paused) return;
    for (var i = 0; i < horses.length; i++) {
      var h = horses[i];
      if (!h.seq) continue;
      var f = h.seq[h.i++];
      if (f) for (var layer in f) setLayer(h, layer, f[layer]);
      if (h.i >= h.seq.length) finish(h);
    }
    if (!moving) { wake(); return; }
    nextFrameAt += 1000 / Math.max(1, K.fps);
    var d = nextFrameAt - now();
    if (d < -250) { nextFrameAt = now(); d = 0; }  // fell far behind (a stalled tab): don't race to catch up
    frameTimer = setTimeout(step, Math.max(0, d));
  }

  function onVisibility() {
    if (!live) return;
    if (document.hidden) {
      paused = true; hiddenAt = now();
      clearTimeout(wakeTimer); clearTimeout(frameTimer); wakeTimer = frameTimer = 0;
    } else if (paused) {
      paused = false;
      var d = now() - hiddenAt;
      for (var i = 0; i < horses.length; i++) if (!horses[i].seq && horses[i].next) horses[i].next += d;
      runFrames(); wake();
    }
  }
  function onMotionPref() {
    if (!live || force) return;
    stopped = !!mql.matches;  // no new idles; horses already moving finish
    if (!stopped) wake();
  }

  // ── Public ──────────────────────────────────────────────────────────────────
  function stop() {
    if (io) { io.disconnect(); io = null; }
    clearTimeout(wakeTimer); clearTimeout(frameTimer); wakeTimer = frameTimer = 0;
    for (var i = 0; i < horses.length; i++) if (horses[i].seq) { applyPose(horses[i], horses[i].to); horses[i].seq = null; }
    horses = []; moving = 0; live = false; paused = false; stopped = false;
  }
  // opts.force: run even with reduced motion (harness preview only); opts.knobs: overrides.
  function init(opts) {
    opts = opts || {};
    stop();
    force = !!opts.force;
    if (!force && mql && mql.matches) return false;
    if (!document.body || !document.body.classList.contains('view-fancy')) return false;
    M = readManifest();
    if (!M || !M.ladder || !document.querySelector('.horse-sprite')) return false;
    POOL = readPool();
    K = knobs(opts.knobs);
    if ('IntersectionObserver' in window) {
      io = new IntersectionObserver(function (entries) {
        for (var i = 0; i < entries.length; i++) {
          var h = entries[i].target._hzIdle;
          if (h) h.visible = entries[i].isIntersecting;
        }
        wake();
      });
    }
    var chips = document.querySelectorAll('.poem-horse');
    for (var i = 0; i < chips.length; i++) {
      var h = adopt(chips[i]);
      if (!h) continue;
      chips[i]._hzIdle = h;
      horses.push(h);
      if (io) io.observe(chips[i]);
    }
    if (!horses.length) { stop(); return false; }
    live = true;
    paused = !!document.hidden; hiddenAt = now();
    wake();
    return true;
  }
  // Play one idle now on this chip, past the cap and the schedule (harness buttons).
  function play(chip, kind, opts) {
    var h = chip && chip._hzIdle;
    if (!live || !h || h.seq || h.suspended) return false;
    return start(h, kind, opts);
  }
  // Roam Free (2.5.3): horse-roam.js takes a horse before it walks and hands it back
  // when it stands again. A suspended chip is never picked for an idle. If it's mid-idle,
  // the idle finishes first, so the horse is in a pool pose: cb runs then (or at once).
  function suspend(chip, cb) {
    var h = chip && chip._hzIdle;
    if (!h || !h.seq) { if (h) h.suspended = true; if (cb) cb(); return true; }
    h.suspended = true; h.onFree = cb || null;
    return false;
  }
  // Hand a chip back: its data-pose (a pool pose, written by horse-roam.js) is its pose now.
  function resume(chip) {
    var h = chip && chip._hzIdle;
    if (!h) return false;
    h.suspended = false; h.onFree = null;
    if (h.seq) return true;  // still finishing an idle: that ends in a pool pose by itself
    var p = (h.svg.getAttribute('data-pose') || '').split(/\s+/);
    if (POOL && p.length === 3 && p[0] in POOL.stance && p[1] in POOL.head && p[2] in POOL.tail) h.pose = { stance: p[0], head: p[1], tail: p[2] };
    schedule(h);
    wake();
    return true;
  }
  // Put a chip in a pool pose at once, cancelling its idle (harness).
  function setPose(chip, p) {
    var h = chip && chip._hzIdle;
    if (!h) return false;
    var was = h.seq ? h.kind : null;
    if (was) { h.seq = null; h.kind = null; moving--; }
    applyPose(h, p);
    if (was) emit(h, 'hz-idle-end', { kind: was, cancelled: true, pose: h.pose });
    return true;
  }

  document.addEventListener('visibilitychange', onVisibility);
  if (mql) {
    if (mql.addEventListener) mql.addEventListener('change', onMotionPref);
    else if (mql.addListener) mql.addListener(onMotionPref);
  }

  window.hzIdle = {
    init: init, stop: stop, play: play, setPose: setPose, suspend: suspend, resume: resume,
    knobs: function () { return K; },
    state: function () { return { live: live, moving: moving, horses: horses.length, paused: paused, stopped: stopped }; }
  };

  if (!window.HZ_IDLE_MANUAL) {
    var go = function () { try { init(); } catch (e) { /* never break the page for a flourish */ } };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', go);
    else go();
  }
})();
