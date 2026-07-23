import pytest

from syntax.hylos_language import (
    HylosLanguageError,
    NumericOperator,
    PreferenceDirection,
    assert_round_trip,
    catalog_from_schema,
    natural_language_to_query,
    parse_query,
    render_query,
)


def schema(*columns):
    return {
        "dataset_name": "test_space",
        "columns": [{"name": name, "type": type_name} for name, type_name in columns],
    }


def catalog():
    return catalog_from_schema(schema(
        ("Epsilon", "number"),
        ("Max Distance", "number"),
        ("Valid", "boolean"),
        ("Class", "string"),
    ))


GOLDEN = """DESIGN quantum_dye
IN SPACE organic_dye_molecules
USING KNOWLEDGE dye_optics_rules, chemical_validity_rules
LEARN FROM matflow_dye_corpus
TARGET extinction_coefficient >= 150000
SUBJECT TO chemical_validity = true, SCScore <= 3.0
PREFER aromaticity HIGH, novelty_to_pubchem HIGH
AVOID training_set_duplicates
IF EMPTY INTERVENE ON latent_space, decoder
CERTIFY epsilon_target_fit, validity, novelty, synthesizability
VALIDATE BY RDKit, ASKCOS, DFT budget 100
CORRECT BY closed_loop
RETURN top 100 candidates EXPLAIN motif_contributions"""


def paper_catalog():
    return catalog_from_schema({"dataset_name": "paper_data", "columns": []}, include_paper_examples=True)


def test_paper_golden_query_accepts_renders_and_round_trips_exactly():
    query = parse_query(GOLDEN, paper_catalog())

    assert render_query(query, paper_catalog()) == GOLDEN
    assert parse_query(render_query(query, paper_catalog()), paper_catalog()) == query
    assert len(query.knowledge_sources) == 2
    assert len(query.preferences) == 2
    assert query.validation_budget == 100


def test_arbitrary_clause_order_is_canonicalized_to_paper_order():
    reordered = "\n".join(reversed(GOLDEN.splitlines()))

    assert render_query(parse_query(reordered, paper_catalog()), paper_catalog()) == GOLDEN


@pytest.mark.parametrize("missing", ["DESIGN quantum_dye", "IN SPACE organic_dye_molecules", "RETURN top 100 candidates EXPLAIN motif_contributions"])
def test_required_clauses_are_required(missing):
    lines = [line for line in GOLDEN.splitlines() if line != missing]
    with pytest.raises(HylosLanguageError, match="Missing required"):
        parse_query("\n".join(lines), paper_catalog())


@pytest.mark.parametrize("count", ["0", "-1", "1.5"])
def test_invalid_return_count_is_rejected(count):
    with pytest.raises(HylosLanguageError):
        parse_query(f"DESIGN candidates\nIN SPACE test_space\nRETURN top {count} candidates", catalog())


def test_return_count_one_is_valid():
    query = parse_query("DESIGN candidates\nIN SPACE test_space\nRETURN top 1 candidates", catalog())
    assert query.return_count == 1


@pytest.mark.parametrize("expression", ["Epsilon = 5", "Epsilon >= 5", "Epsilon <= 5", "Epsilon BETWEEN 5 AND 7"])
def test_target_numeric_forms(expression):
    query = parse_query(f"DESIGN candidates\nIN SPACE test_space\nTARGET {expression}\nRETURN top 1 candidates", catalog())
    assert query.targets[0].property.name == "Epsilon"


@pytest.mark.parametrize("expression", ["Epsilon > 5", "Epsilon < 5", "Valid = true", "Class = label", "Epsilon BETWEEN 7 AND 5"])
def test_invalid_targets_are_rejected(expression):
    with pytest.raises(HylosLanguageError):
        parse_query(f"DESIGN candidates\nIN SPACE test_space\nTARGET {expression}\nRETURN top 1 candidates", catalog())


