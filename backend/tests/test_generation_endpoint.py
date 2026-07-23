import sqlite3

import main as backend_main
from conversations import message_service
from datasets import dataset_service


def setup_endpoint_context(tmp_path, monkeypatch, with_dataset=True):
    database_path = tmp_path / "endpoint.db"
    destination_folder = tmp_path / "project" / "original_datasets"
    with sqlite3.connect(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE datasets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                schema_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                message_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    project = {
        "id": 73,
        "user_id": 91,
        "original_datasets_path": str(destination_folder),
    }
    owner = lambda project_id, user_id: project if (project_id, user_id) == (73, 91) else None
    monkeypatch.setattr(dataset_service, "get_project_by_id", owner)
    monkeypatch.setattr(message_service, "get_project_by_id", owner)

    def connect():
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(dataset_service, "get_connection", connect)
    monkeypatch.setattr(message_service, "get_connection", connect)
    monkeypatch.setattr(backend_main, "get_default_user", lambda: {"id": 91})
    monkeypatch.setenv("LLM_ENABLED", "false")

    if with_dataset:
        csv_path = tmp_path / "Prototype Results.csv"
        csv_path.write_text(
            "Record_ID,Quality Score,Review Status,Long-Term Stability\n"
            "1,82,active,7.5\n2,77,inactive,8.25\n",
            encoding="utf-8",
            newline="",
        )
        assert dataset_service.register_dataset(73, 91, str(csv_path))["success"] is True

    return database_path


def request():
    return backend_main.HylosGenerateRequest(
        query=(
            "Find the top 5 candidates and require quality score at least 80 "
            "and prefer highest long term stability"
        ),
        project_id=73,
    )


def test_successful_endpoint_returns_only_canonical_hylos(tmp_path, monkeypatch):
    setup_endpoint_context(tmp_path, monkeypatch)
    response = backend_main.generate_hylos(request())

    expected = (
        "DESIGN candidates\nIN SPACE prototype_results\n"
        "SUBJECT TO Quality Score >= 80\nPREFER Long-Term Stability HIGH\n"
        "RETURN top 5 candidates"
    )
    assert response == {"hylos_query": expected}
    assert len(message_service.get_messages(73, 91)["messages"]) == 2


def test_failed_endpoint_flow_persists_user_and_assistant_error(tmp_path, monkeypatch):
    setup_endpoint_context(tmp_path, monkeypatch, with_dataset=False)

    response = backend_main.generate_hylos(request())

    assert response == {"hylos_query": None}
    assert len(message_service.get_messages(73, 91)["messages"]) == 2


def test_ambiguous_or_unsupported_request_returns_only_null(tmp_path, monkeypatch):
    setup_endpoint_context(tmp_path, monkeypatch)
    response = backend_main.generate_hylos(
        backend_main.HylosGenerateRequest(
            query="Find candidates with quality score at least 80.",
            project_id=73,
        )
    )
    assert response == {"hylos_query": None}


def test_endpoint_uses_generation_only_resources_without_executing_a_workflow(tmp_path, monkeypatch):
    setup_endpoint_context(tmp_path, monkeypatch)

    response = backend_main.generate_hylos(
        backend_main.HylosGenerateRequest(
            query=(
                "Generate candidates using knowledge dye optics rules. "
                "Validate by RDKit and DFT budget 0. "
                "Return top 2 candidates and explain motif contributions."
            ),
            project_id=73,
        )
    )

    assert response == {"hylos_query": (
        "DESIGN candidates\nIN SPACE prototype_results\n"
        "USING KNOWLEDGE dye_optics_rules\n"
        "VALIDATE BY RDKit, DFT budget 0\n"
        "RETURN top 2 candidates EXPLAIN motif_contributions"
    )}
