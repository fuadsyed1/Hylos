from dataclasses import dataclass, field


@dataclass
class HylosQuery:
    rule: str

    design: str = None
    design_space: str = None

    targets: list = field(default_factory=list)

    constraints: list = field(default_factory=list)

    preferences: list = field(default_factory=list)

    avoid_conditions: list = field(default_factory=list)

    knowledge_sources: list = field(default_factory=list)

    history_sources: list = field(default_factory=list)

    certificates: list = field(default_factory=list)

    validators: list = field(default_factory=list)

    correction_policy: str = None

    budget: int = None

    k: int = 100