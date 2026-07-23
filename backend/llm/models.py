"""Strict LLM extraction envelope used by the typed Hylos adapter."""
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, model_validator


class StructuredHylosExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "unsupported"]
    query: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_status(self):
        if self.status == "ok" and self.query is None:
            raise ValueError("Successful response requires query")
        if self.status == "unsupported" and self.query is not None:
            raise ValueError("Unsupported response must not include query")
        return self
