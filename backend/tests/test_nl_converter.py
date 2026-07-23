import pytest

from syntax.nl_converter import NLConversionError, convert_nl_to_hylos_input


def make_schema(*column_names):
    return {
        "dataset_name": "unrelated_records",
        "columns": [{"name": name, "type": "number"} for name in column_names],
    }


def test_compatibility_converter_returns_official_typed_query():
    converted = convert_nl_to_hylos_input("Show the top 10 candidates", make_schema("Record ID"))

    assert converted["query"].design == "candidates"
    assert converted["query"].design_space == "unrelated_records"
    assert converted["query"].return_count == 10


def test_normalized_field_matching_preserves_canonical_spelling():
    converted = convert_nl_to_hylos_input(
        "Find candidates and require measured response at least 3.5",
        make_schema("Measured_Response"),
    )

    assert converted["query"].constraints[0].property.name == "Measured_Response"
    assert converted["query"].constraints[0].operator.value == ">="


def test_target_preference_and_ambiguous_intent_rules_are_official():
    converted = convert_nl_to_hylos_input(
        "Design candidates with a target Score at least 80 and prefer high Stability",
        make_schema("Score", "Stability"),
    )
    assert converted["query"].targets[0].property.name == "Score"
    assert converted["query"].preferences[0].property.name == "Stability"

    with pytest.raises(NLConversionError, match="Ambiguous TARGET"):
        convert_nl_to_hylos_input("Find candidates with Score at least 80", make_schema("Score"))


@pytest.mark.parametrize("text", [
    "Find candidates and require Metric > 4",
    "Find candidates and require Metric < 4",
    "Find candidates and require Unknown at least 4",
])
def test_strict_or_unknown_requests_are_rejected(text):
    with pytest.raises(NLConversionError):
        convert_nl_to_hylos_input(text, make_schema("Metric"))


def test_ambiguous_normalized_schema_property_is_rejected():
    with pytest.raises(NLConversionError, match="Ambiguous property"):
        convert_nl_to_hylos_input(
            "Find candidates and require Sample Value at least 4",
            make_schema("Sample Value", "Sample_Value"),
        )
