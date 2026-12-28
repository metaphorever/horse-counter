"""
counter_import.py - One-time move of submissions.json into counter_posts (Phase 2.8).

Runs each time the site starts and does nothing once the file has been moved. The
file is only ever renamed, never changed or deleted. If anything about it looks
wrong, nothing is imported and /submissions shows a warning.

Remove this file, and its two uses in app.py, once Phase 2.8 has closed.
"""

import json
import os

from config import SUBMISSIONS_FILE
from db.conn import get_db
from db.counter_posts import text_hash
from matcher import clean_count_html

# Old status -> (status, tumblr_action). 'approved' was set when the review page was
# opened, so nobody knows whether those were posted.
_STATUSES = {
    'pending':  ('pending',  None),
    'rejected': ('rejected', None),
    'posted':   ('posted',   None),
    'approved': ('posted',   'opened'),
}

_error = ''   # why this worker couldn't import the file


def import_old_submissions() -> None:
    """Never raises: a bad file must not stop the site from starting."""
    global _error
    _error = ''
    try:
        count = _import()
        if count is not None:
            print(f"Moved {count} old submissions into the database")
    except Exception as e:
        _error = f'{type(e).__name__}: {e}'
        print(f"WARNING: submissions.json was not imported and is unchanged. {_error}")


def import_warning() -> str:
    """Why old submissions are missing, or ''. A file that is still there wasn't moved."""
    if not os.path.exists(SUBMISSIONS_FILE):
        return ''
    return _error or 'submissions.json is still there; restart the site to try again'


def _import() -> int | None:
    """Return how many submissions the file held, or None if there is nothing to do."""
    try:
        with open(SUBMISSIONS_FILE, encoding='utf-8') as f:
            data = json.load(f)
    except FileNotFoundError:
        return None

    # Exact shape only. Reading a damaged file as "no submissions" would lose them.
    if not isinstance(data, dict) or not isinstance(data.get('submissions'), list):
        raise ValueError('the file does not hold a list of submissions')
    rows = [_to_row(item) for item in data['submissions']]

    # Two workers may both get here. The second waits at BEGIN IMMEDIATE, then finds
    # every id already there and skips it.
    with get_db() as conn:
        conn.execute('BEGIN IMMEDIATE')
        conn.executemany(
            """INSERT INTO counter_posts
               (id, status, type, post_data_json, linked_html, stats_json, famous_tags_json,
                horse_count, source_post_id, text_hash, is_admin, submitter_name,
                submitter_tumblr, created_at, submitted_at, tumblr_action)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO NOTHING""",
            rows,
        )
        conn.execute('COMMIT')
        missing = [
            row[0] for row in rows
            if not conn.execute("SELECT 1 FROM counter_posts WHERE id = ?", (row[0],)).fetchone()
        ]
    if missing:
        raise RuntimeError(f'{len(missing)} submissions did not reach the database')

    _keep_as_backup()
    return len(rows)


def _to_row(item: dict) -> tuple:
    """One old submission as a table row. Raises if it isn't one."""
    if not isinstance(item, dict) or not isinstance(item.get('id'), str) or not item['id']:
        raise ValueError('an entry has no id')
    if item.get('status') not in _STATUSES:
        raise ValueError(f"entry {item['id']} has an unknown status")
    status, action = _STATUSES[item['status']]

    # Old items keep some facts beside the post; the table keeps them all with it.
    post_data = dict(item.get('post_data') or {})
    for key in ('is_text_post', 'is_fallback', 'poem_title'):
        if item.get(key):
            post_data.setdefault(key, item[key])

    submitted_at = float(item['submitted_at'])
    return (
        item['id'], status, item.get('type') or 'url',
        json.dumps(post_data), clean_count_html(item.get('linked_html', '')),
        json.dumps(item.get('stats') or {}), json.dumps(item.get('famous_tags') or []),
        int(item.get('horse_count') or 0), str(post_data.get('post_id') or ''),
        text_hash(post_data), int(bool(item.get('is_admin'))),
        item.get('submitter_name') or '', item.get('submitter_tumblr') or '',
        submitted_at, submitted_at, action,
    )


def _keep_as_backup() -> None:
    """Rename to submissions.json.imported, without replacing an earlier backup."""
    target, n = SUBMISSIONS_FILE + '.imported', 2
    while os.path.exists(target):
        target, n = f'{SUBMISSIONS_FILE}.imported-{n}', n + 1
    try:
        os.rename(SUBMISSIONS_FILE, target)
    except FileNotFoundError:
        pass   # the other worker renamed it first
