"""
tools/render_cards.py - Make the image cards for published poems (Phase 2.7).

Run from repo root:
    python -m tools.render_cards                 every poem whose card is missing or out of date
    python -m tools.render_cards --dry-run       just count them
    python -m tools.render_cards --limit 10      the 10 newest of them
    python -m tools.render_cards -- <short_code> this one, even if it already has a card

(The -- matters: some short codes start with a dash.)

Safe to stop and re-run: finished cards are recorded one by one, so it carries on where it
left off. Exits 1 if any card failed.
"""

import argparse
import os
import sys
import threading
import time
import traceback
from contextlib import contextmanager

from image_card import (
    CARD_ART_VERSION, card_browser, delete_card_files, needs_card, one_at_a_time, record_error, render_card,
)
from poem_db import get_poem_by_short_code, list_card_versions, set_card_rendered

HARD_TIMEOUT_SECONDS = 90    # one card; normally 1-3s


@contextmanager
def _watchdog(code: str):
    """End the whole run if one card hangs, so it can't hold up the others forever."""
    timer = threading.Timer(HARD_TIMEOUT_SECONDS, _give_up, [code])
    timer.daemon = True
    timer.start()
    try:
        yield
    finally:
        timer.cancel()


def _give_up(code: str) -> None:
    print(f'[cards] {code}: stuck for {HARD_TIMEOUT_SECONDS}s, giving up', file=sys.stderr, flush=True)
    record_error(f'{code}: stuck for {HARD_TIMEOUT_SECONDS}s')
    os._exit(1)


def render_one(browser, code: str, only_if_needed: bool = False) -> bool:
    """Make one poem's card. False means it was skipped."""
    poem = get_poem_by_short_code(code)
    if not poem or poem['status'] != 'published':
        print(f'[cards] {code}: not a published poem, skipped', flush=True)
        return False
    if only_if_needed and not needs_card(poem):
        return False    # another run got to it first
    start = time.time()
    result = render_card(browser, poem)
    if not set_card_rendered(poem['id'], CARD_ART_VERSION, result['height']):
        delete_card_files(code)    # the poem was deleted while we were drawing it
        print(f'[cards] {code}: deleted meanwhile, card removed', flush=True)
        return False
    print(f"[cards] {code}: {result['width']}x{result['height']} in {time.time() - start:.1f}s", flush=True)
    return True


def main() -> int:
    try:
        return run()
    except Exception as e:
        record_error(_short(e))    # e.g. the browser is missing
        raise


def _short(e: Exception) -> str:
    """The error without Playwright's boxed advice."""
    return f'{type(e).__name__}: {e}'.split('\n')[0]


def run() -> int:
    parser = argparse.ArgumentParser(description='Make image cards for published poems')
    parser.add_argument('short_code', nargs='?', help='make this one card, even if it has one')
    parser.add_argument('--limit', type=int, help='make at most this many')
    parser.add_argument('--dry-run', action='store_true', help='count, but make nothing')
    args = parser.parse_args()

    if args.short_code:
        codes = [args.short_code]
    else:
        codes = [p['short_code'] for p in list_card_versions() if needs_card(p)][:args.limit]
    if args.dry_run or not codes:
        print(f'[cards] {len(codes)} to make')
        return 0

    if hasattr(os, 'nice'):
        os.nice(10)    # the site itself comes first

    if args.short_code:
        # Wait for our turn before opening a browser, so ten poems approved in a row
        # don't open ten at once.
        with one_at_a_time(), _watchdog(args.short_code), card_browser() as browser:
            if render_one(browser, args.short_code):
                record_error(None)
        return 0

    made, failed, error = 0, [], None
    with card_browser() as browser:
        for code in codes:
            try:
                with one_at_a_time(), _watchdog(code):
                    made += render_one(browser, code, only_if_needed=True)
            except Exception as e:
                failed.append(code)
                error = f'{code}: {_short(e)}'
                print(f'[cards] {code}: failed', file=sys.stderr)
                traceback.print_exc()
    if failed or made:
        record_error(f'{len(failed)} failed. Last: {error}' if failed else None)
    print(f'[cards] done: {made} made, {len(failed)} failed' + (f" ({', '.join(failed)})" if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
