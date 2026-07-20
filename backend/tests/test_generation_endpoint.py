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
            "Find the top 5 candidates with quality score at least 80 "
            "and prefer highest long term stability"
        ),
        project_id=73,
    )


def test_successful_endpoint_conversation_flow_and_output_save(tmp_path, monkeypatch):
    setup_endpoint_context(tmp_path, monkeypatch)
    output_calls = []

    def save_output(project_id, user_id, output_name, table_data):
        output_calls.append(table_data)
        return {
            "success": True,
            "output": {
                "id": 1,
                "project_id": project_id,
                "name": output_name,
                "file_path": "temporary-output.json",
            },
        }

    monkeypatch.setattr(backend_main, "save_output", save_output)
    response = backend_main.generate_hylos(request())

    expected = (
        "DESIGN candidates\nIN SPACE prototype_results\n"
        "SUBJECT TO Quality Score >= 80\nPREFER Long-Term Stability HIGH\n"
        "RETURN top 5 candidates"
    )
    assert response["success"] is True
    assert response["hylos_query"] == expected
    assert [message["role"] for message in response["messages"]] == ["user", "assistant"]
    assert response["messages"][1]["message_type"] == "hylos_query"
    assert output_calls[0]["hylos_query"] == expected
    assert output_calls[0]["result"]["matched_count"] == 1
    assert output_calls[0]["result"]["returned_count"] == 1
    assert response["conversion_source"] == "deterministic"
    assert len(message_service.get_messages(73, 91)["messages"]) == 2


def test_failed_endpoint_flow_persists_user_and_assistant_error(tmp_path, monkeypatch):
    setup_endpoint_context(tmp_path, monkeypatch, with_dataset=False)
    output_calls = []
    monkeypatch.setattr(backend_main, "save_output", lambda *args: output_calls.append(args))

    response = backend_main.generate_hylos(request())

    assert response["success"] is False
    assert response["error"] == "No uploaded dataset found for this project"
    assert [message["message_type"] for message in response["messages"]] == [
        "natural_language", "error"
    ]
    assert len(message_service.get_messages(73, 91)["messages"]) == 2
    assert output_calls == []
    assert response["conversion_source"] == "failed"


def test_output_persistence_failure_does_not_create_success_message(tmp_path, monkeypatch):
    setup_endpoint_context(tmp_path, monkeypatch)
    monkeypatch.setattr(
        backend_main,
        "save_output",
        lambda *args, **kwargs: {"success": False, "error": "disk detail"},
    )

    response = backend_main.generate_hylos(request())

    assert response["success"] is False
    assert response["error"] == "Output persistence failed"
    assert [message["message_type"] for message in response["messages"]] == [
        "natural_language", "error"
    ]
