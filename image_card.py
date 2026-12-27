"""
image_card.py - Turns a poem into pictures (Phase 2.7).

Three files per poem, in data/cards/:
    <short_code>.jpg      the Bluesky image
    <short_code>.png      the download
    <short_code>-og.jpg   the link preview (1200x630)

Run it through `python -m tools.render_cards`, never inside a web request: a render takes
a second or more and there are only two web workers. The page is built here and handed to
the headless browser directly. The browser never contacts poet.horse or anyone else, so a
render can't get stuck waiting on the site it is running beside.
"""

import mimetypes
import os
import subprocess
import sys
import time
from contextlib import contextmanager
from typing import Dict, List, Optional

from jinja2 import Environment, FileSystemLoader

from config import BASE_DIR

try:
    import fcntl
except ImportError:      # Windows: no lock, one person testing
    fcntl = None

# ── TUNE HERE ─────────────────────────────────────────────────────────────────
CARD_ART_VERSION = 2       # add 1 when the horses or the card design change, then
                           # run tools.render_cards to rebuild every card
CARD_WIDTH       = 1000    # pictures come out at twice these sizes
CARD_MIN_HEIGHT  = 600
CARD_MAX_HEIGHT  = 1400
CARD_ZOOM        = (0.8, 2.0)    # smallest and largest the horses may get
OG_SIZE          = (1200, 630)   # comes out at exactly this size
OG_ZOOM          = (1.0, 2.0)
JPEG_QUALITY     = 85
# Text sizes and spacing: static/card.css
# ──────────────────────────────────────────────────────────────────────────────

CARDS_DIR   = os.path.join(BASE_DIR, 'data', 'cards')
_ERROR_FILE = os.path.join(CARDS_DIR, '.last-error')
_STATIC_DIR = os.path.join(BASE_DIR, 'static')
_ORIGIN     = 'http://card.invalid'    # never resolves; exists only inside _serve()
_TIMEOUT_MS = 20_000

_env = Environment(loader=FileSystemLoader(os.path.join(BASE_DIR, 'templates')), autoescape=True)


def card_paths(short_code: str) -> Dict[str, str]:
    base = os.path.join(CARDS_DIR, short_code)
    return {'jpg': base + '.jpg', 'png': base + '.png', 'og': base + '-og.jpg'}


def delete_card_files(short_code: str) -> None:
    for path in card_paths(short_code).values():
        try:
            os.remove(path)
        except FileNotFoundError:
            pass


def card_file(poem: Dict, kind: str) -> Optional[str]:
    """Path of a finished picture ('jpg', 'png' or 'og'), or None. Published poems only."""
    if poem.get('status') != 'published' or not poem.get('card_version'):
        return None
    path = card_paths(poem['short_code'])[kind]
    return path if os.path.isfile(path) else None


def needs_card(poem: Dict) -> bool:
    """True if the card was never made, is out of date, or its files are gone."""
    return ((poem['card_version'] or 0) < CARD_ART_VERSION
            or not all(os.path.isfile(p) for p in card_paths(poem['short_code']).values()))


def record_error(message: Optional[str]) -> None:
    """Keep the latest failure for the Cross-post page (the server log isn't readable). None clears it."""
    try:
        if message is None:
            if os.path.exists(_ERROR_FILE):
                os.remove(_ERROR_FILE)
            return
        os.makedirs(CARDS_DIR, exist_ok=True)
        with open(_ERROR_FILE, 'w', encoding='utf-8') as f:
            f.write(time.strftime('%b %d %H:%M: ') + message.strip()[:600])
    except OSError as e:
        print(f'[cards] could not record an error: {e}', file=sys.stderr)


def last_error() -> Optional[str]:
    try:
        with open(_ERROR_FILE, encoding='utf-8') as f:
            return f.read() or None
    except OSError:
        return None


def start_render(short_code: Optional[str] = None) -> bool:
    """
    Start tools.render_cards in the background and return at once: one poem, or every missing
    or outdated card. Never raises, because a missing card must not stop a poem publishing.
    Whatever doesn't get made here is picked up by the next run without a short code.
    """
    cmd = [sys.executable, '-m', 'tools.render_cards']
    if short_code:
        cmd += ['--', short_code]    # -- because a short code can start with a dash
    try:
        subprocess.Popen(cmd, cwd=BASE_DIR, stdin=subprocess.DEVNULL)    # failures: see last_error()
        return True
    except OSError as e:
        print(f'[cards] could not start a render: {e}', file=sys.stderr)
        record_error(f'could not start the card maker: {e}')
        return False


