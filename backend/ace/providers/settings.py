import logging
import os
from collections.abc import Collection
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from dotenv import dotenv_values
from pydantic import BaseModel, SecretStr

from ace import logs
from ace.errors import AceError

log = logging.getLogger(__name__)

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


CUSTOM = "custom"
OLLAMA = "ollama"
# Sent where no key is needed, so that no other key is picked up in its place.
NO_KEY = SecretStr("none")


class Preset(BaseModel):
    id: str
    name: str
    base_url: str = ""
    model: str = ""
    """The model to start with. Empty means the user has to choose one."""
    models_url: str = ""
    """Where to look up model names."""
    key_name: str = ""
    """The environment variable that holds the key."""
    key_url: str = ""
    key_needed: bool = True
    cost: Literal["paid", "free plan", "on this computer", "any service"] = "paid"
    responses_api: bool = False
    """Use OpenAI's Responses API, which its newer models need for tools."""
    can_forbid_tools: bool = True
    """Whether it obeys ``tool_choice: none``."""


PRESETS = {
    preset.id: preset
    for preset in (
        Preset(
            id="mammouth",
            name="Mammouth",
            base_url="https://api.mammouth.ai/v1",
            model="gpt-6-luna",
            models_url="https://info.mammouth.ai/docs/api-quick-start/",
            key_name="MAMMOUTH_API_KEY",
            key_url="https://mammouth.ai/mammouth-api",
        ),
        Preset(
            id="groq",
            name="Groq",
            base_url="https://api.groq.com/openai/v1",
            model="openai/gpt-oss-120b",
            models_url="https://console.groq.com/docs/models",
            key_name="GROQ_API_KEY",
            key_url="https://console.groq.com/keys",
            cost="free plan",
        ),
        Preset(
            id="ollama",
            name="Ollama",
            base_url="http://127.0.0.1:11434/v1",
            model="gpt-oss:20b",
            models_url="https://ollama.com/library",
            key_needed=False,
            cost="on this computer",
            can_forbid_tools=False,
        ),
        Preset(
            id="openrouter",
            name="OpenRouter",
            base_url="https://openrouter.ai/api/v1",
            models_url="https://openrouter.ai/models",
            key_name="OPENROUTER_API_KEY",
            key_url="https://openrouter.ai/keys",
        ),
        Preset(
            id="gemini",
            name="Gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            models_url="https://ai.google.dev/gemini-api/docs/models",
            key_name="GEMINI_API_KEY",
            key_url="https://aistudio.google.com/apikey",
        ),
        Preset(
            id="openai",
            name="OpenAI",
            base_url="https://api.openai.com/v1",
            models_url="https://platform.openai.com/docs/models",
            key_name="OPENAI_API_KEY",
            key_url="https://platform.openai.com/api-keys",
            responses_api=True,
        ),
        Preset(
            id="anthropic",
            name="Anthropic",
            base_url="https://api.anthropic.com/v1",
            models_url="https://platform.claude.com/docs/en/about-claude/models/overview",
            key_name="ANTHROPIC_API_KEY",
            key_url="https://platform.claude.com/settings/keys",
        ),
        Preset(
            id=CUSTOM,
            name="Custom address",
            key_name="ACE_CUSTOM_KEY",
            key_needed=False,
            cost="any service",
        ),
    )
}


# What a hosted copy offers: no model on the server's own machine, and no address a user
# gives, which the server would then call from inside its own network (ADR 21). The policies
# hold the same list and have the last word; a test keeps the two the same.
HOSTED_PROVIDERS = frozenset(PRESETS) - {"ollama", "custom"}


def provider_keys(env: dict[str, str]) -> list[str]:
    """The names of the provider keys this environment holds. A hosted copy uses none of them."""
    return sorted(p.key_name for p in PRESETS.values() if p.key_name and env.get(p.key_name))


def is_local(url: str) -> bool:
    return urlsplit(url).hostname in ("localhost", "127.0.0.1", "::1")


def ollama_url(text: str) -> str:
    """Check ACE_OLLAMA_URL: where Ollama is, when it is not at this address (ADR 20).

    It is the operator's setting, not the page's, so it may use http on another
    machine: from a container, the computer itself is another machine.
    """
    text = text.strip()
    try:
        parts = urlsplit(text)
        host, _ = parts.hostname, parts.port
    except ValueError:
        host = None
    plain = len(text) <= 500 and text.isascii() and text.isprintable() and " " not in text
    if not host or not plain or parts.scheme not in ("http", "https"):
        raise AceError("It must be a full address, such as http://host.docker.internal:11434/v1.")
    if "@" in parts.netloc or "?" in text or "#" in text:
        raise AceError("The address cannot hold a password, '?' or '#'.")
    return text.rstrip("/").removesuffix("/chat/completions")


def clean_url(text: str) -> str:
    """Check an address that a key may be sent to."""
    text = text.strip()
    try:
        parts = urlsplit(text)
        host, _ = parts.hostname, parts.port
    except ValueError:
        host = None
    if not host or len(text) > 500 or not text.isascii() or not text.isprintable() or " " in text:
        raise AceError("Enter a full address, such as https://example.com/v1.")
    if "@" in parts.netloc or "?" in text or "#" in text:
        raise AceError("The address cannot hold a password, '?' or '#'. Enter the key separately.")
    if parts.scheme != "https" and not (parts.scheme == "http" and is_local(text)):
        raise AceError("The address must start with https://, unless it is on this computer.")
    return text.rstrip("/").removesuffix("/chat/completions")


class Connection(BaseModel):
    """What one model call needs. The key is hidden when printed."""

    preset: Preset
    model: str
    key: SecretStr


