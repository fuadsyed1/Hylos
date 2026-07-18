import io
import sqlite3

import main as backend_main
from auth import development_user_service
from starlette.datastructures import UploadFile


def connect_to(path):
    def connect():
        connection = sqlite3.connect(path)
        connection.row_factory = sqlite3.Row
        return connection

    return connect


def create_users_database(path):
    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE,
                password_hash TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "CREATE TABLE projects (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, name TEXT)"
        )


def test_default_user_reuses_existing_testuser_without_duplicate(tmp_path, monkeypatch):
    database_path = tmp_path / "users.db"
    create_users_database(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO users (id, username, email, password_hash) VALUES (41, 'testuser', NULL, 'stored')"
        )

    monkeypatch.setattr(development_user_service, "get_connection", connect_to(database_path))

    assert development_user_service.get_default_user()["id"] == 41
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM users WHERE username = 'testuser'").fetchone()[0] == 1


def test_default_user_is_created_once_without_reassigning_other_projects(tmp_path, monkeypatch):
    database_path = tmp_path / "users.db"
    create_users_database(database_path)
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "INSERT INTO users (id, username, email, password_hash) VALUES (7, 'another-user', NULL, 'stored')"
        )
        connection.execute("INSERT INTO projects (id, user_id, name) VALUES (19, 7, 'Other user project')")

    monkeypatch.setattr(development_user_service, "get_connection", connect_to(database_path))

    created = development_user_service.get_default_user()
    reused = development_user_service.get_default_user()

    assert created["username"] == "testuser"
    assert reused["id"] == created["id"]
    with sqlite3.connect(database_path) as connection:
        assert connection.execute("SELECT COUNT(*) FROM users WHERE username = 'testuser'").fetchone()[0] == 1
        assert connection.execute("SELECT user_id FROM projects WHERE id = 19").fetchone()[0] == 7


def test_workspace_routes_use_the_default_user(monkeypatch):
    default_user = {"id": 55, "username": "testuser"}
    calls = []
    monkeypatch.setattr(backend_main, "get_default_user", lambda: default_user)
    monkeypatch.setattr(backend_main, "get_projects_by_user", lambda user_id: calls.append(("projects", user_id)) or [])
    monkeypatch.setattr(backend_main, "create_project", lambda user_id, name: calls.append(("create", user_id, name)) or {"success": True})
    monkeypatch.setattr(backend_main, "get_datasets_by_project", lambda project_id, user_id: calls.append(("datasets", project_id, user_id)) or {"success": True})
    monkeypatch.setattr(backend_main, "get_messages", lambda project_id, user_id: calls.append(("messages", project_id, user_id)) or {"success": True})
    monkeypatch.setattr(backend_main, "get_outputs_by_project", lambda project_id, user_id: calls.append(("outputs", project_id, user_id)) or {"success": True})

    backend_main.list_projects()
    backend_main.create_project_route(backend_main.ProjectCreateRequest(name="Prototype"))
    backend_main.list_datasets(11)
    backend_main.load_conversation(11)
    backend_main.list_outputs(11)

    assert calls == [
        ("projects", 55),
        ("create", 55, "Prototype"),
        ("datasets", 11, 55),
        ("messages", 11, 55),
        ("outputs", 11, 55),
    ]


def test_dataset_upload_uses_the_default_user(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "storage").mkdir()
    calls = []
    monkeypatch.setattr(backend_main, "get_default_user", lambda: {"id": 55})
    monkeypatch.setattr(
        backend_main,
        "register_dataset",
        lambda project_id, user_id, path: calls.append((project_id, user_id, path)) or {"success": True},
    )
    upload = UploadFile(filename="arbitrary.csv", file=io.BytesIO(b"Name\nvalue\n"))

    import asyncio

    assert asyncio.run(backend_main.upload_dataset(11, upload)) == {"success": True}
    assert calls == [(11, 55, "storage/arbitrary.csv")]
