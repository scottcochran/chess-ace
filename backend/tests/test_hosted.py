"""A hosted copy: sign-in, settings for each user, what is refused, and the limits (ADR 21)."""

import asyncio
import base64
import json
import logging
import time
from urllib.parse import parse_qs, urlsplit

import chess
import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from ace import logs
from ace.api.app import create_app
from ace.cache import Cache
from ace.engine import BotPool, EnginePool, pool_size
from ace.hosted import config
from ace.hosted.config import HOSTED, LOCAL, Hosting, NotConfigured
from ace.hosted.gate import OPEN
from ace.hosted.limits import STALE_SECONDS, Limits, TooMany
from ace.hosted.signin import (
    SESSION_COOKIE,
    SIGNIN_COOKIE,
    Pending,
    Provider,
    Sessions,
    SignInFailed,
    User,
    cookie,
    read_cookie,
)
from ace.policy import bundle
from ace.providers.settings import HOSTED_PROVIDERS, PRESETS, Settings

ISSUER = "https://idp.example/pool"
SITE = "https://ace.example"
CLIENT, SECRET = "ace-client", "the-client-secret-24680"
START = chess.STARTING_FEN
HOSTING = Hosting(ISSUER, CLIENT, SecretStr(SECRET), SITE, requests_a_minute=1000)
ENV = {
    "ACE_MODE": "hosted",
    "ACE_OIDC_ISSUER": ISSUER,
    "ACE_OIDC_CLIENT_ID": CLIENT,
    "ACE_OIDC_CLIENT_SECRET": SECRET,
    "ACE_PUBLIC_URL": SITE,
}


def token(**claims) -> str:
    """An ID token as a provider would send it. The backend does not check its signature."""

    def part(value: dict) -> str:
        return base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()

    return f"{part({'alg': 'RS256'})}.{part(claims)}.signature"


class FakeProvider:
    """An OpenID Connect provider, as far as the backend talks to one."""

    def __init__(self) -> None:
        self.issuer = ISSUER
        self.codes: dict[str, dict] = {}
        self.seen: list[httpx.Request] = []
        self.token_status = 200

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.seen.append(request)
        if request.url.path.endswith("/.well-known/openid-configuration"):
            return httpx.Response(
                200,
                json={
                    "issuer": self.issuer,
                    "authorization_endpoint": f"{ISSUER}/authorize",
                    "token_endpoint": f"{ISSUER}/token",
                },
            )
        if request.url.path.endswith("/token"):
            form = {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
            claims = self.codes.get(form.get("code", ""))
            if self.token_status != 200 or claims is None:
                return httpx.Response(self.token_status if claims else 400, json={})
            return httpx.Response(200, json={"id_token": token(**claims)})
        return httpx.Response(404)

    def client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(transport=httpx.MockTransport(self.handler))

    def approve(self, url: str, sub: str, email: str = "", **changed) -> tuple[str, str]:
        """The person signs in at the provider. Returns the code and state to come back with."""
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        claims = {
            "iss": ISSUER,
            "aud": CLIENT,
            "sub": sub,
            "email": email,
            "nonce": query["nonce"],
            "exp": int(time.time()) + 300,
        } | changed
        code = f"code-{len(self.codes)}"
        self.codes[code] = claims
        return code, query["state"]


class Site:
    """A hosted backend with a pretend provider, and browsers that visit it."""

    def __init__(self, monkeypatch, hosting: Hosting = HOSTING, **app_options) -> None:
        monkeypatch.setenv("ACE_ALLOWED_HOSTS", "ace.example")
        monkeypatch.setenv("ACE_ALLOWED_ORIGINS", SITE)
        self.idp = FakeProvider()
        self.app = create_app(
            cache=Cache(None),
            mode=HOSTED,
            hosting=hosting,
            provider=Provider(hosting, self.idp.client()),
            **app_options,
        )

    def browser(self) -> TestClient:
        return TestClient(self.app, base_url=SITE, follow_redirects=False)

    def sign_in(self, sub: str, email: str = "", browser: TestClient | None = None) -> TestClient:
        browser = browser or self.browser()
        sent = browser.get("/auth/login")
        assert sent.status_code == 303, sent.text
        code, state = self.idp.approve(sent.headers["location"], sub, email)
        back = browser.get("/auth/callback", params={"code": code, "state": state})
        assert (back.status_code, back.headers["location"]) == (303, "/"), back.headers
        return browser


@pytest.fixture
def site(monkeypatch) -> Site:
    return Site(monkeypatch)


# The mode and its settings


def test_the_mode_is_local_unless_told():
    assert config.mode({}) == LOCAL
    assert config.mode({"ACE_MODE": " Local "}) == LOCAL
    assert config.mode({"ACE_MODE": "hosted"}) == HOSTED


def test_a_mode_nobody_defined_stops_the_start():
    with pytest.raises(NotConfigured, match="local or hosted"):
        config.mode({"ACE_MODE": "public"})


def test_hosting_reads_its_settings():
    found = config.hosting(ENV | {"ACE_PUBLIC_URL": SITE + "/", "ACE_REQUESTS_PER_MINUTE": "30"})
    assert (found.issuer, found.client, found.public_url) == (ISSUER, CLIENT, SITE)
    assert found.secret.get_secret_value() == SECRET
    assert found.redirect_uri == f"{SITE}/auth/callback"
    assert found.requests_a_minute == 30
    assert SECRET not in repr(found)


@pytest.mark.parametrize(
    "name", ["ACE_OIDC_ISSUER", "ACE_OIDC_CLIENT_ID", "ACE_OIDC_CLIENT_SECRET", "ACE_PUBLIC_URL"]
)
def test_a_hosted_copy_without_a_sign_in_setting_does_not_start(monkeypatch, name):
    for key, value in ENV.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv(name)
    with pytest.raises(NotConfigured, match=name):
        create_app(cache=Cache(None))


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("ACE_OIDC_ISSUER", "http://idp.example"),
        ("ACE_OIDC_ISSUER", "idp.example"),
        ("ACE_PUBLIC_URL", "http://ace.example"),
        ("ACE_PUBLIC_URL", "https://user:pw@ace.example"),
        ("ACE_OIDC_SIGNED_OUT_URL", "http://idp.example/logout"),
        ("ACE_REQUESTS_PER_MINUTE", "0"),
        ("ACE_REQUESTS_PER_MINUTE", "many"),
    ],
)
def test_a_setting_that_is_not_safe_stops_the_start(name, value):
    with pytest.raises(NotConfigured):
        config.hosting(ENV | {name: value})


