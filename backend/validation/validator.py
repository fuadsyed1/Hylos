from validation.validation_result import ValidationResult


def validate_hylos_query(query):
    result = ValidationResult()

    if not query.rule:
        result.valid = False
        result.errors.append("Missing rule")

    if not query.design:
        result.valid = False
        result.errors.append("Missing design")

    if not query.design_space:
        result.valid = False
        result.errors.append("Missing design_space")

    if query.k is None:
        result.valid = False
        result.errors.append("Missing return count")
    elif query.k <= 0:
        result.valid = False
        result.errors.append("Return count must be greater than 0")

    for preference in query.preferences:
        if preference.get("direction") not in {None, "highest", "lowest"}:
            result.valid = False
            result.errors.append("Unsupported preference direction")

    return result