class ProviderStatus(BaseModel):
    id: str
    name: str
    default_model: str
    key_url: str
    key_name: str
    key_needed: bool
    models_url: str
    cost: str
    key_from: Literal["env", "screen"] | None


class SettingsView(BaseModel):
    """Settings as the page sees them. Never includes a key."""

    provider: str
    model: str
    ready: bool
    custom_url: str
    providers: list[ProviderStatus]


class Settings:
    """The chosen provider, and each provider's key.

    Keys come from the environment or ``.env``. Keys entered on screen are
    held here only, so they are gone after a restart.
    """

    def __init__(
        self, env: dict[str, str] | None = None, offered: Collection[str] | None = None
    ) -> None:
        # A hosted copy offers fewer providers (ADR 21). None means all of them.
        self._offered = set(PRESETS if offered is None else offered) & set(PRESETS)
        if env is None:
            stored = {k: v for k, v in dotenv_values(ENV_FILE).items() if v}
            env = {**stored, **os.environ}
        self._env = {
            p.id: env[p.key_name] for p in PRESETS.values() if p.key_name and env.get(p.key_name)
        }
        for key in self._env.values():
            logs.hide(key)
        self._entered: dict[str, SecretStr] = {}
        self._custom_url = self._env_url = ""
        if env.get("ACE_CUSTOM_URL"):
            try:
                self._custom_url = self._env_url = clean_url(env["ACE_CUSTOM_URL"])
            except AceError as error:
                log.warning("ACE_CUSTOM_URL was ignored. %s", error.message)
        self._ollama_url = ""
        if env.get("ACE_OLLAMA_URL"):
            try:
                self._ollama_url = ollama_url(env["ACE_OLLAMA_URL"])
                log.info("Settings: Ollama is at %s", self._ollama_url)
            except AceError as error:
                log.warning("ACE_OLLAMA_URL was ignored. %s", error.message)
        wanted = env.get("ACE_PROVIDER", "mammouth")
        self._provider = wanted if wanted in self._offered else "mammouth"
        self._model = env.get("ACE_MODEL") or PRESETS[self._provider].model

    def choose(
        self, provider: str, model: str, url: str = "", key: SecretStr | None = None
    ) -> None:
        """Switch provider. Nothing changes unless everything is valid."""
        preset = self._preset(provider)
        model = model.strip() or preset.model
        if not model:
            raise AceError("Enter the name of a model.")
        if len(model) > 200 or not model.isprintable():
            raise AceError("That model name is not valid.")
        if provider == CUSTOM:
            url = clean_url(url or self._custom_url)
        checked = _clean_key(key) if key else None

        if provider == CUSTOM and url != self._custom_url:
            # A key belongs to one address. Never send it to another.
            self._entered.pop(CUSTOM, None)
            self._custom_url = url
        if checked:
            logs.hide(checked.get_secret_value())
            self._entered[provider] = checked
        self._provider = provider
        self._model = model
        # Logged only now that everything was valid: a refused value could be a misplaced key.
        log.info(
            "Settings: provider %s, model %s%s",
            provider,
            model,
            "; a key was entered" if checked else "",
        )

    def remove_key(self, provider: str) -> None:
        """Forget a key that was entered on screen."""
        if self._entered.pop(self._preset(provider).id, None):
            log.info("Settings: the key entered for %s was forgotten", provider)

    def connection(self) -> Connection:
        problem = self._problem()
        if problem:
            raise AceError(problem, 409)
        preset = PRESETS[self._provider]
        if preset.id == CUSTOM:
            preset = preset.model_copy(update={"base_url": self._custom_url})
        elif preset.id == OLLAMA and self._ollama_url:
            preset = preset.model_copy(update={"base_url": self._ollama_url})
        return Connection(preset=preset, model=self._model, key=self._key(preset.id) or NO_KEY)

    def _problem(self) -> str | None:
        preset = PRESETS[self._provider]
        if preset.key_needed and self._key(preset.id) is None:
            return f"Add a {preset.name} API key in Settings to use AI analysis."
        if preset.id == CUSTOM and not self._custom_url:
            return "Add the address of your model in Settings to use AI analysis."
        if not self._model:
            return f"Choose a {preset.name} model in Settings to use AI analysis."
        return None

    def view(self) -> SettingsView:
        return SettingsView(
            provider=self._provider,
            model=self._model,
            ready=self._problem() is None,
            custom_url=self._custom_url,
            providers=[
                ProviderStatus(
                    id=p.id,
                    name=p.name,
                    default_model=p.model,
                    key_url=p.key_url,
                    key_name=p.key_name,
                    key_needed=p.key_needed,
                    models_url=p.models_url,
                    cost=p.cost,
                    key_from=self._key_from(p.id),
                )
                for p in PRESETS.values()
                if p.id in self._offered
            ],
        )

    def _key_from(self, provider: str) -> Literal["env", "screen"] | None:
        if provider in self._entered:
            return "screen"
        if provider not in self._env:
            return None
        # The key from the environment is for the address from the environment.
        if provider == CUSTOM and self._custom_url != self._env_url:
            return None
        return "env"

    def _key(self, provider: str) -> SecretStr | None:
        source = self._key_from(provider)
        if source == "screen":
            return self._entered[provider]
        return SecretStr(self._env[provider]) if source == "env" else None

    def _preset(self, provider: str) -> Preset:
        if provider not in self._offered:
            raise AceError("That provider is not available.")
        return PRESETS[provider]


def _clean_key(key: SecretStr) -> SecretStr | None:
    value = key.get_secret_value().strip()
    if len(value) > 500 or not value.isascii() or not value.isprintable() or " " in value:
        raise AceError("That does not look like an API key.")
    return SecretStr(value) if value else None