def test_the_mode_can_be_tried_on_this_computer_over_http():
    assert config.hosting(ENV | {"ACE_PUBLIC_URL": "http://127.0.0.1:8000"}).public_url


@pytest.mark.parametrize(
    ("text", "found"),
    [("C113CF5186c4", "c113cf5186c4"), ("unknown", ""), ("abc", ""), ("c113cf5; rm", ""), ("", "")],
)
def test_the_source_link_takes_only_a_commit(text, found):
    assert config.revision({"ACE_REVISION": text}) == found
    expected = f"{config.SOURCE}/tree/{found}" if found else config.SOURCE
    assert config.source({"ACE_REVISION": text}) == expected


def test_the_local_app_is_unchanged(monkeypatch):
    monkeypatch.delenv("ACE_MODE", raising=False)
    api = TestClient(create_app(settings=Settings({}), cache=Cache(None)))
    headers = {"Host": "127.0.0.1:8000"}
    assert api.get("/api/v1/session", headers=headers).json() == {
        "mode": "local",
        "signed_in": True,
        "email": "",
        "source": config.SOURCE,
    }
    assert api.get("/api/v1/settings", headers=headers).status_code == 200
    assert len(api.get("/api/v1/settings", headers=headers).json()["providers"]) == len(PRESETS)
    assert api.get("/auth/login", headers=headers, follow_redirects=False).status_code == 404
    assert api.post("/api/v1/settings/clear-saved", headers=headers).status_code == 204


# Who may call


def api_routes(app) -> list[tuple[str, str]]:
    return sorted(
        (method.upper(), path)
        for path, methods in app.openapi()["paths"].items()
        if path.startswith("/api/")
        for method in methods
    )


def test_a_signed_out_request_is_refused_at_every_address(site):
    browser = site.browser()
    routes = api_routes(site.app)
    assert len(routes) >= 15
    for method, path in routes:
        answer = browser.request(method, path, json={})
        if path in OPEN:
            assert answer.status_code == 200, path
        else:
            assert answer.status_code == 401, (method, path, answer.status_code)
            assert answer.json() == {"detail": "Sign in to use ACE."}


def test_only_health_and_the_session_are_open():
    assert OPEN == {"/api/v1/health", "/api/v1/session"}


def test_a_made_up_cookie_signs_nobody_in(site):
    browser = site.browser()
    browser.cookies.set(SESSION_COOKIE, "made-up", domain="ace.example")
    assert browser.get("/api/v1/settings").status_code == 401
    assert browser.get("/api/v1/session").json()["signed_in"] is False


