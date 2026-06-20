from validation.validation_result import ValidationResult
from validation.validator import validate_hylos_query
from validation.schema_validator import validate_schema


def merge_results(results):
    final = ValidationResult()

    for result in results:
        if not result.valid:
            final.valid = False

        final.errors.extend(result.errors)
        final.warnings.extend(result.warnings)
        final.suggestions.extend(result.suggestions)

    return final


def validate_pipeline(query, available_fields):
    return merge_results([
        validate_hylos_query(query),
        validate_schema(query, available_fields),
    ])