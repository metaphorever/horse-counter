"""
bluesky.py — Bluesky (AT Protocol) connector for cross-posting poems.

App-password auth (not OAuth). Set BLUESKY_HANDLE + BLUESKY_APP_PASSWORD in the
environment; the app password is a Bluesky "App Password" (Settings → App
Passwords), never the account's main password, and lives only in the VPS env.

Two shapes of post:
  * With an image card (Phase 2.7), the usual one: byline hook + permalink + reach
    hashtags, and the card as the picture. The whole poem goes in the picture's
    description (alt text), since that is the only copy a screen reader can read.
  * Without one: byline hook + as much of the poem as fits the 300-char limit
    (whole-horse truncation) + hashtags + an external link card to the permalink.
    A poem hidden on the site has no public page, so it gets no link card.
A Bluesky post can hold pictures or a link card, not both. Adult poems carry a
self-label either way.
"""

import time
from typing import List, Optional, Tuple

from config import BLUESKY_HANDLE, BLUESKY_APP_PASSWORD

# Re-login if the cached session is older than this (seconds).
_SESSION_TTL = 3600

# Bluesky's hard limit is 300 graphemes. We budget to 290 and count codepoints
# (len) — identical for Latin horse names, and the 10-char margin absorbs the
# grapheme gap for anything unusual rather than pulling in a grapheme dep. 2.3.
_TEXT_BUDGET = 290
_TRUNC = '[…]'        # "[…]" truncation marker
_HEADER_SEP = '\n\n'       # blank line between header and poem sample
_TAG_SEP = '\n\n'          # blank line between poem and the hashtag line
_ALT_LIMIT = 2000          # longest picture description Bluesky's own apps allow


def _compose_body(header: str, line_horses: List[List[str]], tag_render: str) -> str:
    """Header + as much of the poem as fits the budget, whole horses only.

    Lines are kept whole; if the poem overflows, append a […] marker. If even
    the first line won't fit whole, cut it at a horse boundary (the last shown
    line ends the poem partway). `tag_render` is the rendered hashtag line whose
    length must be reserved here so the connector can append it within budget.
    """
    tag_block = (_TAG_SEP + tag_render) if tag_render else ''
    remaining = _TEXT_BUDGET - len(header) - len(_HEADER_SEP) - len(tag_block)

    lines = [' '.join(h for h in horses if h) for horses in line_horses if any(horses)]
    if not lines or remaining <= 0:
        return header  # nothing fits; header + card carry the post

    def fit(budget: int):
        out, used = [], 0
        for ln in lines:
            add = len(ln) + (1 if out else 0)   # +1 for the joining '\n'
            if used + add <= budget:
                out.append(ln)
                used += add
            else:
                return out, True
        return out, False

    fitted, truncated = fit(remaining)
    if truncated:
        fitted, _ = fit(remaining - len('\n' + _TRUNC))

    if not fitted:
        # Degenerate: first line too long alone — cut it at a horse boundary.
        budget_d = remaining - len('\n' + _TRUNC)
        parts, used = [], 0
        for disp in line_horses[0]:
            add = len(disp) + (1 if parts else 0)
            if used + add <= budget_d:
                parts.append(disp)
                used += add
            else:
                break
        fitted = [' '.join(parts)] if parts else []
        truncated = True

    body = header + _HEADER_SEP + '\n'.join(fitted)
    if truncated:
        body += '\n' + _TRUNC
    return body


def compose_alt(intro: str, line_horses: List[List[str]], link_url: str) -> str:
    """Picture description: who and what, then the whole poem, line by line (an
    empty line is a stanza break). Too long: stop after a whole line, or a whole
    horse if the first line alone is too long, and point to the permalink."""
    text = intro + '\n\n' + '\n'.join(' '.join(line) for line in line_horses).strip('\n')
    if len(text) <= _ALT_LIMIT:
        return text
    ending = f'\n{_TRUNC}\nFull poem: {link_url}'
    text = text[:_ALT_LIMIT - len(ending) + 1]
    cut = text.rfind('\n')
    if cut <= len(intro) + 1:      # not even one whole line fits
        cut = _last_horse_break(line_horses, len(intro) + 2, len(text) - 1)
    return text[:cut].rstrip() + ending


