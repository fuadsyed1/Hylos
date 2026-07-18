from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, model_validator


RuleName = Literal[
    "basic_retrieval",
    "hard_constraint",
    "preference_ranking",
    "full_hylos_query",
]


class ModelSlots(BaseModel):
    model_config = ConfigDict(extra="forbid")

    design: str | None = None
    design_space: str | None = None
    k: int = 10
    constraint_property: str | None = None
    constraint_operator: str | None = None
    constraint_value: Any = None
    preference_property: str | None = None
    preference_direction: Literal["highest", "lowest"] | None = None
    property: str | None = None


class ModelConversion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok", "clarification"] = "ok"
    rule: RuleName | None = None
    slots: ModelSlots | None = None
    message: str | None = None

    @model_validator(mode="after")
    def validate_status(self):
        if self.status == "ok" and (self.rule is None or self.slots is None):
            raise ValueError("Successful response requires rule and slots")
        if self.status == "clarification" and not self.message:
            raise ValueError("Clarification response requires message")
        return self
