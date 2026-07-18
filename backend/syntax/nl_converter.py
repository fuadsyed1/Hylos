import re


DEFAULT_TOP_K = 10
ALLOWED_OPERATORS = {">", ">=", "<", "<=", "="}
SUPPORTED_RULES = {
    "basic_retrieval",
    "hard_constraint",
    "preference_ranking",
    "full_hylos_query",
}

OPERATOR_PATTERNS = (
    (r"\b(?:at\s+most|no\s+more\s+than)\b|<=", "<="),
    (r"\b(?:at\s+least|no\s+less\s+than)\b|>=", ">="),
    (r"\b(?:greater\s+than|above|more\s+than)\b|(?<!>)>(?!=)", ">"),
    (r"\b(?:less\s+than|below|under)\b|(?<!<)<(?!=)", "<"),
    (r"\b(?:equal\s+to|equals)\b|(?<![<>=])=(?!=)", "="),
)


class NLConversionError(ValueError):
    """Raised when a natural-language query cannot be grounded in its schema."""


def normalize_field_reference(value: str) -> str:
    return re.sub(r"[\W_]+", " ", value.casefold(), flags=re.UNICODE).strip()


def _schema_columns(schema: dict):
    if not isinstance(schema, dict):
        raise NLConversionError("Dataset schema is missing or malformed")

    columns = schema.get("columns")
    if not isinstance(columns, list) or not columns:
        raise NLConversionError("Dataset schema has no columns")

    names = []
    for column in columns:
        if not isinstance(column, dict) or not isinstance(column.get("name"), str):
            raise NLConversionError("Dataset schema contains a malformed column")
        names.append(column["name"])

    return names


def _resolve_field(reference: str, column_names):
    normalized_reference = normalize_field_reference(reference)

    if not normalized_reference:
        raise NLConversionError("A column reference is required")

    matches = [
        name
        for name in column_names
        if normalize_field_reference(name) == normalized_reference
    ]

    if not matches:
        raise NLConversionError(f"Unknown column reference: {reference.strip()}")

    if len(matches) > 1:
        raise NLConversionError(f"Ambiguous column reference: {reference.strip()}")

    return matches[0]


def normalize_structured_hylos_input(rule: str, slots: dict, schema: dict):
    if rule not in SUPPORTED_RULES or not isinstance(slots, dict):
        raise NLConversionError("Unsupported Hylos rule from model")

    column_names = _schema_columns(schema)
    design_space = schema.get("dataset_name")
    if not isinstance(design_space, str) or not design_space.strip():
        raise NLConversionError("Dataset schema is missing dataset_name")

    try:
        k = int(slots.get("k", DEFAULT_TOP_K))
    except (TypeError, ValueError) as exc:
        raise NLConversionError("Top N must be a positive integer") from exc
    if k <= 0:
        raise NLConversionError("Top N must be a positive integer")

    constraint_name = slots.get("constraint_property")
    preference_name = slots.get("preference_property") or slots.get("property")
    has_constraint = constraint_name is not None
    has_preference = preference_name is not None

    expected_rule = (
        "full_hylos_query" if has_constraint and has_preference
        else "hard_constraint" if has_constraint
        else "preference_ranking" if has_preference
        else "basic_retrieval"
    )
    if rule != expected_rule:
        raise NLConversionError("Model returned an inconsistent Hylos rule and slots")

    normalized = {
        "design": "candidates",
        "design_space": design_space,
        "k": k,
    }

    if has_constraint:
        operator = slots.get("constraint_operator")
        value = slots.get("constraint_value")
        if operator not in ALLOWED_OPERATORS:
            raise NLConversionError("Model returned an unsupported comparison operator")
        if value is None or isinstance(value, (dict, list)):
            raise NLConversionError("Model returned an invalid comparison value")
        normalized.update({
            "constraint_property": _resolve_field(constraint_name, column_names),
            "constraint_operator": operator,
            "constraint_value": str(value),
        })

    if has_preference:
        direction = slots.get("preference_direction")
        if direction not in {None, "highest", "lowest"}:
            raise NLConversionError("Model returned an invalid preference direction")
        exact_name = _resolve_field(preference_name, column_names)
        key = "property" if rule == "preference_ranking" else "preference_property"
        normalized[key] = exact_name
        if direction:
            normalized["preference_direction"] = direction

    return {"rule": rule, "slots": normalized}


