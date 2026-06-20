from syntax.templates import SYNTAX_TEMPLATES


def validate_template_key(template_key: str):
    if template_key not in SYNTAX_TEMPLATES:
        return False, f"Unknown template: {template_key}"
    return True, None


def validate_slots(template_key: str, slots: dict):
    valid, error = validate_template_key(template_key)
    if not valid:
        return False, error

    required_slots = SYNTAX_TEMPLATES[template_key]["slots"]

    for slot_name in required_slots:
        if slot_name not in slots or slots[slot_name] in [None, ""]:
            return False, f"Missing required slot: {slot_name}"

    return True, None