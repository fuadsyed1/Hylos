from semantic.query_object import HylosQuery


def build_query(rule: str, slots: dict):
    query = HylosQuery(
        rule=rule,
        design=slots.get("design"),
        design_space=slots.get("design_space"),
        k=int(slots.get("k", 100)),
    )

    if "target_property" in slots:
        query.targets.append({
            "property": slots.get("target_property"),
            "operator": slots.get("operator") or slots.get("target_operator"),
            "value": slots.get("value") or slots.get("target_value"),
        })

    if "constraint_property" in slots:
        query.constraints.append({
            "property": slots.get("constraint_property"),
            "operator": slots.get("constraint_operator") or slots.get("operator"),
            "value": slots.get("constraint_value") or slots.get("value"),
        })

    if "constraint_property_2" in slots:
        query.constraints.append({
            "property": slots.get("constraint_property_2"),
            "operator": slots.get("constraint_operator_2"),
            "value": slots.get("constraint_value_2"),
        })

    for constraint in slots.get("constraints", []):
        query.constraints.append(dict(constraint))

    if "property" in slots:
        query.preferences.append({
            "property": slots.get("property"),
            "direction": slots.get("preference_direction"),
        })

    if "preference_property" in slots:
        query.preferences.append({
            "property": slots.get("preference_property"),
            "direction": slots.get("preference_direction"),
        })

    for preference in slots.get("preferences", []):
        query.preferences.append(dict(preference))

    if "condition" in slots:
        query.avoid_conditions.append(slots.get("condition"))

    if "knowledge_source" in slots:
        query.knowledge_sources.append(slots.get("knowledge_source"))

    if "history_source" in slots:
        query.history_sources.append(slots.get("history_source"))

    if "certificate" in slots:
        query.certificates.append(slots.get("certificate"))

    if "validator" in slots:
        query.validators.append(slots.get("validator"))

    if "budget" in slots:
        query.budget = int(slots.get("budget"))

    if "policy" in slots:
        query.correction_policy = slots.get("policy")

    return query
