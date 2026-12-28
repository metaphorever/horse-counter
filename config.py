"""
config.py - Central configuration for Horse Counter
All env vars and constants live here. Never import from app.py.
"""

import os
import hashlib
import secrets

# ── Tumblr OAuth ──────────────────────────────────────────────────────────────
TUMBLR_CONSUMER_KEY    = os.environ.get('TUMBLR_CONSUMER_KEY', '')
TUMBLR_CONSUMER_SECRET = os.environ.get('TUMBLR_CONSUMER_SECRET', '')
TUMBLR_REDIRECT_URI    = os.environ.get(
    'TUMBLR_REDIRECT_URI',
    'https://horsecounterbot.pythonanywhere.com/callback'
)
TUMBLR_BLOG_NAME       = os.environ.get('TUMBLR_BLOG_NAME', 'counting-horses')

# ── Bluesky (AT Protocol) ─────────────────────────────────────────────────────
# App-password auth — set both in the VPS environment. BLUESKY_APP_PASSWORD is a
# Bluesky "App Password" (Settings → App Passwords), never the main password, and
# never committed to the repo.
BLUESKY_HANDLE       = os.environ.get('BLUESKY_HANDLE', '')
BLUESKY_APP_PASSWORD = os.environ.get('BLUESKY_APP_PASSWORD', '')

# ── App security ──────────────────────────────────────────────────────────────
# SECRET_KEY: used for Flask session signing.
# On PythonAnywhere set this as a stable env var so sessions survive restarts.
SECRET_KEY = os.environ.get('SECRET_KEY', secrets.token_hex(32))

# PINS: comma-separated SHA-256 hashes of allowed PINs.
# To add a PIN, compute sha256(pin_string).hexdigest() and append to the env var.
# Example env value: "abc123hash,def456hash"
# Helper: python3 -c "import hashlib; print(hashlib.sha256(b'mypin').hexdigest())"
_raw_pins = os.environ.get('APP_PINS', '').strip().strip('"\'')
VALID_PIN_HASHES = {p.strip().strip('"\'') for p in _raw_pins.split(',') if p.strip()}


def check_pin(pin: str) -> bool:
    """Return True if the given PIN matches any stored hash."""
    if not pin:
        return False
    pin_hash = hashlib.sha256(pin.encode()).hexdigest()
    return pin_hash in VALID_PIN_HASHES


# ── File paths ────────────────────────────────────────────────────────────────
BASE_DIR       = os.path.dirname(os.path.abspath(__file__))
TOKEN_FILE     = os.path.join(BASE_DIR, 'tumblr_tokens.json')
# Old submissions list, moved into the database at startup by counter_import.py
SUBMISSIONS_FILE = os.path.join(BASE_DIR, 'submissions.json')

# Dictionary: try new rich format first, fall back to legacy compressed format
HORSES_RICH_FILE      = os.path.join(BASE_DIR, 'data', 'horses.json.gz')
HORSES_LEGACY_FILE    = os.path.join(BASE_DIR, 'horses_compressed.json.gz')
HORSE_OVERRIDES_FILE  = os.path.join(BASE_DIR, 'data', 'horse_overrides.json')
FAMOUS_HORSES_FILE    = os.path.join(BASE_DIR, 'data', 'famous_horses.json')

# Hosted third-party static site, served at /howardthesis/. Uploaded to the VPS
# by SFTP, not committed (hosted/ is gitignored). Override with HOWARDTHESIS_DIR.
HOWARDTHESIS_DIR = os.environ.get(
    'HOWARDTHESIS_DIR', os.path.join(BASE_DIR, 'hosted', 'howard_thesis')
)

# ── Session ───────────────────────────────────────────────────────────────────
SESSION_LIFETIME_SECONDS = 86400  # 24 hours

# ── Horse counter ─────────────────────────────────────────────────────────────
COUNT_TTL_SECONDS     = 7 * 86400  # a count nobody submits or posts is deleted after 7 days
SENDING_STUCK_SECONDS = 300        # a send unfinished after 5 minutes may or may not have posted

# ── Post templates ────────────────────────────────────────────────────────────
POST_PREFIX_SINGLE = "<p><b>This post contains {count} horse{plural} ({density}% of the post)</b></p>"
POST_PREFIX_MULTI  = "<p><b>These posts contain {count} horse{plural} ({density}% of the post)</b></p>"
POST_SUFFIX = (
    "<p><small>Posts are selected by humans, processed automatically and queued "
    "to post. Click the links for more information about each horse. You can "
    "submit a link or text to be counted to my ask box or via DM or submit it via "
    "<a href=\"https://www.poet.horse/count\">the counter on poet.horse</a></small></p>"
)


def format_prefix(count: int, is_multi: bool, density: float = 0.0) -> str:
    plural = 's' if count != 1 else ''
    template = POST_PREFIX_MULTI if is_multi else POST_PREFIX_SINGLE
    return template.format(count=count, plural=plural, density=density)


# ── Tags ──────────────────────────────────────────────────────────────────────
COUNT_TAGS = [
    "how many horses?",
    "{count} horse{plural}",
    "{density}% horse",
]
SEO_TAGS = [
    "gimmick account",
    "counting-horses",
    "horseblr",
]
DEFAULT_TAGS = COUNT_TAGS + SEO_TAGS  # kept for any legacy callers

OPTIONAL_TAGS = [
    "request",
    "long post",
    "text post",
    "meme",
    "heritage post",
    "humor",
    "reply",
    "horse mention",
    "horse image",
    "image",
    "video",
    "animated gif",
    "art",
    "laugh rule",
    "informative",
    "vocabulary altering post",
    "lyrics",
    "poetry",
    "nsfw",
]

HORSE_EMOJIS = ["🐴", "🐎", "🏇", "🎠", "𓃗", "♞", "🥕", "🍎", "🦄"]


def get_horse_emoji(username: str) -> str:
    """Stable emoji for a username based on hash (not Python's randomised hash)."""
    if not username or username == 'unknown':
        return '🐴'
    # Use hashlib so result is stable across process restarts
    h = int(hashlib.md5(username.encode()).hexdigest(), 16)
    return HORSE_EMOJIS[h % len(HORSE_EMOJIS)]


def build_default_tags(count: int, density: float = 0.0) -> list[str]:
    plural = 's' if count != 1 else ''
    tags = []
    for t in COUNT_TAGS:
        t = t.replace('{count}', str(count))
        t = t.replace('{plural}', plural)
        t = t.replace('{density}', str(density))
        tags.append(t)
    return tags
