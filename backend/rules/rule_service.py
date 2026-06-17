import json

from database.connection import get_connection
from rules.rule_definitions import HYLOS_RULES


def seed_rules():
    conn = get_connection()
    cursor = conn.cursor()

    for rule in HYLOS_RULES:
        cursor.execute(
            """
            INSERT OR REPLACE INTO rules (
                rule_key,
                rule_name,
                template_json
            )
            VALUES (?, ?, ?)
            """,
            (
                rule["rule_key"],
                rule["rule_name"],
                json.dumps(rule["template"])
            )
        )

    conn.commit()
    conn.close()

    return {
        "success": True,
        "message": "Hylos rules seeded successfully"
    }


def get_all_rules():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, rule_key, rule_name, template_json, created_at
        FROM rules
        ORDER BY id ASC
        """
    )

    rows = cursor.fetchall()
    conn.close()

    return [_format_rule(row) for row in rows]


def get_rule_by_key(rule_key: str):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id, rule_key, rule_name, template_json, created_at
        FROM rules
        WHERE rule_key = ?
        """,
        (rule_key,)
    )

    row = cursor.fetchone()
    conn.close()

    if not row:
        return None

    return _format_rule(row)


def _format_rule(row):
    rule = dict(row)
    rule["template_json"] = json.loads(rule["template_json"])
    return rule