import json


def build_conversion_prompt(nl_query: str, schema: dict) -> str:
    columns = [
        {"name": column["name"], "type": column["type"]}
        for column in schema["columns"]
    ]
    response_shape = {
        "status": "ok",
        "rule": "hard_constraint",
        "slots": {
            "design": "candidates",
            "design_space": schema["dataset_name"],
            "k": 10,
            "constraint_property": "EXACT CSV COLUMN OR null",
            "constraint_operator": "> | >= | < | <= | = OR null",
            "constraint_value": "value OR null",
            "preference_property": "EXACT CSV COLUMN OR null",
            "preference_direction": "highest | lowest OR null",
        },
    }
    return f"""Convert the request into schema-grounded Hylos rule JSON only.
Dataset: {schema['dataset_name']}
Columns: {json.dumps(columns, ensure_ascii=False)}
Allowed operators: >, >=, <, <=, =
Allowed rules: basic_retrieval, hard_constraint, preference_ranking, full_hylos_query
Scope: basic retrieval, one comparison, optional preference, and top N only.
Preserve exact CSV column spelling. Never invent columns, datasets, operators, or values.
Use hard_constraint for a comparison and full_hylos_query for comparison plus preference.
If mapping is unsafe, return {{"status":"clarification","message":"..."}}.
Required successful shape: {json.dumps(response_shape, ensure_ascii=False)}
Natural-language request: {nl_query}
"""
