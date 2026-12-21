"""GatewayLLM against a stand-in client. Nothing is sent over the network."""

from types import SimpleNamespace

import httpx2
import openai
import pytest

from flagpoint.config import Settings
from flagpoint.errors import ConfigError, TransientLLMError
from flagpoint.llm import TIMEOUT_S, GatewayLLM

KEY = "unit-test-key"
SETTINGS = Settings(llm_api_key=KEY, llm_base_url="https://gateway.example/v1", llm_model="m")
REQUEST = httpx2.Request("POST", "https://gateway.example/v1")


def status_error(code):
    response = httpx2.Response(code, request=REQUEST)
    return openai.APIStatusError(f"bad key {KEY}", response=response, body=None)


def client(monkeypatch, outcome):
    """Replace the SDK client; return what it was built and called with."""
    seen = {}

    def create(**kwargs):
        seen["call"] = kwargs
        if isinstance(outcome, Exception):
            raise outcome
        message = SimpleNamespace(content=outcome)
        usage = SimpleNamespace(prompt_tokens=3, completion_tokens=2)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)], usage=usage)

    def build(**kwargs):
        seen["built"] = kwargs
        completions = SimpleNamespace(create=create)
        return SimpleNamespace(chat=SimpleNamespace(completions=completions))

    monkeypatch.setattr(openai, "OpenAI", build)
    return seen


def test_request_settings_and_reply(monkeypatch):
    seen = client(monkeypatch, f"echo {KEY}")
    llm = GatewayLLM(SETTINGS)
    assert llm.complete([{"role": "user", "content": "hi"}]) == "echo ***"
    assert seen["call"]["temperature"] == 0 and seen["call"]["model"] == "m"
    assert seen["call"]["response_format"] == {"type": "json_object"}
    assert seen["built"]["timeout"] == TIMEOUT_S and seen["built"]["max_retries"] == 0
    assert llm.last_usage == {"prompt_tokens": 3, "completion_tokens": 2}
    assert KEY not in repr(llm)


@pytest.mark.parametrize(("raised", "expected"), [
    (openai.APITimeoutError(request=REQUEST), TransientLLMError),
    (openai.APIConnectionError(request=REQUEST), TransientLLMError),
    (status_error(500), TransientLLMError),
    (status_error(503), TransientLLMError),
    (status_error(429), TransientLLMError),
    (status_error(401), ConfigError),
    (status_error(404), ConfigError),
])
def test_errors_are_translated_without_the_provider_text(monkeypatch, raised, expected):
    client(monkeypatch, raised)
    with pytest.raises(expected) as error:
        GatewayLLM(SETTINGS).complete([])
    assert KEY not in str(error.value) and error.value.__suppress_context__


def test_missing_settings_are_named():
    with pytest.raises(ConfigError, match="FLAGPOINT_LLM_API_KEY, FLAGPOINT_LLM_MODEL"):
        GatewayLLM(Settings(llm_base_url="https://gateway.example/v1"))
