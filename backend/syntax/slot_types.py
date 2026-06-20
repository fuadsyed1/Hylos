from enum import Enum


class SlotType(str, Enum):
    TEXT = "text"
    NUMBER = "number"
    DATASET = "dataset"
    FIELD = "field"
    OPERATOR = "operator"
    CONDITION = "condition"