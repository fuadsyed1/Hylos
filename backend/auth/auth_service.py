import hashlib
from database.connection import get_connection


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def create_user(username: str, email: str, password: str):
    conn = get_connection()
    cursor = conn.cursor()

    password_hash = hash_password(password)

    try:
        cursor.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (username, email, password_hash)
        )
        conn.commit()
        user_id = cursor.lastrowid

        return {
            "success": True,
            "user_id": user_id,
            "username": username,
            "email": email
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

    finally:
        conn.close()


def login_user(username: str, password: str):
    conn = get_connection()
    cursor = conn.cursor()

    password_hash = hash_password(password)

    cursor.execute(
        """
        SELECT id, username, email
        FROM users
        WHERE username = ? AND password_hash = ?
        """,
        (username, password_hash)
    )

    user = cursor.fetchone()
    conn.close()

    if not user:
        return {
            "success": False,
            "error": "Invalid username or password"
        }

    return {
        "success": True,
        "user": dict(user)
    }


def get_user_by_id(user_id: int):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, username, email
        FROM users
        WHERE id = ?
        """,
        (user_id,)
    )

    user = cursor.fetchone()
    conn.close()

    if not user:
        return None

    return dict(user)