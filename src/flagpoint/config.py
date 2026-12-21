"""Run limits, and model gateway settings read from the environment."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import dotenv_values
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from flagpoint.paths import REPO_ROOT


class AgentBudget(BaseModel):
    """Per-run limits for one agent version (docs/plan.md section 6).

    Tools are allowed through turn `tool_turns`, the plan is due on the next turn,
    and the last turn is kept for one repair.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    max_model_turns: int = Field(gt=0)
    max_tool_calls: int = Field(gt=0)
    tool_turns: int = Field(gt=0)


V1_BUDGET = AgentBudget(max_model_turns=8, max_tool_calls=6, tool_turns=6)


DEFAULT_ENV_FILE = REPO_ROOT / ".env"
ENV_PREFIX = "FLAGPOINT_"


class Settings(BaseModel):
    """Model gateway settings. A value is None when it is not set."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    llm_api_key: SecretStr | None = None
    llm_base_url: str | None = None
    llm_model: str | None = None


def load_settings(env_file: Path | None = DEFAULT_ENV_FILE) -> Settings:
    """Read the FLAGPOINT_LLM_* variables, falling back to `env_file` if it exists.

    A variable set in the environment wins over the file. The file's values are not
    copied into the process environment, so child processes do not inherit them.
    """
    from_file = dotenv_values(env_file) if env_file is not None and env_file.is_file() else {}
    values: dict[str, str] = {}
    for field in Settings.model_fields:
        name = ENV_PREFIX + field.upper()
        value = os.environ.get(name, "").strip() or (from_file.get(name) or "").strip()
        if value:
            values[field] = value
    return Settings.model_validate(values)
