"""
tools/check_tumblr_queue.py - What does Tumblr tell us about the queue? (Phase 2.8)

Run from repo root, on the server:
    python -m tools.check_tumblr_queue

Read-only: it changes nothing on Tumblr. Prints field names, counts and planned times,
never post text or login details.
"""

import os
import time
from collections import Counter

PAGE = 20
MAX_PAGES = 50


def _load_env() -> None:
    """The service gets .env from systemd; a command run by hand doesn't."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.env')
    try:
        with open(path, encoding='utf-8') as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        return
    for line in lines:
        key, eq, value = line.strip().partition('=')
        if eq and not key.startswith('#'):
            os.environ.setdefault(key.strip(), value.strip().strip('"\''))


def _time(value) -> str:
    try:
        return time.strftime('%Y-%m-%d %H:%M', time.localtime(int(value)))
    except (TypeError, ValueError):
        return repr(value)[:40]


def _counts_in(blog: dict) -> dict:
    """Numbers whose name suggests the queue, drafts or scheduling."""
    return {k: v for k, v in blog.items()
            if any(w in k.lower() for w in ('queue', 'draft', 'sched')) and isinstance(v, (int, float))}


def main() -> None:
    _load_env()
    from auth import TumblrManager
    from config import TUMBLR_BLOG_NAME as blog

    tumblr = TumblrManager()
    if not tumblr.authenticated:
        print('Not connected to Tumblr, so there is nothing to check.')
        return

    def ask(endpoint, **params) -> dict:
        response = (tumblr.make_request(endpoint, 'GET', params or None) or {}).get('response')
        return response if isinstance(response, dict) else {}

    print('blog/info numbers:', _counts_in(ask(f'blog/{blog}/info').get('blog') or {}) or 'none')
    mine = [b for b in (ask('user/info').get('user') or {}).get('blogs') or [] if b.get('name') == blog]
    print('user/info numbers:', _counts_in(mine[0]) if mine else 'blog not listed')

    posts, ids = [], set()
    for page in range(MAX_PAGES):
        batch = ask(f'blog/{blog}/posts/queue', offset=page * PAGE, limit=PAGE).get('posts') or []
        fresh = [p for p in batch if p.get('id') not in ids]
        ids.update(p.get('id') for p in fresh)
        posts += fresh
        if len(fresh) < PAGE:
            print(f'pages read: {page + 1}; last page had {len(batch)} posts, {len(fresh)} of them new')
            break
    else:
        print(f'stopped at {MAX_PAGES} pages')
    print('posts in the queue:', len(posts))
    if not posts:
        return

    print('fields on the first post:', ', '.join(sorted(posts[0])))
    for name in ('state', 'queued_state'):
        print(f'{name}:', dict(Counter(str(p.get(name, 'MISSING')) for p in posts)))
    planned = [p['scheduled_publish_time'] for p in posts if p.get('scheduled_publish_time')]
    print(f'posts with scheduled_publish_time: {len(planned)} of {len(posts)}')
    if planned:
        print('  first three:', ', '.join(map(_time, planned[:3])))
        print('  last one:', _time(planned[-1]), '· latest of all:', _time(max(planned)))


if __name__ == '__main__':
    main()
