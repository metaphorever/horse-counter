"""
tumblr_queue.py - How full the Tumblr queue is, for the counter's admin pages.

Tumblr has no single answer for this. blog/info counts queued and scheduled posts
together, so we read the queue itself, a page at a time. The result is kept in
admin_settings, where both gunicorn workers can use it.
"""

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from config import TUMBLR_BLOG_NAME
from db.admin_settings import get_setting, set_setting

KEEP_SECONDS  = 600     # ask Tumblr again after 10 minutes
RETRY_SECONDS = 60      # after a failure, don't make the next page load wait too
PAGE          = 20      # the most Tumblr gives at once
MAX_POSTS     = 1000    # Tumblr's own limit for a queue

_KEY = 'tumblr_queue_numbers'


def queue_line(tumblr, refresh: bool = False) -> str:
    """'182 queued · 3 scheduled · about 181 days of runway', asking Tumblr if needed."""
    now     = time.time()
    numbers = _saved()
    recent  = now - numbers.get('at', 0) < KEEP_SECONDS
    failed  = now - numbers.get('failed_at', 0) < RETRY_SECONDS
    if refresh or not (recent or failed):
        fresh = _ask_tumblr(tumblr)
        numbers = fresh or {**numbers, 'failed_at': now}
        failed  = not fresh
        set_setting(_KEY, json.dumps(numbers))
    if 'queued' not in numbers:
        return "Tumblr isn't answering, so there are no queue numbers right now."
    line = _describe(numbers, now)
    if failed:
        line += f" (from {_ago(now - numbers['at'])}; Tumblr isn't answering)"
    return line


def note_queued() -> None:
    """Count a post we just queued, so the number moves before the next look at Tumblr."""
    numbers = _saved()
    if 'queued' in numbers:
        numbers['queued'] += 1
        set_setting(_KEY, json.dumps(numbers))


def _saved() -> dict:
    try:
        numbers = json.loads(get_setting(_KEY) or '{}')
    except ValueError:
        return {}
    return numbers if isinstance(numbers, dict) else {}


def _ask_tumblr(tumblr) -> dict | None:
    """Read the whole queue. None if any part of it is missing: half a count is worse than an old one."""
    def ask(endpoint, params=None) -> dict | None:
        response = (tumblr.make_request(endpoint, 'GET', params) or {}).get('response')
        return response if isinstance(response, dict) else None

    # First and alone, so a login that needs refreshing is refreshed once
    info  = ask(f'blog/{TUMBLR_BLOG_NAME}/info')
    total = ((info or {}).get('blog') or {}).get('queue')
    if not isinstance(total, int):
        return None

    posts = {}
    pool  = ThreadPoolExecutor(5)
    try:
        for page in pool.map(
            lambda offset: ask(f'blog/{TUMBLR_BLOG_NAME}/posts/queue', {'offset': offset, 'limit': PAGE}),
            range(0, min(total, MAX_POSTS), PAGE),
        ):
            if page is None or not isinstance(page.get('posts'), list):
                return None
            posts.update((post.get('id'), post) for post in page['posts'])
    finally:
        pool.shutdown(cancel_futures=True)

    # Scheduled posts have a date of their own, which can be months past the end of the queue
    queued = [p for p in posts.values() if p.get('queued_state') != 'scheduled']
    times  = [p.get('scheduled_publish_time') for p in queued]
    return {
        'queued':    len(queued),
        'scheduled': len(posts) - len(queued),
        'last':      max(times) if times and all(isinstance(t, int) for t in times) else None,
        'at':        time.time(),
    }


def _describe(numbers: dict, now: float) -> str:
    parts = [f"{numbers['queued']} queued", f"{numbers['scheduled']} scheduled"]
    if not numbers['queued']:
        parts.append('no runway: the queue is empty')
    elif numbers.get('last'):
        days = round((numbers['last'] - now) / 86400)
        if days < 1:
            parts.append('less than a day of runway')
        else:
            parts.append(f"about {days} day{'s' if days != 1 else ''} of runway")
    return ' · '.join(parts)


def _ago(seconds: float) -> str:
    minutes = max(round(seconds / 60), 1)
    if minutes < 60:
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    then = datetime.fromtimestamp(time.time() - seconds)
    return f'{then.day} {then:%b %H:%M}'
