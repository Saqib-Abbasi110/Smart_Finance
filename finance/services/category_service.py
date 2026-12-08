"""Category management (FR-04)."""
import sqlite3

from finance.auth.guard import owned
from finance.errors import ConflictError, ValidationError
from finance.repositories import categories
from finance.validation import TYPES, clean_category_name, clean_choice


def require_category(conn, user_id, category_id, type_):
    """The category must exist, belong to this user and match the type."""
    category = owned(categories.get(conn, user_id, category_id), "Category")
    if category["type"] != type_:
        raise ValidationError(f"'{category['name']}' is not an {type_} category.")
    return category


class CategoryService:
    def __init__(self, db, guard):
        self.db = db
        self.guard = guard

    def list_all(self, token, type_=None) -> list[dict]:
        user_id = self.guard.user_id(token)
        with self.db.session() as conn:
            return [dict(row) for row in categories.list_all(conn, user_id, type_)]

    def create(self, token, name, type_) -> int:
        user_id = self.guard.user_id(token)
        name, type_ = clean_category_name(name), clean_choice(type_, TYPES, "Type")
        try:
            with self.db.session() as conn:
                return categories.insert(conn, user_id, name, type_)
        except sqlite3.IntegrityError:
            raise ConflictError(f"You already have an {type_} category called '{name}'.") from None

    def rename(self, token, category_id, name) -> None:
        user_id = self.guard.user_id(token)
        name = clean_category_name(name)
        try:
            with self.db.session() as conn:
                owned(categories.get(conn, user_id, category_id), "Category")
                categories.rename(conn, user_id, category_id, name)
        except sqlite3.IntegrityError:
            raise ConflictError(f"You already have a category called '{name}'.") from None

    def delete(self, token, category_id) -> None:
        user_id = self.guard.user_id(token)
        try:
            with self.db.session() as conn:
                owned(categories.get(conn, user_id, category_id), "Category")
                categories.delete(conn, user_id, category_id)
        except sqlite3.IntegrityError:
            raise ConflictError(
                "This category is used by a transaction, budget or recurring rule, "
                "so it cannot be deleted."
            ) from None
