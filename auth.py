"""
auth.py - Tumblr OAuth2 PKCE authentication

Handles token storage, refresh, and API requests.
Tokens are kept in TOKEN_FILE (JSON on disk), so they survive restarts and
both gunicorn workers can use them.
"""

import base64
import hashlib
import json
import os
import secrets
import time
from contextlib import contextmanager
from typing import Optional, Tuple

import requests
from flask import session

from config import (
    TUMBLR_CONSUMER_KEY,
    TUMBLR_CONSUMER_SECRET,
    TUMBLR_REDIRECT_URI,
    TOKEN_FILE,
)

try:
    import fcntl
except ImportError:      # Windows: no lock, one person testing
    fcntl = None


@contextmanager
def _token_lock():
    """Only one worker at a time may change the login."""
    if fcntl is None:
        yield
        return
    with open(TOKEN_FILE + '.lock', 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def _refusal(r) -> str:
    """Tumblr's reason for saying no, in one line."""
    try:
        answer = r.json()
        error  = (answer.get('errors') or [{}])[0]
        reason = error.get('detail') or error.get('title') or answer.get('meta', {}).get('msg')
    except Exception:
        reason = None
    return f"Tumblr said no: {str(reason or 'no reason given')[:200].rstrip('.')} ({r.status_code})."


class TumblrManager:
    """
    One per gunicorn worker. The workers share one login through TOKEN_FILE: Tumblr may
    retire the old refresh token each time it issues a new one, so only one worker
    refreshes at a time, and the others pick up the result from the file.
    """

    def __init__(self):
        self.access_token:     str   = ''
        self.refresh_token:    str   = ''
        self.token_expires_at: float = 0
        self._connected:       bool  = False
        self._refused_token:   str   = ''    # a refresh token Tumblr turned down
        self._check_login()

    @property
    def authenticated(self) -> bool:
        """We have a login that Tumblr hasn't turned down."""
        if not self._connected:
            self._load_tokens()    # another worker may have reconnected since
        return self._connected

    # ── Token persistence ─────────────────────────────────────────────────────

    def _load_tokens(self) -> None:
        """Use the login in TOKEN_FILE, unless it is the one Tumblr turned down."""
        try:
            with open(TOKEN_FILE) as f:
                tokens = json.load(f)
        except FileNotFoundError:
            return
        except Exception as e:
            print(f"Token load error: {e}")
            return
        access, refresh = tokens.get('access_token') or '', tokens.get('refresh_token') or ''
        if not access or (refresh and refresh == self._refused_token):
            return
        if (tokens.get('expires_at') or 0) < self.token_expires_at:
            return    # ours is newer: saving it must have failed
        self.access_token     = access
        self.refresh_token    = refresh
        self.token_expires_at = tokens.get('expires_at') or 0
        self._connected       = True

    def _save_tokens(self, access_token: str, refresh_token: str, expires_in: int) -> None:
        """Call inside _token_lock()."""
        self.access_token     = access_token
        self.refresh_token    = refresh_token or self.refresh_token
        self.token_expires_at = time.time() + expires_in
        self._connected       = True
        tmp = TOKEN_FILE + '.tmp'
        try:
            # Swapped in whole, so another worker never reads half a file
            with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f:
                json.dump({
                    'access_token':  self.access_token,
                    'refresh_token': self.refresh_token,
                    'expires_at':    self.token_expires_at,
                }, f)
            os.replace(tmp, TOKEN_FILE)
        except Exception as e:
            print(f"Token save error: {e}")

    # ── Token refresh ─────────────────────────────────────────────────────────

    def _refresh(self) -> bool:
        """
        Get a fresh access token, from the file if another worker already has one.
        False if we couldn't. Only a clear no from Tumblr disconnects us: a timeout or
        an outage leaves the login as it is, to try again next time.
        """
        with _token_lock():
            old = self.access_token
            self._load_tokens()
            if self.access_token != old and time.time() < self.token_expires_at - 300:
                return True
            if not self.refresh_token:
                self._connected = False
                return False
            try:
                r = requests.post(
                    'https://api.tumblr.com/v2/oauth2/token',
                    data={
                        'grant_type':    'refresh_token',
                        'refresh_token': self.refresh_token,
                        'client_id':     TUMBLR_CONSUMER_KEY,
                        'client_secret': TUMBLR_CONSUMER_SECRET,
                    },
                    timeout=10,
                )
                d = r.json() if r.status_code == 200 else {}
            except Exception as e:
                print(f"Token refresh error: {e}")
                return False
            if d.get('access_token'):
                self._save_tokens(
                    d['access_token'], d.get('refresh_token'), d.get('expires_in') or 3600)
                return True
            print(f"Token refresh returned {r.status_code}")
            if r.status_code in (400, 401):
                self._refused_token = self.refresh_token
                self._connected = False
            return False

    def _check_login(self) -> None:
        """At startup: find out now, not at the first post, if Tumblr has dropped the login."""
        self._load_tokens()
        if self._connected:
            self.make_request('user/info')

    # ── API request ───────────────────────────────────────────────────────────

    def make_request(
        self,
        endpoint: str,
        method:   str  = 'GET',
        data:     dict = None,
        _retry:   bool = True,
    ) -> Optional[dict]:
        """
        Return Tumblr's answer, or None if we couldn't ask. A GET that Tumblr refuses is
        None too; a refused POST returns {'refused': why}.
        A POST that Tumblr may have acted on without telling us returns
        {'no_answer': True}, so the caller doesn't blindly send it again.
        """
        if not self.authenticated:
            return None

        # Proactively refresh if token expires within 5 minutes
        if time.time() > self.token_expires_at - 300:
            self._refresh()
            if not self._connected:
                return None

        try:
            headers = {'Authorization': f'Bearer {self.access_token}'}
            url = f'https://api.tumblr.com/v2/{endpoint}'

            if method == 'GET':
                r = requests.get(url, headers=headers, params=data, timeout=10)
            else:
                r = requests.post(url, headers=headers, json=data, timeout=10)

            if r.status_code == 401:
                if _retry and self._refresh():
                    return self.make_request(endpoint, method, data, _retry=False)
                return None

            if r.status_code in (200, 201):
                return r.json()

            print(f"API {method} {endpoint} returned {r.status_code}: {r.text[:200]}")
            if method == 'GET':
                return None
            if r.status_code >= 500:
                return {'no_answer': True}
            return {'refused': _refusal(r)}

        except requests.exceptions.ConnectTimeout as e:
            print(f"API request never reached Tumblr: {e}")
            return None
        except Exception as e:
            print(f"API request error: {e}")
            return None if method == 'GET' else {'no_answer': True}

    # ── OAuth2 PKCE flow ──────────────────────────────────────────────────────

    def get_auth_url(self) -> Optional[str]:
        try:
            code_verifier = (
                base64.urlsafe_b64encode(secrets.token_bytes(32))
                .decode()
                .rstrip('=')
            )
            code_challenge = (
                base64.urlsafe_b64encode(
                    hashlib.sha256(code_verifier.encode()).digest()
                )
                .decode()
                .rstrip('=')
            )
            state = secrets.token_urlsafe(16)

            session['code_verifier'] = code_verifier
            session['oauth_state']   = state

            import urllib.parse
            params = {
                'client_id':             TUMBLR_CONSUMER_KEY,
                'response_type':         'code',
                'scope':                 'basic write offline_access',
                'redirect_uri':          TUMBLR_REDIRECT_URI,
                'state':                 state,
                'code_challenge':        code_challenge,
                'code_challenge_method': 'S256',
            }
            return 'https://www.tumblr.com/oauth2/authorize?' + urllib.parse.urlencode(params)
        except Exception as e:
            print(f"get_auth_url error: {e}")
            return None

    def exchange_code(
        self, code: str, code_verifier: str
    ) -> Tuple[Optional[str], Optional[str], int]:
        try:
            r = requests.post(
                'https://api.tumblr.com/v2/oauth2/token',
                data={
                    'grant_type':    'authorization_code',
                    'code':          code,
                    'redirect_uri':  TUMBLR_REDIRECT_URI,
                    'code_verifier': code_verifier,
                    'client_id':     TUMBLR_CONSUMER_KEY,
                    'client_secret': TUMBLR_CONSUMER_SECRET,
                },
                timeout=10,
            )
            if r.status_code == 200:
                d = r.json()
                return (
                    d.get('access_token'),
                    d.get('refresh_token'),
                    d.get('expires_in', 3600),
                )
        except Exception as e:
            print(f"exchange_code error: {e}")
        return None, None, 0

    def complete_auth(self, code: str, code_verifier: str) -> bool:
        access, refresh, expires_in = self.exchange_code(code, code_verifier)
        if not access:
            return False
        with _token_lock():
            self._save_tokens(access, refresh, expires_in)
        self.make_request('user/info')
        return self.authenticated
