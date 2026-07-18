import json
import sqlite3

from outputs import output_service


def setup_outputs(tmp_path, monkeypatch):
    database_path = tmp_path / "outputs.db"
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            CREATE TABLE outputs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                file_path TEXT,
                table_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

    project = {
        "id": 12,
        "user_id": 3,
        "outputs_path": str(tmp_path / "outputs"),
    }
    monkeypatch.setattr(
        output_service,
        "get_project_by_id",
        lambda project_id, user_id: (
            project if (project_id, user_id) == (12, 3) else None
        ),
    )

    def connect():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(output_service, "get_connection", connect)
    return database_path


def insert_output(database_path, project_id, name, path, created_at):
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            """
            INSERT INTO outputs (project_id, name, file_path, table_json, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (project_id, name, str(path), "[]", created_at),
        )


def test_output_listing_is_frontend_ready_and_newest_first(tmp_path, monkeypatch):
    database_path = setup_outputs(tmp_path, monkeypatch)
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    first.write_text(json.dumps([{"hylos_query": "DESIGN first"}]), encoding="utf-8")
    second.write_text(json.dumps([{"hylos_query": "DESIGN second"}]), encoding="utf-8")
    insert_output(database_path, 12, "first", first, "2026-01-01 10:00:00")
    insert_output(database_path, 12, "second", second, "2026-01-01 11:00:00")

    result = output_service.get_outputs_by_project(12, 3)

    assert result["success"] is True
    assert [output["name"] for output in result["outputs"]] == [
        "second.json", "first.json"
    ]
    assert result["outputs"][0]["content"] == "DESIGN second"
    assert result["outputs"][0]["type"] == "hylos_query"
    assert result["outputs"][0]["created_at"] == "2026-01-01 11:00:00"


def test_output_listing_enforces_project_ownership(tmp_path, monkeypatch):
    setup_outputs(tmp_path, monkeypatch)

    result = output_service.get_outputs_by_project(12, 999)

    assert result == {"success": False, "error": "Project not found or access denied"}


def test_output_listing_rejects_missing_file(tmp_path, monkeypatch):
    database_path = setup_outputs(tmp_path, monkeypatch)
    insert_output(database_path, 12, "missing", tmp_path / "missing.json", "2026-01-01")

    result = output_service.get_outputs_by_project(12, 3)

    assert result == {
        "success": False,
        "error": "Saved output file is missing: missing.json",
    }


def test_output_listing_rejects_malformed_file(tmp_path, monkeypatch):
    database_path = setup_outputs(tmp_path, monkeypatch)
    malformed = tmp_path / "malformed.json"
    malformed.write_text("not-json", encoding="utf-8")
    insert_output(database_path, 12, "malformed", malformed, "2026-01-01")

    result = output_service.get_outputs_by_project(12, 3)

    assert result == {
        "success": False,
        "error": "Saved output file is malformed: malformed.json",
    }
