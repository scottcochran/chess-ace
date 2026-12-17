import logging
import re
from typing import Any, Protocol

import httpx
import openai
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from ace.providers.settings import Connection

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 90
MAX_REPLY_TOKENS = 4000
CUT_OFF = "The model's reply was too long and got cut off."


class ModelError(Exception):
    """A failed call, worded for the user. Never holds the provider's own text."""


class Model(Protocol):
    async def reply(self, system: str, user: str, name: str, schema: dict[str, Any]) -> str: ...


class ChatModel:
    """Calls the chosen provider once per question, without retrying."""

    def __init__(self, connection: Connection, http: httpx.AsyncClient | None = None) -> None:
        self._name = connection.preset.name
        self._model = connection.model
        self._chat = ChatOpenAI(
            model=connection.model,
            api_key=connection.key,
            base_url=connection.preset.base_url,
            max_retries=0,
            timeout=TIMEOUT_SECONDS,
            max_tokens=MAX_REPLY_TOKENS,
            http_async_client=http,
        )

    async def reply(self, system: str, user: str, name: str, schema: dict[str, Any]) -> str:
        """Ask for JSON. Uses the schema as a constraint where the model allows it."""
        messages = [SystemMessage(system), HumanMessage(user)]
        constrained = self._chat.bind(
            response_format={
                "type": "json_schema",
                "json_schema": {"name": name, "strict": True, "schema": schema},
            }
        )
        try:
            try:
                message = await constrained.ainvoke(messages)
            except openai.BadRequestError:
                # Some models refuse a schema. The prompt describes the format too.
                message = await self._chat.ainvoke(messages)
        except openai.OpenAIError as error:
            raise ModelError(self._explain(error)) from None
        if message.response_metadata.get("finish_reason") == "length":
            raise ModelError(CUT_OFF)
        usage = message.usage_metadata or {}
        log.info(
            "%s %s %s: %s tokens in, %s out",
            self._name,
            self._model,
            name,
            usage.get("input_tokens"),
            usage.get("output_tokens"),
        )
        return message.text

    def _explain(self, error: openai.OpenAIError) -> str:
        name = self._name
        if isinstance(error, openai.LengthFinishReasonError):
            return CUT_OFF
        if isinstance(error, openai.AuthenticationError):
            return f"{name} did not accept the API key. Check it in Settings."
        if isinstance(error, openai.RateLimitError):
            wait = error.response.headers.get("retry-after", "")
            when = f"Try again in {wait} s." if re.fullmatch(r"\d{1,6}", wait) else "Try later."
            return f"{name}'s usage limit was reached. {when}"
        if isinstance(error, openai.NotFoundError):
            return f"{name} has no model called {self._model}. Change it in Settings."
        if isinstance(error, openai.APITimeoutError):
            return f"{name} took too long to reply."
        if isinstance(error, openai.APIConnectionError):
            return f"{name} could not be reached. Check your connection."
        if isinstance(error, openai.APIStatusError):
            if error.status_code in (402, 403):
                return f"{name} refused the request. Check your credit and the model you chose."
            return f"{name} could not answer (error {error.status_code})."
        return f"{name} could not answer."
