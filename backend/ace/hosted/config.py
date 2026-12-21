"""What a hosted copy is told by its environment (ADR 21).

``ACE_MODE=hosted`` turns the mode on. Anything else, or nothing, is the
local app, which none of this changes.
"""

import os
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal
from urllib.parse import urlsplit

from pydantic import SecretStr

Mode = Literal["local", "hosted"]
LOCAL: Mode = "local"
HOSTED: Mode = "hosted"

SESSION_HOURS = 8
REQUESTS_A_MINUTE = 360
SOURCE = "https://github.com/scottcochran/chess-ace"


class NotConfigured(RuntimeError):
    """A hosted copy that lacks a setting does not start: it must not run open."""


def mode(env: Mapping[str, str] | None = None) -> Mode:
    env = os.environ if env is None else env
    wanted = env.get("ACE_MODE", "").strip().lower()
    if wanted in ("", LOCAL):
        return LOCAL
    if wanted == HOSTED:
        return HOSTED
    raise NotConfigured(f"ACE_MODE must be local or hosted, not {wanted!r}.")


@dataclass(frozen=True)
class Hosting:
    """Who signs people in, and where this copy is."""

    issuer: str
    client: str
    secret: SecretStr
    public_url: str
    """The address people use, such as https://ace.example. The provider sends them back to it."""
    signed_out_url: str = ""
    """Where to send someone who signs out, if the provider has a page that ends its own session."""
    requests_a_minute: int = REQUESTS_A_MINUTE

    @property
    def redirect_uri(self) -> str:
        return f"{self.public_url}/auth/callback"


def _https(name: str, value: str, local_ok: bool = False) -> str:
    value = value.strip().rstrip("/")
    try:
        parts = urlsplit(value)
        host = parts.hostname
    except ValueError:
        host = None
    plain = parts.scheme == "http" and host in ("localhost", "127.0.0.1") if host else False
    if not host or "@" in parts.netloc or not (parts.scheme == "https" or (local_ok and plain)):
        raise NotConfigured(f"{name} must be a full https address.")
    return value


def hosting(env: Mapping[str, str] | None = None) -> Hosting:
    """The hosted copy's settings. Every one of the first four is needed."""
    env = os.environ if env is None else env
    names = ("ACE_OIDC_ISSUER", "ACE_OIDC_CLIENT_ID", "ACE_OIDC_CLIENT_SECRET", "ACE_PUBLIC_URL")
    missing = [name for name in names if not env.get(name, "").strip()]
    if missing:
        raise NotConfigured(f"A hosted copy needs {', '.join(missing)}.")
    ceiling = env.get("ACE_REQUESTS_PER_MINUTE", "").strip() or str(REQUESTS_A_MINUTE)
    if not ceiling.isdigit() or int(ceiling) < 1:
        raise NotConfigured("ACE_REQUESTS_PER_MINUTE must be a whole number above zero.")
    signed_out = env.get("ACE_OIDC_SIGNED_OUT_URL", "").strip()
    return Hosting(
        issuer=_https("ACE_OIDC_ISSUER", env["ACE_OIDC_ISSUER"]),
        client=env["ACE_OIDC_CLIENT_ID"].strip(),
        secret=SecretStr(env["ACE_OIDC_CLIENT_SECRET"].strip()),
        # Plain http on this computer is allowed, so the mode can be tried before it is deployed.
        public_url=_https("ACE_PUBLIC_URL", env["ACE_PUBLIC_URL"], local_ok=True),
        signed_out_url=_https("ACE_OIDC_SIGNED_OUT_URL", signed_out) if signed_out else "",
        requests_a_minute=int(ceiling),
    )


def revision(env: Mapping[str, str] | None = None) -> str:
    """The commit this copy was built from, if the image says. Hex only."""
    env = os.environ if env is None else env
    text = env.get("ACE_REVISION", "").strip().lower()
    ok = 7 <= len(text) <= 40 and all(c in "0123456789abcdef" for c in text)
    return text if ok else ""


def source(env: Mapping[str, str] | None = None) -> str:
    """Where this copy's source is: the repository, at the commit when it is known."""
    commit = revision(env)
    return f"{SOURCE}/tree/{commit}" if commit else SOURCE
