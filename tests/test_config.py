"""Budget values and settings loading."""

from __future__ import annotations

import os

import pytest
from pydantic import ValidationError

from flagpoint.config import V1_BUDGET, load_settings

NAMES = ("FLAGPOINT_LLM_API_KEY", "FLAGPOINT_LLM_BASE_URL", "FLAGPOINT_LLM_MODEL")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in NAMES:
        monkeypatch.delenv(name, raising=False)


def test_v1_budget_values():
    assert V1_BUDGET.max_model_turns == 8
    assert V1_BUDGET.max_tool_calls == 6
    assert V1_BUDGET.tool_turns == 6


def test_budget_keeps_two_turns_for_the_plan_and_the_repair():
    assert V1_BUDGET.max_model_turns - V1_BUDGET.tool_turns == 2


def test_budget_is_frozen():
    with pytest.raises(ValidationError):
        V1_BUDGET.max_tool_calls = 99


def test_settings_are_none_when_unset():
    settings = load_settings(env_file=None)
    assert settings.llm_api_key is None
    assert settings.llm_base_url is None
    assert settings.llm_model is None


def test_settings_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("FLAGPOINT_LLM_API_KEY", "test-key")
    monkeypatch.setenv("FLAGPOINT_LLM_BASE_URL", "https://gateway.example/v1")
    monkeypatch.setenv("FLAGPOINT_LLM_MODEL", "  test-model  ")
    settings = load_settings(env_file=None)
    assert settings.llm_api_key.get_secret_value() == "test-key"
    assert settings.llm_base_url == "https://gateway.example/v1"
    assert settings.llm_model == "test-model"


def test_api_key_is_hidden_when_printed(monkeypatch):
    monkeypatch.setenv("FLAGPOINT_LLM_API_KEY", "test-key")
    settings = load_settings(env_file=None)
    assert "test-key" not in repr(settings)
    assert "test-key" not in str(settings.model_dump())


def test_environment_wins_over_file_and_file_is_not_exported(monkeypatch, tmp_path):
    env_file = tmp_path / "settings.env"
    env_file.write_text("FLAGPOINT_LLM_MODEL=from-file\nFLAGPOINT_LLM_BASE_URL=https://file.example\n")
    monkeypatch.setenv("FLAGPOINT_LLM_MODEL", "from-env")
    settings = load_settings(env_file=env_file)
    assert settings.llm_model == "from-env"
    assert settings.llm_base_url == "https://file.example"
    assert "FLAGPOINT_LLM_BASE_URL" not in os.environ