def _last_horse_break(line_horses: List[List[str]], start: int, limit: int) -> int:
    end = start
    for name in next(line for line in line_horses if line):
        step = end + len(name) + (1 if end > start else 0)
        if step > limit:
            break
        end = step
    return end


class BlueskyManager:
    """Mirrors TumblrManager's shape (an `authenticated` flag + a post method).

    Login is lazy: we only talk to Bluesky on the first dispatch, so a missing
    `atproto` install or bad creds can't break app startup. `authenticated`
    reports whether both creds are configured; a genuine login failure surfaces
    as the error string from `post_poem`.
    """

    def __init__(self):
        self._client = None
        self._logged_in_at = 0.0
        self.authenticated = bool(BLUESKY_HANDLE and BLUESKY_APP_PASSWORD)

    def _client_session(self):
        """Return a logged-in atproto Client, re-using the session within TTL."""
        if self._client is not None and (time.time() - self._logged_in_at) < _SESSION_TTL:
            return self._client
        from atproto import Client, Request  # lazy import keeps the dep optional at boot
        client = Client(request=Request(timeout=15))    # the default 5s is tight for a picture
        client.login(BLUESKY_HANDLE, BLUESKY_APP_PASSWORD)
        self._client = client
        self._logged_in_at = time.time()
        return client

    def post_poem(
        self,
        header: str,
        line_horses: List[List[str]],
        tags: List[str],
        link_url: str,
        link_title: str,
        link_desc: str = '',
        self_label: Optional[str] = None,
        image_path: Optional[str] = None,
        image_alt: str = '',
        image_size: Optional[Tuple[int, int]] = None,
    ) -> Tuple[bool, Optional[str]]:
        """Post a poem, as a picture if `image_path` is given. Returns (ok, err).

        `header` is the byline hook, `line_horses` the poem as per-line horse
        displays (sampled here to fit Bluesky's limit), `tags` the reach hashtags
        (rendered as tappable facets), `self_label` an optional moderation label
        (e.g. 'sexual'). `image_size` is (width, height) in pixels: cards vary in
        height, and without it Bluesky crops tall ones in the feed. If the picture
        can't be sent, nothing is posted, so Retry can try again.
        """
        if not self.authenticated:
            return False, 'Bluesky not configured (BLUESKY_HANDLE / BLUESKY_APP_PASSWORD)'
        try:
            from atproto import client_utils, models
            client = self._client_session()

            builder = client_utils.TextBuilder()
            if image_path:
                builder.text(header + _HEADER_SEP)
                builder.link(link_url.removeprefix('https://'), link_url)
            else:
                tag_render = ' '.join('#' + t for t in tags)
                builder.text(_compose_body(header, line_horses, tag_render))
            if tags:
                builder.text(_TAG_SEP)
                for i, tag in enumerate(tags):
                    if i:
                        builder.text(' ')
                    builder.tag('#' + tag, tag)

            if image_path:
                with open(image_path, 'rb') as f:
                    blob = client.upload_blob(f.read()).blob
                embed = models.AppBskyEmbedImages.Main(images=[models.AppBskyEmbedImages.Image(
                    image=blob,
                    alt=image_alt,
                    aspect_ratio=models.AppBskyEmbedDefs.AspectRatio(
                        width=image_size[0], height=image_size[1]) if image_size else None,
                )])
            elif not link_url:
                embed = None
            else:
                embed = models.AppBskyEmbedExternal.Main(
                    external=models.AppBskyEmbedExternal.External(
                        uri=link_url,
                        title=link_title or 'A poem on poet.horse',
                        description=link_desc or '',
                    )
                )
            labels = None
            if self_label:
                labels = models.ComAtprotoLabelDefs.SelfLabels(
                    values=[models.ComAtprotoLabelDefs.SelfLabel(val=self_label)]
                )
            record = models.AppBskyFeedPost.Record(
                created_at=client.get_current_time_iso(),
                text=builder.build_text(),
                facets=builder.build_facets(),
                embed=embed,
                langs=['en'],
                labels=labels,
            )
            client.app.bsky.feed.post.create(client.me.did, record)
            return True, None
        except Exception as e:
            # Drop the cached session so the next attempt re-logs in cleanly.
            self._client = None
            return False, str(e) or repr(e)    # some library errors have no message
