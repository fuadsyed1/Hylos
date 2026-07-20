from database.connection import get_connection
from projects.project_service import get_project_by_id


ROLES = {"user", "assistant"}
MESSAGE_TYPES = {"natural_language", "hylos_query", "error"}


def _format_message(row):
    return dict(row) if row else None


def save_message(project_id, user_id, role, content, message_type, output_id=None):
    if role not in ROLES or message_type not in MESSAGE_TYPES or not content:
        return {"success": False, "error": "Invalid conversation message"}
    if not get_project_by_id(project_id, user_id):
        return {"success": False, "error": "Project not found or access denied"}

    conn = get_connection()
    cursor = conn.cursor()
    try:
        columns = {row["name"] for row in cursor.execute("PRAGMA table_info(messages)")}
        if output_id is not None and "output_id" in columns:
            cursor.execute(
                """
                INSERT INTO messages (project_id, user_id, role, content, message_type, output_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (project_id, user_id, role, content, message_type, output_id),
            )
        else:
            cursor.execute(
                """
                INSERT INTO messages (project_id, user_id, role, content, message_type)
                VALUES (?, ?, ?, ?, ?)
                """,
                (project_id, user_id, role, content, message_type),
            )
        message_id = cursor.lastrowid
        conn.commit()
        cursor.execute("SELECT * FROM messages WHERE id = ?", (message_id,))
        return {"success": True, "message": _format_message(cursor.fetchone())}
    except Exception:
        conn.rollback()
        return {"success": False, "error": "Unable to persist conversation message"}
    finally:
        conn.close()


def get_messages(project_id, user_id):
    if not get_project_by_id(project_id, user_id):
        return {"success": False, "error": "Project not found or access denied"}

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT * FROM messages
            WHERE project_id = ? AND user_id = ?
            ORDER BY created_at ASC, id ASC
            """,
            (project_id, user_id),
        )
        return {
            "success": True,
            "messages": [_format_message(row) for row in cursor.fetchall()],
        }
    finally:
        conn.close()
