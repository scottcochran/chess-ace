import os
from pathlib import Path
from typing import Literal

from dotenv import dotenv_values
from pydantic import BaseModel, SecretStr

from ace.errors import AceError

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Preset(BaseModel):
    id: str
    name: str
    base_url: str
    model: str
    """The model to start with."""
    key_name: str
    """The environment variable that holds the key."""
    key_url: str
    free: bool


PRESETS = {
    preset.id: preset
    for preset in (
        Preset(
            id="mammouth",
            name="Mammouth",
            base_url="https://api.mammouth.ai/v1",
            model="gpt-6-luna",
            key_name="MAMMOUTH_API_KEY",
            key_url="https://mammouth.ai/mammouth-api",
            free=False,
        ),
        Preset(
            id="groq",
            name="Groq",
            base_url="https://api.groq.com/openai/v1",
            model="openai/gpt-oss-120b",
            key_name="GROQ_API_KEY",
            key_url="https://console.groq.com/keys",
            free=True,
        ),
    )
}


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
    free: bool
    key_from: Literal["env", "screen"] | None


class SettingsView(BaseModel):
    """Settings as the page sees them. Never includes a key."""

    provider: str
    model: str
    ready: bool
    providers: list[ProviderStatus]


class Settings:
    """The chosen provider, and each provider's key.

    Keys come from the environment or ``.env``. Keys entered on screen are
    held here only, so they are gone after a restart.
    """

    def __init__(self, env: dict[str, str] | None = None) -> None:
        if env is None:
            stored = {k: v for k, v in dotenv_values(ENV_FILE).items() if v}
            env = {**stored, **os.environ}
        self._env = {p.id: env[p.key_name] for p in PRESETS.values() if env.get(p.key_name)}
        self._entered: dict[str, SecretStr] = {}
        wanted = env.get("ACE_PROVIDER", "mammouth")
        self._provider = wanted if wanted in PRESETS else "mammouth"
        self._model = env.get("ACE_MODEL") or PRESETS[self._provider].model

    def choose(self, provider: str, model: str) -> None:
        preset = self._preset(provider)
        model = model.strip()
        if len(model) > 200 or not model.isprintable():
            raise AceError("That model name is not valid.")
        self._provider = provider
        self._model = model or preset.model

    def set_key(self, provider: str, key: SecretStr) -> None:
        """Hold a key in memory. An empty one removes it."""
        self._preset(provider)
        value = key.get_secret_value().strip()
        if not value:
            self._entered.pop(provider, None)
        elif len(value) > 500 or not value.isascii() or not value.isprintable() or " " in value:
            raise AceError("That does not look like an API key.")
        else:
            self._entered[provider] = SecretStr(value)

    def connection(self) -> Connection:
        preset = PRESETS[self._provider]
        key = self._key(preset.id)
        if key is None:
            raise AceError(f"Add a {preset.name} API key in Settings to use AI analysis.", 409)
        return Connection(preset=preset, model=self._model, key=key)

    def view(self) -> SettingsView:
        return SettingsView(
            provider=self._provider,
            model=self._model,
            ready=self._key(self._provider) is not None,
            providers=[
                ProviderStatus(
                    id=p.id,
                    name=p.name,
                    default_model=p.model,
                    key_url=p.key_url,
                    key_name=p.key_name,
                    free=p.free,
                    key_from="screen"
                    if p.id in self._entered
                    else "env"
                    if p.id in self._env
                    else None,
                )
                for p in PRESETS.values()
            ],
        )

    def _key(self, provider: str) -> SecretStr | None:
        if provider in self._entered:
            return self._entered[provider]
        return SecretStr(self._env[provider]) if provider in self._env else None

    @staticmethod
    def _preset(provider: str) -> Preset:
        if provider not in PRESETS:
            raise AceError("That provider is not available.")
        return PRESETS[provider]
