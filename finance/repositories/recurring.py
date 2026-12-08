"""SQL for recurring rules. Every query filters by user_id."""

_SELECT = """
    SELECT r.*, c.name AS category
    FROM recurring r JOIN categories c ON c.id = r.category_id
"""


def insert(conn, user_id, category_id, type_, amount, description, frequency, start, end) -> int:
    return conn.execute(
        """INSERT INTO recurring (user_id, category_id, type, amount, description,
                                  frequency, start_date, next_due, end_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, category_id, type_, amount, description, frequency, start, start, end),
    ).lastrowid


def get(conn, user_id, rule_id):
    return conn.execute(_SELECT + "WHERE r.id = ? AND r.user_id = ?", (rule_id, user_id)).fetchone()


def list_all(conn, user_id):
    return conn.execute(_SELECT + "WHERE r.user_id = ? ORDER BY r.next_due, r.id", (user_id,)).fetchall()


def update(conn, user_id, rule_id, amount, description, active, next_due):
    conn.execute(
        """UPDATE recurring SET amount = ?, description = ?, active = ?, next_due = ?
           WHERE id = ? AND user_id = ?""",
        (amount, description, int(active), next_due, rule_id, user_id),
    )


def set_next_due(conn, user_id, rule_id, next_due):
    conn.execute(
        "UPDATE recurring SET next_due = ? WHERE id = ? AND user_id = ?", (next_due, rule_id, user_id)
    )


def delete(conn, user_id, rule_id):
    conn.execute("DELETE FROM recurring WHERE id = ? AND user_id = ?", (rule_id, user_id))
