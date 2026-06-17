import json
import shutil
from pathlib import Path

from database.connection import get_connection
from projects.project_service import get_project_by_id


def register_dataset(project_id: int, user_id: int, source_file_path: str):
    project = get_project_by_id(project_id, user_id)

    if not project:
        return {
            "success": False,
            "error": "Project not found or access denied"
        }

    source_path = Path(source_file_path)

    if not source_path.exists():
        return {
            "success": False,
            "error": "Source file does not exist"
        }

    dataset_folder = Path(project["original_datasets_path"])
    dataset_folder.mkdir(parents=True, exist_ok=True)

    destination_path = dataset_folder / source_path.name
    shutil.copy2(source_path, destination_path)

    schema_json = {
        "status": "pending",
        "message": "Schema extraction not implemented yet"
    }

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO datasets (
                project_id,
                name,
                file_path,
                schema_json
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                project_id,
                source_path.name,
                str(destination_path),
                json.dumps(schema_json)
            )
        )

        conn.commit()
        dataset_id = cursor.lastrowid

        return {
            "success": True,
            "dataset": {
                "id": dataset_id,
                "project_id": project_id,
                "name": source_path.name,
                "file_path": str(destination_path),
                "schema_json": schema_json
            }
        }

    except Exception as e:
        conn.rollback()
        return {
            "success": False,
            "error": str(e)
        }

    finally:
        conn.close()


def get_datasets_by_project(project_id: int, user_id: int):
    project = get_project_by_id(project_id, user_id)

    if not project:
        return {
            "success": False,
            "error": "Project not found or access denied"
        }

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, project_id, name, file_path, schema_json, created_at
        FROM datasets
        WHERE project_id = ?
        ORDER BY created_at DESC
        """,
        (project_id,)
    )

    datasets = []

    for row in cursor.fetchall():
        item = dict(row)
        item["schema_json"] = json.loads(item["schema_json"]) if item["schema_json"] else None
        datasets.append(item)

    conn.close()

    return {
        "success": True,
        "datasets": datasets
    }


def get_dataset_by_id(dataset_id: int, project_id: int, user_id: int):
    project = get_project_by_id(project_id, user_id)

    if not project:
        return None

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, project_id, name, file_path, schema_json, created_at
        FROM datasets
        WHERE id = ? AND project_id = ?
        """,
        (dataset_id, project_id)
    )

    dataset = cursor.fetchone()
    conn.close()

    if not dataset:
        return None

    item = dict(dataset)
    item["schema_json"] = json.loads(item["schema_json"]) if item["schema_json"] else None

    return item