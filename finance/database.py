"""SQLite schema and connection handling.

Money is stored as whole paisa (INTEGER), never as a float, so totals are exact.

The composite foreign keys (category_id, user_id, type) make the database
itself refuse a transaction that points at another user's category, or an
expense that points at an income category.
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    full_name     TEXT NOT NULL,
    password_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS revoked_tokens (
    jti        TEXT PRIMARY KEY,
    expires_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS categories (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name    TEXT NOT NULL COLLATE NOCASE,
    type    TEXT NOT NULL CHECK (type IN ('income', 'expense')),
    UNIQUE (user_id, type, name),
    UNIQUE (id, user_id, type)
);

CREATE TABLE IF NOT EXISTS recurring (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id INTEGER NOT NULL,
    type        TEXT NOT NULL,
    amount      INTEGER NOT NULL CHECK (amount > 0),
    description TEXT NOT NULL DEFAULT '',
    frequency   TEXT NOT NULL CHECK (frequency IN ('weekly', 'monthly', 'yearly')),
    start_date  TEXT NOT NULL,
    next_due    TEXT NOT NULL,
    end_date    TEXT,
    active      INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    FOREIGN KEY (category_id, user_id, type) REFERENCES categories (id, user_id, type)
);

CREATE TABLE IF NOT EXISTS transactions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id   INTEGER NOT NULL,
    type          TEXT NOT NULL,
    amount        INTEGER NOT NULL CHECK (amount > 0),
    date          TEXT NOT NULL,
    description   TEXT NOT NULL DEFAULT '',
    recurring_id  INTEGER REFERENCES recurring(id) ON DELETE SET NULL,
    recurring_due TEXT,
    UNIQUE (recurring_id, recurring_due),
    FOREIGN KEY (category_id, user_id, type) REFERENCES categories (id, user_id, type)
);
CREATE INDEX IF NOT EXISTS ix_transactions_user_date ON transactions (user_id, date);

CREATE TABLE IF NOT EXISTS budgets (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id    INTEGER,               -- NULL means "all spending"
    category_type  TEXT NOT NULL DEFAULT 'expense' CHECK (category_type = 'expense'),
    period         TEXT NOT NULL CHECK (period IN ('weekly', 'monthly')),
    period_start   TEXT NOT NULL,
    amount         INTEGER NOT NULL CHECK (amount >= 0),
    savings_target INTEGER CHECK (savings_target > 0),
    FOREIGN KEY (category_id, user_id, category_type) REFERENCES categories (id, user_id, type)
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_budget_slot
    ON budgets (user_id, period, period_start, IFNULL(category_id, 0));
"""


class Database:
    def __init__(self, path: str):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.session() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def session(self):
        """One unit of work: commit if all goes well, roll back on any error."""
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
