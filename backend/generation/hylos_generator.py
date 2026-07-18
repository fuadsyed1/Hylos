def generate_hylos(query):
    lines = [
        f"DESIGN {query.design}",
        f"IN SPACE {query.design_space}",
    ]

    for source in query.knowledge_sources:
        lines.append(f"USING KNOWLEDGE {source}")

    for source in query.history_sources:
        lines.append(f"LEARN FROM {source}")

    for target in query.targets:
        lines.append(
            f"TARGET {target['property']} "
            f"{target['operator']} {target['value']}"
        )

    for constraint in query.constraints:
        lines.append(
            f"SUBJECT TO {constraint['property']} "
            f"{constraint['operator']} {constraint['value']}"
        )

    for preference in query.preferences:
        direction = preference.get("direction")
        suffix = {
            "highest": " HIGH",
            "lowest": " LOW",
        }.get(direction, "")
        lines.append(f"PREFER {preference['property']}{suffix}")

    for condition in query.avoid_conditions:
        lines.append(f"AVOID {condition}")

    for certificate in query.certificates:
        lines.append(f"CERTIFY {certificate}")

    for validator in query.validators:
        lines.append(f"VALIDATE BY {validator}")

    if query.budget is not None:
        lines.append(f"BUDGET {query.budget}")

    if query.correction_policy:
        lines.append(f"CORRECT BY {query.correction_policy}")

    lines.append(f"RETURN top {query.k} candidates")

    return "\n".join(lines)