def test_subject_to_numeric_boolean_and_membership():
    query = parse_query(
        "DESIGN candidates\nIN SPACE test_space\n"
        "SUBJECT TO Epsilon >= 5, Valid = true, Class IN {donor, acceptor}\n"
        "RETURN top 1 candidates",
        catalog(),
    )
    assert len(query.constraints) == 3
    assert render_query(query, catalog()).splitlines()[2] == (
        "SUBJECT TO Epsilon >= 5, Valid = true, Class IN {donor, acceptor}"
    )


@pytest.mark.parametrize("expression", ["Class IN {}", "Class IN {donor,}", "Valid = maybe", "Class = donor"])
def test_invalid_subject_to_expressions_are_rejected(expression):
    with pytest.raises(HylosLanguageError):
        parse_query(f"DESIGN candidates\nIN SPACE test_space\nSUBJECT TO {expression}\nRETURN top 1 candidates", catalog())


def test_preferences_preserve_lexicographic_order_and_near():
    query = parse_query(
        "DESIGN candidates\nIN SPACE test_space\n"
        "PREFER Epsilon HIGH, Max Distance LOW, Epsilon NEAR 10\nRETURN top 1 candidates",
        catalog(),
    )
    assert [item.direction for item in query.preferences] == [
        PreferenceDirection.HIGH, PreferenceDirection.LOW, PreferenceDirection.NEAR,
    ]
    assert query.preferences[-1].near_value.text == "10"


@pytest.mark.parametrize("preference", ["Epsilon", "Epsilon SIDEWAYS", "Class NEAR 3"])
def test_invalid_preferences_are_rejected(preference):
    with pytest.raises(HylosLanguageError):
        parse_query(f"DESIGN candidates\nIN SPACE test_space\nPREFER {preference}\nRETURN top 1 candidates", catalog())


def test_zero_validation_and_optional_intervention_budget_are_valid():
    query = parse_query(
        "DESIGN quantum_dye\nIN SPACE organic_dye_molecules\n"
        "IF EMPTY INTERVENE ON latent_space budget 0\n"
        "VALIDATE BY RDKit budget 0\nRETURN top 1 candidates",
        paper_catalog(),
    )
    assert query.validation_budget == 0
    assert query.intervention_budget == 0


@pytest.mark.parametrize("line", ["VALIDATE BY RDKit budget -1", "VALIDATE BY RDKit budget 1.5", "BUDGET 5"])
def test_invalid_or_standalone_budgets_are_rejected(line):
    with pytest.raises(HylosLanguageError):
        parse_query(f"DESIGN candidates\nIN SPACE test_space\n{line}\nRETURN top 1 candidates", catalog())


@pytest.mark.parametrize("line", [
    "USING KNOWLEDGE unknown", "LEARN FROM unknown", "CERTIFY unknown",
    "VALIDATE BY unknown budget 1", "CORRECT BY unknown",
    "IF EMPTY INTERVENE ON unknown", "RETURN top 1 candidates EXPLAIN unknown",
])
def test_unknown_typed_resources_are_rejected(line):
    with pytest.raises(HylosLanguageError):
        parse_query(f"DESIGN candidates\nIN SPACE test_space\n{line}", catalog())


def test_duplicate_clause_and_duplicate_list_item_are_rejected():
    with pytest.raises(HylosLanguageError, match="Duplicate"):
        parse_query("DESIGN candidates\nIN SPACE test_space\nTARGET Epsilon >= 1\nTARGET Epsilon <= 2\nRETURN top 1 candidates", catalog())
    with pytest.raises(HylosLanguageError, match="Duplicate"):
        parse_query("DESIGN quantum_dye\nIN SPACE organic_dye_molecules\nUSING KNOWLEDGE dye_optics_rules, dye_optics_rules\nRETURN top 1 candidates", paper_catalog())


