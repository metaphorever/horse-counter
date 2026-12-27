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

from image_card import CARD_ART_VERSION, card_browser, delete_card_files, render_card
from poem_db import get_poem_by_short_code, list_stale_card_codes, set_card_rendered

HARD_TIMEOUT_SECONDS = 90    # one card; normally 1-3s


def _give_up(code: str) -> None:
    print(f'[cards] {code}: stuck for {HARD_TIMEOUT_SECONDS}s, giving up', file=sys.stderr, flush=True)
    os._exit(1)


def render_one(browser, code: str) -> bool:
    """Make one poem's card. False means it was skipped."""
    poem = get_poem_by_short_code(code)
    if not poem or poem['status'] != 'published':
        print(f'[cards] {code}: not a published poem, skipped', flush=True)
        return False
    start = time.time()
    result = render_card(browser, poem)
    if not set_card_rendered(poem['id'], CARD_ART_VERSION, result['height']):
        delete_card_files(code)    # the poem was deleted while we were drawing it
        print(f'[cards] {code}: deleted meanwhile, card removed', flush=True)
        return False
    print(f"[cards] {code}: {result['width']}x{result['height']} in {time.time() - start:.1f}s", flush=True)
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description='Make image cards for published poems')
    parser.add_argument('short_code', nargs='?', help='make this one card, even if it has one')
    parser.add_argument('--limit', type=int, help='make at most this many')
    parser.add_argument('--dry-run', action='store_true', help='count, but make nothing')
    args = parser.parse_args()

    codes = [args.short_code] if args.short_code else list_stale_card_codes(CARD_ART_VERSION, args.limit)
    if args.dry_run or not codes:
        print(f'[cards] {len(codes)} to make')
        return 0

    made, failed = 0, []
    with card_browser() as browser:
        for code in codes:
            watchdog = threading.Timer(HARD_TIMEOUT_SECONDS, _give_up, [code])
            watchdog.daemon = True
            watchdog.start()
            try:
                made += render_one(browser, code)
            except Exception:
                failed.append(code)
                print(f'[cards] {code}: failed', file=sys.stderr)
                traceback.print_exc()
            finally:
                watchdog.cancel()
    print(f'[cards] done: {made} made, {len(failed)} failed' + (f" ({', '.join(failed)})" if failed else ''))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
