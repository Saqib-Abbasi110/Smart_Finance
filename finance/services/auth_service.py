"""Registration, login and logout (FR-01, FR-02)."""
import sqlite3
import time

from finance.auth.passwords import hash_password, verify_password
from finance.auth.tokens import decode_token, issue_token
from finance.config import DEFAULT_CATEGORIES
from finance.errors import AuthError, ConflictError
from finance.repositories import categories, users
from finance.validation import check_password, clean_text, clean_username

# Checked when the username is unknown, so both failures take the same time.
_DUMMY_HASH = hash_password("no-such-user")


class AuthService:
    def __init__(self, db, guard, settings):
        self.db = db
        self.guard = guard
        self.settings = settings

    def register(self, username, full_name, password) -> int:
        """Create the user and their starter categories together, or not at all."""
        username = clean_username(username)
        full_name = clean_text(full_name, "Full name", max_length=60, required=True)
        password_hash = hash_password(check_password(password))
        try:
            with self.db.session() as conn:
                user_id = users.insert(conn, username, full_name, password_hash)
                for type_, names in DEFAULT_CATEGORIES.items():
                    for name in names:
                        categories.insert(conn, user_id, name, type_)
                return user_id
        except sqlite3.IntegrityError:
            raise ConflictError("This username is already taken.") from None

    def login(self, username, password) -> str:
        """Return a signed JWT. The error never says which part was wrong."""
        with self.db.session() as conn:
            user = users.get_by_username(conn, str(username or "").strip().lower())
        valid = verify_password(str(password or ""), user["password_hash"] if user else _DUMMY_HASH)
        if user is None or not valid:
            raise AuthError("Wrong username or password.")
        return issue_token(user["id"], self.settings.jwt_secret, self.settings.token_minutes)

    def logout(self, token) -> None:
        claims = decode_token(token, self.settings.jwt_secret)
        with self.db.session() as conn:
            users.revoke_token(conn, claims["jti"], claims["exp"], int(time.time()))

    def current_user(self, token) -> dict:
        user_id = self.guard.user_id(token)
        with self.db.session() as conn:
            user = users.get(conn, user_id)
        return {"id": user["id"], "username": user["username"], "full_name": user["full_name"]}