def test_natural_language_distinguishes_target_constraint_and_preference():
    query = natural_language_to_query(
        "Generate candidates with a target Epsilon of at least 50000 and prefer high Max Distance.",
        catalog(),
    )
    assert query.targets[0].operator is NumericOperator.GREATER_EQUAL
    assert query.preferences[0].direction is PreferenceDirection.HIGH
    assert not query.constraints

    required = natural_language_to_query("Generate candidates and require Epsilon at least 50000.", catalog())
    assert required.constraints[0].operator is NumericOperator.GREATER_EQUAL
    assert not required.targets


def test_dye_compounds_target_with_repeated_property_and_comparative_preference():
    catalog = catalog_from_schema({
        "dataset_name": "dye_compounds",
        "columns": [{"name": "Epsilon", "type": "number"}],
    })

    query = natural_language_to_query(
        "Generate dye compounds. Target Epsilon at least 50000, "
        "prefer higher Epsilon, and return the top 5.",
        catalog,
    )

    assert render_query(query, catalog) == (
        "DESIGN candidates\nIN SPACE dye_compounds\n"
        "TARGET Epsilon >= 50000\nPREFER Epsilon HIGH\n"
        "RETURN top 5 candidates"
    )


def test_natural_language_resource_clauses_are_catalog_bound():
    query = natural_language_to_query(
        "Show candidates using knowledge dye optics rules. "
        "Validate by RDKit, ASKCOS, DFT budget 0. Correct by closed loop.",
        paper_catalog(),
    )

    assert query.knowledge_sources == ("dye_optics_rules",)
    assert query.validators == ("RDKit", "ASKCOS", "DFT")
    assert query.validation_budget == 0
    assert query.correction_policy == "closed_loop"


@pytest.mark.parametrize("text", [
    "Tell me a joke", "Generate Epsilon candidates", "Generate candidates with Epsilon > 5",
])
def test_natural_language_rejects_irrelevant_incomplete_and_unsupported(text):
    with pytest.raises(HylosLanguageError):
        natural_language_to_query(text, catalog())


def test_natural_language_rejects_ambiguous_normalized_property():
    ambiguous = catalog_from_schema(schema(("Sample Value", "number"), ("Sample_Value", "number")))
    with pytest.raises(HylosLanguageError, match="Ambiguous property"):
        natural_language_to_query("Generate candidates and require Sample Value at least 5", ambiguous)


@pytest.mark.parametrize("text, expected_values", [
    ("Generate candidates. Require Smiles in {c1ccccc1}. Return top 2.", ("c1ccccc1",)),
    (
        "Generate candidates. Require Smiles in {c1ccc2ccccc2c1, C[Si](C)(C)c1cccc2ccccc12}. Return top 2.",
        ("c1ccc2ccccc2c1", "C[Si](C)(C)c1cccc2ccccc12"),
    ),
    ("Generate candidates. Smiles must be in {C[Si](C)(C)c1cccc2ccccc12}. Return top 2.", ("C[Si](C)(C)c1cccc2ccccc12",)),
    ("Generate candidates. Only allow Smiles from {c1ccccc1, C[Si](C)(C)c1cccc2ccccc12}. Return top 2.", ("c1ccccc1", "C[Si](C)(C)c1cccc2ccccc12")),
])
def test_natural_language_extracts_schema_bound_membership(text, expected_values):
    membership_catalog = catalog_from_schema(schema(("Smiles", "string"), ("Score", "number")))
    query = natural_language_to_query(text, membership_catalog)
    assert tuple(query.constraints[0].values) == expected_values
    assert query.constraints[0].property.name == "Smiles"


@pytest.mark.parametrize("text", [
    "Generate candidates. Require Smiles in {}. Return top 2.",
    "Generate candidates. Require Smiles in {c1ccccc1,}. Return top 2.",
    "Generate candidates. Require Smiles in {c1ccccc1. Return top 2.",
    "Generate candidates. Require Unknown in {a, b}. Return top 2.",
])
def test_natural_language_rejects_malformed_or_unknown_membership(text):
    membership_catalog = catalog_from_schema(schema(("Smiles", "string"),))
    with pytest.raises(HylosLanguageError):
        natural_language_to_query(text, membership_catalog)


