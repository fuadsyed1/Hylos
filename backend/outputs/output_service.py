import json
from pathlib import Path

from database.connection import get_connection
from projects.project_service import get_project_by_id


def _read_output_payload(payload):
    if isinstance(payload, list) and payload and isinstance(payload[0], dict):
        return payload[0]
    if isinstance(payload, dict):
        return payload
    return None


def save_output(project_id: int, user_id: int, output_name: str, table_data):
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

        cursor.execute(
            "SELECT created_at FROM outputs WHERE id = ?",
            (output_id,),
        )
        created_at = cursor.fetchone()["created_at"]

        return {
            "success": True,
            "output": {
                "id": output_id,
                "project_id": project_id,
                "name": f"{output_name}.json",
                "file_path": str(output_file),
                "content": (_read_output_payload(table_data) or {}).get("hylos_query", ""),
                "result": (_read_output_payload(table_data) or {}).get("result"),
                "created_at": created_at,
                "type": "hylos_query",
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
        ORDER BY created_at DESC, id DESC
        """,
        (project_id,)
    )

    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()

    outputs = []
    for row in rows:
        output_path = Path(row["file_path"] or "")
        if not output_path.is_file():
            return {
                "success": False,
                "error": f"Saved output file is missing: {row['name']}.json",
            }
        try:
            payload = json.loads(output_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return {
                "success": False,
                "error": f"Saved output file is malformed: {row['name']}.json",
            }
        output_payload = _read_output_payload(payload)
        if not output_payload or not isinstance(output_payload.get("hylos_query"), str):
            return {
                "success": False,
                "error": f"Saved output file is malformed: {row['name']}.json",
            }
        outputs.append({
            "id": row["id"],
            "project_id": row["project_id"],
            "name": f"{row['name']}.json",
            "file_path": row["file_path"],
            "content": output_payload["hylos_query"],
            "result": output_payload.get("result"),
            "created_at": row["created_at"],
            "type": "hylos_query",
        })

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
