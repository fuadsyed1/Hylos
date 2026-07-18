import pytest

from pipeline.hylos_pipeline import run_hylos_pipeline


FIELDS = [
    "Epsilon",
    "Total Atoms",
    "Aromatic Atom Count",
]


def test_basic_retrieval():
    result = run_hylos_pipeline(
        "basic_retrieval",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert result["hylos"] == (
        "DESIGN quantum_dye\n"
        "IN SPACE organic_dye_molecules\n"
        "RETURN top 50 candidates"
    )


def test_target_property():
    result = run_hylos_pipeline(
        "target_property",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "target_property": "Epsilon",
            "operator": ">=",
            "value": "150000",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "TARGET Epsilon >= 150000" in result["hylos"]


def test_hard_constraint():
    result = run_hylos_pipeline(
        "hard_constraint",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "constraint_property": "Total Atoms",
            "operator": "<",
            "value": "80",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "SUBJECT TO Total Atoms < 80" in result["hylos"]


def test_multiple_hard_constraints():
    result = run_hylos_pipeline(
        "multiple_hard_constraints",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "constraint_1": "Total Atoms < 80",
            "constraint_2": "Aromatic Atom Count > 10",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True


def test_target_constraint():
    result = run_hylos_pipeline(
        "target_constraint",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "target_property": "Epsilon",
            "target_operator": ">=",
            "target_value": "150000",
            "constraint_property": "Total Atoms",
            "constraint_operator": "<",
            "constraint_value": "80",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "TARGET Epsilon >= 150000" in result["hylos"]
    assert "SUBJECT TO Total Atoms < 80" in result["hylos"]

def test_preference_ranking():
    result = run_hylos_pipeline(
        "preference_ranking",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "property": "Aromatic Atom Count",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "PREFER Aromatic Atom Count" in result["hylos"]


@pytest.mark.parametrize(
    ("direction", "keyword"),
    [("highest", "HIGH"), ("lowest", "LOW")],
)
def test_preference_ranking_preserves_direction(direction, keyword):
    result = run_hylos_pipeline(
        "preference_ranking",
        {
            "design": "candidate",
            "design_space": "arbitrary_records",
            "property": "Aromatic Atom Count",
            "preference_direction": direction,
            "k": "10",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert f"PREFER Aromatic Atom Count {keyword}" in result["hylos"]


def test_invalid_preference_direction_is_rejected():
    result = run_hylos_pipeline(
        "preference_ranking",
        {
            "design": "candidate",
            "design_space": "arbitrary_records",
            "property": "Aromatic Atom Count",
            "preference_direction": "sideways",
            "k": "10",
        },
        FIELDS,
    )

    assert result["success"] is False
    assert result["validation"].errors == ["Unsupported preference direction"]


def test_target_preference():
    result = run_hylos_pipeline(
        "target_preference",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "target_property": "Epsilon",
            "target_operator": ">=",
            "target_value": "150000",
            "preference_property": "Aromatic Atom Count",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "TARGET Epsilon >= 150000" in result["hylos"]
    assert "PREFER Aromatic Atom Count" in result["hylos"]


def test_avoid_condition():
    result = run_hylos_pipeline(
        "avoid_condition",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "condition": "unstable_structure",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "AVOID unstable_structure" in result["hylos"]


def test_knowledge_guided():
    result = run_hylos_pipeline(
        "knowledge_guided",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "knowledge_source": "chemical_design_knowledge",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "USING KNOWLEDGE chemical_design_knowledge" in result["hylos"]


def test_learn_from_history():
    result = run_hylos_pipeline(
        "learn_from_history",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "history_source": "Dye-Compounds.csv",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "LEARN FROM Dye-Compounds.csv" in result["hylos"]


def test_knowledge_target():
    result = run_hylos_pipeline(
        "knowledge_target",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "knowledge_source": "chemical_design_knowledge",
            "target_property": "Epsilon",
            "target_operator": ">=",
            "target_value": "150000",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "USING KNOWLEDGE chemical_design_knowledge" in result["hylos"]
    assert "TARGET Epsilon >= 150000" in result["hylos"]


def test_certification():
    result = run_hylos_pipeline(
        "certification",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "certificate": "chemical_validity",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "CERTIFY chemical_validity" in result["hylos"]


def test_validation():
    result = run_hylos_pipeline(
        "validation",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "validator": "dft_simulation",
            "budget": "20",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "VALIDATE BY dft_simulation" in result["hylos"]
    assert "BUDGET 20" in result["hylos"]


def test_closed_loop_correction():
    result = run_hylos_pipeline(
        "closed_loop_correction",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "validator": "dft_simulation",
            "budget": "20",
            "policy": "relax_failed_constraints",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "VALIDATE BY dft_simulation" in result["hylos"]
    assert "CORRECT BY relax_failed_constraints" in result["hylos"]


def test_full_hylos_query():
    result = run_hylos_pipeline(
        "full_hylos_query",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "knowledge_source": "chemical_design_knowledge",
            "history_source": "Dye-Compounds.csv",
            "target_property": "Epsilon",
            "target_operator": ">=",
            "target_value": "150000",
            "constraint_property": "Total Atoms",
            "constraint_operator": "<",
            "constraint_value": "80",
            "preference_property": "Aromatic Atom Count",
            "condition": "unstable_structure",
            "certificate": "chemical_validity",
            "validator": "dft_simulation",
            "budget": "20",
            "policy": "relax_failed_constraints",
            "k": "50",
        },
        FIELDS,
    )

    assert result["success"] is True
    assert "USING KNOWLEDGE chemical_design_knowledge" in result["hylos"]
    assert "LEARN FROM Dye-Compounds.csv" in result["hylos"]
    assert "TARGET Epsilon >= 150000" in result["hylos"]
    assert "SUBJECT TO Total Atoms < 80" in result["hylos"]
    assert "PREFER Aromatic Atom Count" in result["hylos"]
    assert "AVOID unstable_structure" in result["hylos"]
    assert "CERTIFY chemical_validity" in result["hylos"]
    assert "VALIDATE BY dft_simulation" in result["hylos"]
    assert "BUDGET 20" in result["hylos"]
    assert "CORRECT BY relax_failed_constraints" in result["hylos"]