def test_natural_language_allows_numeric_membership_when_schema_sort_allows_it():
    membership_catalog = catalog_from_schema(schema(("Score", "number"),))
    query = natural_language_to_query("Generate candidates. Require Score in {1, 2.5}. Return top 2.", membership_catalog)
    assert render_query(query, membership_catalog).splitlines()[2] == "SUBJECT TO Score IN {1, 2.5}"


@pytest.mark.parametrize("word", ["candidates", "valid", "invalid", "consider", "identifier", "validity"])
def test_short_schema_property_does_not_match_inside_other_words(word):
    boundary_catalog = catalog_from_schema(schema(("id", "number"), ("Total Atoms", "number")))
    query = natural_language_to_query(
        f"Generate candidates. {word.title()} candidates must have Total Atoms no more than 40. Return top 2.",
        boundary_catalog,
    )
    assert [item.property.name for item in query.constraints] == ["Total Atoms"]


def test_short_schema_property_matches_explicit_standalone_mention():
    boundary_catalog = catalog_from_schema(schema(("id", "number"),))
    query = natural_language_to_query("Generate candidates and require id at most 40.", boundary_catalog)
    assert query.constraints[0].property.name == "id"


@pytest.mark.parametrize("text, expected", [
    (
        "Generate candidates. Target Epsilon at least 50 and require Max Distance at most 20. Return top 2.",
        "TARGET Epsilon >= 50\nSUBJECT TO Max Distance <= 20",
    ),
    (
        "Generate candidates. Require Max Distance at most 20 and target Epsilon at least 50. Return top 2.",
        "TARGET Epsilon >= 50\nSUBJECT TO Max Distance <= 20",
    ),
    (
        "Generate candidates. Target Epsilon between 50 and 80, require Max Distance at most 20, prefer lower Epsilon, and return top 2.",
        "TARGET Epsilon BETWEEN 50 AND 80\nSUBJECT TO Max Distance <= 20\nPREFER Epsilon LOW",
    ),
    (
        "Generate candidates. Target Epsilon at least 50 and Max Distance at most 20. Require Epsilon at most 100 and return top 2.",
        "TARGET Epsilon >= 50, Max Distance <= 20\nSUBJECT TO Epsilon <= 100",
    ),
])
def test_natural_language_binds_clause_intent_per_property_span(text, expected):
    query = natural_language_to_query(text, catalog())
    rendered = render_query(query, catalog())
    assert expected in rendered


def test_constraint_contradictions_and_compatible_intersections():
    with pytest.raises(HylosLanguageError, match="Contradictory numeric"):
        parse_query(
            "DESIGN candidates\nIN SPACE test_space\n"
            "SUBJECT TO Epsilon >= 50000, Epsilon <= 1000\nRETURN top 1 candidates",
            catalog(),
        )
    with pytest.raises(HylosLanguageError, match="Contradictory boolean"):
        parse_query(
            "DESIGN candidates\nIN SPACE test_space\n"
            "SUBJECT TO Valid = true, Valid = false\nRETURN top 1 candidates",
            catalog(),
        )
    compatible = parse_query(
        "DESIGN candidates\nIN SPACE test_space\n"
        "SUBJECT TO Epsilon BETWEEN 1000 AND 5000, Epsilon <= 4000, Epsilon = 3000\nRETURN top 1 candidates",
        catalog(),
    )
    assert len(compatible.constraints) == 3


def test_natural_language_rejects_contradictory_repeated_constraints():
    with pytest.raises(HylosLanguageError, match="Contradictory numeric"):
        natural_language_to_query(
            "Generate candidates. Require Epsilon at least 50000 and Epsilon at most 1000. Return top 2.",
            catalog(),
        )


@pytest.mark.parametrize("count", ["0", "-5", "+0", "2.5", "--5", "+5", "five"])
def test_natural_language_rejects_explicit_invalid_return_counts(count):
    with pytest.raises(HylosLanguageError, match="RETURN count"):
        natural_language_to_query(f"Generate candidates and return top {count}.", catalog())


