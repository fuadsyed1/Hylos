from rules.rule_definitions_extra import EXTRA_HYLOS_RULES

CORE_HYLOS_RULES = [
    {
        "rule_key": "basic_retrieval",
        "rule_name": "Basic Retrieval",
        "template": {
            "required_slots": ["entity", "design_space", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "RETURN"]
        }
    },
    {
        "rule_key": "target_property",
        "rule_name": "Target Property",
        "template": {
            "required_slots": ["entity", "design_space", "property", "operator", "value", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "TARGET", "RETURN"]
        }
    },
    {
        "rule_key": "hard_constraint",
        "rule_name": "Hard Constraint",
        "template": {
            "required_slots": ["entity", "design_space", "property", "operator", "value", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "SUBJECT TO", "RETURN"]
        }
    },
    {
        "rule_key": "multiple_hard_constraints",
        "rule_name": "Multiple Hard Constraints",
        "template": {
            "required_slots": ["entity", "design_space", "constraints", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "SUBJECT TO", "RETURN"]
        }
    },
    {
        "rule_key": "target_constraint",
        "rule_name": "Target + Constraint",
        "template": {
            "required_slots": ["entity", "design_space", "target", "constraint", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "TARGET", "SUBJECT TO", "RETURN"]
        }
    },
    {
        "rule_key": "preference_ranking",
        "rule_name": "Preference Ranking",
        "template": {
            "required_slots": ["entity", "design_space", "preference", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "PREFER", "RETURN"]
        }
    },
    {
        "rule_key": "target_preference",
        "rule_name": "Target + Preference",
        "template": {
            "required_slots": ["entity", "design_space", "target", "preference", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "TARGET", "PREFER", "RETURN"]
        }
    },
    {
        "rule_key": "avoid_condition",
        "rule_name": "Avoid Condition",
        "template": {
            "required_slots": ["entity", "design_space", "avoid_condition", "top_k"],
            "optional_slots": [],
            "clauses": ["DESIGN", "IN SPACE", "AVOID", "RETURN"]
        }
    }
]

HYLOS_RULES = CORE_HYLOS_RULES + EXTRA_HYLOS_RULES