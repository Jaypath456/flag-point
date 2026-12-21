"""The base every contract shares."""

from __future__ import annotations

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

Sha256 = Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]


class Contract(BaseModel):
    """Strict and frozen. Unknown keys are errors and values are not converted between types."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
