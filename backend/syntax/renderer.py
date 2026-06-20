from syntax.templates import SYNTAX_TEMPLATES
from syntax.validator import validate_slots


def render_syntax(template_key: str, slots: dict):
    valid, error = validate_slots(template_key, slots)
    if not valid:
        return {
            "success": False,
            "error": error,
            "query": None,
        }

    pattern = SYNTAX_TEMPLATES[template_key]["pattern"]
    query = pattern.format(**slots)

    return {
        "success": True,
        "error": None,
        "query": query,
    }