import json


def build_conversion_prompt(nl_query: str, schema: dict) -> str:
    columns = [
        {"name": column["name"], "type": column["type"]}
        for column in schema["columns"]
    ]
    response_shape = {
        "status": "ok",
        "query": {
            "design": "candidates",
            "design_space": schema["dataset_name"],
            "return_count": 10,
            "targets": [{"property": "EXACT NUMERIC CSV COLUMN", "operator": ">= | <= | = | BETWEEN", "value": "number", "upper_value": "required only for BETWEEN"}],
            "constraints": [{"kind": "numeric | boolean | membership", "property": "EXACT CSV COLUMN", "operator": ">= | <= | = | BETWEEN", "value": "value"}],
            "preferences": [{"property": "EXACT CSV COLUMN", "direction": "HIGH | LOW | NEAR", "value": "required only for NEAR"}],
        },
    }
    return f"""Convert the request into strict, schema-grounded Hylos semantic JSON only.
Dataset: {schema['dataset_name']}
Columns: {json.dumps(columns, ensure_ascii=False)}
TARGET numeric operators: >=, <=, =, BETWEEN. SUBJECT TO also permits boolean equality and membership.
PREFER directions: HIGH, LOW, NEAR. Strict > and < are forbidden.
Preserve exact CSV column spelling. Never invent columns, datasets, resources, operators, or values.
Do not generate Hylos text. Do not add fields outside the shape below.
If mapping is unsafe, return {{"status":"unsupported"}}.
Required successful shape: {json.dumps(response_shape, ensure_ascii=False)}
Natural-language request: {nl_query}
"""
