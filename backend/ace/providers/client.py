import logging
import re
import time
from typing import Any, Protocol

import httpx
import openai
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI

from ace import logs
from ace.providers.settings import OLLAMA, Connection, is_local

log = logging.getLogger(__name__)

TIMEOUT_SECONDS = 90
# A model on this computer is slower.
LOCAL_TIMEOUT_SECONDS = 600
MAX_REPLY_TOKENS = 4000
CUT_OFF = "The model's reply was too long and got cut off."


class ModelError(Exception):
    """A failed call, worded for the user. Never holds the provider's own text."""


class Model(Protocol):
    async def reply(self, system: str, user: str, name: str, schema: dict[str, Any]) -> str: ...

    async def converse(
        self, messages: list[BaseMessage], tools: list[dict[str, Any]], may_call: bool
    ) -> AIMessage: ...


class ChatModel:
    """Calls the chosen provider once per question, without retrying."""

    def __init__(self, connection: Connection, http: httpx.AsyncClient | None = None) -> None:
        self._name = connection.preset.name
        self._model = connection.model
        self._can_forbid_tools = connection.preset.can_forbid_tools
        # Ollama runs on the user's own computer, even when a container reaches it by another
        # name (ACE_OLLAMA_URL, ADR 20).
        self._local = is_local(connection.preset.base_url) or connection.preset.id == OLLAMA
        self._chat = ChatOpenAI(
            model=connection.model,
            api_key=connection.key,
            base_url=connection.preset.base_url,
            max_retries=0,
            timeout=LOCAL_TIMEOUT_SECONDS if self._local else TIMEOUT_SECONDS,
            max_tokens=MAX_REPLY_TOKENS,
            http_async_client=http,
            # Stated, because LangChain would otherwise choose by model name, and
            # most providers do not offer OpenAI's Responses API.
            use_responses_api=connection.preset.responses_api,
        )

        if connection.preset.id != "openai":
            # The library reads these from OPENAI_ORG_ID and OPENAI_PROJECT_ID
            # and would send them to every provider.
            client = self._chat.root_async_client
            client.organization = client.project = None

    async def reply(self, system: str, user: str, name: str, schema: dict[str, Any]) -> str:
        """Ask for JSON. Uses the schema as a constraint where the model allows it."""
        messages: list[BaseMessage] = [SystemMessage(system), HumanMessage(user)]
        constrained = self._chat.bind(
            response_format={
                "type": "json_schema",
                "json_schema": {"name": name, "strict": True, "schema": schema},
            }
        )
        # The prompt describes the format too, for models that refuse a schema.
        return (await self._ask(constrained, messages, name)).text

    async def converse(
        self, messages: list[BaseMessage], tools: list[dict[str, Any]], may_call: bool
    ) -> AIMessage:
        """Continue a conversation, where the model may ask to use a tool.

        ``may_call`` is False once the tool has been used. The tools are still
        sent, because some providers need them to read the earlier call. A
        provider that cannot be told to leave them alone does not get them.
        """
        if not may_call and not self._can_forbid_tools:
            tools = []
        choice = "auto" if may_call else "none"
        chat = self._chat.bind_tools(tools, tool_choice=choice) if tools else self._chat
        return await self._ask(chat, messages, "chat")

    async def _ask(
        self, chat: Runnable[Any, AIMessage], messages: list[BaseMessage], name: str
    ) -> AIMessage:
        """One call. If the model refuses the extra options, one more without them."""
        call = f"{self._name} {self._model} {name}"
        log.debug(
            "model call %s: %d messages, %d characters",
            call,
            len(messages),
            sum(len(message.text) for message in messages),
        )
        for message in messages:
            logs.trace(log, "model call %s, %s message: %s", call, message.type, message.text)
        start = time.perf_counter()
        try:
            try:
                message = await chat.ainvoke(messages)
            except openai.BadRequestError:
                if chat is self._chat:
                    raise
                log.info("model call %s: the options were refused; asking again without them", call)
                message = await self._chat.ainvoke(messages)
        except openai.OpenAIError as error:
            # The provider's own text is not logged: it can repeat part of a key.
            log.warning(
                "model call %s failed after %d ms: %s%s",
                call,
                logs.milliseconds(start),
                type(error).__name__,
                f" (status {error.status_code})"
                if isinstance(error, openai.APIStatusError)
                else "",
            )
            raise ModelError(self._explain(error)) from None
        took = logs.milliseconds(start)
        logs.trace(log, "model call %s reply: %s", call, message.text)
        if message.tool_calls:
            logs.trace(log, "model call %s asks for tools: %s", call, message.tool_calls)
        about = message.response_metadata
        if about.get("finish_reason") == "length" or about.get("status") == "incomplete":
            log.warning("model call %s: the reply was cut off after %d ms", call, took)
            raise ModelError(CUT_OFF)
        usage = message.usage_metadata or {}
        log.info(
            "model call %s: %s tokens in, %s out, %d ms",
            call,
            usage.get("input_tokens"),
            usage.get("output_tokens"),
            took,
        )
        return message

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
            hint = "Is it running?" if self._local else "Check your connection."
            return f"{name} could not be reached. {hint}"
        if isinstance(error, openai.APIStatusError):
            if error.status_code in (402, 403):
                return f"{name} refused the request. Check your credit and the model you chose."
            hint = ""
            if self._local and error.status_code >= 500:
                hint = " This computer may be short of memory. Try a smaller model."
            return f"{name} could not answer (error {error.status_code}).{hint}"
        return f"{name} could not answer."
