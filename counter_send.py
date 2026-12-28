"""
counter_send.py - Sending a counted post to Tumblr.

Every way of posting a count goes through send_count(). It builds the text and tags,
claims the post so it can't go out twice, and records what Tumblr said.
"""

import html
import re

from config import (
    OPTIONAL_TAGS, POST_SUFFIX, SEO_TAGS, build_default_tags, format_prefix,
)
from db.counter_posts import claim_for_sending, get_post, mark_posted, put_back
from poetry import POEM_SUFFIX, build_poem_tags, format_poem_prefix
from queue_handler import assemble_tags, build_post_body, send_post

ACTION_LABELS = {'post': 'posted', 'queue': 'queued on Tumblr', 'draft': 'saved as a Tumblr draft'}

LONG_POST_CHARS = 2500

MAYBE_POSTED = 'May have posted: check Tumblr before sending it again.'


# ── Text and tags ─────────────────────────────────────────────────────────────

def _attribution_html(name: str, tumblr: str) -> str:
    """'Submitted by …' line for the post, or '' if nobody is named."""
    if not name and not tumblr:
        return ''
    display = name or f'@{tumblr}'
    if tumblr:
        display = f'<a href="https://www.tumblr.com/{tumblr}">{display}</a>'
    return f'<p>Submitted by {display}</p>'


def auto_tags(post: dict) -> list[str]:
    """Optional tags that fit what is in the post."""
    post_data = post['post_data']
    all_text  = ' '.join(item.get('text', '') for item in post_data.get('chain', []))
    tags = []
    if re.search(r'\[{3}(?:IMAGE|GIF)', all_text):
        tags += ['horse image', 'image']
    if re.search(r'\[{3}GIF', all_text):
        tags.append('animated gif')
    if '[[[VIDEO]]]' in all_text:
        tags.append('video')
    if not re.search(r'\[{3}(?:IMAGE|GIF|VIDEO)', all_text):
        tags.append('text post')
    if re.search(r'\bhorse\b', all_text, re.IGNORECASE):
        tags.append('horse mention')
    if post_data.get('is_reply'):
        tags.append('reply')
    shown = html.unescape(re.sub(r'<[^>]+>', '', post['linked_html']))
    if len(shown.strip()) > LONG_POST_CHARS:
        tags.append('long post')
    return [t for t in OPTIONAL_TAGS if t in tags]   # same order as the review form


def default_fields(post: dict) -> dict:
    """What the review form holds before anyone edits it. A quick post sends exactly this."""
    count, name, tumblr = post['horse_count'], post['submitter_name'], post['submitter_tumblr']

    if post['type'] == 'poem':
        return {
            'pre': format_poem_prefix(count, post['poem_title'], name, tumblr),
            'mid': '',
            'suf': POEM_SUFFIX,
            'prefix_tags':   '',
            'tags_default':  [],
            'tags_optional': [],
            'tags_custom':   ','.join(build_poem_tags(count, name, tumblr, is_admin=post['is_admin'])),
        }

    density = post['stats'].get('horse_density', 0.0)
    # A reply counts only the reply, however long the chain it answers
    is_chain = post['post_data'].get('is_multi', False) and not post['post_data'].get('is_reply')
    return {
        'pre': format_prefix(count, is_chain, density),
        'mid': '',
        'suf': POST_SUFFIX,
        'credit_name':   name,
        'credit_tumblr': tumblr,
        'prefix_tags':   '' if post['is_admin'] else 'user submission',
        'tags_default':  build_default_tags(count, density),
        'tags_optional': auto_tags(post),
        'tags_custom':   ','.join(post['famous_tags']),
    }


def form_fields(post: dict) -> dict:
    """The review form's contents: the last edits if a send failed, else the defaults."""
    if not post['edits']:
        return default_fields(post)
    # Edits saved before the credit had its own boxes have it in 'mid' and 'prefix_tags'
    return {'credit_name': '', 'credit_tumblr': '', **post['edits']}


def _credit_tags(name: str, tumblr: str) -> list[str]:
    if not name and not tumblr:
        return []
    return [t for t in ('user submission', f'by {name}' if name else '', tumblr) if t]


# ── Sending ───────────────────────────────────────────────────────────────────

def send_count(post_id: str, action: str, tumblr, edits: dict | None = None) -> tuple[str, str]:
    """
    Send one counted post. tumblr: the site's TumblrManager. edits: the review form's
    fields, or None for a quick post.

    Returns (outcome, message):
      'sent'     Tumblr accepted it
      'refused'  Tumblr said no; the post is back where it was, edits kept
      'unclear'  no clear answer, so it may have posted; it isn't offered again at once
      'blocked'  not sent: already sent, being sent, rejected or expired
    """
    if action not in ACTION_LABELS:
        action = 'queue'
    post = get_post(post_id)
    if not post:
        return 'blocked', 'That count has expired. Please count the post again.'
    if not tumblr.authenticated:
        return 'refused', "Tumblr isn't connected, so this wasn't sent."

    # Build everything before claiming, so a bug here can't leave the post claimed
    fields = edits or form_fields(post)
    credit = (fields.get('credit_name', ''), fields.get('credit_tumblr', ''))
    body = build_post_body(fields['pre'], post['linked_html'],
                           _attribution_html(*credit) + fields['mid'], fields['suf'])
    tags = assemble_tags(
        default_tags=_credit_tags(*credit)
                     + [t.strip() for t in fields['prefix_tags'].split(',') if t.strip()]
                     + fields['tags_default'],
        optional_tags=fields['tags_optional'],
        custom_tags=fields['tags_custom'],
        seo_tags=SEO_TAGS,
    )

    if not claim_for_sending(post_id, action, edits):
        return 'blocked', _why_blocked(get_post(post_id))

    result = send_post(post['post_data'], action, body, tags, tumblr.make_request)
    if result.ok:
        mark_posted(post_id, result.tumblr_post_id)
        return 'sent', ACTION_LABELS[action]
    if result.unclear:
        return 'unclear', f'{result.error} It will be back under Pending in 5 minutes.'
    put_back(post_id)
    return 'refused', f'{result.error} Nothing was posted, and your edits are kept.'


def _why_blocked(post: dict | None) -> str:
    status = post['status'] if post else None
    if status == 'posted':
        done = ACTION_LABELS.get(post['tumblr_action'], 'sent')
        return f"This one was already {done}. It wasn't sent again."
    if status == 'sending':
        return ("This one is already being sent, so it wasn't sent twice. If Tumblr doesn't "
                "answer, it will be back under Pending in 5 minutes.")
    if status == 'rejected':
        return "This one was rejected, so it wasn't sent."
    return 'That count is no longer available, so nothing was sent.'