@pytest.mark.parametrize("text, count", [
    ("Generate candidates and return top 1.", 1),
    ("Generate candidates and return the top 5 candidates.", 5),
    ("Generate candidates.", 10),
])
def test_natural_language_return_count_uses_default_only_when_absent(text, count):
    assert natural_language_to_query(text, catalog()).return_count == count


def test_prepositional_in_after_numeric_expression_is_not_membership():
    dye_catalog = catalog_from_schema(schema(("Epsilon", "number"), ("C Atom Count", "number")))
    query = natural_language_to_query(
        "Minimize C Atom Count. Require C Atom Count at most 24. "
        "Aim for Epsilon at least 62000 in generated dye compounds. Return top 3.",
        dye_catalog,
    )
    assert render_query(query, dye_catalog) == (
        "DESIGN candidates\nIN SPACE test_space\nTARGET Epsilon >= 62000\n"
        "SUBJECT TO C Atom Count <= 24\nPREFER C Atom Count LOW\nRETURN top 3 candidates"
    )


def test_coordinated_preferences_keep_each_property_and_direction():
    coordinated_catalog = catalog_from_schema(schema(("Epsilon", "number"), ("Total Atoms", "number"), ("C Atom Count", "number")))
    query = natural_language_to_query(
        "Prefer higher Epsilon and lower Total Atoms. "
        "Generate candidates with target Epsilon at least 50000. Return top 9.",
        coordinated_catalog,
    )
    assert [(item.property.name, item.direction.value) for item in query.preferences] == [
        ("Epsilon", "HIGH"), ("Total Atoms", "LOW"),
    ]


def test_explicit_unknown_design_space_is_rejected_but_default_space_is_preserved():
    dye_catalog = catalog_from_schema({
        "dataset_name": "dye_compounds",
        "columns": [{"name": "Epsilon", "type": "number"}],
    })
    with pytest.raises(HylosLanguageError, match="Unknown design space"):
        natural_language_to_query(
            "Generate candidates in the imaginary quantum_dye space and return top 5.",
            dye_catalog,
        )
    assert natural_language_to_query(
        "Generate candidates in generated dye compounds and return top 5.", dye_catalog
    ).design_space == "dye_compounds"


@pytest.mark.parametrize("text, expected_count", [
    ("Generate candidates from dye records and return top 5.", 5),
    ("Within dye records, target Score at least 10.", 10),
    ("Using the dye records dataset, prefer lower Mass.", 10),
    ("Generate from dye records; require Score at most 20.", 10),
    ("Return top 5 candidates from dye records.", 5),
    ("From dye records then maximize Score.", 10),
])
def test_bare_explicit_design_space_stops_at_generic_clause_boundaries(text, expected_count):
    records_catalog = catalog_from_schema({
        "dataset_name": "dye records",
        "columns": [
            {"name": "Score", "type": "number"},
            {"name": "Mass", "type": "number"},
        ],
    })

    query = natural_language_to_query(text, records_catalog)

    assert query.design_space == "dye records"
    assert query.return_count == expected_count


def test_bare_explicit_unknown_design_space_remains_rejected_at_clause_boundary():
    records_catalog = catalog_from_schema({
        "dataset_name": "dye records",
        "columns": [{"name": "Score", "type": "number"}],
    })

    with pytest.raises(HylosLanguageError, match="Unknown design space"):
        natural_language_to_query(
            "Generate candidates from imaginary records and return top 5.", records_catalog,
        )


