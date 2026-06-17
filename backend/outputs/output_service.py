import json
from pathlib import Path

from database.connection import get_connection
from projects.project_service import get_project_by_id


def save_output(project_id: int, user_id: int, output_name: str, table_data: list):
    project = get_project_by_id(project_id, user_id)

    if not project:
        return {
            "success": False,
            "error": "Project not found or access denied"
        }

    outputs_folder = Path(project["outputs_path"])
    outputs_folder.mkdir(parents=True, exist_ok=True)

    output_file = outputs_folder / f"{output_name}.json"

    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(table_data, f, indent=4)

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO outputs (
                project_id,
                name,
                file_path,
                table_json
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                project_id,
                output_name,
                str(output_file),
                json.dumps(table_data)
            )
        )

        conn.commit()

        output_id = cursor.lastrowid

        return {
            "success": True,
            "output": {
                "id": output_id,
                "project_id": project_id,
                "name": output_name,
                "file_path": str(output_file)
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


def get_outputs_by_project(project_id: int, user_id: int):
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
        SELECT *
        FROM outputs
        WHERE project_id = ?
        ORDER BY created_at DESC
        """,
        (project_id,)
    )

    outputs = [dict(row) for row in cursor.fetchall()]

    conn.close()

    return {
        "success": True,
        "outputs": outputs
    }


def get_output_by_id(output_id: int, project_id: int, user_id: int):
    project = get_project_by_id(project_id, user_id)

    if not project:
        return None

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT *
        FROM outputs
        WHERE id = ? AND project_id = ?
        """,
        (output_id, project_id)
    )

    output = cursor.fetchone()

    conn.close()

    if not output:
        return None

    return dict(output)