"""Persistence helpers and a typed conversational conversion adapter.

Conversation state is retained for storage compatibility, but incomplete or
ambiguous language is intentionally not turned into a clarification flow: the
public Hylos generation contract returns ``null`` for it.
"""
import json

from database.connection import get_connection
from syntax.hylos_language import (
    HylosLanguageError,
    assert_round_trip,
    catalog_from_schema,
    natural_language_to_query,
)


def get_request_state(project_id, user_id):
    conn = get_connection()
    try:
        try:
            row = conn.execute(
                "SELECT state_json FROM conversation_states WHERE project_id=? AND user_id=?",
                (project_id, user_id),
            ).fetchone()
        except Exception as error:
            if "no such table" in str(error):
                return None
            raise
        return json.loads(row["state_json"]) if row else None
    finally:
        conn.close()


def save_request_state(project_id, user_id, state):
    conn = get_connection()
    try:
        try:
            conn.execute(
                """INSERT INTO conversation_states (project_id,user_id,state_json)
                VALUES (?,?,?) ON CONFLICT(project_id,user_id) DO UPDATE SET
                state_json=excluded.state_json, updated_at=CURRENT_TIMESTAMP""",
                (project_id, user_id, json.dumps(state)),
            )
            conn.commit()
        except Exception as error:
            if "no such table" not in str(error):
                raise
    finally:
        conn.close()


def clear_request_state(project_id, user_id):
    conn = get_connection()
    try:
        try:
            conn.execute(
                "DELETE FROM conversation_states WHERE project_id=? AND user_id=?",
                (project_id, user_id),
            )
            conn.commit()
        except Exception as error:
            if "no such table" not in str(error):
                raise
    finally:
        conn.close()


def process_request(text, schema, pending_state=None, config=None, provider=None):
    """Convert one request through the official typed language pipeline.

    ``pending_state``, ``config``, and ``provider`` are accepted solely for
    compatibility with existing callers. No conversational inference or
    unvalidated LLM text is permitted here.
    """
    del pending_state, config, provider
    try:
        catalog = catalog_from_schema(schema)
        query = natural_language_to_query(text, catalog)
        hylos = assert_round_trip(query, catalog)
    except HylosLanguageError as error:
        return {"request_status": "unsupported", "response": str(error)}
    return {
        "request_status": "complete",
        "query": query,
        "hylos_query": hylos,
    }
