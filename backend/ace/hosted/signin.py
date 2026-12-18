"""Sign-in with OpenID Connect, and the sessions it gives (ADR 21).

The backend does the whole exchange: the browser is sent to the provider, comes
back with a code, and the backend trades the code for an ID token over TLS.
The browser is then given a session cookie and never sees a token.

The ID token's signature is not checked. It comes straight from the provider's
token endpoint over a TLS connection the backend made, which OpenID Connect
Core (3.1.3.7, step 6) accepts in place of the signature for this flow. Its
issuer, audience, expiry and nonce are checked.

Sessions and half-finished sign-ins are held in memory, so a restart signs
everyone out.
"""

import base64
import binascii
import hashlib
import json
import logging
import secrets
import time
from dataclasses import dataclass, field
from urllib.parse import urlencode, urlsplit

import httpx

from ace.hosted.config import SESSION_HOURS, Hosting

log = logging.getLogger(__name__)

SESSION_COOKIE = "__Host-ace_session"
SIGNIN_COOKIE = "__Host-ace_signin"
SESSION_SECONDS = SESSION_HOURS * 3600
SIGNIN_SECONDS = 600
# Half-finished sign-ins cost memory and need no account to start, so they are capped.
MAX_PENDING = 500
MAX_SESSIONS = 5000
TIMEOUT_SECONDS = 10


class SignInFailed(Exception):
    """Why a sign-in did not finish. The reason is logged, never shown in detail."""


@dataclass(frozen=True)
class User:
    id: str
    """The provider's own name for the person: the ID token's ``sub``."""
    email: str = ""

    @property
    def tag(self) -> str:
        """A short hash for the log. The email address is never logged."""
        return hashlib.sha256(self.id.encode()).hexdigest()[:8]


@dataclass
class Session:
    user: User
    expires: float


@dataclass
class Pending:
    """A sign-in the browser has been sent away to do."""

    nonce: str
    verifier: str
    expires: float


def _claims(token: str) -> dict:
    """The payload of an ID token. See the module's note on its signature."""
    try:
        payload = token.split(".")[1]
        decoded = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
        claims = json.loads(decoded)
    except (IndexError, ValueError, binascii.Error) as error:
        raise SignInFailed("the ID token could not be read") from error
    if not isinstance(claims, dict):
        raise SignInFailed("the ID token is not an object")
    return claims


class Provider:
    """The OpenID Connect provider: where to send people, and where to trade a code."""

    def __init__(self, hosting: Hosting, http: httpx.AsyncClient | None = None) -> None:
        self._hosting = hosting
        self._http = http or httpx.AsyncClient(timeout=TIMEOUT_SECONDS)
        self._authorize = self._token = ""

    async def _discover(self) -> None:
        if self._token:
            return
        url = f"{self._hosting.issuer}/.well-known/openid-configuration"
        try:
            response = await self._http.get(url)
            response.raise_for_status()
            found = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise SignInFailed(f"the provider's settings could not be read: {error}") from error
        named = found.get("issuer", "") if isinstance(found, dict) else ""
        if not isinstance(named, str) or named.rstrip("/") != self._hosting.issuer:
            raise SignInFailed("the provider's settings name another issuer")
        authorize, token = found.get("authorization_endpoint"), found.get("token_endpoint")
        for endpoint in (authorize, token):
            if not isinstance(endpoint, str) or urlsplit(endpoint).scheme != "https":
                raise SignInFailed("the provider's settings lack an https endpoint")
        self._authorize, self._token = authorize, token
        log.info("Sign-in: the provider's settings were read from %s", self._hosting.issuer)

    async def start(self) -> tuple[str, str, Pending]:
        """Where to send the browser, the state it will come back with, and what to keep."""
        await self._discover()
        state, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(3))
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        query = {
            "response_type": "code",
            "client_id": self._hosting.client,
            "redirect_uri": self._hosting.redirect_uri,
            "scope": "openid email",
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge.rstrip(b"=").decode(),
            "code_challenge_method": "S256",
        }
        pending = Pending(nonce, verifier, time.time() + SIGNIN_SECONDS)
        return f"{self._authorize}?{urlencode(query)}", state, pending

    async def finish(self, code: str, pending: Pending) -> User:
        """Trade the code for an ID token, and check the token is for this sign-in."""
        await self._discover()
        form = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": self._hosting.redirect_uri,
            "code_verifier": pending.verifier,
        }
        secret = self._hosting.secret.get_secret_value()
        try:
            response = await self._http.post(
                self._token, data=form, auth=(self._hosting.client, secret)
            )
            response.raise_for_status()
            token = response.json().get("id_token")
        except (httpx.HTTPError, ValueError, AttributeError) as error:
            raise SignInFailed(f"the code was not accepted: {type(error).__name__}") from error
        if not isinstance(token, str):
            raise SignInFailed("the provider sent no ID token")
        claims = _claims(token)
        audience = claims.get("aud")
        audiences = audience if isinstance(audience, list) else [audience]
        if str(claims.get("iss", "")).rstrip("/") != self._hosting.issuer:
            raise SignInFailed("the ID token is from another issuer")
        if audiences != [self._hosting.client]:
            raise SignInFailed("the ID token is for another client")
        expires = claims.get("exp")
        if not isinstance(expires, int | float) or expires <= time.time():
            raise SignInFailed("the ID token has expired")
        if not secrets.compare_digest(str(claims.get("nonce", "")), pending.nonce):
            raise SignInFailed("the ID token is for another sign-in")
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject or len(subject) > 255:
            raise SignInFailed("the ID token names nobody")
        email = claims.get("email")
        return User(subject, email if isinstance(email, str) and len(email) <= 320 else "")

    async def close(self) -> None:
        await self._http.aclose()


