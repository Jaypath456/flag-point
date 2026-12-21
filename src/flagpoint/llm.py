"""Chat-completions gateway client."""

from __future__ import annotations

import openai

from flagpoint.actions import parse_action
from flagpoint.config import ENV_PREFIX, Settings
from flagpoint.errors import ConfigError, TransientLLMError

__all__ = ["TIMEOUT_S", "GatewayLLM", "parse_action"]
TIMEOUT_S = 60.0


class GatewayLLM:
    """Client for any chat-completions endpoint. The API key never leaves this object."""

    def __init__(self, settings: Settings) -> None:
        missing = [ENV_PREFIX + name.upper() for name, value in settings if not value]
        if missing:
            raise ConfigError(f"missing environment variables: {', '.join(missing)}")
        self.model = settings.llm_model
        self._key = settings.llm_api_key.get_secret_value()
        self.last_usage: dict[str, int | None] | None = None
        self._client = openai.OpenAI(base_url=settings.llm_base_url, api_key=self._key,
                                     timeout=TIMEOUT_S, max_retries=0)  # the graph owns retries

    def __repr__(self) -> str:
        return f"GatewayLLM(model={self.model!r})"

    def complete(self, messages: list[dict[str, str]]) -> str:
        """Send chat messages and return the raw reply text ("" if there is none)."""
        self.last_usage = None
        # Provider error text can quote the key, so it is never passed on.
        try:
            response = self._client.chat.completions.create(
                model=self.model, messages=messages, temperature=0,
                response_format={"type": "json_object"})
        except openai.APITimeoutError:
            raise TransientLLMError(f"model request timed out after {TIMEOUT_S:g} s") from None
        except openai.APIConnectionError:
            raise TransientLLMError("could not connect to the gateway") from None
        except openai.APIStatusError as error:
            if error.status_code >= 500 or error.status_code == 429:
                raise TransientLLMError(f"gateway returned HTTP {error.status_code}") from None
            raise ConfigError(f"gateway rejected the request with HTTP {error.status_code}; "
                              f"check the {ENV_PREFIX}LLM_* settings") from None
        except openai.APIError:
            raise ConfigError("gateway sent a reply that could not be read") from None
        usage = getattr(response, "usage", None)
        if usage is not None:
            self.last_usage = {name: getattr(usage, name, None)
                               for name in ("prompt_tokens", "completion_tokens")}
        choices = getattr(response, "choices", None) or []
        content = choices[0].message.content if choices else None
        return (content or "").replace(self._key, "***")