@pytest.mark.parametrize("text, attribute, expected", [
    ("Generate candidates using knowledge dye_optics_rules.", "knowledge_sources", ("dye_optics_rules",)),
    ("Generate candidates. Learn from matflow_dye_corpus.", "history_source", "matflow_dye_corpus"),
    ("Generate candidates. Avoid training_set_duplicates.", "avoid_items", ("training_set_duplicates",)),
    ("Generate candidates. If empty, intervene on latent_space budget 0.", "intervention_families", ("latent_space",)),
    ("Generate candidates. Certify epsilon_target_fit, validity.", "certificates", ("epsilon_target_fit", "validity")),
    ("Generate candidates. Validate by RDKit, ASKCOS budget 0.", "validators", ("RDKit", "ASKCOS")),
    ("Generate candidates. Correct by closed_loop.", "correction_policy", "closed_loop"),
    ("Generate candidates and explain motif_contributions.", "explanation_fields", ("motif_contributions",)),
])
def test_natural_language_extracts_each_generation_only_resource_clause(text, attribute, expected):
    query = natural_language_to_query(text, catalog())

    assert getattr(query, attribute) == expected
    if attribute == "validators":
        assert query.validation_budget == 0
    if attribute == "intervention_families":
        assert query.intervention_budget == 0


def test_natural_language_resource_aliases_and_lists_preserve_catalog_order():
    query = natural_language_to_query(
        "Use dye optics rules and chemical validity rules. "
        "Use the matflow dye corpus as training history. "
        "Exclude training set duplicates. "
        "If no candidates remain, intervene on latent_space and decoder. "
        "Require certificates for validity and novelty. "
        "Verify using RDKit and DFT with budget 20. "
        "Use closed loop correction. Return top 7 candidates and explain motif contributions.",
        catalog(),
    )

    assert query.knowledge_sources == ("dye_optics_rules", "chemical_validity_rules")
    assert query.history_source == "matflow_dye_corpus"
    assert query.avoid_items == ("training_set_duplicates",)
    assert query.intervention_families == ("latent_space", "decoder")
    assert query.certificates == ("validity", "novelty")
    assert query.validators == ("RDKit", "DFT")
    assert query.validation_budget == 20
    assert query.correction_policy == "closed_loop"
    assert query.explanation_fields == ("motif_contributions",)


@pytest.mark.parametrize("text", [
    "Generate candidates using knowledge imaginary_rules.",
    "Generate candidates. Learn from imaginary_history.",
    "Generate candidates. Avoid imaginary_duplicates.",
    "Generate candidates. If empty, intervene on imaginary_family.",
    "Generate candidates. Certify imaginary_certificate.",
    "Generate candidates. Validate by imaginary_validator budget 1.",
    "Generate candidates. Correct by imaginary_policy.",
    "Generate candidates and explain imaginary_field.",
])
def test_natural_language_rejects_unknown_generation_only_resources(text):
    with pytest.raises(HylosLanguageError, match="Unknown"):
        natural_language_to_query(text, catalog())


@pytest.mark.parametrize("text", [
    "Generate candidates. Validate by RDKit.",
    "Generate candidates. Validate by RDKit budget -1.",
    "Generate candidates. Verify using RDKit with budget 1.5.",
    "Generate candidates. Validate by RDKit budget +1.",
    "Generate candidates. Validate by RDKit budget many.",
    "Generate candidates. If empty, intervene on latent_space budget -1.",
])
def test_natural_language_rejects_invalid_generation_only_budgets(text):
    with pytest.raises(HylosLanguageError):
        natural_language_to_query(text, catalog())


def test_full_authoritative_paper_query_is_generated_and_round_trips_without_execution():
    query = natural_language_to_query(
        "Design quantum_dye in the organic_dye_molecules space. "
        "Apply knowledge from dye optics rules and chemical validity rules. "
        "Use the matflow dye corpus as training history. "
        "Target extinction_coefficient at least 150000. "
        "Require chemical_validity equal to true and SCScore at most 3.0. "
        "Prefer high aromaticity and high novelty_to_pubchem. "
        "Exclude training set duplicates. "
        "If no candidates remain, intervene on latent_space and decoder. "
        "Require certificates for epsilon target fit, validity, novelty, and synthesizability. "
        "Verify using RDKit and ASKCOS and DFT with budget 100. "
        "Use closed loop correction. "
        "Return top 100 candidates and explain motif contributions.",
        paper_catalog(),
    )

    assert assert_round_trip(query, paper_catalog()) == GOLDEN
