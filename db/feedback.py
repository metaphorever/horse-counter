"""
db/feedback.py — Bug report / feedback helpers for poet.horse.
"""

import time

from db.conn import get_db


def create_feedback(
    message: str,
    user_id=None,
    contact: str = '',
    user_agent: str = '',
    spam_reason: str | None = None,
) -> dict:
    """Store a submission. spam_reason is set when the form's spam trap
    tripped ('honeypot', 'too-fast', 'no-token'); the row is kept so a
    false positive can be found under the Spam filter."""
    now = time.time()
    with get_db() as conn:
        conn.execute(
            """INSERT INTO feedback (user_id, contact, message, user_agent, created_at, spam_reason)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, contact[:200], message[:2000], user_agent[:300], now, spam_reason),
        )
        row = conn.execute(
            "SELECT * FROM feedback WHERE rowid = last_insert_rowid()"
        ).fetchone()
    return dict(row)


def set_github_url(feedback_id: int, url: str) -> None:
    with get_db() as conn:
        conn.execute(
            "UPDATE feedback SET github_issue_url = ? WHERE id = ?",
            (url, feedback_id),
        )


def get_feedback(feedback_id: int) -> dict | None:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM feedback WHERE id = ?", (feedback_id,)
        ).fetchone()
    return dict(row) if row else None


# show -> WHERE clause. Spam is kept out of Unread and All, and has its own view.
_SHOW_WHERE = {
    'unread': "WHERE f.read_at IS NULL AND f.spam_reason IS NULL",
    'all':    "WHERE f.spam_reason IS NULL",
    'spam':   "WHERE f.spam_reason IS NOT NULL",
}


def list_feedback(show: str = 'unread') -> list:
    where = _SHOW_WHERE.get(show, _SHOW_WHERE['unread'])
    with get_db() as conn:
        rows = conn.execute(f"""
            SELECT f.*, u.slug AS user_slug, u.display_name AS user_display_name
              FROM feedback f
              LEFT JOIN users u ON u.id = f.user_id
            {where}
            ORDER BY f.created_at DESC
        """).fetchall()
    return [dict(r) for r in rows]


def mark_read(feedback_id: int) -> None:
    with get_db() as conn:
        conn.execute(
            "UPDATE feedback SET read_at = ? WHERE id = ?",
            (time.time(), feedback_id),
        )


def set_spam(feedback_id: int, reason: str | None) -> None:
    """reason='admin' marks a message spam by hand. None un-marks it and
    puts it back in Unread, so a real message the trap caught gets read."""
    with get_db() as conn:
        if reason is None:
            conn.execute(
                "UPDATE feedback SET spam_reason = NULL, read_at = NULL WHERE id = ?",
                (feedback_id,),
            )
        else:
            conn.execute(
                "UPDATE feedback SET spam_reason = ? WHERE id = ?",
                (reason, feedback_id),
            )


def delete_feedback(feedback_id: int) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM feedback WHERE id = ?", (feedback_id,))


def count_unread() -> int:
    """Unread messages that aren't spam: the admin nav badge."""
    with get_db() as conn:
        return conn.execute(
            "SELECT COUNT(*) FROM feedback WHERE read_at IS NULL AND spam_reason IS NULL"
        ).fetchone()[0]
