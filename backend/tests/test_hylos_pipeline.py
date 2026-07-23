from pipeline.hylos_pipeline import run_hylos_pipeline
from syntax.hylos_language import catalog_from_schema, natural_language_to_query


def test_pipeline_canonically_renders_a_valid_typed_query():
    catalog = catalog_from_schema({
        "dataset_name": "records",
        "columns": [{"name": "Epsilon", "type": "number"}],
    })
    query = natural_language_to_query(
        "Generate candidates and require Epsilon at least 50000", catalog,
    )

    result = run_hylos_pipeline(query, catalog)

    assert result["success"] is True
    assert result["hylos"] == (
        "DESIGN candidates\nIN SPACE records\nSUBJECT TO Epsilon >= 50000\n"
        "RETURN top 10 candidates"
    )


def test_pipeline_rejects_legacy_rule_slot_arguments():
    result = run_hylos_pipeline("hard_constraint", {"constraint_property": "Epsilon"})

    assert result["success"] is False
    assert result["hylos"] is None
