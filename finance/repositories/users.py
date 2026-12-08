"""SQL for users and revoked tokens."""


def insert(conn, username, full_name, password_hash) -> int:
    return conn.execute(
        "INSERT INTO users (username, full_name, password_hash) VALUES (?, ?, ?)",
        (username, full_name, password_hash),
    ).lastrowid


def get(conn, user_id):
    return conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_by_username(conn, username):
    return conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()


def delete(conn, user_id):
    conn.execute("DELETE FROM users WHERE id = ?", (user_id,))


def revoke_token(conn, jti, expires_at, now):
    conn.execute("DELETE FROM revoked_tokens WHERE expires_at < ?", (now,))
    conn.execute("INSERT OR IGNORE INTO revoked_tokens VALUES (?, ?)", (jti, expires_at))


def is_revoked(conn, jti) -> bool:
    return conn.execute("SELECT 1 FROM revoked_tokens WHERE jti = ?", (jti,)).fetchone() is not None
