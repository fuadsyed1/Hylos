import pytest

from syntax.nl_converter import NLConversionError, convert_nl_to_hylos_input


def make_schema(*column_names):
    return {
        "original_filename": "Unrelated Records.csv",
        "dataset_name": "unrelated_records",
        "columns": [
            {"name": name, "type": "string", "sample_values": []}
            for name in column_names
        ],
        "row_count": 0,
    }


def test_basic_retrieval_and_top_n():
    parsed = convert_nl_to_hylos_input(
        "Show the top 10 candidates",
        make_schema("Record ID"),
    )

    assert parsed == {
        "rule": "basic_retrieval",
        "slots": {
            "design": "candidates",
            "design_space": "unrelated_records",
            "k": 10,
        },
    }


def test_case_insensitive_field_matching_and_numeric_comparison():
    parsed = convert_nl_to_hylos_input(
        "Find candidates with measured response greater than 3.5",
        make_schema("Measured Response"),
    )

    assert parsed["rule"] == "hard_constraint"
    assert parsed["slots"]["constraint_property"] == "Measured Response"
    assert parsed["slots"]["constraint_operator"] == ">"
    assert parsed["slots"]["constraint_value"] == "3.5"
    assert parsed["slots"]["k"] == 10


def test_spaces_underscores_and_punctuation_are_equivalent():
    parsed = convert_nl_to_hylos_input(
        "Find candidates with response value at most 9",
        make_schema("Response_Value"),
    )

    assert parsed["slots"]["constraint_property"] == "Response_Value"
    assert parsed["slots"]["constraint_operator"] == "<="


@pytest.mark.parametrize(
    ("operator_text", "expected_operator"),
    [
        ("greater than", ">"),
        ("above", ">"),
        ("more than", ">"),
        (">", ">"),
        ("at least", ">="),
        ("no less than", ">="),
        (">=", ">="),
        ("less than", "<"),
        ("below", "<"),
        ("under", "<"),
        ("<", "<"),
        ("at most", "<="),
        ("no more than", "<="),
        ("<=", "<="),
        ("equal to", "="),
        ("equals", "="),
        ("=", "="),
    ],
)
def test_supported_comparison_operator_phrases(operator_text, expected_operator):
    parsed = convert_nl_to_hylos_input(
        f"Find candidates with Metric {operator_text} 4",
        make_schema("Metric"),
    )

    assert parsed["slots"]["constraint_operator"] == expected_operator


@pytest.mark.parametrize(
    ("value_text", "expected_value"),
    [
        ("active", "active"),
        ('"active record"', "active record"),
    ],
)
def test_string_comparison(value_text, expected_value):
    parsed = convert_nl_to_hylos_input(
        f"Find candidates with Category equal to {value_text}",
        make_schema("Category"),
    )

    assert parsed["slots"]["constraint_property"] == "Category"
    assert parsed["slots"]["constraint_operator"] == "="
    assert parsed["slots"]["constraint_value"] == expected_value


@pytest.mark.parametrize("direction", ["highest", "lowest"])
def test_highest_and_lowest_preference(direction):
    parsed = convert_nl_to_hylos_input(
        f"Show candidates and prefer {direction} Stability Index",
        make_schema("Stability Index"),
    )

    assert parsed["rule"] == "preference_ranking"
    assert parsed["slots"]["property"] == "Stability Index"
    assert parsed["slots"]["preference_direction"] == direction


def test_comparison_with_preference_and_top_n():
    parsed = convert_nl_to_hylos_input(
        "Find the top 5 candidates with Score at least 80 "
        "and prefer highest Stability",
        make_schema("Score", "Stability"),
    )

    assert parsed == {
        "rule": "full_hylos_query",
        "slots": {
            "design": "candidates",
            "design_space": "unrelated_records",
            "k": 5,
            "constraint_property": "Score",
            "constraint_operator": ">=",
            "constraint_value": "80",
            "preference_property": "Stability",
            "preference_direction": "highest",
        },
    }


def test_rank_by_preference():
    parsed = convert_nl_to_hylos_input(
        "Show candidates rank by Priority Score",
        make_schema("Priority Score"),
    )

    assert parsed["rule"] == "preference_ranking"
    assert parsed["slots"]["property"] == "Priority Score"


def test_operator_word_inside_preference_field_is_not_a_comparison():
    parsed = convert_nl_to_hylos_input(
        "Show candidates and prefer highest Above Average",
        make_schema("Above Average"),
    )

    assert parsed["rule"] == "preference_ranking"
    assert parsed["slots"]["property"] == "Above Average"


def test_unknown_field_is_rejected():
    with pytest.raises(NLConversionError, match="Unknown column reference: Missing Field"):
        convert_nl_to_hylos_input(
            "Find candidates with Missing Field above 4",
            make_schema("Known Field"),
        )


def test_ambiguous_field_is_rejected():
    with pytest.raises(NLConversionError, match="Ambiguous column reference: Sample Value"):
        convert_nl_to_hylos_input(
            "Find candidates with Sample Value below 4",
            make_schema("Sample Value", "Sample_Value"),
        )
