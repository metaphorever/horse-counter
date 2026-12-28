"""
queue_handler.py - Building post bodies and posting to Tumblr

Counted posts go through counter_send.py, which calls send_post().
Poem cross-posts call submit_post().

Posting strategy:
- Normal reblog:  POST /blog/{blog}/post/reblog  (legacy v1 endpoint, still works)
- Fallback post:  POST /blog/{blog}/post          (text post, used when no reblog key)
- Text-only post: POST /blog/{blog}/post          (for ask replies / standalone)
"""

from dataclasses import dataclass
from typing import Dict, Any

from config import TUMBLR_BLOG_NAME


# ── Tag assembly ──────────────────────────────────────────────────────────────

def assemble_tags(
    default_tags:  list,
    optional_tags: list,
    custom_tags:   str,
    seo_tags:      list = None,
) -> str:
    """Combine all tag sources into a comma-separated string, dropping repeats."""
    tags = list(default_tags) + list(optional_tags)
    if custom_tags:
        extras = [t.strip() for t in custom_tags.split(',') if t.strip()]
        tags.extend(extras)
    if seo_tags:
        tags.extend(seo_tags)
    seen, unique = set(), []
    for tag in tags:
        if tag.lower() not in seen:
            seen.add(tag.lower())
            unique.append(tag)
    return ','.join(unique)


# ── HTML assembly ─────────────────────────────────────────────────────────────

def build_post_body(
    prefix:      str,
    linked_html: str,
    middle:      str,
    suffix:      str,
) -> str:
    """Assemble the final HTML body for a post."""
    parts = [prefix, f'<blockquote>{linked_html}</blockquote>']
    if middle.strip():
        parts.append(middle)
    parts.append(suffix)
    return ''.join(parts)


# ── Posting ───────────────────────────────────────────────────────────────────

def _post_state(action: str) -> str:
    return {'post': 'published', 'queue': 'queue', 'draft': 'draft'}.get(action, 'queue')


def _api_ok(result) -> bool:
    """Return True if the Tumblr API response indicates success."""
    if not result:
        return False
    if result.get('meta', {}).get('status') in (200, 201):
        return True
    if result.get('status') in (200, 201):
        return True
    if result.get('response', {}).get('id'):
        return True
    return False


@dataclass
class SendResult:
    ok:             bool
    error:          str  = ''
    unclear:        bool = False   # no clear answer: Tumblr may have posted it
    tumblr_post_id: str  = ''


def _to_result(result) -> SendResult:
    if _api_ok(result):
        response = result.get('response') or {}
        return SendResult(True, tumblr_post_id=str(response.get('id_string') or response.get('id') or ''))
    if result is None:
        return SendResult(False, error="Couldn't reach Tumblr, or its login has run out.")
    if result.get('refused'):
        return SendResult(False, error=result['refused'])
    # Neither a refusal nor a clear yes
    return SendResult(False, unclear=True, error=(
        "Tumblr didn't give a clear answer, so this may have posted. "
        "Check Tumblr before sending it again."))


def submit_post(
    draft:      Dict[str, Any],
    action:     str,
    body:       str,
    tags:       str,
    make_request,           # TumblrManager.make_request
) -> tuple[bool, str]:
    """
    Submit a poem cross-post to Tumblr.
    Returns (success: bool, error_message: str).
    """
    post_data = {
        **draft.get('post_data', {}),
        'is_text_post': draft.get('is_text_post', False),
        'is_fallback':  draft.get('is_fallback', False),
    }
    result = send_post(post_data, action, body, tags, make_request)
    return result.ok, result.error


def send_post(
    post_data:  Dict[str, Any],
    action:     str,
    body:       str,
    tags:       str,
    make_request,
) -> SendResult:
    """Send one post to Tumblr: a reblog if we can, otherwise a text post."""
    state = _post_state(action)

    # Standalone text, or a post fetched without a reblog key
    if post_data.get('is_text_post') or post_data.get('is_fallback'):
        return _create_text_post(make_request, body, tags, state)

    post_id    = post_data.get('post_id', '')
    reblog_key = post_data.get('reblog_key', '')
    if not post_id or not reblog_key:
        # Missing reblog key — fall back to text post and note the issue
        print(f"Warning: missing reblog key for post {post_id}, creating text post")
        return _create_text_post(make_request, body, tags, state)

    return _create_reblog(make_request, post_id, reblog_key, body, tags, state)


def _create_reblog(
    make_request,
    post_id:    str,
    reblog_key: str,
    body:       str,
    tags:       str,
    state:      str,
) -> SendResult:
    """
    Reblog using the v1 /post/reblog endpoint.
    This endpoint still works as of 2024 and is the correct way to reblog
    with a comment via the API (NPF reblog via /posts requires extra steps).
    """
    data = {
        'id':         post_id,
        'reblog_key': reblog_key,
        'comment':    body,
        'state':      state,
        'tags':       tags,
    }
    result = make_request(f'blog/{TUMBLR_BLOG_NAME}/post/reblog', 'POST', data)
    return _to_result(result)


def _create_text_post(
    make_request,
    body:  str,
    tags:  str,
    state: str,
    title: str = '',
) -> SendResult:
    data = {
        'type':  'text',
        'state': state,
        'title': title,
        'body':  body,
        'tags':  tags,
    }
    result = make_request(f'blog/{TUMBLR_BLOG_NAME}/post', 'POST', data)
    return _to_result(result)
