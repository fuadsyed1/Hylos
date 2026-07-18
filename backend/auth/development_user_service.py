import hashlib

from database.connection import get_connection


DEFAULT_DEVELOPMENT_USERNAME = "testuser"


def get_default_user():
    """Return the development user, creating it once when it is absent."""
    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT id, username, email FROM users WHERE username = ?",
            (DEFAULT_DEVELOPMENT_USERNAME,),
        )
        user = cursor.fetchone()

        if not user:
            placeholder_hash = hashlib.sha256(
                f"development-user:{DEFAULT_DEVELOPMENT_USERNAME}".encode("utf-8")
            ).hexdigest()
            cursor.execute(
                """
                INSERT OR IGNORE INTO users (username, email, password_hash)
                VALUES (?, NULL, ?)
                """,
                (DEFAULT_DEVELOPMENT_USERNAME, placeholder_hash),
            )
            conn.commit()
            cursor.execute(
                "SELECT id, username, email FROM users WHERE username = ?",
                (DEFAULT_DEVELOPMENT_USERNAME,),
            )
            user = cursor.fetchone()

        return dict(user)
    finally:
        conn.close()
