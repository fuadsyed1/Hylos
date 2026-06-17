from pathlib import Path
from database.connection import get_connection


BASE_DIR = Path(__file__).resolve().parent.parent
STORAGE_DIR = BASE_DIR / "storage" / "users"


def create_project(user_id: int, name: str):
    conn = get_connection()
    cursor = conn.cursor()

    try:
        temp_root = "pending"

        cursor.execute(
            """
            INSERT INTO projects (
                user_id,
                name,
                root_path,
                original_datasets_path,
                outputs_path
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, name, temp_root, temp_root, temp_root)
        )

        project_id = cursor.lastrowid

        project_root = STORAGE_DIR / f"user_{user_id}" / "projects" / f"project_{project_id}"
        original_datasets_path = project_root / "original_datasets"
        outputs_path = project_root / "outputs"

        original_datasets_path.mkdir(parents=True, exist_ok=True)
        outputs_path.mkdir(parents=True, exist_ok=True)

        cursor.execute(
            """
            UPDATE projects
            SET root_path = ?,
                original_datasets_path = ?,
                outputs_path = ?
            WHERE id = ?
            """,
            (
                str(project_root),
                str(original_datasets_path),
                str(outputs_path),
                project_id
            )
        )

        conn.commit()

        return {
            "success": True,
            "project": {
                "id": project_id,
                "user_id": user_id,
                "name": name,
                "root_path": str(project_root),
                "original_datasets_path": str(original_datasets_path),
                "outputs_path": str(outputs_path)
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


def get_projects_by_user(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, user_id, name, root_path, original_datasets_path, outputs_path, created_at
        FROM projects
        WHERE user_id = ?
        ORDER BY created_at DESC
        """,
        (user_id,)
    )

    projects = [dict(row) for row in cursor.fetchall()]
    conn.close()

    return projects


def get_project_by_id(project_id: int, user_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, user_id, name, root_path, original_datasets_path, outputs_path, created_at
        FROM projects
        WHERE id = ? AND user_id = ?
        """,
        (project_id, user_id)
    )

    project = cursor.fetchone()
    conn.close()

    if not project:
        return None

    return dict(project)