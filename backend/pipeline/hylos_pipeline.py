from semantic.builder import build_query
from validation.pipeline_validator import validate_pipeline
from generation.hylos_generator import generate_hylos


def run_hylos_pipeline(rule, slots, available_fields):
    query = build_query(rule, slots)
    validation = validate_pipeline(query, available_fields)

    if not validation.valid:
        return {
            "success": False,
            "query": query,
            "validation": validation,
            "hylos": None,
        }

    hylos = generate_hylos(query)

    return {
        "success": True,
        "query": query,
        "validation": validation,
        "hylos": hylos,
    }