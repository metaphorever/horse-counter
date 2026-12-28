"""
db/counter_posts.py - Counted posts and submissions for the horse counter.

A count starts as a 'draft'. Submitting makes it 'pending'. Sending it to Tumblr
goes through claim_for_sending(), so one post can't be sent twice. The statuses
are listed with the table in schema.sql.

Poem submissions are separate: see poem_submissions.py.
"""

import hashlib
import json
import secrets
import time

from config import COUNT_TTL_SECONDS, SENDING_STUCK_SECONDS
from db.conn import get_db

# Rows an admin can act on: waiting, or a send that never finished.
# Takes one parameter, _stuck_before().
_OPEN = "(status = 'pending' OR (status = 'sending' AND sending_at < ?))"


def _stuck_before() -> float:
    return time.time() - SENDING_STUCK_SECONDS


def text_hash(post_data: dict) -> str:
    """Fingerprint of a post's words, ignoring case, spacing and who posted it."""
    text  = ' '.join(item.get('text', '') for item in post_data.get('chain', []))
    words = ' '.join(text.lower().split())
    return hashlib.sha256(words.encode('utf-8', 'replace')).hexdigest() if words else ''


def _as_dict(row) -> dict:
    """Row -> the dict the routes and templates use."""
    post = dict(row)
    post['post_data']    = json.loads(post.pop('post_data_json'))
    post['stats']        = json.loads(post.pop('stats_json'))
    post['famous_tags']  = json.loads(post.pop('famous_tags_json'))
    post['edits']        = json.loads(post.pop('edits_json') or 'null')
    post['is_admin']     = bool(post['is_admin'])
    post['poem_title']   = post['post_data'].get('poem_title', '')
    post['maybe_posted'] = post['status'] == 'sending'
    return post


# ── Counting and submitting ───────────────────────────────────────────────────