def test_another_website_is_still_refused_when_signed_in(site):
    browser = site.sign_in("ann")
    answer = browser.post("/api/v1/settings", json={}, headers={"Origin": "https://evil.example"})
    assert answer.status_code == 403


def test_the_session_says_who_is_signed_in(site):
    assert site.browser().get("/api/v1/session").json() == {
        "mode": "hosted",
        "signed_in": False,
        "email": "",
        "source": config.SOURCE,
    }
    browser = site.sign_in("ann", "ann@example.org")
    answer = browser.get("/api/v1/session").json()
    assert (answer["signed_in"], answer["email"]) == (True, "ann@example.org")


# Sign-in


def test_sign_in_sends_the_browser_to_the_provider(site):
    sent = site.browser().get("/auth/login")
    assert sent.status_code == 303
    url = urlsplit(sent.headers["location"])
    query = {k: v[0] for k, v in parse_qs(url.query).items()}
    assert f"{url.scheme}://{url.netloc}{url.path}" == f"{ISSUER}/authorize"
    assert query["client_id"] == CLIENT
    assert query["redirect_uri"] == f"{SITE}/auth/callback"
    assert query["response_type"] == "code"
    assert "openid" in query["scope"].split()
    assert query["code_challenge_method"] == "S256"
    assert len(query["state"]) >= 32 and len(query["nonce"]) >= 32
    assert SECRET not in sent.headers["location"]
    began = sent.headers["set-cookie"]
    assert began.startswith(f"{SIGNIN_COOKIE}={query['state']};")
    for part in ("HttpOnly", "Secure", "SameSite=Lax", "Path=/"):
        assert part in began


def test_the_code_is_traded_with_the_secret_and_the_verifier(site):
    site.sign_in("ann")
    trade = next(r for r in site.idp.seen if r.url.path.endswith("/token"))
    form = {k: v[0] for k, v in parse_qs(trade.content.decode()).items()}
    assert form["grant_type"] == "authorization_code"
    assert form["redirect_uri"] == f"{SITE}/auth/callback"
    assert len(form["code_verifier"]) >= 43
    expected = base64.b64encode(f"{CLIENT}:{SECRET}".encode()).decode()
    assert trade.headers["authorization"] == f"Basic {expected}"
    assert SECRET not in trade.content.decode()


def test_the_session_cookie_is_kept_from_scripts_and_other_sites(site):
    browser = site.browser()
    sent = browser.get("/auth/login")
    code, state = site.idp.approve(sent.headers["location"], "ann")
    back = browser.get("/auth/callback", params={"code": code, "state": state})
    session = next(c for c in back.headers.get_list("set-cookie") if c.startswith(SESSION_COOKIE))
    assert session.startswith("__Host-ace_session=")
    for part in ("HttpOnly", "Secure", "SameSite=Lax", "Path=/", "Max-Age=28800"):
        assert part in session
    assert "Domain" not in session
    assert back.headers["cache-control"] == "no-store"


def came_back(site: Site, browser: TestClient, **changed) -> httpx.Response:
    sent = browser.get("/auth/login")
    code, state = site.idp.approve(sent.headers["location"], **({"sub": "ann"} | changed))
    return browser.get("/auth/callback", params={"code": code, "state": state})


@pytest.mark.parametrize(
    "changed",
    [
        {"iss": "https://other.example"},
        {"aud": "another-client"},
        {"aud": [CLIENT, "another-client"]},
        {"nonce": "not-the-one-sent"},
        {"exp": 1},
        {"exp": "soon"},
        {"sub": ""},
        {"sub": 7},
    ],
)
def test_a_token_that_is_not_for_this_sign_in_signs_nobody_in(site, changed):
    browser = site.browser()
    back = came_back(site, browser, **changed)
    assert (back.status_code, back.headers["location"]) == (303, "/?signin=failed")
    assert not any(c.startswith(SESSION_COOKIE) for c in back.headers.get_list("set-cookie"))
    assert browser.get("/api/v1/settings").status_code == 401


def test_a_reply_this_browser_did_not_begin_is_refused(site):
    victim, attacker = site.browser(), site.browser()
    sent = attacker.get("/auth/login")
    code, state = site.idp.approve(sent.headers["location"], "attacker")
    # The attacker hands their own finished sign-in to someone else's browser.
    back = victim.get("/auth/callback", params={"code": code, "state": state})
    assert back.headers["location"] == "/?signin=failed"
    assert victim.get("/api/v1/session").json()["signed_in"] is False


