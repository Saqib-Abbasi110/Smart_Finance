"""SQL for transactions and their totals. Every query filters by user_id."""

_SELECT = """
    SELECT t.*, c.name AS category
    FROM transactions t JOIN categories c ON c.id = t.category_id
"""


def insert(conn, user_id, category_id, type_, amount, day, description,
           recurring_id=None, recurring_due=None) -> int:
    return conn.execute(
        """INSERT INTO transactions
           (user_id, category_id, type, amount, date, description, recurring_id, recurring_due)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (user_id, category_id, type_, amount, day, description, recurring_id, recurring_due),
    ).lastrowid


def get(conn, user_id, transaction_id):
    return conn.execute(
        _SELECT + "WHERE t.id = ? AND t.user_id = ?", (transaction_id, user_id)
    ).fetchone()


def search(conn, user_id, start=None, end=None, type_=None, category_id=None, text=""):
    sql, params = _SELECT + "WHERE t.user_id = ?", [user_id]
    for condition, value in (
        ("t.date >= ?", start),
        ("t.date <= ?", end),
        ("t.type = ?", type_),
        ("t.category_id = ?", category_id),
        ("instr(lower(t.description), lower(?)) > 0", text),
    ):
        if value:
            sql += f" AND {condition}"
            params.append(value)
    return conn.execute(sql + " ORDER BY t.date DESC, t.id DESC", params).fetchall()


def update(conn, user_id, transaction_id, category_id, type_, amount, day, description):
    conn.execute(
        """UPDATE transactions
           SET category_id = ?, type = ?, amount = ?, date = ?, description = ?
           WHERE id = ? AND user_id = ?""",
        (category_id, type_, amount, day, description, transaction_id, user_id),
    )


def delete(conn, user_id, transaction_id):
    conn.execute("DELETE FROM transactions WHERE id = ? AND user_id = ?", (transaction_id, user_id))


def totals_by_type(conn, user_id, start, end) -> dict:
    rows = conn.execute(
        """SELECT type, SUM(amount) AS total FROM transactions
           WHERE user_id = ? AND date BETWEEN ? AND ? GROUP BY type""",
        (user_id, start, end),
    )
    return {row["type"]: row["total"] for row in rows}


def expenses_by_category(conn, user_id, start, end):
    return conn.execute(
        """SELECT c.id AS category_id, c.name AS category, SUM(t.amount) AS total
           FROM transactions t JOIN categories c ON c.id = t.category_id
           WHERE t.user_id = ? AND t.type = 'expense' AND t.date BETWEEN ? AND ?
           GROUP BY c.id ORDER BY total DESC, c.name""",
        (user_id, start, end),
    ).fetchall()


def daily_totals(conn, user_id, start, end):
    return conn.execute(
        """SELECT date, type, SUM(amount) AS total FROM transactions
           WHERE user_id = ? AND date BETWEEN ? AND ? GROUP BY date, type""",
        (user_id, start, end),
    ).fetchall()