def _extract_top_k(text: str) -> int:
    match = re.search(r"\btop\s+(\d+)\b", text, flags=re.IGNORECASE)
    return int(match.group(1)) if match else DEFAULT_TOP_K


def _extract_preference(text: str, column_names):
    patterns = (
        (r"\bprefer\s+(highest|lowest)\s+(.+?)\s*[.!?]?\s*$", True),
        (r"\brank\s+by\s+(.+?)\s*[.!?]?\s*$", False),
    )

    for pattern, has_direction in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if not match:
            continue

        if has_direction:
            direction = match.group(1).casefold()
            reference = match.group(2)
        else:
            direction = None
            reference = match.group(1)

        return {
            "property": _resolve_field(reference, column_names),
            "direction": direction,
            "start": match.start(),
        }

    return None


def _find_operator(text: str):
    matches = []

    for pattern, operator in OPERATOR_PATTERNS:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            matches.append((match.start(), match, operator))

    if not matches:
        return None

    _, match, operator = min(matches, key=lambda item: item[0])
    return match, operator


def _extract_condition(text: str, column_names, preference):
    comparison_text = text[:preference["start"]] if preference else text
    operator_result = _find_operator(comparison_text)
    if not operator_result:
        return None

    operator_match, operator = operator_result
    field_prefix = text[:operator_match.start()]
    condition_markers = list(
        re.finditer(
            r"\b(?:with|where|having|whose|subject\s+to)\b",
            field_prefix,
            flags=re.IGNORECASE,
        )
    )

    if condition_markers:
        field_reference = field_prefix[condition_markers[-1].end():]
    else:
        field_reference = re.sub(
            r"^.*?\bcandidates?\b",
            "",
            field_prefix,
            count=1,
            flags=re.IGNORECASE,
        )

    field_reference = re.sub(r"\b(?:the|a|an)\b", " ", field_reference)
    field_reference = field_reference.strip(" ,:-")
    property_name = _resolve_field(field_reference, column_names)

    value_text = text[operator_match.end():]
    if preference and preference["start"] > operator_match.end():
        value_text = text[operator_match.end():preference["start"]]
    value_text = re.sub(r"^\s*", "", value_text)
    value_text = re.sub(r"\s+and\s*$", "", value_text, flags=re.IGNORECASE)

    quoted_match = re.match(r'''(["'])(.*?)\1''', value_text)
    numeric_match = re.match(
        r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\b",
        value_text,
    )
    bare_match = re.match(r"[^\s,;.!?]+", value_text)

    if quoted_match:
        value = quoted_match.group(2)
    elif numeric_match:
        value = numeric_match.group(0)
    elif bare_match:
        value = bare_match.group(0)
    else:
        raise NLConversionError(f"Missing comparison value for {property_name}")

    return {
        "property": property_name,
        "operator": operator,
        "value": value,
    }


def convert_nl_to_hylos_input(nl_query: str, schema: dict):
    text = nl_query.strip()
    if not text:
        raise NLConversionError("Query cannot be empty")

    column_names = _schema_columns(schema)
    design_space = schema.get("dataset_name")
    if not isinstance(design_space, str) or not design_space.strip():
        raise NLConversionError("Dataset schema is missing dataset_name")

    preference = _extract_preference(text, column_names)
    condition = _extract_condition(text, column_names, preference)

    slots = {
        "design": "candidates",
        "design_space": design_space,
        "k": _extract_top_k(text),
    }

    if condition:
        slots.update({
            "constraint_property": condition["property"],
            "constraint_operator": condition["operator"],
            "constraint_value": condition["value"],
        })

    if preference:
        slots["preference_property"] = preference["property"]
        if preference["direction"]:
            slots["preference_direction"] = preference["direction"]

    if condition and preference:
        rule = "full_hylos_query"
    elif condition:
        rule = "hard_constraint"
    elif preference:
        rule = "preference_ranking"
        slots["property"] = slots.pop("preference_property")
    else:
        if not re.search(
            r"\b(?:show|find|list|return)\b.*\bcandidates?\b",
            text,
            flags=re.IGNORECASE,
        ):
            raise NLConversionError("Unsupported request")
        rule = "basic_retrieval"

    return {
        "rule": rule,
        "slots": slots,
    }
