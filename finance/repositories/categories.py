"""SQL for categories. Every query filters by user_id."""


def insert(conn, user_id, name, type_) -> int:
    return conn.execute(
        "INSERT INTO categories (user_id, name, type) VALUES (?, ?, ?)", (user_id, name, type_)
    ).lastrowid


def get(conn, user_id, category_id):
    return conn.execute(
        "SELECT * FROM categories WHERE id = ? AND user_id = ?", (category_id, user_id)
    ).fetchone()


def list_all(conn, user_id, type_=None):
    return conn.execute(
        "SELECT * FROM categories WHERE user_id = ? AND (? IS NULL OR type = ?) ORDER BY type, name",
        (user_id, type_, type_),
    ).fetchall()


def rename(conn, user_id, category_id, name):
    conn.execute(
        "UPDATE categories SET name = ? WHERE id = ? AND user_id = ?", (name, category_id, user_id)
    )


def delete(conn, user_id, category_id):
    conn.execute("DELETE FROM categories WHERE id = ? AND user_id = ?", (category_id, user_id))
