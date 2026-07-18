import sqlite3

from conversations import message_service


def create_messages_database(path):
    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                message_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def patch_service(monkeypatch, path, owned_pairs):
    monkeypatch.setattr(
        message_service,
        "get_project_by_id",
        lambda project_id, user_id: {"id": project_id}
        if (project_id, user_id) in owned_pairs else None,
    )

    def connect():
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        return connection

    monkeypatch.setattr(message_service, "get_connection", connect)


def test_conversation_persistence_and_chronological_loading(tmp_path, monkeypatch):
    path = tmp_path / "messages.db"
    create_messages_database(path)
    patch_service(monkeypatch, path, {(1, 8)})

    message_service.save_message(1, 8, "user", "Find candidates", "natural_language")
    message_service.save_message(1, 8, "assistant", "DESIGN candidates", "hylos_query")
    loaded = message_service.get_messages(1, 8)

    assert loaded["success"] is True
    assert [message["role"] for message in loaded["messages"]] == ["user", "assistant"]
    assert [message["message_type"] for message in loaded["messages"]] == [
        "natural_language", "hylos_query"
    ]


def test_project_conversation_isolation_and_ownership(tmp_path, monkeypatch):
    path = tmp_path / "isolation.db"
    create_messages_database(path)
    patch_service(monkeypatch, path, {(1, 8), (2, 8)})

    message_service.save_message(1, 8, "user", "Project one", "natural_language")
    message_service.save_message(2, 8, "user", "Project two", "natural_language")

    assert [m["content"] for m in message_service.get_messages(1, 8)["messages"]] == ["Project one"]
    assert [m["content"] for m in message_service.get_messages(2, 8)["messages"]] == ["Project two"]
    assert message_service.get_messages(1, 999) == {
        "success": False,
        "error": "Project not found or access denied",
    }