def test_a_sign_in_can_be_finished_once(site):
    browser = site.browser()
    sent = browser.get("/auth/login")
    code, state = site.idp.approve(sent.headers["location"], "ann")
    assert browser.get("/auth/callback", params={"code": code, "state": state}).headers[
        "location"
    ] == ("/")
    browser.cookies.set(SIGNIN_COOKIE, state, domain="ace.example")
    again = browser.get("/auth/callback", params={"code": code, "state": state})
    assert again.headers["location"] == "/?signin=failed"


@pytest.mark.parametrize("params", [{}, {"code": "x"}, {"state": "y"}, {"code": "", "state": ""}])
def test_a_reply_with_parts_missing_is_refused(site, params):
    back = site.browser().get("/auth/callback", params=params)
    assert back.headers["location"] == "/?signin=failed"


def test_a_code_the_provider_refuses_signs_nobody_in(site):
    browser = site.browser()
    sent = browser.get("/auth/login")
    _, state = site.idp.approve(sent.headers["location"], "ann")
    back = browser.get("/auth/callback", params={"code": "never-issued", "state": state})
    assert back.headers["location"] == "/?signin=failed"


def test_a_provider_that_names_another_issuer_is_not_used(site):
    site.idp.issuer = "https://other.example"
    sent = site.browser().get("/auth/login")
    assert (sent.status_code, sent.headers["location"]) == (303, "/?signin=unavailable")


def test_too_many_sign_ins_under_way_are_refused():
    sessions = Sessions()
    soon = time.time() + 60
    assert all(sessions.expect(f"s{n}", Pending("n", "v", soon)) for n in range(500))
    assert not sessions.expect("one-more", Pending("n", "v", soon))
    assert sessions.expected("s1") and sessions.expected("s1") is None
    assert sessions.expect("one-more", Pending("n", "v", soon))


def test_a_sign_in_left_too_long_is_forgotten():
    sessions = Sessions()
    sessions.expect("old", Pending("n", "v", time.time() - 1))
    assert sessions.expected("old") is None


def test_a_session_ends_after_its_hours(monkeypatch):
    sessions = Sessions()
    key = sessions.open(User("ann"))
    assert sessions.user(key) == User("ann")
    real = time.time()
    monkeypatch.setattr(time, "time", lambda: real + 8 * 3600 + 1)
    assert sessions.user(key) is None
    assert sessions.signed_in() == set()


def test_cookies_are_read_by_name():
    header = f"other=1; {SESSION_COOKIE}=abc; {SIGNIN_COOKIE}=def"
    assert read_cookie(header, SESSION_COOKIE) == "abc"
    assert read_cookie(header, "missing") is None
    assert read_cookie(None, SESSION_COOKIE) is None
    assert "Max-Age=0" in cookie(SESSION_COOKIE, "", 0)


def test_the_token_endpoint_must_be_https():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "issuer": ISSUER,
                "authorization_endpoint": f"{ISSUER}/authorize",
                "token_endpoint": "http://idp.example/token",
            },
        )

    provider = Provider(HOSTING, httpx.AsyncClient(transport=httpx.MockTransport(handler)))
    with pytest.raises(SignInFailed, match="https"):
        asyncio.run(provider.start())


# Each user's own settings and keys


def choose(browser: TestClient, provider: str, model: str, key: str | None = None) -> dict:
    body = {"provider": provider, "model": model} | ({"key": key} if key else {})
    answer = browser.post("/api/v1/settings", json=body, headers={"Origin": SITE})
    assert answer.status_code == 200, answer.text
    return answer.json()


def key_from(view: dict, provider: str) -> str | None:
    return next(p["key_from"] for p in view["providers"] if p["id"] == provider)


def test_two_users_never_see_each_others_provider_model_or_key(site):
    ann, bob = site.sign_in("ann"), site.sign_in("bob")
    chosen = choose(ann, "groq", "anns-model", "anns-key-13579")
    assert (chosen["provider"], chosen["model"], chosen["ready"]) == ("groq", "anns-model", True)
    seen = bob.get("/api/v1/settings")
    assert "anns-key-13579" not in seen.text and "anns-model" not in seen.text
    assert (seen.json()["provider"], seen.json()["ready"]) == ("mammouth", False)
    assert key_from(seen.json(), "groq") is None
    choose(bob, "anthropic", "bobs-model", "bobs-key-24680")
    mine = ann.get("/api/v1/settings").json()
    assert (mine["provider"], mine["model"]) == ("groq", "anns-model")
    assert key_from(mine, "groq") == "screen" and key_from(mine, "anthropic") is None


