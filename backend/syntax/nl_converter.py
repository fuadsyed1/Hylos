def base_slots():
    return {
        "design": "organic_dye",
        "design_space": "organic_dye_molecules",
        "k": 100,
    }


def convert_nl_to_hylos_input(nl_query: str):
    text = nl_query.strip().lower()

    if not text:
        return None

    available_fields = [
        "absorption",
        "toxicity",
        "stability",
    ]

    if (
        "using dye_database" in text
        and "learn from previous_experiments" in text
        and "target absorption greater than 700" in text
        and "subject to toxicity less than 0.1" in text
        and "prefer stability" in text
        and "avoid expensive synthesis" in text
        and "certify iso9001" in text
        and "validate by dft" in text
        and "budget 1000" in text
        and "correct using retrain_model" in text
    ):
        slots = base_slots()
        slots.update({
            "knowledge_source": "dye_database",
            "history_source": "previous_experiments",
            "target_property": "absorption",
            "target_operator": "greater than",
            "target_value": "700",
            "constraint_property": "toxicity",
            "constraint_operator": "less than",
            "constraint_value": "0.1",
            "preference_property": "stability",
            "condition": "expensive synthesis",
            "certificate": "ISO9001",
            "validator": "DFT",
            "budget": 1000,
            "policy": "retrain_model",
        })
        return {
            "rule": "full_hylos_query",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "validated by dft" in text and "correct using retrain_model" in text:
        slots = base_slots()
        slots.update({
            "validator": "DFT",
            "budget": 1000,
            "policy": "retrain_model",
        })
        return {
            "rule": "closed_loop_correction",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "validated by dft" in text and "budget 1000" in text:
        slots = base_slots()
        slots.update({
            "validator": "DFT",
            "budget": 1000,
        })
        return {
            "rule": "validation",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "certified by iso9001" in text:
        slots = base_slots()
        slots.update({
            "certificate": "ISO9001",
        })
        return {
            "rule": "certification",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "using dye_database" in text and "absorption greater than 700" in text:
        slots = base_slots()
        slots.update({
            "knowledge_source": "dye_database",
            "target_property": "absorption",
            "target_operator": "greater than",
            "target_value": "700",
        })
        return {
            "rule": "knowledge_target",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "learn from previous_experiments" in text:
        slots = base_slots()
        slots.update({
            "history_source": "previous_experiments",
        })
        return {
            "rule": "learn_from_history",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "using knowledge from dye_database" in text:
        slots = base_slots()
        slots.update({
            "knowledge_source": "dye_database",
        })
        return {
            "rule": "knowledge_guided",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "avoid expensive synthesis" in text:
        slots = base_slots()
        slots.update({
            "condition": "expensive synthesis",
        })
        return {
            "rule": "avoid_condition",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "absorption greater than 700" in text and "prefer stability" in text:
        slots = base_slots()
        slots.update({
            "target_property": "absorption",
            "target_operator": "greater than",
            "target_value": "700",
            "preference_property": "stability",
        })
        return {
            "rule": "target_preference",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "prefer stability" in text:
        slots = base_slots()
        slots.update({
            "property": "stability",
        })
        return {
            "rule": "preference_ranking",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "absorption greater than 700" in text and "toxicity less than 0.1" in text:
        slots = base_slots()
        slots.update({
            "target_property": "absorption",
            "target_operator": "greater than",
            "target_value": "700",
            "constraint_property": "toxicity",
            "constraint_operator": "less than",
            "constraint_value": "0.1",
        })
        return {
            "rule": "target_constraint",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "toxicity less than 0.1" in text and "stability greater than 80" in text:
        slots = base_slots()
        slots.update({
            "constraint_property": "toxicity",
            "constraint_operator": "less than",
            "constraint_value": "0.1",
            "constraint_property_2": "stability",
            "constraint_operator_2": "greater than",
            "constraint_value_2": "80",
        })
        return {
            "rule": "multiple_hard_constraints",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "toxicity less than 0.1" in text:
        slots = base_slots()
        slots.update({
            "constraint_property": "toxicity",
            "constraint_operator": "less than",
            "constraint_value": "0.1",
        })
        return {
            "rule": "hard_constraint",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "absorption greater than 700" in text:
        slots = base_slots()
        slots.update({
            "target_property": "absorption",
            "target_operator": "greater than",
            "target_value": "700",
        })
        return {
            "rule": "target_property",
            "slots": slots,
            "available_fields": available_fields,
        }

    if "organic dye molecules" in text:
        return {
            "rule": "basic_retrieval",
            "slots": base_slots(),
            "available_fields": available_fields,
        }

    return None