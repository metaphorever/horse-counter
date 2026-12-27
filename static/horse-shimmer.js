/* Phase 2.4 — famous-horse shimmer (Fancy view only, progressive enhancement).
 *
 * The base SVG horse (no-JS) already renders + carries a gold glow on famous
 * horses. This adds the moving light sweep ACROSS THE WHOLE silhouette: a single
 * gradient (one shared coordinate space) masked to the horse shape, overlaid on
 * the chip. If JS is off, or motion is reduced, horses still render fine — they
 * just don't sweep. Clover approved "JS as a treat."
 *
 * The mask is a copy of the chip's own horse_svg() markup (macros.html), so it
 * follows whatever pose that chip was given (2.5.1 varies it per render).
 *
 * Idles (2.5.2): horse-idle.js fires hz-idle-start / hz-idle-end on a chip as
 * it moves. The band hides while the horse moves, and on end the mask is
 * rebuilt from the chip's new <use> refs, so it's never stale past one idle.
 * This script needs no other knowledge of idles.
 */
(function () {
  if (!document.body.classList.contains('view-fancy')) return;
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  if (!document.querySelector('.horse-sprite')) return;

  var n = 0;

  function maskParts(chip) {
    // white copies (currentColor -> #fff via style) of exactly the parts this
    // chip renders, same layout, so the sweep is clipped to its silhouette.
    var copy = chip.querySelector('.hz').cloneNode(true);
    var parts = copy.querySelectorAll('use, rect');
    for (var i = 0; i < parts.length; i++) {
      parts[i].removeAttribute('class');
      parts[i].setAttribute('style', 'color:#fff;fill:#fff');
    }
    return copy.innerHTML;
  }

  function enhance(chip) {
    if (chip.querySelector('.hz-shine')) return;
    var w = chip.clientWidth;
    if (!w) return;
    var id = 'hz' + (++n);
    var flip = chip.classList.contains('rev') ? ' scaleX(-1)' : '';
    var svg =
      '<svg class="hz-shine" aria-hidden="true" overflow="visible" ' +
        'style="position:absolute;left:0;top:50%;width:100%;height:26px;' +
        'transform:translateY(-40%)' + flip + ';overflow:visible;pointer-events:none;' +
        'z-index:0;mix-blend-mode:screen">' +
        '<defs>' +
          '<linearGradient id="' + id + 'g" x1="0" y1="0" x2="1" y2="0">' +
            '<stop offset=".42" stop-color="#fff" stop-opacity="0"/>' +
            '<stop offset=".5" stop-color="#fff" stop-opacity=".55"/>' +
            '<stop offset=".58" stop-color="#fff" stop-opacity="0"/>' +
          '</linearGradient>' +
          '<mask id="' + id + 'm">' + maskParts(chip) + '</mask>' +
        '</defs>' +
        // the mask sits on a still group; the band inside it slides across
        // (CSS animation .hz-shine-band in style.css — not SMIL, see there)
        '<g mask="url(#' + id + 'm)">' +
          '<rect class="hz-shine-band" x="0" y="-46" width="' + w + '" height="130" ' +
            'fill="url(#' + id + 'g)"/>' +
        '</g>' +
      '</svg>';
    chip.insertAdjacentHTML('beforeend', svg);
  }

  function shineOf(e) {
    var chip = e.target && e.target.closest ? e.target.closest('.poem-horse.famous-horse') : null;
    return chip ? { chip: chip, shine: chip.querySelector('.hz-shine') } : null;
  }
  document.addEventListener('hz-idle-start', function (e) {
    var s = shineOf(e);
    if (s && s.shine) s.shine.style.visibility = 'hidden';
  });
  document.addEventListener('hz-idle-end', function (e) {
    var s = shineOf(e);
    if (!s) return;
    try {
      if (!s.shine) { enhance(s.chip); return; }
      var mask = s.shine.querySelector('mask');
      if (mask) mask.innerHTML = maskParts(s.chip);  // keep the band, so the sweep doesn't jump
      s.shine.style.visibility = '';
    } catch (err) { /* never break the page for a flourish */ }
  });

  // Skips chips that already have a band, so it's safe to call again after
  // adding chips (pasture.html does, on scroll). Undefined when this script
  // bailed out above: check before calling.
  window.__shimmer = function (root) {
    var chips = root.querySelectorAll('.poem-horse.famous-horse');
    for (var i = 0; i < chips.length; i++) {
      try { enhance(chips[i]); } catch (e) { /* never break the page for a flourish */ }
    }
  };
  window.__shimmer(document);
})();
