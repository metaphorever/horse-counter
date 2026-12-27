/* Fits a poem onto an image card (Phase 2.7). Runs only inside image_card.py's
   headless browser, never on the site.

   Scale to fit: the poem is as large as it can be (up to maxZoom) with every line whole.
   Below minZoom the names get hard to read, so from there long lines wrap and a long
   poem loses lines from the end. Never cuts through a horse. Safe to call again after
   the layout changes: each call starts from the full poem. */
(function () {
  const card = document.querySelector('.card');
  const body = document.querySelector('.card-body');
  const poem = document.querySelector('.card-poem');
  const more = document.querySelector('.card-more');
  const full = poem.innerHTML;

  window.fitCard = function ({ maxHeight, minZoom, maxZoom }) {
    poem.innerHTML = full;
    poem.style.zoom = 1;
    poem.classList.remove('wraps');
    card.classList.remove('is-cut');
    card.style.minHeight = '';

    const pad = getComputedStyle(body);
    const roomW = body.clientWidth - parseFloat(pad.paddingLeft) - parseFloat(pad.paddingRight);
    const roomH = () => maxHeight - parseFloat(pad.paddingTop) - parseFloat(pad.paddingBottom)
      - document.querySelector('.card-head').offsetHeight
      - document.querySelector('.card-foot').offsetHeight - more.offsetHeight;
    const box = () => poem.getBoundingClientRect();
    const tooTall = () => box().height > roomH() + 0.5;
    const tooWide = () => box().width > roomW + 0.5;

    const natural = box();
    let zoom = Math.min(maxZoom, roomW / natural.width, roomH() / natural.height);
    zoom = Math.max(minZoom, zoom);
    poem.style.zoom = zoom;
    // Text widths don't scale perfectly evenly; step down if rounding tipped it over.
    while (zoom > minZoom && (tooWide() || tooTall())) {
      zoom = Math.max(minZoom, zoom - 0.01);
      poem.style.zoom = zoom;
    }
    if (tooWide()) poem.classList.add('wraps');

    let cutLines = 0, cutHorses = 0;
    if (tooTall()) {
      card.classList.add('is-cut');   // first, so the note's own height is counted
      const last = () => poem.lastElementChild;
      while (poem.children.length > 1 && (tooTall() || !last().children.length)) {
        last().remove();
        cutLines++;
      }
      // One line, still too tall: drop horses from its end.
      while (tooTall() && last().children.length > 1) {
        last().lastElementChild.remove();
        cutHorses++;
      }
    }
    // Whole pixels, or a sliver of grass shows under the footer.
    const height = Math.ceil(card.getBoundingClientRect().height);
    card.style.minHeight = height + 'px';
    return {
      zoom: +zoom.toFixed(3), wraps: poem.classList.contains('wraps'), cutLines, cutHorses,
      height, overflow: tooTall() || tooWide(),
    };
  };
})();
