"""SQL for budgets. Every query filters by user_id."""

_SELECT = """
    SELECT b.*, IFNULL(c.name, 'All spending') AS category
    FROM budgets b LEFT JOIN categories c ON c.id = b.category_id
"""


def insert(conn, user_id, category_id, period, period_start, amount, savings_target) -> int:
    return conn.execute(
        """INSERT INTO budgets (user_id, category_id, period, period_start, amount, savings_target)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (user_id, category_id, period, period_start, amount, savings_target),
    ).lastrowid


def get(conn, user_id, budget_id):
    return conn.execute(_SELECT + "WHERE b.id = ? AND b.user_id = ?", (budget_id, user_id)).fetchone()


def for_period(conn, user_id, period, period_start):
    return conn.execute(
        _SELECT + """WHERE b.user_id = ? AND b.period = ? AND b.period_start = ?
                     ORDER BY b.category_id IS NOT NULL, c.name""",
        (user_id, period, period_start),
    ).fetchall()


def starting_by(conn, user_id, end):
    """Budgets whose period starts on or before `end`."""
    return conn.execute(
        _SELECT + """WHERE b.user_id = ? AND b.period_start <= ?
                     ORDER BY b.period_start, b.period, b.category_id IS NOT NULL, c.name""",
        (user_id, end),
    ).fetchall()


def update(conn, user_id, budget_id, amount, savings_target):
    conn.execute(
        "UPDATE budgets SET amount = ?, savings_target = ? WHERE id = ? AND user_id = ?",
        (amount, savings_target, budget_id, user_id),
    )


def delete(conn, user_id, budget_id):
    conn.execute("DELETE FROM budgets WHERE id = ? AND user_id = ?", (budget_id, user_id))
