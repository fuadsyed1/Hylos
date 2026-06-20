from syntax.slot_types import SlotType


SYNTAX_TEMPLATES = {
    "basic_retrieval": {
        "label": "Basic Retrieval",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "k": SlotType.NUMBER,
        },
    },
    "target_property": {
        "label": "Target Property",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "TARGET {target_property} {operator} {value}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "target_property": SlotType.FIELD,
            "operator": SlotType.OPERATOR,
            "value": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },
    "hard_constraint": {
        "label": "Hard Constraint",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "SUBJECT TO {constraint_property} {operator} {value}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "constraint_property": SlotType.FIELD,
            "operator": SlotType.OPERATOR,
            "value": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "multiple_hard_constraints": {
        "label": "Multiple Hard Constraints",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "SUBJECT TO\n"
            "{constraint_1}\n"
            "AND\n"
            "{constraint_2}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "constraint_1": SlotType.TEXT,
            "constraint_2": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "target_constraint": {
        "label": "Target Plus Constraint",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "TARGET {target_property} {target_operator} {target_value}\n"
            "SUBJECT TO {constraint_property} {constraint_operator} {constraint_value}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "target_property": SlotType.FIELD,
            "target_operator": SlotType.OPERATOR,
            "target_value": SlotType.TEXT,
            "constraint_property": SlotType.FIELD,
            "constraint_operator": SlotType.OPERATOR,
            "constraint_value": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "preference_ranking": {
        "label": "Preference Ranking",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "PREFER {property}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "property": SlotType.FIELD,
            "k": SlotType.NUMBER,
        },
    },

    "target_preference": {
        "label": "Target Plus Preference",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "TARGET {target_property} {target_operator} {target_value}\n"
            "PREFER {preference_property}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "target_property": SlotType.FIELD,
            "target_operator": SlotType.OPERATOR,
            "target_value": SlotType.TEXT,
            "preference_property": SlotType.FIELD,
            "k": SlotType.NUMBER,
        },
    },

    "avoid_condition": {
        "label": "Avoid Condition",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "AVOID {condition}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.DATASET,
            "condition": SlotType.CONDITION,
            "k": SlotType.NUMBER,
        },
    },

    "knowledge_guided": {
        "label": "Knowledge Guided Search",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "USING KNOWLEDGE {knowledge_source}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "knowledge_source": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "learn_from_history": {
        "label": "Learn From History",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "LEARN FROM {history_source}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "history_source": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "knowledge_target": {
        "label": "Knowledge Plus Target",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "USING KNOWLEDGE {knowledge_source}\n"
            "TARGET {target_property} "
            "{target_operator} "
            "{target_value}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "knowledge_source": SlotType.TEXT,
            "target_property": SlotType.FIELD,
            "target_operator": SlotType.OPERATOR,
            "target_value": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "knowledge_target": {
        "label": "Knowledge Plus Target",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "USING KNOWLEDGE {knowledge_source}\n"
            "TARGET {target_property} {target_operator} {target_value}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "knowledge_source": SlotType.TEXT,
            "target_property": SlotType.FIELD,
            "target_operator": SlotType.OPERATOR,
            "target_value": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "certification": {
        "label": "Certification",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "CERTIFY {certificate}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "certificate": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "validation": {
        "label": "Validation",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "VALIDATE BY {validator}\n"
            "BUDGET {budget}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "validator": SlotType.TEXT,
            "budget": SlotType.NUMBER,
            "k": SlotType.NUMBER,
        },
    },

    "closed_loop_correction": {
        "label": "Closed Loop Correction",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "VALIDATE BY {validator}\n"
            "BUDGET {budget}\n"
            "CORRECT BY {policy}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "validator": SlotType.TEXT,
            "budget": SlotType.NUMBER,
            "policy": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },

    "full_hylos_query": {
        "label": "Full Hylos Query",
        "pattern": (
            "DESIGN {design}\n"
            "IN SPACE {design_space}\n"
            "USING KNOWLEDGE {knowledge_source}\n"
            "LEARN FROM {history_source}\n"
            "TARGET {target_property} {target_operator} {target_value}\n"
            "SUBJECT TO {constraint_property} {constraint_operator} {constraint_value}\n"
            "PREFER {preference_property}\n"
            "AVOID {condition}\n"
            "CERTIFY {certificate}\n"
            "VALIDATE BY {validator}\n"
            "BUDGET {budget}\n"
            "CORRECT BY {policy}\n"
            "RETURN top {k} candidates"
        ),
        "slots": {
            "design": SlotType.TEXT,
            "design_space": SlotType.TEXT,
            "knowledge_source": SlotType.TEXT,
            "history_source": SlotType.TEXT,
            "target_property": SlotType.FIELD,
            "target_operator": SlotType.OPERATOR,
            "target_value": SlotType.TEXT,
            "constraint_property": SlotType.FIELD,
            "constraint_operator": SlotType.OPERATOR,
            "constraint_value": SlotType.TEXT,
            "preference_property": SlotType.FIELD,
            "condition": SlotType.CONDITION,
            "certificate": SlotType.TEXT,
            "validator": SlotType.TEXT,
            "budget": SlotType.NUMBER,
            "policy": SlotType.TEXT,
            "k": SlotType.NUMBER,
        },
    },
}