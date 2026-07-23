import sqlite3

from conversations import request_service


SCHEMA = {
    "dataset_name": "generic_measurements",
    "columns": [
        {"name": "Measured Response", "type": "number"},
        {"name": "Stability", "type": "integer"},
    ],
}


def test_complete_request_uses_the_typed_language_pipeline():
    outcome = request_service.process_request(
        "Generate candidates and require Measured Response at least 8 and prefer high Stability.",
        SCHEMA,
    )

    assert outcome["request_status"] == "complete"
    assert outcome["hylos_query"] == (
        "DESIGN candidates\nIN SPACE generic_measurements\n"
        "SUBJECT TO Measured Response >= 8\nPREFER Stability HIGH\n"
        "RETURN top 10 candidates"
    )


def test_incomplete_or_ambiguous_request_is_not_a_clarification_flow():
    outcome = request_service.process_request("Generate candidates with Measured Response.", SCHEMA)

    assert outcome["request_status"] == "unsupported"
    assert "query" not in outcome


def test_conversation_request_state_is_isolated_between_projects(tmp_path, monkeypatch):
    database_path = tmp_path / "states.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """CREATE TABLE conversation_states (
                project_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
                state_json TEXT NOT NULL, updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (project_id, user_id)
            )"""
        )

    def connect():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(request_service, "get_connection", connect)
    request_service.save_request_state(1, 9, {"request": "one"})
    request_service.save_request_state(2, 9, {"request": "two"})

    assert request_service.get_request_state(1, 9) == {"request": "one"}
    assert request_service.get_request_state(2, 9) == {"request": "two"}
