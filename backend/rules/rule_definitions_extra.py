EXTRA_HYLOS_RULES = [
    {
        "rule_key": "knowledge_guided",
        "rule_name": "Knowledge Guided Search",
        "template": {
            "required_slots": ["entity", "design_space", "knowledge_source", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "USING KNOWLEDGE", "RETURN"]
        }
    },
    {
        "rule_key": "learn_from_history",
        "rule_name": "Learn From History",
        "template": {
            "required_slots": ["entity", "design_space", "history_source", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "LEARN FROM", "RETURN"]
        }
    },
    {
        "rule_key": "knowledge_target",
        "rule_name": "Knowledge + Target",
        "template": {
            "required_slots": ["entity", "design_space", "knowledge_source", "property", "operator", "value", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "USING KNOWLEDGE", "TARGET", "RETURN"]
        }
    },
    {
        "rule_key": "certification",
        "rule_name": "Certification",
        "template": {
            "required_slots": ["entity", "design_space", "certificate", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "CERTIFY", "RETURN"]
        }
    },
    {
        "rule_key": "validation",
        "rule_name": "Validation",
        "template": {
            "required_slots": ["entity", "design_space", "validator", "budget", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "VALIDATE", "RETURN"]
        }
    },
    {
        "rule_key": "closed_loop_correction",
        "rule_name": "Closed Loop Correction",
        "template": {
            "required_slots": ["entity", "design_space", "validator", "correction_policy", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "VALIDATE", "CORRECT", "RETURN"]
        }
    },
    {
        "rule_key": "full_hylos_query",
        "rule_name": "Full Hylos Query",
        "template": {
            "required_slots": ["entity", "design_space", "target", "top_k"],
            "optional_slots": ["knowledge_source", "history_source", "constraints", "preferences", "avoid_conditions", "certificates", "validator", "budget", "correction_policy"],
            "clauses": ["DESIGN", "IN SPACE", "USING KNOWLEDGE", "LEARN FROM", "TARGET", "SUBJECT TO", "PREFER", "AVOID", "CERTIFY", "VALIDATE", "CORRECT", "RETURN"]
        }
    },
]