@dataclass
class Sessions:
    """Who is signed in, and the sign-ins under way. In memory only."""

    _sessions: dict[str, Session] = field(default_factory=dict)
    _pending: dict[str, Pending] = field(default_factory=dict)
    # Users with a session that ran out, until ``ended`` is asked.
    _ended: set[str] = field(default_factory=set)

    def expect(self, state: str, pending: Pending) -> bool:
        """Remember a sign-in that has started. False when too many are under way."""
        now = time.time()
        for old in [key for key, kept in self._pending.items() if kept.expires <= now]:
            del self._pending[old]
        if len(self._pending) >= MAX_PENDING:
            return False
        self._pending[state] = pending
        return True

    def expected(self, state: str) -> Pending | None:
        """The sign-in this state belongs to. It can be finished once."""
        pending = self._pending.pop(state, None)
        return pending if pending and pending.expires > time.time() else None

    def open(self, user: User) -> str:
        """Sign the user in. Returns the cookie's value."""
        self._sweep()
        if len(self._sessions) >= MAX_SESSIONS:
            oldest = min(self._sessions, key=lambda key: self._sessions[key].expires)
            self._ended.add(self._sessions.pop(oldest).user.id)
        token = secrets.token_urlsafe(32)
        self._sessions[token] = Session(user, time.time() + SESSION_SECONDS)
        return token

    def user(self, token: str | None) -> User | None:
        session = self._sessions.get(token) if token else None
        if session is None:
            return None
        if session.expires <= time.time():
            self._ended.add(self._sessions.pop(token).user.id)
            return None
        return session.user

    def close(self, token: str | None) -> User | None:
        """Sign out. Returns the user if this was their last session."""
        session = self._sessions.pop(token, None) if token else None
        if session is None:
            return None
        still = any(kept.user.id == session.user.id for kept in self._sessions.values())
        return None if still else session.user

    def signed_in(self) -> set[str]:
        """The IDs of everyone with a live session."""
        self._sweep()
        return {session.user.id for session in self._sessions.values()}

    def ended(self) -> set[str]:
        """The IDs of users whose last session has run out since this was last asked.

        Whoever keeps something for a user, such as their keys, drops it for these.
        """
        self._sweep()
        gone = self._ended - {session.user.id for session in self._sessions.values()}
        self._ended = set()
        return gone

    def _sweep(self) -> None:
        now = time.time()
        for old in [key for key, kept in self._sessions.items() if kept.expires <= now]:
            self._ended.add(self._sessions.pop(old).user.id)


def cookie(name: str, value: str, seconds: int) -> str:
    """A Set-Cookie value. A ``__Host-`` cookie is Secure, for the whole site, with no Domain."""
    life = f"Max-Age={seconds}" if value else "Max-Age=0"
    return f"{name}={value}; Path=/; {life}; HttpOnly; Secure; SameSite=Lax"


def read_cookie(header: str | None, name: str) -> str | None:
    for part in (header or "").split(";"):
        key, _, value = part.strip().partition("=")
        if key == name and value:
            return value
    return None