def test_one_user_on_two_browsers_has_one_set_of_settings(site):
    first, second = site.sign_in("ann"), site.sign_in("ann")
    choose(first, "groq", "anns-model", "anns-key-13579")
    assert second.get("/api/v1/settings").json()["model"] == "anns-model"


def test_a_key_is_never_sent_back(site):
    ann = site.sign_in("ann")
    answer = ann.post(
        "/api/v1/settings",
        json={"provider": "groq", "model": "m", "key": "anns-key-13579"},
        headers={"Origin": SITE},
    )
    assert "anns-key-13579" not in answer.text


def test_the_operators_keys_are_not_used(monkeypatch, caplog):
    monkeypatch.setenv("MAMMOUTH_API_KEY", "the-operators-key-97531")
    monkeypatch.setenv("ACE_PROVIDER", "groq")
    with caplog.at_level(logging.WARNING, logger="ace.api.app"):
        site = Site(monkeypatch)
    warned = [r.getMessage() for r in caplog.records if "ignores the keys" in r.getMessage()]
    assert warned == ["A hosted copy ignores the keys in its environment: MAMMOUTH_API_KEY"]
    view = site.sign_in("ann").get("/api/v1/settings").json()
    assert (view["provider"], view["ready"]) == ("mammouth", False)
    assert key_from(view, "mammouth") is None
    assert "the-operators-key-97531" not in json.dumps(view)


def test_signing_out_forgets_the_users_keys(site):
    ann = site.sign_in("ann")
    choose(ann, "groq", "m", "anns-key-13579")
    out = ann.post("/auth/logout", headers={"Origin": SITE})
    assert out.json() == {"next": "/"}
    assert "Max-Age=0" in out.headers["set-cookie"]
    assert ann.get("/api/v1/settings").status_code == 401
    assert site.app.state.users == {}
    again = site.sign_in("ann")
    view = again.get("/api/v1/settings").json()
    assert (view["provider"], key_from(view, "groq")) == ("mammouth", None)


def test_a_session_that_runs_out_takes_the_users_keys_with_it(site, monkeypatch):
    ann, bob = site.sign_in("ann"), site.sign_in("bob")
    choose(ann, "groq", "m", "anns-key-13579")
    choose(bob, "groq", "m", "bobs-key-24680")
    assert set(site.app.state.users) == {"ann", "bob"}
    real = time.time()
    monkeypatch.setattr(time, "time", lambda: real + 8 * 3600 + 1)
    real_clock = time.monotonic()
    monkeypatch.setattr(time, "monotonic", lambda: real_clock + 8 * 3600 + 1)
    # Nobody signed out. The next request of any kind, here the server's own health check,
    # finds the sessions run out and drops both users' keys.
    assert site.browser().get("/api/v1/health").status_code == 200
    assert site.app.state.users == {}
    assert ann.get("/api/v1/settings").status_code == 401


def test_a_run_out_session_keeps_the_keys_while_the_user_has_another(site, monkeypatch):
    first = site.sign_in("ann")
    choose(first, "groq", "m", "anns-key-13579")
    real, real_clock = time.time(), time.monotonic()
    monkeypatch.setattr(time, "time", lambda: real + 4 * 3600)
    second = site.sign_in("ann")
    monkeypatch.setattr(time, "time", lambda: real + 8 * 3600 + 1)
    monkeypatch.setattr(time, "monotonic", lambda: real_clock + 8 * 3600 + 1)
    assert first.get("/api/v1/settings").status_code == 401
    assert key_from(second.get("/api/v1/settings").json(), "groq") == "screen"
    assert set(site.app.state.users) == {"ann"}


def test_ended_names_a_user_once_and_only_without_a_live_session(monkeypatch):
    sessions = Sessions()
    sessions.open(User("ann"))
    sessions.open(User("bob"))
    assert sessions.ended() == set()
    real = time.time()
    monkeypatch.setattr(time, "time", lambda: real + 8 * 3600 + 1)
    sessions.open(User("bob"))
    assert sessions.ended() == {"ann"}
    assert sessions.ended() == set()


def test_signing_out_on_one_browser_keeps_the_keys_for_the_other(site):
    first, second = site.sign_in("ann"), site.sign_in("ann")
    choose(first, "groq", "m", "anns-key-13579")
    first.post("/auth/logout", headers={"Origin": SITE})
    assert key_from(second.get("/api/v1/settings").json(), "groq") == "screen"


