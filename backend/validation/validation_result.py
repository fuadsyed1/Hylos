from dataclasses import dataclass, field


@dataclass
class ValidationResult:
    valid: bool = True

    errors: list = field(default_factory=list)

    warnings: list = field(default_factory=list)

    suggestions: list = field(default_factory=list)