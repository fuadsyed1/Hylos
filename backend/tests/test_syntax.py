from syntax.hylos_language import catalog_from_schema, natural_language_to_query
from syntax.renderer import render_syntax


def test_renderer_accepts_only_typed_hylos_ir():
    catalog = catalog_from_schema({"dataset_name": "records", "columns": []})
    query = natural_language_to_query("Show the top 2 candidates", catalog)

    result = render_syntax(query, catalog)

    assert result == {
        "success": True,
        "error": None,
        "query": "DESIGN candidates\nIN SPACE records\nRETURN top 2 candidates",
    }


def test_renderer_rejects_legacy_template_arguments():
    result = render_syntax("basic_retrieval", {"design": "candidates"})

    assert result["success"] is False
    assert "disabled" in result["error"]