def test_signing_out_goes_to_the_providers_page_when_there_is_one(monkeypatch):
    there = f"{ISSUER}/logout?client_id={CLIENT}"
    hosting = Hosting(ISSUER, CLIENT, SecretStr(SECRET), SITE, signed_out_url=there)
    site = Site(monkeypatch, hosting)
    out = site.sign_in("ann").post("/auth/logout", headers={"Origin": SITE})
    assert out.json() == {"next": there}


def test_another_website_cannot_sign_a_user_out(site):
    ann = site.sign_in("ann")
    out = ann.post("/auth/logout", headers={"Origin": "https://evil.example"})
    assert out.status_code == 403
    assert ann.get("/api/v1/settings").status_code == 200


# What a hosted copy does not offer


def test_a_hosted_copy_offers_six_providers(site):
    view = site.sign_in("ann").get("/api/v1/settings").json()
    offered = {p["id"] for p in view["providers"]}
    assert offered == HOSTED_PROVIDERS == set(PRESETS) - {"ollama", "custom"}


def test_the_offered_providers_are_the_ones_the_policies_allow():
    modes = json.loads((bundle.SOURCES / "config" / "data.json").read_text())["modes"]
    assert set(modes["hosted"]["providers"]) == HOSTED_PROVIDERS
    assert set(modes["local"]["providers"]) == set(PRESETS)


@pytest.mark.parametrize(
    "body",
    [
        {"provider": "ollama", "model": "gpt-oss:20b"},
        {"provider": "custom", "model": "m", "url": "https://169.254.169.254/latest"},
        {"provider": "custom", "model": "m", "url": "https://internal.example/v1"},
    ],
)
def test_the_server_is_never_told_where_to_call(site, body):
    ann = site.sign_in("ann")
    answer = ann.post("/api/v1/settings", json=body, headers={"Origin": SITE})
    assert answer.status_code == 422
    assert answer.json() == {"detail": "That provider is not available."}
    assert ann.get("/api/v1/settings").json()["provider"] == "mammouth"


def test_the_log_stream_and_the_clear_button_are_refused(site):
    ann = site.sign_in("ann")
    stream = ann.get("/api/v1/logs")
    assert (stream.status_code, stream.json()["detail"]) == (403, config_refusal())
    cleared = ann.post("/api/v1/settings/clear-saved", headers={"Origin": SITE})
    assert cleared.status_code == 403


def config_refusal() -> str:
    return "This is not offered on a hosted copy."


@pytest.fixture
def logging_restored():
    """``logs.setup`` changes handlers and levels for the whole process. Put them back."""
    names = ("", "ace", "uvicorn")
    levels = {name: logging.getLogger(name).level for name in names}
    handlers = logging.getLogger().handlers[:]
    yield
    logging.getLogger().handlers[:] = handlers
    for name, level in levels.items():
        logging.getLogger(name).setLevel(level)


