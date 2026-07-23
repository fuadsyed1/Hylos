def validate_template_key(template_key: str):
    return False, "Legacy templates are disabled; use syntax.hylos_language"


def validate_slots(template_key: str, slots: dict):
    del template_key, slots
    return False, "Legacy templates are disabled; use syntax.hylos_language"
