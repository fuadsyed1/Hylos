from syntax.renderer import render_syntax


def test_basic_retrieval():
    result = render_syntax(
        "basic_retrieval",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "k": "100",
        },
    )

    assert result["success"] is True
    assert result["query"] == (
        "DESIGN quantum_dye\n"
        "IN SPACE organic_dye_molecules\n"
        "RETURN top 100 candidates"
    )


def test_target_property():
    result = render_syntax(
        "target_property",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "target_property": "extinction_coefficient",
            "operator": ">=",
            "value": "150000",
            "k": "100",
        },
    )

    assert result["success"] is True
    assert result["query"] == (
        "DESIGN quantum_dye\n"
        "IN SPACE organic_dye_molecules\n"
        "TARGET extinction_coefficient >= 150000\n"
        "RETURN top 100 candidates"
    )


def test_hard_constraint():
    result = render_syntax(
        "hard_constraint",
        {
            "design": "quantum_dye",
            "design_space": "organic_dye_molecules",
            "constraint_property": "chemical_validity",
            "operator": "=",
            "value": "true",
            "k": "100",
        },
    )

    assert result["success"] is True
    assert result["query"] == (
        "DESIGN quantum_dye\n"
        "IN SPACE organic_dye_molecules\n"
        "SUBJECT TO chemical_validity = true\n"
        "RETURN top 100 candidates"
    )


def test_missing_slot():
    result = render_syntax(
        "basic_retrieval",
        {
            "design": "quantum_dye",
        },
    )

    assert result["success"] is False
    assert result["error"] == "Missing required slot: design_space"