def _trim_blank_lines(lines: List[list]) -> List[list]:
    """Blank lines at either end of a poem leave big gaps on a card."""
    full = [i for i, line in enumerate(lines) if line]
    return lines[full[0]:full[-1] + 1] if full else []


def card_html(poem: Dict) -> str:
    return _env.get_template('poem_card.html').render(
        poem=poem,
        title=poem.get('title') or 'A horse poem',
        lines=_trim_blank_lines(poem['lines']),
    )


def _serve(route, html: str) -> None:
    """Answer every request the card page makes, from memory or static/. Block the rest."""
    url = route.request.url.split('?')[0]
    if url == _ORIGIN + '/':
        route.fulfill(body=html, content_type='text/html; charset=utf-8')
        return
    if url.startswith(_ORIGIN + '/static/'):
        path = os.path.join(_STATIC_DIR, *url[len(_ORIGIN + '/static/'):].split('/'))
        if os.path.isfile(path):
            route.fulfill(path=path, content_type=mimetypes.guess_type(path)[0] or 'application/octet-stream')
            return
    route.abort()


@contextmanager
def card_browser():
    """One headless browser. Costs nothing when no cards are being made."""
    from playwright.sync_api import sync_playwright    # only the render process needs it
    with sync_playwright() as pw:
        browser = pw.chromium.launch(timeout=_TIMEOUT_MS)
        try:
            yield browser
        finally:
            browser.close()


@contextmanager
def one_at_a_time():
    """Poems published together take turns, instead of rendering at once on a small server."""
    if fcntl is None:
        yield
        return
    os.makedirs(CARDS_DIR, exist_ok=True)
    with open(os.path.join(CARDS_DIR, '.lock'), 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def render_card(browser, poem: Dict) -> Dict:
    """
    Make all three pictures of `poem`. Returns the size in pixels of the .jpg/.png, plus how
    each layout was fitted. Raises if anything went wrong, leaving any earlier card in place.
    Call it inside one_at_a_time().
    """
    os.makedirs(CARDS_DIR, exist_ok=True)
    paths = card_paths(poem['short_code'])
    html = card_html(poem)
    page = browser.new_page(viewport={'width': CARD_WIDTH, 'height': CARD_MIN_HEIGHT},
                            device_scale_factor=2)
    try:
        page.set_default_timeout(_TIMEOUT_MS)
        page.route('**/*', lambda route: _serve(route, html))
        page.goto(_ORIGIN + '/', wait_until='load')

        fit = _lay_out(page, CARD_WIDTH, CARD_MIN_HEIGHT, CARD_MAX_HEIGHT, CARD_ZOOM)
        shots = {
            'jpg': page.screenshot(type='jpeg', quality=JPEG_QUALITY),
            'png': page.screenshot(type='png'),
        }
        page.evaluate("document.body.classList.add('card-og')")
        og_fit = _lay_out(page, OG_SIZE[0], OG_SIZE[1], OG_SIZE[1], OG_ZOOM)
        shots['og'] = page.screenshot(type='jpeg', quality=JPEG_QUALITY, scale='css')
    finally:
        page.close()

    # Write beside, then swap in, so nobody is ever served half a picture.
    for kind, data in shots.items():
        tmp = f'{paths[kind]}.{os.getpid()}.tmp'
        with open(tmp, 'wb') as f:
            f.write(data)
        os.replace(tmp, paths[kind])
    return {'width': CARD_WIDTH * 2, 'height': fit['height'] * 2, 'card': fit, 'og': og_fit}


def _lay_out(page, width: int, min_height: int, max_height: int, zoom: tuple) -> Dict:
    page.set_viewport_size({'width': width, 'height': min_height})
    page.evaluate(
        """async ([min, max]) => {
             document.body.style.setProperty('--card-min-h', min + 'px');
             document.body.style.setProperty('--card-max-h', max + 'px');
             await document.fonts.ready;
             if ([...document.fonts].some(f => f.status === 'error')) throw new Error('a card font did not load');
           }""", [min_height, max_height])
    fit = page.evaluate('opts => fitCard(opts)',
                        {'maxHeight': max_height, 'minZoom': zoom[0], 'maxZoom': zoom[1]})
    page.evaluate('() => document.fonts.ready.then(() => null)')    # in case cutting showed new text
    if fit['overflow']:
        raise RuntimeError(f'poem does not fit the card: {fit}')
    if fit['height'] != min_height:
        page.set_viewport_size({'width': width, 'height': fit['height']})
    return fit