def save_count(
    post_data:   dict,
    linked_html: str,
    stats:       dict,
    famous_tags: list,
    horse_count: int,
    is_admin:    bool = False,
) -> str:
    """Store a finished count as a draft and return its id. Clears out expired drafts."""
    now     = time.time()
    post_id = secrets.token_urlsafe(16)
    with get_db() as conn:
        conn.execute(
            "DELETE FROM counter_posts WHERE status = 'draft' AND created_at < ?",
            (now - COUNT_TTL_SECONDS,),
        )
        conn.execute(
            """INSERT INTO counter_posts
               (id, status, type, post_data_json, linked_html, stats_json, famous_tags_json,
                horse_count, source_post_id, text_hash, is_admin, created_at)
               VALUES (?, 'draft', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                post_id, 'text' if post_data.get('is_text_post') else 'url',
                json.dumps(post_data), linked_html, json.dumps(stats), json.dumps(famous_tags),
                horse_count, str(post_data.get('post_id') or ''), text_hash(post_data),
                int(is_admin), now,
            ),
        )
    return post_id


def submit_count(post_id: str, is_admin: bool, name: str, tumblr: str, edits: dict | None = None) -> bool:
    """Draft -> pending. True if it is on the list afterwards (a second click counts)."""
    now = time.time()
    with get_db() as conn:
        changed = conn.execute(
            """UPDATE counter_posts
                  SET status = 'pending', submitted_at = ?, is_admin = ?,
                      submitter_name = ?, submitter_tumblr = ?, edits_json = ?
                WHERE id = ? AND status = 'draft' AND created_at >= ?""",
            (now, int(is_admin), name, tumblr, json.dumps(edits) if edits else None, post_id, now - COUNT_TTL_SECONDS),
        ).rowcount
        if changed:
            return True
        row = conn.execute(
            "SELECT submitted_at FROM counter_posts WHERE id = ?", (post_id,)
        ).fetchone()
    return row is not None and row['submitted_at'] is not None


# ── Reading ───────────────────────────────────────────────────────────────────

def get_post(post_id: str) -> dict | None:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM counter_posts WHERE id = ?", (post_id,)).fetchone()
    return _as_dict(row) if row else None


def list_pending() -> list[dict]:
    """Newest first. Includes sends that never finished, with maybe_posted set."""
    with get_db() as conn:
        rows = conn.execute(
            f"""SELECT * FROM counter_posts WHERE {_OPEN}
                ORDER BY COALESCE(submitted_at, created_at) DESC""",
            (_stuck_before(),),
        ).fetchall()
    return [_as_dict(r) for r in rows]


PAGE_SIZE = 50


def list_done(status: str, page: int = 1) -> tuple[list[dict], bool]:
    """One page of 'posted' or 'rejected' items, latest first, and whether there are more."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM counter_posts WHERE status = ?
                ORDER BY COALESCE(resolved_at, submitted_at, created_at) DESC, id
                LIMIT ? OFFSET ?""",
            (status, PAGE_SIZE + 1, (page - 1) * PAGE_SIZE),
        ).fetchall()
    return [_as_dict(r) for r in rows[:PAGE_SIZE]], len(rows) > PAGE_SIZE


def count_waiting() -> int:
    with get_db() as conn:
        return conn.execute(
            f"SELECT COUNT(*) FROM counter_posts WHERE {_OPEN}", (_stuck_before(),)
        ).fetchone()[0]


def count_done(status: str) -> int:
    with get_db() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM counter_posts WHERE status = ?", (status,)
        ).fetchone()[0]


def find_repeats(post: dict) -> list[dict]:
    """Other submissions or posts of the same Tumblr post, or of the same words. Latest first."""
    with get_db() as conn:
        rows = conn.execute(
            """SELECT * FROM counter_posts
                WHERE id != ? AND status != 'draft'
                  AND ((source_post_id != '' AND source_post_id = ?)
                       OR (text_hash != '' AND text_hash = ?))
                ORDER BY COALESCE(resolved_at, submitted_at, created_at) DESC LIMIT 3""",
            (post['id'], post['source_post_id'], post['text_hash']),
        ).fetchall()
    return [_as_dict(r) for r in rows]


# ── Sending ───────────────────────────────────────────────────────────────────

def claim_for_sending(post_id: str, action: str, edits: dict | None = None) -> bool:
    """
    Reserve a post before sending it. Only one caller gets True, and only that
    caller may send. Every claim must end in mark_posted() or put_back(), unless
    nobody knows whether Tumblr took it: then leave it, and it returns to the list
    after SENDING_STUCK_SECONDS with a warning.
    """
    with get_db() as conn:
        return conn.execute(
            f"""UPDATE counter_posts
                   SET status = 'sending', sending_at = ?, tumblr_action = ?,
                       edits_json = COALESCE(?, edits_json)
                 WHERE id = ? AND (status = 'draft' OR {_OPEN})""",
            (time.time(), action, json.dumps(edits) if edits else None,
             post_id, _stuck_before()),
        ).rowcount == 1


def mark_posted(post_id: str, tumblr_post_id: str) -> None:
    with get_db() as conn:
        conn.execute(
            """UPDATE counter_posts
                  SET status = 'posted', resolved_at = ?, sending_at = NULL, tumblr_post_id = ?
                WHERE id = ? AND status = 'sending'""",
            (time.time(), tumblr_post_id, post_id),
        )


def put_back(post_id: str) -> None:
    """Tumblr refused: return the post to where it was before the claim."""
    with get_db() as conn:
        conn.execute(
            """UPDATE counter_posts
                  SET status = CASE WHEN submitted_at IS NULL THEN 'draft' ELSE 'pending' END,
                      sending_at = NULL, tumblr_action = NULL
                WHERE id = ? AND status = 'sending'""",
            (post_id,),
        )


def reject_post(post_id: str) -> bool:
    with get_db() as conn:
        return conn.execute(
            f"""UPDATE counter_posts
                   SET status = 'rejected', resolved_at = ?, sending_at = NULL, tumblr_action = NULL
                 WHERE id = ? AND {_OPEN}""",
            (time.time(), post_id, _stuck_before()),
        ).rowcount == 1


def restore_post(post_id: str) -> bool:
    """Posted or rejected -> pending, so it can be sent (again)."""
    with get_db() as conn:
        return conn.execute(
            """UPDATE counter_posts
                  SET status = 'pending', submitted_at = COALESCE(submitted_at, ?),
                      resolved_at = NULL, tumblr_action = NULL, tumblr_post_id = NULL
                WHERE id = ? AND status IN ('posted', 'rejected')""",
            (time.time(), post_id),
        ).rowcount == 1


def delete_post(post_id: str) -> bool:
    """Forget a posted or rejected item. Doesn't touch Tumblr."""
    with get_db() as conn:
        return conn.execute(
            "DELETE FROM counter_posts WHERE id = ? AND status IN ('posted', 'rejected')",
            (post_id,),
        ).rowcount == 1
