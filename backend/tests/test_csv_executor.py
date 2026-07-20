from pathlib import Path

from execution.csv_executor import execute_hylos_query
from semantic.builder import build_query


def dataset(tmp_path):
    source = Path(tmp_path) / "arbitrary.csv"
    source.write_text(
        "Record ID,Measured Response,Stability\n"
        "a,3.5,7\n"
        "b,8.1,4\n"
        "c,6.0,9\n"
        "d,9.0,8\n",
        encoding="utf-8",
    )
    return {
        "file_path": str(source),
        "schema_json": {
            "columns": [
                {"name": "Record ID", "type": "string"},
                {"name": "Measured Response", "type": "number"},
                {"name": "Stability", "type": "integer"},
            ]
        },
    }


def test_executes_constraint_high_ranking_and_top_n(tmp_path):
    query = build_query(
        "full_hylos_query",
        {
            "design": "candidates",
            "design_space": "arbitrary",
            "k": 2,
            "constraint_property": "Measured Response",
            "constraint_operator": ">=",
            "constraint_value": "6",
            "preference_property": "Stability",
            "preference_direction": "highest",
        },
    )

    result = execute_hylos_query(query, dataset(tmp_path))

    assert result["matched_count"] == 3
    assert result["returned_count"] == 2
    assert [row["Record ID"] for row in result["rows"]] == ["c", "d"]
    assert result["query_columns"] == ["Measured Response", "Stability"]


def test_executes_low_ranking_and_returns_empty_results(tmp_path):
    query = build_query(
        "full_hylos_query",
        {
            "design": "candidates",
            "design_space": "arbitrary",
            "k": 5,
            "constraint_property": "Measured Response",
            "constraint_operator": ">",
            "constraint_value": "20",
            "preference_property": "Measured Response",
            "preference_direction": "lowest",
        },
    )

    result = execute_hylos_query(query, dataset(tmp_path))

    assert result["matched_count"] == 0
    assert result["returned_count"] == 0
    assert result["rows"] == []
