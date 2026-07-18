import json
import shutil
from pathlib import Path

from database.connection import get_connection
from datasets.schema_extractor import CSVSchemaError, extract_csv_schema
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

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT 1 FROM datasets WHERE project_id = ? LIMIT 1",
            (project_id,)
        )

        if cursor.fetchone():
            return {
                "success": False,
                "error": "This project already has a dataset. Only one dataset is supported."
            }

        schema_json = extract_csv_schema(
            source_path,
            original_filename=source_path.name,
        )

        dataset_folder = Path(project["original_datasets_path"])
        dataset_folder.mkdir(parents=True, exist_ok=True)

        destination_path = dataset_folder / source_path.name
        shutil.copy2(source_path, destination_path)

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
                json.dumps(schema_json, ensure_ascii=False)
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

    except CSVSchemaError as error:
        conn.rollback()
        return {
            "success": False,
            "error": str(error)
        }

    except Exception as error:
        conn.rollback()
        return {
            "success": False,
            "error": str(error)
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


def get_single_dataset_by_project(project_id: int, user_id: int):
    project = get_project_by_id(project_id, user_id)

    if not project:
        return {
            "success": False,
            "error": "Project not found or access denied"
        }

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT id, project_id, name, file_path, schema_json, created_at
            FROM datasets
            WHERE project_id = ?
            ORDER BY created_at DESC
            """,
            (project_id,)
        )
        rows = cursor.fetchall()
    finally:
        conn.close()

    if not rows:
        return {
            "success": False,
            "error": "No uploaded dataset found for this project"
        }

    if len(rows) > 1:
        return {
            "success": False,
            "error": "More than one dataset exists for this project; exactly one is required"
        }

    dataset = dict(rows[0])
    raw_schema = dataset.get("schema_json")

    if not raw_schema:
        return {
            "success": False,
            "error": "Dataset schema_json is missing"
        }

    try:
        schema = json.loads(raw_schema) if isinstance(raw_schema, str) else raw_schema
    except (TypeError, json.JSONDecodeError):
        return {
            "success": False,
            "error": "Dataset schema_json is malformed"
        }

    if not isinstance(schema, dict):
        return {
            "success": False,
            "error": "Dataset schema_json is malformed"
        }

    columns = schema.get("columns")

    if not isinstance(columns, list):
        return {
            "success": False,
            "error": "Dataset schema_json is malformed"
        }

    if not columns:
        return {
            "success": False,
            "error": "Dataset schema has no columns"
        }

    if (
        not isinstance(schema.get("original_filename"), str)
        or not schema["original_filename"].strip()
        or not isinstance(schema.get("dataset_name"), str)
        or not schema["dataset_name"].strip()
        or not isinstance(schema.get("row_count"), int)
        or schema["row_count"] < 0
    ):
        return {
            "success": False,
            "error": "Dataset schema_json is malformed"
        }

    if any(
        not isinstance(column, dict)
        or not isinstance(column.get("name"), str)
        or not column["name"].strip()
        or column.get("type") not in {"integer", "number", "boolean", "string"}
        or not isinstance(column.get("sample_values"), list)
        for column in columns
    ):
        return {
            "success": False,
            "error": "Dataset schema_json is malformed"
        }

    dataset["schema_json"] = schema

    return {
        "success": True,
        "dataset": dataset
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
