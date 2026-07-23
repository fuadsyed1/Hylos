"""The authoritative typed Hylos surface language.

This module is deliberately the single source of truth for the paper's
surface grammar, typed catalogue binding, rendering, and round-trip parsing.
It does not execute a design study.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import Enum
import re
from typing import Iterable, Sequence


class HylosLanguageError(ValueError):
    """A query cannot be represented by the official Hylos language."""


class PropertySort(str, Enum):
    NUMERIC = "numeric"
    BOOLEAN = "boolean"
    CATEGORICAL = "categorical"


class NumericOperator(str, Enum):
    GREATER_EQUAL = ">="
    LESS_EQUAL = "<="
    EQUAL = "="
    BETWEEN = "BETWEEN"


class PreferenceDirection(str, Enum):
    HIGH = "HIGH"
    LOW = "LOW"
    NEAR = "NEAR"


def normalize_identifier(value: str) -> str:
    return re.sub(r"[\W_]+", "", value.casefold(), flags=re.UNICODE)


def _require_identifier(value: str, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise HylosLanguageError(f"{label} is required")
    return value.strip()


@dataclass(frozen=True)
class PropertyDefinition:
    name: str
    sort: PropertySort
    unit: str | None = None


@dataclass(frozen=True)
class NumericValue:
    text: str
    value: Decimal
    unit: str | None = None

    @classmethod
    def parse(cls, raw: str) -> "NumericValue":
        match = re.fullmatch(
            r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)\s*([^\s]+)?\s*",
            raw,
        )
        if not match:
            raise HylosLanguageError(f"Invalid numeric value: {raw}")
        try:
            value = Decimal(match.group(1))
        except InvalidOperation as error:
            raise HylosLanguageError(f"Invalid numeric value: {raw}") from error
        if not value.is_finite():
            raise HylosLanguageError(f"Invalid numeric value: {raw}")
        return cls(match.group(1), value, match.group(2))

    def render(self) -> str:
        return f"{self.text}{f' {self.unit}' if self.unit else ''}"


class TypedRegistry:
    """Case- and punctuation-insensitive registry preserving canonical names."""

    def __init__(self, entries: Iterable[str]):
        self.entries = tuple(dict.fromkeys(_require_identifier(item, "Identifier") for item in entries))
        self._by_normalized: dict[str, list[str]] = {}
        for entry in self.entries:
            self._by_normalized.setdefault(normalize_identifier(entry), []).append(entry)

    def resolve(self, raw: str, label: str) -> str:
        value = _require_identifier(raw, label)
        matches = self._by_normalized.get(normalize_identifier(value), [])
        if not matches:
            raise HylosLanguageError(f"Unknown {label}: {value}")
        if len(matches) != 1:
            raise HylosLanguageError(f"Ambiguous {label}: {value}")
        return matches[0]


class PropertyRegistry:
    def __init__(self, entries: Iterable[PropertyDefinition]):
        self.entries = tuple(entries)
        self._by_normalized: dict[str, list[PropertyDefinition]] = {}
        for entry in self.entries:
            self._by_normalized.setdefault(normalize_identifier(entry.name), []).append(entry)

    def resolve(self, raw: str) -> PropertyDefinition:
        value = _require_identifier(raw, "Property")
        matches = self._by_normalized.get(normalize_identifier(value), [])
        if not matches:
            raise HylosLanguageError(f"Unknown property: {value}")
        if len(matches) != 1:
            raise HylosLanguageError(f"Ambiguous property: {value}")
        return matches[0]


@dataclass(frozen=True)
class HylosCatalog:
    design_spaces: TypedRegistry
    properties: PropertyRegistry
    knowledge_sources: TypedRegistry
    history_sources: TypedRegistry
    avoidance_items: TypedRegistry
    descriptor_families: TypedRegistry
    certificates: TypedRegistry
    validators: TypedRegistry
    correction_policies: TypedRegistry
    explanation_fields: TypedRegistry


GENERATION_ONLY_RESOURCES = {
    "knowledge_sources": ("dye_optics_rules", "chemical_validity_rules"),
    "history_sources": ("matflow_dye_corpus",),
    "avoidance_items": ("training_set_duplicates",),
    "descriptor_families": ("latent_space", "decoder"),
    "certificates": ("epsilon_target_fit", "validity", "novelty", "synthesizability"),
    "validators": ("RDKit", "ASKCOS", "DFT"),
    "correction_policies": ("closed_loop",),
    "explanation_fields": ("motif_contributions",),
}

PAPER_EXAMPLE_DESIGN_SPACES = ("organic_dye_molecules",)

PAPER_PROPERTIES = (
    PropertyDefinition("extinction_coefficient", PropertySort.NUMERIC),
    PropertyDefinition("chemical_validity", PropertySort.BOOLEAN),
    PropertyDefinition("SCScore", PropertySort.NUMERIC),
    PropertyDefinition("aromaticity", PropertySort.NUMERIC),
    PropertyDefinition("novelty_to_pubchem", PropertySort.NUMERIC),
)


def _property_sort(schema_type: str) -> PropertySort:
    normalized = (schema_type or "string").casefold()
    if normalized in {"number", "integer", "float", "decimal"}:
        return PropertySort.NUMERIC
    if normalized in {"boolean", "bool"}:
        return PropertySort.BOOLEAN
    return PropertySort.CATEGORICAL


def catalog_from_schema(schema: dict, *, include_paper_examples: bool = False) -> HylosCatalog:
    if not isinstance(schema, dict):
        raise HylosLanguageError("Dataset schema is missing or malformed")
    dataset_name = _require_identifier(schema.get("dataset_name"), "Dataset name")
    columns = schema.get("columns")
    if not isinstance(columns, list):
        raise HylosLanguageError("Dataset schema columns are missing or malformed")
    properties = []
    for column in columns:
        if not isinstance(column, dict):
            raise HylosLanguageError("Dataset schema contains a malformed column")
        properties.append(PropertyDefinition(
            _require_identifier(column.get("name"), "Dataset property"),
            _property_sort(column.get("type")),
            column.get("unit"),
        ))
    if include_paper_examples:
        properties.extend(PAPER_PROPERTIES)
    return HylosCatalog(
        TypedRegistry((
            dataset_name,
            *(PAPER_EXAMPLE_DESIGN_SPACES if include_paper_examples else ()),
        )),
        PropertyRegistry(properties),
        TypedRegistry(GENERATION_ONLY_RESOURCES["knowledge_sources"]),
        TypedRegistry(GENERATION_ONLY_RESOURCES["history_sources"]),
        TypedRegistry(GENERATION_ONLY_RESOURCES["avoidance_items"]),
        TypedRegistry(GENERATION_ONLY_RESOURCES["descriptor_families"]),
        TypedRegistry(GENERATION_ONLY_RESOURCES["certificates"]),
        TypedRegistry(GENERATION_ONLY_RESOURCES["validators"]),
        TypedRegistry(GENERATION_ONLY_RESOURCES["correction_policies"]),
        TypedRegistry(GENERATION_ONLY_RESOURCES["explanation_fields"]),
    )


@dataclass(frozen=True)
class NumericExpression:
    property: PropertyDefinition
    operator: NumericOperator
    value: NumericValue
    upper_value: NumericValue | None = None


@dataclass(frozen=True)
class BooleanExpression:
    property: PropertyDefinition
    value: bool


@dataclass(frozen=True)
class MembershipExpression:
    property: PropertyDefinition
    values: tuple[str | NumericValue | bool, ...]


HardExpression = NumericExpression | BooleanExpression | MembershipExpression


@dataclass(frozen=True)
class Preference:
    property: PropertyDefinition
    direction: PreferenceDirection
    near_value: NumericValue | None = None


@dataclass(frozen=True)
class HylosQuery:
    design: str
    design_space: str
    return_count: int
    knowledge_sources: tuple[str, ...] = ()
    history_source: str | None = None
    targets: tuple[NumericExpression, ...] = ()
    constraints: tuple[HardExpression, ...] = ()
    preferences: tuple[Preference, ...] = ()
    avoid_items: tuple[str, ...] = ()
    intervention_families: tuple[str, ...] = ()
    intervention_budget: int | None = None
    certificates: tuple[str, ...] = ()
    validators: tuple[str, ...] = ()
    validation_budget: int | None = None
    correction_policy: str | None = None
    explanation_fields: tuple[str, ...] = ()


def _unique(items: Sequence, label: str) -> tuple:
    if not items:
        raise HylosLanguageError(f"{label} list must not be empty")
    if len(set(items)) != len(items):
        raise HylosLanguageError(f"Duplicate {label} item")
    return tuple(items)


def _validate_number(value: NumericValue, prop: PropertyDefinition) -> None:
    if prop.sort is not PropertySort.NUMERIC:
        raise HylosLanguageError(f"Property {prop.name} is not numeric")
    if prop.unit and value.unit and prop.unit != value.unit:
        raise HylosLanguageError(f"Incompatible unit for {prop.name}: {value.unit}")
    if prop.unit and not value.unit:
        # A plain number is permitted for a catalog property whose dataset values
        # already carry the declared unit; it renders without an invented unit.
        return


def validate_query(query: HylosQuery, catalog: HylosCatalog) -> HylosQuery:
    _require_identifier(query.design, "DESIGN")
    if query.design_space != catalog.design_spaces.resolve(query.design_space, "design space"):
        raise HylosLanguageError("Design space must use canonical catalog spelling")
    if not isinstance(query.return_count, int) or isinstance(query.return_count, bool) or query.return_count < 1:
        raise HylosLanguageError("RETURN count must be an integer greater than or equal to 1")
    for sources, registry, label in (
        (query.knowledge_sources, catalog.knowledge_sources, "knowledge source"),
        (query.avoid_items, catalog.avoidance_items, "avoidance item"),
        (query.intervention_families, catalog.descriptor_families, "descriptor family"),
        (query.certificates, catalog.certificates, "certificate"),
        (query.validators, catalog.validators, "validator"),
        (query.explanation_fields, catalog.explanation_fields, "explanation field"),
    ):
        if sources:
            _unique(sources, label)
            for item in sources:
                if item != registry.resolve(item, label):
                    raise HylosLanguageError(f"{label} must use canonical catalog spelling")
    if query.history_source is not None:
        if query.history_source != catalog.history_sources.resolve(query.history_source, "history source"):
            raise HylosLanguageError("History source must use canonical catalog spelling")
    if query.correction_policy is not None:
        if query.correction_policy != catalog.correction_policies.resolve(query.correction_policy, "correction policy"):
            raise HylosLanguageError("Correction policy must use canonical catalog spelling")
    if query.validators and query.validation_budget is None:
        raise HylosLanguageError("VALIDATE BY requires an inline budget")
    if query.validation_budget is not None and (not isinstance(query.validation_budget, int) or isinstance(query.validation_budget, bool) or query.validation_budget < 0):
        raise HylosLanguageError("Validation budget must be a non-negative integer")
    if query.intervention_families:
        if query.intervention_budget is not None and (not isinstance(query.intervention_budget, int) or isinstance(query.intervention_budget, bool) or query.intervention_budget < 0):
            raise HylosLanguageError("Intervention budget must be a non-negative integer")
    elif query.intervention_budget is not None:
        raise HylosLanguageError("Intervention budget requires IF EMPTY INTERVENE ON")
    for expressions, label in (
        (query.targets, "TARGET"),
        (query.constraints, "SUBJECT TO"),
        (query.preferences, "PREFER"),
    ):
        if len(set(expressions)) != len(expressions):
            raise HylosLanguageError(f"Duplicate {label} item")
    for expression in query.targets:
        _validate_numeric_expression(expression)
    for expression in query.constraints:
        _validate_hard_expression(expression)
    _validate_constraint_consistency(query.constraints)
    for preference in query.preferences:
        if preference.direction is PreferenceDirection.NEAR:
            if preference.near_value is None:
                raise HylosLanguageError("PREFER NEAR requires a numeric value")
            _validate_number(preference.near_value, preference.property)
        elif preference.near_value is not None:
            raise HylosLanguageError("Only PREFER NEAR accepts a numeric value")
    return query


def _validate_numeric_expression(expression: NumericExpression) -> None:
    _validate_number(expression.value, expression.property)
    if expression.operator is NumericOperator.BETWEEN:
        if expression.upper_value is None:
            raise HylosLanguageError("BETWEEN requires lower and upper bounds")
        _validate_number(expression.upper_value, expression.property)
        if expression.value.unit != expression.upper_value.unit:
            raise HylosLanguageError("BETWEEN bounds must use compatible units")
        if expression.value.value > expression.upper_value.value:
            raise HylosLanguageError("BETWEEN lower bound must not exceed upper bound")
    elif expression.upper_value is not None:
        raise HylosLanguageError("Only BETWEEN accepts two values")


def _validate_hard_expression(expression: HardExpression) -> None:
    if isinstance(expression, NumericExpression):
        _validate_numeric_expression(expression)
    elif isinstance(expression, BooleanExpression):
        if expression.property.sort is not PropertySort.BOOLEAN:
            raise HylosLanguageError(f"Property {expression.property.name} is not boolean")
    elif isinstance(expression, MembershipExpression):
        _unique(expression.values, "membership")
        for value in expression.values:
            if expression.property.sort is PropertySort.NUMERIC:
                if not isinstance(value, NumericValue):
                    raise HylosLanguageError("Membership value must be numeric")
                _validate_number(value, expression.property)
            elif expression.property.sort is PropertySort.BOOLEAN:
                if not isinstance(value, bool):
                    raise HylosLanguageError("Membership value must be boolean")
            elif not isinstance(value, str) or not value:
                raise HylosLanguageError("Membership value must be categorical")
    else:
        raise HylosLanguageError("Unsupported SUBJECT TO expression")


def _validate_constraint_consistency(constraints: Sequence[HardExpression]) -> None:
    """Reject constraint sets whose intersection is empty.

    Individual expressions are type-checked above.  This second pass is the
    semantic check that prevents an NL request from silently retaining only
    one of several constraints on the same property.
    """
    numeric: dict[PropertyDefinition, list[NumericExpression]] = {}
    boolean: dict[PropertyDefinition, list[BooleanExpression]] = {}
    membership: dict[PropertyDefinition, list[MembershipExpression]] = {}
    for expression in constraints:
        if isinstance(expression, NumericExpression):
            numeric.setdefault(expression.property, []).append(expression)
        elif isinstance(expression, BooleanExpression):
            boolean.setdefault(expression.property, []).append(expression)
        else:
            membership.setdefault(expression.property, []).append(expression)

    for prop, expressions in numeric.items():
        units = {value.unit for expression in expressions for value in (expression.value, expression.upper_value) if value is not None}
        if len(units) > 1:
            raise HylosLanguageError(f"Incompatible constraint units for {prop.name}")
        lower: Decimal | None = None
        upper: Decimal | None = None
        for expression in expressions:
            if expression.operator is NumericOperator.GREATER_EQUAL:
                lower = expression.value.value if lower is None else max(lower, expression.value.value)
            elif expression.operator is NumericOperator.LESS_EQUAL:
                upper = expression.value.value if upper is None else min(upper, expression.value.value)
            elif expression.operator is NumericOperator.EQUAL:
                lower = expression.value.value if lower is None else max(lower, expression.value.value)
                upper = expression.value.value if upper is None else min(upper, expression.value.value)
            else:
                assert expression.upper_value is not None
                lower = expression.value.value if lower is None else max(lower, expression.value.value)
                upper = expression.upper_value.value if upper is None else min(upper, expression.upper_value.value)
        if lower is not None and upper is not None and lower > upper:
            raise HylosLanguageError(f"Contradictory numeric constraints for {prop.name}")

    for prop, expressions in boolean.items():
        if len({expression.value for expression in expressions}) > 1:
            raise HylosLanguageError(f"Contradictory boolean constraints for {prop.name}")

    for prop, expressions in membership.items():
        def membership_key(value):
            return (value.value, value.unit) if isinstance(value, NumericValue) else value

        allowed = set(membership_key(value) for value in expressions[0].values)
        for expression in expressions[1:]:
            allowed &= {membership_key(value) for value in expression.values}
        if not allowed:
            raise HylosLanguageError(f"Contradictory membership constraints for {prop.name}")
        if prop.sort is PropertySort.BOOLEAN and prop in boolean:
            if boolean[prop][0].value not in allowed:
                raise HylosLanguageError(f"Contradictory boolean and membership constraints for {prop.name}")
        if prop.sort is PropertySort.NUMERIC and prop in numeric:
            units = {unit for _, unit in allowed}
            numeric_units = {value.unit for expression in numeric[prop] for value in (expression.value, expression.upper_value) if value is not None}
            if units | numeric_units and len(units | numeric_units) > 1:
                raise HylosLanguageError(f"Incompatible constraint units for {prop.name}")
            lower: Decimal | None = None
            upper: Decimal | None = None
            for expression in numeric[prop]:
                if expression.operator is NumericOperator.GREATER_EQUAL:
                    lower = expression.value.value if lower is None else max(lower, expression.value.value)
                elif expression.operator is NumericOperator.LESS_EQUAL:
                    upper = expression.value.value if upper is None else min(upper, expression.value.value)
                elif expression.operator is NumericOperator.EQUAL:
                    lower = upper = expression.value.value
                else:
                    assert expression.upper_value is not None
                    lower = expression.value.value if lower is None else max(lower, expression.value.value)
                    upper = expression.upper_value.value if upper is None else min(upper, expression.upper_value.value)
            if not any((lower is None or value >= lower) and (upper is None or value <= upper) for value, _ in allowed):
                raise HylosLanguageError(f"Contradictory numeric and membership constraints for {prop.name}")


def _split_list(raw: str, label: str) -> list[str]:
    values, part, depth = [], [], 0
    for char in raw:
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth < 0:
                raise HylosLanguageError(f"Malformed {label} list")
        if char == "," and depth == 0:
            value = "".join(part).strip()
            if not value:
                raise HylosLanguageError(f"Malformed {label} list")
            values.append(value)
            part = []
        else:
            part.append(char)
    if depth != 0:
        raise HylosLanguageError(f"Malformed {label} list")
    value = "".join(part).strip()
    if not value:
        raise HylosLanguageError(f"Malformed {label} list")
    values.append(value)
    return values


def _resolve_list(raw: str, registry: TypedRegistry, label: str) -> tuple[str, ...]:
    values = tuple(registry.resolve(item, label) for item in _split_list(raw, label))
    return _unique(values, label)


def _parse_budget(raw: str, label: str) -> int:
    if not re.fullmatch(r"\d+", raw.strip()):
        raise HylosLanguageError(f"{label} must be a non-negative integer")
    return int(raw.strip())


def _parse_nl_budget(raw: str, label: str) -> int:
    """Accept sentence-final punctuation without weakening integer validation."""
    cleaned = raw.strip()
    if cleaned.endswith((".", ",", ";")) and len(cleaned) > 1 and cleaned[-2] != cleaned[-1]:
        cleaned = cleaned[:-1]
    return _parse_budget(cleaned, label)


def _parse_numeric_expression(raw: str, catalog: HylosCatalog) -> NumericExpression:
    between = re.fullmatch(r"\s*(.+?)\s+BETWEEN\s+(.+?)\s+AND\s+(.+?)\s*", raw, re.IGNORECASE)
    if between:
        prop = catalog.properties.resolve(between.group(1))
        expression = NumericExpression(prop, NumericOperator.BETWEEN, NumericValue.parse(between.group(2)), NumericValue.parse(between.group(3)))
        _validate_numeric_expression(expression)
        return expression
    match = re.fullmatch(r"\s*(.+?)\s*(>=|<=|=)\s*(.+?)\s*", raw)
    if not match:
        if re.search(r"(?<![<>=])[<>](?![=])", raw):
            raise HylosLanguageError("Strict > and < comparisons are not supported")
        raise HylosLanguageError(f"Malformed numeric expression: {raw}")
    prop = catalog.properties.resolve(match.group(1))
    expression = NumericExpression(prop, NumericOperator(match.group(2)), NumericValue.parse(match.group(3)))
    _validate_numeric_expression(expression)
    return expression


def _parse_membership_value(raw: str, prop: PropertyDefinition):
    text = raw.strip()
    if not text:
        raise HylosLanguageError("Membership list must not contain an empty value")
    if prop.sort is PropertySort.NUMERIC:
        return NumericValue.parse(text)
    if prop.sort is PropertySort.BOOLEAN:
        if text.casefold() not in {"true", "false"}:
            raise HylosLanguageError("Membership value must be true or false")
        return text.casefold() == "true"
    if len(text) >= 2 and text[0] == text[-1] and text[0] in {"'", '"'}:
        text = text[1:-1]
    return text


def _parse_hard_expression(raw: str, catalog: HylosCatalog) -> HardExpression:
    membership = re.fullmatch(r"\s*(.+?)\s+IN\s*\{(.*)\}\s*", raw, re.IGNORECASE)
    if membership:
        prop = catalog.properties.resolve(membership.group(1))
        values = tuple(_parse_membership_value(item, prop) for item in _split_list(membership.group(2), "membership"))
        expression = MembershipExpression(prop, values)
        _validate_hard_expression(expression)
        return expression
    match = re.fullmatch(r"\s*(.+?)\s*=\s*(true|false)\s*", raw, re.IGNORECASE)
    if match:
        expression = BooleanExpression(catalog.properties.resolve(match.group(1)), match.group(2).casefold() == "true")
        _validate_hard_expression(expression)
        return expression
    return _parse_numeric_expression(raw, catalog)


def _parse_preference(raw: str, catalog: HylosCatalog) -> Preference:
    near = re.fullmatch(r"\s*(.+?)\s+NEAR\s+(.+?)\s*", raw, re.IGNORECASE)
    if near:
        preference = Preference(catalog.properties.resolve(near.group(1)), PreferenceDirection.NEAR, NumericValue.parse(near.group(2)))
        _validate_number(preference.near_value, preference.property)
        return preference
    match = re.fullmatch(r"\s*(.+?)\s+(HIGH|LOW)\s*", raw, re.IGNORECASE)
    if not match:
        raise HylosLanguageError("PREFER requires HIGH, LOW, or NEAR numeric_value")
    return Preference(catalog.properties.resolve(match.group(1)), PreferenceDirection(match.group(2).upper()))


def _render_numeric(expression: NumericExpression) -> str:
    if expression.operator is NumericOperator.BETWEEN:
        return f"{expression.property.name} BETWEEN {expression.value.render()} AND {expression.upper_value.render()}"
    return f"{expression.property.name} {expression.operator.value} {expression.value.render()}"


def _render_membership_value(value) -> str:
    if isinstance(value, NumericValue):
        return value.render()
    if isinstance(value, bool):
        return str(value).lower()
    return value if re.fullmatch(r"[^\s,{}]+", value) else f'"{value}"'


def _render_hard(expression: HardExpression) -> str:
    if isinstance(expression, NumericExpression):
        return _render_numeric(expression)
    if isinstance(expression, BooleanExpression):
        return f"{expression.property.name} = {str(expression.value).lower()}"
    return f"{expression.property.name} IN {{{', '.join(_render_membership_value(value) for value in expression.values)}}}"


def render_query(query: HylosQuery, catalog: HylosCatalog) -> str:
    validate_query(query, catalog)
    lines = [f"DESIGN {query.design}", f"IN SPACE {query.design_space}"]
    if query.knowledge_sources:
        lines.append(f"USING KNOWLEDGE {', '.join(query.knowledge_sources)}")
    if query.history_source:
        lines.append(f"LEARN FROM {query.history_source}")
    if query.targets:
        lines.append(f"TARGET {', '.join(_render_numeric(item) for item in query.targets)}")
    if query.constraints:
        lines.append(f"SUBJECT TO {', '.join(_render_hard(item) for item in query.constraints)}")
    if query.preferences:
        rendered = []
        for preference in query.preferences:
            if preference.direction is PreferenceDirection.NEAR:
                rendered.append(f"{preference.property.name} NEAR {preference.near_value.render()}")
            else:
                rendered.append(f"{preference.property.name} {preference.direction.value}")
        lines.append(f"PREFER {', '.join(rendered)}")
    if query.avoid_items:
        lines.append(f"AVOID {', '.join(query.avoid_items)}")
    if query.intervention_families:
        budget = f" budget {query.intervention_budget}" if query.intervention_budget is not None else ""
        lines.append(f"IF EMPTY INTERVENE ON {', '.join(query.intervention_families)}{budget}")
    if query.certificates:
        lines.append(f"CERTIFY {', '.join(query.certificates)}")
    if query.validators:
        lines.append(f"VALIDATE BY {', '.join(query.validators)} budget {query.validation_budget}")
    if query.correction_policy:
        lines.append(f"CORRECT BY {query.correction_policy}")
    explain = f" EXPLAIN {', '.join(query.explanation_fields)}" if query.explanation_fields else ""
    lines.append(f"RETURN top {query.return_count} candidates{explain}")
    return "\n".join(lines)


def parse_query(text: str, catalog: HylosCatalog) -> HylosQuery:
    if not isinstance(text, str) or not text.strip():
        raise HylosLanguageError("Query is required")
    values: dict[str, object] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        patterns = (
            ("design", r"DESIGN\s+(.+)$"),
            ("design_space", r"IN\s+SPACE\s+(.+)$"),
            ("knowledge_sources", r"USING\s+KNOWLEDGE\s+(.+)$"),
            ("history_source", r"LEARN\s+FROM\s+(.+)$"),
            ("targets", r"TARGET\s+(.+)$"),
            ("constraints", r"SUBJECT\s+TO\s+(.+)$"),
            ("preferences", r"PREFER\s+(.+)$"),
            ("avoid_items", r"AVOID\s+(.+)$"),
            ("intervention", r"IF\s+EMPTY\s+INTERVENE\s+ON\s+(.+)$"),
            ("certificates", r"CERTIFY\s+(.+)$"),
            ("validation", r"VALIDATE\s+BY\s+(.+)$"),
            ("correction_policy", r"CORRECT\s+BY\s+(.+)$"),
            ("return", r"RETURN\s+top\s+(.+)$"),
        )
        found = None
        for key, pattern in patterns:
            match = re.fullmatch(pattern, line, re.IGNORECASE)
            if match:
                found = key, match.group(1)
                break
        if not found:
            if re.fullmatch(r"BUDGET\s+.+", line, re.IGNORECASE):
                raise HylosLanguageError("Standalone BUDGET is not official Hylos syntax")
            raise HylosLanguageError(f"Unknown or malformed Hylos clause: {line}")
        key, raw = found
        if key in values:
            raise HylosLanguageError(f"Duplicate {key.replace('_', ' ')} clause")
        values[key] = raw
    for required in ("design", "design_space", "return"):
        if required not in values:
            raise HylosLanguageError(f"Missing required {required.replace('_', ' ').upper()} clause")
    return_match = re.fullmatch(r"(\d+)\s+candidates(?:\s+EXPLAIN\s+(.+))?", str(values["return"]), re.IGNORECASE)
    if not return_match:
        raise HylosLanguageError("Malformed RETURN clause")
    validation_match = None
    if "validation" in values:
        validation_match = re.fullmatch(r"(.+?)\s+budget\s+(\S+)\s*", str(values["validation"]), re.IGNORECASE)
        if not validation_match:
            raise HylosLanguageError("VALIDATE BY requires an inline budget")
    intervention_raw, intervention_budget = (), None
    if "intervention" in values:
        match = re.fullmatch(r"(.+?)(?:\s+budget\s+(\S+))?\s*", str(values["intervention"]), re.IGNORECASE)
        intervention_raw = _resolve_list(match.group(1), catalog.descriptor_families, "descriptor family")
        intervention_budget = _parse_budget(match.group(2), "Intervention budget") if match.group(2) is not None else None
    query = HylosQuery(
        design=_require_identifier(values["design"], "DESIGN"),
        design_space=catalog.design_spaces.resolve(values["design_space"], "design space"),
        return_count=_parse_budget(return_match.group(1), "RETURN count"),
        knowledge_sources=_resolve_list(values["knowledge_sources"], catalog.knowledge_sources, "knowledge source") if "knowledge_sources" in values else (),
        history_source=catalog.history_sources.resolve(values["history_source"], "history source") if "history_source" in values else None,
        targets=tuple(_parse_numeric_expression(item, catalog) for item in _split_list(values["targets"], "TARGET") ) if "targets" in values else (),
        constraints=tuple(_parse_hard_expression(item, catalog) for item in _split_list(values["constraints"], "SUBJECT TO")) if "constraints" in values else (),
        preferences=tuple(_parse_preference(item, catalog) for item in _split_list(values["preferences"], "PREFER")) if "preferences" in values else (),
        avoid_items=_resolve_list(values["avoid_items"], catalog.avoidance_items, "avoidance item") if "avoid_items" in values else (),
        intervention_families=intervention_raw,
        intervention_budget=intervention_budget,
        certificates=_resolve_list(values["certificates"], catalog.certificates, "certificate") if "certificates" in values else (),
        validators=_resolve_list(validation_match.group(1), catalog.validators, "validator") if validation_match else (),
        validation_budget=_parse_budget(validation_match.group(2), "Validation budget") if validation_match else None,
        correction_policy=catalog.correction_policies.resolve(values["correction_policy"], "correction policy") if "correction_policy" in values else None,
        explanation_fields=_resolve_list(return_match.group(2), catalog.explanation_fields, "explanation field") if return_match.group(2) else (),
    )
    return validate_query(query, catalog)


def assert_round_trip(query: HylosQuery, catalog: HylosCatalog) -> str:
    rendered = render_query(query, catalog)
    if parse_query(rendered, catalog) != query:
        raise HylosLanguageError("Hylos renderer/parser round trip failed")
    return rendered


def query_from_structured(payload: dict, catalog: HylosCatalog) -> HylosQuery:
    """Bind a strict structured extraction (for example an LLM response) to IR.

    The extractor never supplies executable Hylos text.  Every identifier and
    expression is still resolved by this module before rendering.
    """
    if not isinstance(payload, dict):
        raise HylosLanguageError("Structured Hylos extraction must be an object")
    allowed = {
        "design", "design_space", "return_count", "knowledge_sources",
        "history_source", "targets", "constraints", "preferences", "avoid_items",
        "intervention_families", "intervention_budget", "certificates", "validators",
        "validation_budget", "correction_policy", "explanation_fields",
    }
    extra = set(payload) - allowed
    if extra:
        raise HylosLanguageError(f"Structured Hylos extraction has unsupported fields: {', '.join(sorted(extra))}")

    def string_list(name: str, registry: TypedRegistry, label: str) -> tuple[str, ...]:
        raw = payload.get(name, [])
        if not isinstance(raw, list) or not all(isinstance(item, str) for item in raw):
            raise HylosLanguageError(f"{name} must be a list of strings")
        return _unique(tuple(registry.resolve(item, label) for item in raw), label) if raw else ()

    def expression_list(name: str, parser) -> tuple:
        raw = payload.get(name, [])
        if not isinstance(raw, list) or not all(isinstance(item, dict) for item in raw):
            raise HylosLanguageError(f"{name} must be a list of objects")
        return tuple(parser(item) for item in raw)

    def numeric(item: dict) -> NumericExpression:
        if set(item) - {"property", "operator", "value", "upper_value"}:
            raise HylosLanguageError("Target has unsupported fields")
        required = {"property", "operator", "value"}
        if not required <= set(item) or not all(isinstance(item[key], str) for key in required):
            raise HylosLanguageError("Target is incomplete")
        if item["operator"] == "BETWEEN":
            if not isinstance(item.get("upper_value"), str):
                raise HylosLanguageError("BETWEEN target is incomplete")
            raw = f"{item['property']} BETWEEN {item['value']} AND {item['upper_value']}"
        elif item["operator"] in {">=", "<=", "="} and "upper_value" not in item:
            raw = f"{item['property']} {item['operator']} {item['value']}"
        else:
            raise HylosLanguageError("Unsupported TARGET operator")
        return _parse_numeric_expression(raw, catalog)

    def hard(item: dict) -> HardExpression:
        kind = item.get("kind")
        if kind == "numeric":
            if set(item) - {"kind", "property", "operator", "value", "upper_value"}:
                raise HylosLanguageError("Numeric constraint has unsupported fields")
            return numeric({key: value for key, value in item.items() if key != "kind"})
        if kind == "boolean":
            if set(item) != {"kind", "property", "value"} or not isinstance(item["property"], str) or not isinstance(item["value"], bool):
                raise HylosLanguageError("Boolean constraint is incomplete")
            return _parse_hard_expression(f"{item['property']} = {str(item['value']).lower()}", catalog)
        if kind == "membership":
            if set(item) != {"kind", "property", "values"} or not isinstance(item["property"], str) or not isinstance(item["values"], list):
                raise HylosLanguageError("Membership constraint is incomplete")
            if not item["values"] or not all(isinstance(value, (str, int, float, bool)) for value in item["values"]):
                raise HylosLanguageError("Membership constraint is malformed")
            return _parse_hard_expression(f"{item['property']} IN {{{', '.join(str(value).lower() if isinstance(value, bool) else str(value) for value in item['values'])}}}", catalog)
        raise HylosLanguageError("Unsupported SUBJECT TO expression")

    def preference(item: dict) -> Preference:
        if set(item) - {"property", "direction", "value"}:
            raise HylosLanguageError("Preference has unsupported fields")
        if not isinstance(item.get("property"), str) or not isinstance(item.get("direction"), str):
            raise HylosLanguageError("Preference is incomplete")
        direction = item["direction"].upper()
        if direction == "NEAR":
            if not isinstance(item.get("value"), str):
                raise HylosLanguageError("PREFER NEAR is incomplete")
            return _parse_preference(f"{item['property']} NEAR {item['value']}", catalog)
        if direction in {"HIGH", "LOW"} and "value" not in item:
            return _parse_preference(f"{item['property']} {direction}", catalog)
        raise HylosLanguageError("Unsupported preference direction")

    design = _require_identifier(payload.get("design"), "DESIGN")
    design_space = catalog.design_spaces.resolve(payload.get("design_space"), "design space")
    return_count = payload.get("return_count")
    if not isinstance(return_count, int) or isinstance(return_count, bool):
        raise HylosLanguageError("RETURN count must be an integer")
    history = payload.get("history_source")
    if history is not None and not isinstance(history, str):
        raise HylosLanguageError("history_source must be a string")
    correction = payload.get("correction_policy")
    if correction is not None and not isinstance(correction, str):
        raise HylosLanguageError("correction_policy must be a string")
    for budget_name in ("intervention_budget", "validation_budget"):
        budget = payload.get(budget_name)
        if budget is not None and (not isinstance(budget, int) or isinstance(budget, bool)):
            raise HylosLanguageError(f"{budget_name} must be an integer")
    return validate_query(HylosQuery(
        design, design_space, return_count,
        knowledge_sources=string_list("knowledge_sources", catalog.knowledge_sources, "knowledge source"),
        history_source=catalog.history_sources.resolve(history, "history source") if history else None,
        targets=expression_list("targets", numeric),
        constraints=expression_list("constraints", hard),
        preferences=expression_list("preferences", preference),
        avoid_items=string_list("avoid_items", catalog.avoidance_items, "avoidance item"),
        intervention_families=string_list("intervention_families", catalog.descriptor_families, "descriptor family"),
        intervention_budget=payload.get("intervention_budget"),
        certificates=string_list("certificates", catalog.certificates, "certificate"),
        validators=string_list("validators", catalog.validators, "validator"),
        validation_budget=payload.get("validation_budget"),
        correction_policy=catalog.correction_policies.resolve(correction, "correction policy") if correction else None,
        explanation_fields=string_list("explanation_fields", catalog.explanation_fields, "explanation field"),
    ), catalog)


def _find_properties(text: str, catalog: HylosCatalog) -> list[tuple[int, int, PropertyDefinition]]:
    """Find complete, normalized property phrases without substring matches.

    The expression deliberately treats punctuation, spaces, underscores, and
    hyphens as interchangeable separators while requiring lexical boundaries
    around the entire phrase.  It therefore links ``id`` in ``require id``
    but never the letters in ``candidates`` or ``validity``.
    """
    candidates: list[tuple[int, int, PropertyDefinition]] = []
    for prop in catalog.properties.entries:
        pattern = r"(?<!\w)" + _natural_property_pattern(prop.name) + r"(?!\w)"
        for match in re.finditer(pattern, text, re.IGNORECASE):
            candidates.append((match.start(), match.end(), prop))
    by_span: dict[tuple[int, int], list[PropertyDefinition]] = {}
    for start, end, prop in candidates:
        by_span.setdefault((start, end), []).append(prop)
    for matches in by_span.values():
        if len({prop.name for prop in matches}) > 1:
            raise HylosLanguageError(f"Ambiguous property: {matches[0].name}")
    selected: list[tuple[int, int, PropertyDefinition]] = []
    for candidate in sorted(candidates, key=lambda item: (-(item[1] - item[0]), item[0], item[2].name)):
        start, end, _ = candidate
        if any(start < chosen_end and end > chosen_start for chosen_start, chosen_end, _ in selected):
            continue
        selected.append(candidate)
    return sorted(selected, key=lambda item: item[0])


def _nl_number(text: str) -> NumericValue:
    cleaned = text.strip()
    if cleaned.endswith(".") and not cleaned.endswith(".."):
        cleaned = cleaned[:-1]
    return NumericValue.parse(cleaned)


def _natural_property_pattern(name: str) -> str:
    return r"[\W_]+".join(re.escape(part) for part in re.split(r"[\W_]+", name) if part)


def _nl_expression(text: str, prop: PropertyDefinition) -> NumericExpression | None:
    if prop.sort is not PropertySort.NUMERIC:
        return None
    property_pattern = _natural_property_pattern(prop.name)
    between = re.search(property_pattern + r"\s+between\s+([^\s,;]+)\s+and\s+([^\s,;]+)", text, re.IGNORECASE)
    if between:
        return NumericExpression(prop, NumericOperator.BETWEEN, _nl_number(between.group(1)), _nl_number(between.group(2)))
    patterns = ((r"(?:of\s+)?(?:at least|no less than|greater than or equal to|>=)\s*([^\s,;]+)", NumericOperator.GREATER_EQUAL),
                (r"(?:at most|no more than|less than or equal to|<=)\s*([^\s,;]+)", NumericOperator.LESS_EQUAL),
                (r"(?:equal to|equals|=)\s*([^\s,;]+)", NumericOperator.EQUAL))
    property_match = re.search(property_pattern, text, re.IGNORECASE)
    if not property_match:
        return None
    segment = text[property_match.start():]
    for pattern, operator in patterns:
        match = re.search(pattern, segment, re.IGNORECASE)
        if match:
            return NumericExpression(prop, operator, _nl_number(match.group(1)))
    if re.search(r"(?<![<>=])>(?![=])|(?<![<>=])<(?![=])", segment):
        raise HylosLanguageError("Strict > and < comparisons are not supported")
    return None


def _nl_boolean_expression(text: str, prop: PropertyDefinition) -> BooleanExpression | None:
    if prop.sort is not PropertySort.BOOLEAN:
        return None
    property_pattern = r"(?<!\w)" + _natural_property_pattern(prop.name) + r"(?!\w)"
    match = re.search(
        property_pattern + r"\s+(?:is\s+)?(?:equal\s+to\s+|equals\s+|=\s*)?(true|false)\b",
        text,
        re.IGNORECASE,
    )
    return BooleanExpression(prop, match.group(1).casefold() == "true") if match else None


def _nl_membership_expression(text: str, prop: PropertyDefinition) -> MembershipExpression | None:
    property_pattern = _natural_property_pattern(prop.name)
    property_match = re.search(r"(?<!\w)" + property_pattern + r"(?!\w)", text, re.IGNORECASE)
    if not property_match:
        return None
    remainder = text[property_match.end():]
    marker = re.search(r"\b(?:in|from)\s*(\{)|\bis\s+one\s+of\s*(\{)", remainder, re.IGNORECASE)
    if not marker:
        return None
    opening = marker.start(1) if marker.group(1) is not None else marker.start(2)
    depth = 0
    closing = None
    for index in range(opening, len(remainder)):
        character = remainder[index]
        if character == "{":
            depth += 1
        elif character == "}":
            depth -= 1
            if depth == 0:
                closing = index
                break
            if depth < 0:
                break
    if closing is None or depth != 0:
        raise HylosLanguageError(f"Malformed membership set for {prop.name}")
    values = tuple(
        _parse_membership_value(value, prop)
        for value in _split_list(remainder[opening + 1:closing], "membership")
    )
    expression = MembershipExpression(prop, values)
    _validate_hard_expression(expression)
    return expression


def _nl_preference(text: str, prop: PropertyDefinition) -> Preference | None:
    property_pattern = _natural_property_pattern(prop.name)
    boundary_property = r"(?<!\w)" + property_pattern + r"(?!\w)"
    near = re.search(boundary_property + r"\s+near\s+([^\s,.;]+)", text, re.IGNORECASE)
    if near:
        return Preference(prop, PreferenceDirection.NEAR, _nl_number(near.group(1)))
    direction = re.search(
        r"(?:prefer|favor|prioritize)\s+(?:the\s+)?(?:highest|higher|high|lowest|lower|low)\s+" + boundary_property,
        text,
        re.IGNORECASE,
    )
    if direction:
        token = direction.group(0).casefold()
        return Preference(prop, PreferenceDirection.LOW if "low" in token or "lower" in token else PreferenceDirection.HIGH)
    coordinated_direction = re.search(
        r"\b(?:highest|higher|high|lowest|lower|low)\s+" + boundary_property,
        text,
        re.IGNORECASE,
    )
    if coordinated_direction:
        token = coordinated_direction.group(0).casefold()
        return Preference(prop, PreferenceDirection.LOW if "low" in token or "lower" in token else PreferenceDirection.HIGH)
    if re.search(r"(?:maximize|rank\s+higher)\s+" + boundary_property, text, re.IGNORECASE):
        return Preference(prop, PreferenceDirection.HIGH)
    if re.search(r"(?:minimize|rank\s+lower)\s+" + boundary_property, text, re.IGNORECASE):
        return Preference(prop, PreferenceDirection.LOW)
    return None


_INTENT_PATTERNS = (
    ("target", re.compile(r"\b(?:target|aim\s+for|desired|seek|design\s+for)\b", re.IGNORECASE)),
    ("hard", re.compile(r"\b(?:require|must|only\s+allow|constrain|subject\s+to|no\s+candidate\s+may\s+violate)\b", re.IGNORECASE)),
    ("prefer", re.compile(r"\b(?:prefer|favor|prioritize|maximize|minimize|near|higher|lower)\b", re.IGNORECASE)),
)


def _sentence_bounds(text: str, start: int) -> tuple[int, int]:
    boundaries = [match.start() for match in re.finditer(r"[;\n]|\.(?=\s|$)", text)]
    previous = max((position for position in boundaries if position < start), default=-1)
    next_positions = [position for position in boundaries if position >= start]
    return previous + 1, min(next_positions) if next_positions else len(text)


def _intent_for_property(text: str, start: int, end: int) -> str | None:
    sentence_start, sentence_end = _sentence_bounds(text, start)
    candidates = []
    sentence = text[sentence_start:sentence_end]
    for intent, pattern in _INTENT_PATTERNS:
        for match in pattern.finditer(sentence):
            marker_start = sentence_start + match.start()
            marker_end = sentence_start + match.end()
            distance = start - marker_end if marker_end <= start else marker_start - end if marker_start >= end else 0
            candidates.append((max(distance, 0), marker_start, intent))
    if not candidates:
        return None
    candidates.sort()
    nearest_distance = candidates[0][0]
    intents = {intent for distance, _, intent in candidates if distance == nearest_distance}
    if len(intents) > 1:
        raise HylosLanguageError("Ambiguous clause intent for property expression")
    return candidates[0][2]


def _explicit_design_space(text: str, catalog: HylosCatalog) -> str | None:
    """Resolve a user-named space; default only when none was named.

    A trailing ``space`` or ``dataset`` makes the phrase unambiguously a
    design-space reference.  Bare ``from``/``within`` forms are also accepted
    when they name a catalog entry.  Ordinary prose such as "in generated dye
    compounds" is intentionally not interpreted as a space declaration.
    """
    patterns = (
        r"\b(?:in|from|within)\s+(?:the\s+)?(?P<space>[A-Za-z][A-Za-z0-9_\- ]*?)\s+space\b",
        r"\busing\s+(?:the\s+)?(?P<space>[A-Za-z][A-Za-z0-9_\- ]*?)\s+dataset\b",
    )
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return catalog.design_spaces.resolve(match.group("space"), "design space")
    # Bare references are delimited by the next clause, rather than by a
    # fixed number of words.  The lazy capture is important: a greedy capture
    # would absorb ``and`` (or a later clause's words) before the look-ahead
    # has a chance to recognize it as a boundary.
    clause_boundary = (
        r"(?=\s*(?:[,.;]|\b(?:and|then|with|return|target|aim\s+for|"
        r"subject\s+to|require|must|only\s+allow|prefer|favor|prioritize|"
        r"maximize|minimize|validate|certify|correct|avoid|if\s+empty|"
        r"intervene|explain)\b|$))"
    )
    for marker in ("from", "within"):
        matches = re.finditer(
            rf"\b{marker}\s+(?:the\s+)?(?P<space>[A-Za-z][A-Za-z0-9_\-]*(?:[ _\-]+[A-Za-z0-9_\-]+)*?){clause_boundary}",
            text,
            re.IGNORECASE,
        )
        for match in matches:
            if marker == "from" and re.search(r"\b(?:learn|knowledge)\s+$", text[:match.start()], re.IGNORECASE):
                continue
            return catalog.design_spaces.resolve(match.group("space"), "design space")
    return None


def _registry_natural_pattern(registry: TypedRegistry) -> str:
    """Match registered identifiers as natural words without accepting substrings."""
    patterns = sorted((_natural_property_pattern(item) for item in registry.entries), key=len, reverse=True)
    return r"(?:" + "|".join(patterns) + r")"


def _resolve_nl_resource_list(raw: str, registry: TypedRegistry, label: str) -> tuple[str, ...]:
    """Bind a comma- or conjunction-separated natural-language resource list."""
    normalized = re.sub(r"\s*(?:,\s*)?(?:\band\b)\s*|\s*,\s*", ",", raw.strip(), flags=re.IGNORECASE)
    return _resolve_list(normalized, registry, label)


_NL_RESOURCE_CLAUSE_START = (
    r"(?:using\s+knowledge|apply\s+knowledge\s+from|learn\s+from|target|aim\s+for|"
    r"require|must|only\s+allow|subject\s+to|prefer|favor|prioritize|maximize|minimize|"
    r"avoid|exclude|if\s+(?:empty|no\s+candidates\s+remain)|certify|require\s+certificates|"
    r"validate\s+by|verify\s+using|correct\s+by|explain|return)"
)


def _nl_resource_clause_items(text: str, marker: str, label: str) -> str | None:
    """Extract a resource clause payload, stopping before the next NL clause."""
    match = re.search(marker, text, re.IGNORECASE)
    if not match:
        return None
    remainder = text[match.end():]
    boundary = re.search(
        rf"(?=\s*(?:[.;]|(?:,\s*|\b(?:and|then)\s+){_NL_RESOURCE_CLAUSE_START}\b))",
        remainder,
        re.IGNORECASE,
    )
    raw = remainder[:boundary.start()] if boundary else remainder
    raw = raw.strip(" ,")
    if not raw:
        raise HylosLanguageError(f"{label} requires a registered identifier")
    return raw


def natural_language_to_query(text: str, catalog: HylosCatalog) -> HylosQuery:
    """Deterministic, schema-linked NL conversion into the typed IR.

    Ambiguity deliberately raises instead of beginning a conversational
    clarification: the public endpoint must return ``hylos_query: null``.
    """
    if not isinstance(text, str) or not text.strip():
        raise HylosLanguageError("Request is empty")
    stripped = text.strip()
    if re.search(r"(?mi)^\s*DESIGN\s+.+\n\s*IN\s+SPACE\s+", stripped):
        return parse_query(stripped, catalog)
    lowered = stripped.casefold()
    if not re.search(r"\b(?:generate|design|find|show|list|return|candidate|compound|material|target|require|prefer|favor|prioritize|maximize|minimize)\b", lowered):
        raise HylosLanguageError("Irrelevant request")
    design_space = _explicit_design_space(stripped, catalog) or catalog.design_spaces.entries[0]
    named_design = re.search(r"\bdesign\s+(?P<design>[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+)\b", stripped, re.IGNORECASE)
    design = named_design.group("design") if named_design else "candidates"
    top = re.search(r"\btop\b(?:\s+([^\s,;!?]+))?", stripped, re.IGNORECASE)
    if top:
        raw_count = top.group(1)
        if raw_count is not None:
            raw_count = raw_count.rstrip(",;!?")
            if raw_count.endswith(".") and raw_count[:-1].isdigit():
                raw_count = raw_count[:-1]
        if raw_count is None or not re.fullmatch(r"[1-9]\d*", raw_count):
            raise HylosLanguageError("RETURN count must be an unsigned integer greater than or equal to 1")
        return_count = int(raw_count)
    else:
        return_count = 10
    targets: list[NumericExpression] = []
    constraints: list[HardExpression] = []
    preferences: list[Preference] = []
    linked_properties = _find_properties(stripped, catalog)
    for index, (start, end, prop) in enumerate(linked_properties):
        sentence_start, sentence_end = _sentence_bounds(stripped, start)
        previous_end = linked_properties[index - 1][1] if index else sentence_start
        next_start = linked_properties[index + 1][0] if index + 1 < len(linked_properties) else sentence_end
        span_start = max(sentence_start, previous_end)
        span_end = min(sentence_end, next_start)
        span = stripped[span_start:span_end]
        membership = _nl_membership_expression(span, prop)
        preference = _nl_preference(span, prop)
        expression = _nl_expression(span, prop) or _nl_boolean_expression(span, prop)
        intent = _intent_for_property(stripped, start, end)
        if membership is not None:
            if intent not in {None, "hard"}:
                raise HylosLanguageError(f"SUBJECT TO membership requires hard-constraint intent for {prop.name}")
            constraints.append(membership)
            continue
        if preference is not None:
            preferences.append(preference)
        elif intent == "prefer" and expression is None:
            raise HylosLanguageError(f"PREFER requires a valid direction for {prop.name}")
        if expression is None:
            continue
        if intent == "target":
            if not isinstance(expression, NumericExpression):
                raise HylosLanguageError(f"TARGET requires a numeric property: {prop.name}")
            targets.append(expression)
        elif intent == "hard":
            constraints.append(expression)
        elif intent == "prefer":
            raise HylosLanguageError(f"PREFER does not accept a numeric threshold for {prop.name}")
        else:
            raise HylosLanguageError(f"Ambiguous TARGET versus SUBJECT TO intent for {prop.name}")
    if re.search(r"\bprefer\s+[^.,;]+", lowered) and not preferences:
        raise HylosLanguageError("PREFER requires a known property and HIGH, LOW, or NEAR value")
    if not linked_properties and re.search(r"(?:at\s+least|at\s+most|between|equal\s+to|equals|>=|<=|\bin\s*\{|\bfrom\s*\{|(?<![<>=])[<>](?![=]))", stripped, re.IGNORECASE):
        raise HylosLanguageError("Unknown property in a requested expression")
    if not (targets or constraints or preferences):
        has_design_request = re.search(r"\b(?:generate|design|show|find|list|return)\b.*\bcandidates?\b", lowered)
        if linked_properties or not has_design_request:
            raise HylosLanguageError("Incomplete request")
    knowledge_hint = _registry_natural_pattern(catalog.knowledge_sources)
    knowledge_raw = _nl_resource_clause_items(
        stripped,
        rf"\b(?:using\s+knowledge|apply\s+knowledge\s+from)\s+|\buse\s+(?:the\s+)?(?={knowledge_hint}\b)",
        "USING KNOWLEDGE",
    )
    knowledge_sources = _resolve_nl_resource_list(knowledge_raw, catalog.knowledge_sources, "knowledge source") if knowledge_raw else ()

    avoid_raw = _nl_resource_clause_items(stripped, r"\b(?:avoid|exclude)\s+", "AVOID")
    avoid_items = _resolve_nl_resource_list(avoid_raw, catalog.avoidance_items, "avoidance item") if avoid_raw else ()

    certificate_raw = _nl_resource_clause_items(stripped, r"\b(?:certify|require\s+certificates\s+for)\s+", "CERTIFY")
    certificates = _resolve_nl_resource_list(certificate_raw, catalog.certificates, "certificate") if certificate_raw else ()

    explanation_raw = _nl_resource_clause_items(stripped, r"\bexplain\s+", "EXPLAIN")
    explanation_fields = _resolve_nl_resource_list(explanation_raw, catalog.explanation_fields, "explanation field") if explanation_raw else ()

    learn_raw = _nl_resource_clause_items(stripped, r"\blearn\s+from\s+", "LEARN FROM")
    history_source = catalog.history_sources.resolve(learn_raw, "history source") if learn_raw else None
    if history_source is None:
        history_match = re.search(
            r"\buse\s+(?:the\s+)?(?P<history>[^.;]+?)\s+as\s+training\s+history\b",
            stripped,
            re.IGNORECASE,
        )
        if history_match:
            history_source = catalog.history_sources.resolve(history_match.group("history"), "history source")

    correction_raw = _nl_resource_clause_items(stripped, r"\bcorrect\s+by\s+", "CORRECT BY")
    correction_policy = catalog.correction_policies.resolve(correction_raw, "correction policy") if correction_raw else None
    if correction_policy is None:
        correction_match = re.search(
            r"\buse\s+(?:the\s+)?(?P<policy>[^.;]+?)\s+correction\b",
            stripped,
            re.IGNORECASE,
        )
        if correction_match:
            correction_policy = catalog.correction_policies.resolve(correction_match.group("policy"), "correction policy")

    validation_marker = re.search(r"\b(?:validate\s+by|verify\s+using)\s+", stripped, re.IGNORECASE)
    validators, validation_budget = (), None
    if validation_marker:
        validation_tail = stripped[validation_marker.end():]
        validation_match = re.match(r"(?P<items>.+?)\s+(?:with\s+)?budget\s+(?P<budget>\S+)", validation_tail, re.IGNORECASE)
        if not validation_match:
            raise HylosLanguageError("VALIDATE BY requires an inline budget")
        validators = _resolve_nl_resource_list(validation_match.group("items"), catalog.validators, "validator")
        validation_budget = _parse_nl_budget(validation_match.group("budget"), "Validation budget")

    intervention_marker = re.search(
        r"\bif\s+(?:empty|no\s+candidates\s+remain)\s*,?\s*intervene\s+on\s+",
        stripped,
        re.IGNORECASE,
    )
    intervention_families, intervention_budget = (), None
    if intervention_marker:
        intervention_tail = stripped[intervention_marker.end():]
        intervention_match = re.match(
            rf"(?P<items>.+?)(?:\s+(?:with\s+)?budget\s+(?P<budget>\S+))?(?=\s*(?:[.;]|(?:,\s*|\b(?:and|then)\s+){_NL_RESOURCE_CLAUSE_START}\b))",
            intervention_tail,
            re.IGNORECASE,
        )
        if not intervention_match:
            raise HylosLanguageError("IF EMPTY INTERVENE ON requires a registered identifier")
        intervention_families = _resolve_nl_resource_list(intervention_match.group("items"), catalog.descriptor_families, "descriptor family")
        if intervention_match.group("budget") is not None:
            intervention_budget = _parse_nl_budget(intervention_match.group("budget"), "Intervention budget")
    query = HylosQuery(
        design, design_space, return_count,
        knowledge_sources=knowledge_sources,
        history_source=history_source,
        targets=tuple(targets), constraints=tuple(constraints), preferences=tuple(preferences),
        avoid_items=avoid_items,
        intervention_families=intervention_families,
        intervention_budget=intervention_budget,
        certificates=certificates,
        validators=validators,
        validation_budget=validation_budget,
        correction_policy=correction_policy,
        explanation_fields=explanation_fields,
    )
    return validate_query(query, catalog)