def test_trace_is_refused_on_a_hosted_copy(monkeypatch, logging_restored):
    monkeypatch.setenv("ACE_MODE", "hosted")
    said = []

    class Kept(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            said.append(record.getMessage())

    mine = Kept()
    logging.getLogger("ace.logs").addHandler(mine)
    try:
        level = logs.setup("TRACE")
    finally:
        logging.getLogger("ace.logs").removeHandler(mine)
    assert level == logging.DEBUG
    assert "ACE_LOG_LEVEL=TRACE is refused on a hosted copy. Using DEBUG." in said
    assert not any("TRACE shows whole prompts" in line for line in said)


def test_trace_still_works_locally(monkeypatch, logging_restored):
    monkeypatch.delenv("ACE_MODE", raising=False)
    assert logs.setup("TRACE") == logs.TRACE


def test_log_lines_name_the_user_by_a_hash_and_never_by_email(site, caplog):
    ann = site.sign_in("ann", "ann@example.org")
    with caplog.at_level(logging.INFO, logger="ace"):
        ann.get("/api/v1/settings")
        site.browser().get("/api/v1/session")
        site.browser().get("/api/v1/health")
    tag = User("ann").tag
    line = next(r for r in caplog.records if "GET /api/v1/settings" in r.getMessage())
    assert line.request.endswith(f" u:{tag}") and len(tag) == 8
    nobody = next(r for r in caplog.records if "GET /api/v1/session" in r.getMessage())
    assert " u:" not in nobody.request
    # The alarm's checkers ask this address all day, so a hosted copy logs it at DEBUG.
    assert not any("GET /api/v1/health" in r.getMessage() for r in caplog.records)
    assert not any("ann@example.org" in r.getMessage() for r in caplog.records)
    assert "ann" != tag and "ann@example.org" not in tag


def test_the_policies_are_told_the_mode(site, guard):
    assert site.app.state.guard.mode == "hosted"
    assert guard.mode == "local"


def allowed(guard, mode: str, provider: str) -> bool:
    chosen = Settings({}, None)
    key = SecretStr("a-key-13579") if PRESETS[provider].key_needed else None
    chosen.choose(provider, "m", "https://here.example/v1" if provider == "custom" else "", key)
    guard.mode = mode
    try:
        reasons = guard.before_bot("model", 0, chosen.connection(), []).reasons
    finally:
        guard.mode = "local"
    return "This provider or model is not allowed." not in reasons


@pytest.mark.parametrize("provider", sorted(PRESETS))
def test_the_bundle_denies_what_a_hosted_copy_does_not_offer(guard, provider):
    assert allowed(guard, "local", provider)
    assert allowed(guard, "hosted", provider) is (provider in HOSTED_PROVIDERS)
    assert not allowed(guard, "public", provider)


# Limits


def test_a_user_has_a_ceiling_of_requests_a_minute(monkeypatch):
    hosting = Hosting(ISSUER, CLIENT, SecretStr(SECRET), SITE, requests_a_minute=3)
    site = Site(monkeypatch, hosting)
    ann, bob = site.sign_in("ann"), site.sign_in("bob")
    assert [ann.get("/api/v1/settings").status_code for _ in range(4)] == [200, 200, 200, 429]
    over = ann.get("/api/v1/settings")
    assert over.status_code == 429 and 1 <= int(over.headers["retry-after"]) <= 60
    assert "Try again in" in over.json()["detail"]
    # Another user is not held back, and the open addresses are not counted.
    assert bob.get("/api/v1/settings").status_code == 200
    assert ann.get("/api/v1/health").status_code == 200


def test_the_ceiling_lets_requests_through_again_after_a_minute():
    limits = Limits(2)
    limits.count("ann", now=0)
    limits.count("ann", now=30)
    with pytest.raises(TooMany) as over:
        limits.count("ann", now=40)
    assert over.value.wait == 20 and over.value.status == 429
    limits.count("ann", now=61)
    limits.count("bob", now=40)


def test_one_piece_of_work_of_each_kind_at_a_time():
    limits = Limits(100)
    first = limits.take("ann", "analysis")
    with pytest.raises(TooMany, match="One analysis at a time"):
        limits.take("ann", "analysis")
    limits.take("ann", "chat")
    limits.take("bob", "analysis")
    limits.give_back("ann", "analysis", first)
    second = limits.take("ann", "analysis")
    # The first request's late hand-back does not free the second's place.
    limits.give_back("ann", "analysis", first)
    with pytest.raises(TooMany):
        limits.take("ann", "analysis")
    limits.give_back("ann", "analysis", second)
    with limits.one("ann", "analysis"):
        with pytest.raises(TooMany):
            limits.take("ann", "analysis")
    limits.take("ann", "analysis")


def test_a_place_never_given_back_frees_itself():
    limits = Limits(100)
    limits.take("ann", "bot", now=0)
    with pytest.raises(TooMany):
        limits.take("ann", "bot", now=STALE_SECONDS - 1)
    limits.take("ann", "bot", now=STALE_SECONDS)


def test_a_second_bot_move_is_refused_while_the_first_is_thought_about(monkeypatch):
    site = Site(monkeypatch)
    ann = site.sign_in("ann")
    held = site.app.state.limits.take("ann", "bot")
    body = {"fen": START, "history": [], "opponent": "rules", "level": 0}
    busy = ann.post("/api/v1/bot/move", json=body, headers={"Origin": SITE})
    assert (busy.status_code, busy.headers["retry-after"]) == (429, "2")
    assert busy.json() == {"detail": "The bot is already thinking about a move."}
    site.app.state.limits.give_back("ann", "bot", held)
    assert ann.post("/api/v1/bot/move", json=body, headers={"Origin": SITE}).status_code == 200
    # The place was given back when the move was made.
    assert ann.post("/api/v1/bot/move", json=body, headers={"Origin": SITE}).status_code == 200


def test_a_place_is_given_back_when_the_work_fails(site):
    ann = site.sign_in("ann")
    body = {"fen": START, "history": [], "question": "Why?"}
    # No key was entered, so the question is refused before any model is asked.
    for _ in range(2):
        answer = ann.post("/api/v1/chat", json=body, headers={"Origin": SITE})
        assert answer.status_code == 409
    for _ in range(2):
        answer = ann.post("/api/v1/analysis", json=body | {"groups": []}, headers={"Origin": SITE})
        assert answer.status_code == 409


# The pools


class Slow:
    """An engine that waits until told, so that a test can see who holds it."""

    available = True

    def __init__(self) -> None:
        self.go = asyncio.Event()
        self.asked = 0
        self.closed = False

    async def lines(self, board, count, moves=None):
        self.asked += 1
        await self.go.wait()
        return []

    async def move(self, board, level):
        self.asked += 1
        await self.go.wait()
        if level == 99:
            raise RuntimeError("stopped")
        return chess.Move.from_uci("e2e4")

    async def close(self):
        self.closed = True


def test_a_pool_lends_each_engine_to_one_request_and_takes_it_back():
    async def work():
        engines = [Slow(), Slow()]
        pool = EnginePool(engines)
        assert (pool.size, pool.free, pool.available) == (2, 2, True)
        board = chess.Board()
        asking = [asyncio.create_task(pool.lines(board, 1)) for _ in range(3)]
        await asyncio.sleep(0.01)
        # Two are searching, each on its own engine. The third waits.
        assert (pool.free, [e.asked for e in engines]) == (0, [1, 1])
        engines[0].go.set()
        await asyncio.sleep(0.01)
        # The first engine was given back and lent at once to the request that waited.
        assert [e.asked for e in engines] == [2, 1]
        assert pool.free == 1
        engines[1].go.set()
        assert await asyncio.gather(*asking) == [[], [], []]
        assert pool.free == 2
        await pool.close()
        assert all(e.closed for e in engines)

    asyncio.run(work())


def test_a_pool_takes_an_engine_back_when_the_request_is_dropped_or_fails():
    async def work():
        engine = Slow()
        pool = BotPool([engine])
        dropped = asyncio.create_task(pool.move(chess.Board(), 1))
        await asyncio.sleep(0.01)
        assert pool.free == 0
        dropped.cancel()
        with pytest.raises(asyncio.CancelledError):
            await dropped
        assert pool.free == 1
        engine.go.set()
        with pytest.raises(RuntimeError):
            await pool.move(chess.Board(), 99)
        assert pool.free == 1
        assert (await pool.move(chess.Board(), 1)).uci() == "e2e4"

    asyncio.run(work())


def test_a_waiting_request_that_is_dropped_takes_no_engine():
    async def work():
        engine = Slow()
        pool = EnginePool([engine])
        first = asyncio.create_task(pool.lines(chess.Board(), 1))
        waiting = asyncio.create_task(pool.lines(chess.Board(), 1))
        await asyncio.sleep(0.01)
        waiting.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiting
        engine.go.set()
        await first
        assert (pool.free, engine.asked) == (1, 1)

    asyncio.run(work())


def test_a_pool_needs_an_engine():
    with pytest.raises(ValueError):
        EnginePool([])


@pytest.mark.parametrize(
    ("text", "size"), [("", 3), ("4", 4), ("1", 1), ("0", 3), ("-2", 3), ("many", 3), ("500", 64)]
)
def test_the_size_of_a_pool_is_the_setting_or_the_default(text, size):
    assert pool_size("ACE_ENGINES", 3, {"ACE_ENGINES": text}) == size


def test_a_hosted_copy_has_pools_and_the_local_app_does_not(monkeypatch):
    monkeypatch.setenv("ACE_ENGINES", "3")
    monkeypatch.setenv("ACE_BOT_ENGINES", "2")
    site = Site(monkeypatch)
    assert isinstance(site.app.state.engine, EnginePool) and site.app.state.engine.size == 3
    assert isinstance(site.app.state.bot_engine, BotPool) and site.app.state.bot_engine.size == 2
    local = create_app(settings=Settings({}), cache=Cache(None), mode=LOCAL)
    assert not isinstance(local.state.engine, EnginePool)


def test_a_signed_in_user_gets_facts_and_a_bot_move(site):
    ann = site.sign_in("ann")
    facts = ann.post(
        "/api/v1/facts",
        json={"fen": START, "history": [], "engine": False},
        headers={"Origin": SITE},
    )
    assert facts.status_code == 200 and len(facts.json()["panels"]) == 9
    body = {"fen": START, "history": [], "opponent": "rules", "level": 0}
    move = ann.post("/api/v1/bot/move", json=body, headers={"Origin": SITE})
    assert move.status_code == 200 and move.json()["move"]
