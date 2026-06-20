from validation.validation_result import ValidationResult


def validate_schema(query, available_fields):
    result = ValidationResult()

    for target in query.targets:
        if target["property"] not in available_fields:
            result.valid = False
            result.errors.append(
                f"Unknown target property: {target['property']}"
            )

    for constraint in query.constraints:
        if constraint["property"] not in available_fields:
            result.valid = False
            result.errors.append(
                f"Unknown constraint property: {constraint['property']}"
            )

    for preference in query.preferences:
        if preference["property"] not in available_fields:
            result.valid = False
            result.errors.append(
                f"Unknown preference property: {preference['property']}"
            )

    return result