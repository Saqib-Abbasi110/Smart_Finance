"""Income and expense transactions (FR-03)."""
from datetime import date

from finance.auth.guard import owned
from finance.errors import ValidationError
from finance.repositories import transactions
from finance.services.category_service import require_category
from finance.validation import TYPES, clean_choice, clean_date, clean_range, clean_text, to_paisa


class TransactionService:
    def __init__(self, db, guard, today=date.today):
        self.db = db
        self.guard = guard
        self.today = today

    def _clean(self, type_, amount, day, description):
        type_ = clean_choice(type_, TYPES, "Type")
        amount = to_paisa(amount)
        day = clean_date(day)
        if day > self.today():
            raise ValidationError("Date cannot be in the future. Use Recurring for expected items.")
        return type_, amount, day.isoformat(), clean_text(description, "Description", max_length=200)

    def create(self, token, type_, amount, day, category_id, description="") -> int:
        user_id = self.guard.user_id(token)
        type_, amount, day, description = self._clean(type_, amount, day, description)
        with self.db.session() as conn:
            require_category(conn, user_id, category_id, type_)
            return transactions.insert(conn, user_id, category_id, type_, amount, day, description)

    def get(self, token, transaction_id) -> dict:
        user_id = self.guard.user_id(token)
        with self.db.session() as conn:
            return dict(owned(transactions.get(conn, user_id, transaction_id), "Transaction"))

    def list_all(self, token, start, end, type_=None, category_id=None, text="") -> list[dict]:
        user_id = self.guard.user_id(token)
        start, end = clean_range(start, end)
        with self.db.session() as conn:
            rows = transactions.search(
                conn, user_id, start.isoformat(), end.isoformat(), type_, category_id, text.strip()
            )
        return [dict(row) for row in rows]

    def update(self, token, transaction_id, type_, amount, day, category_id, description="") -> None:
        user_id = self.guard.user_id(token)
        type_, amount, day, description = self._clean(type_, amount, day, description)
        with self.db.session() as conn:
            owned(transactions.get(conn, user_id, transaction_id), "Transaction")
            require_category(conn, user_id, category_id, type_)
            transactions.update(
                conn, user_id, transaction_id, category_id, type_, amount, day, description
            )

    def delete(self, token, transaction_id) -> None:
        user_id = self.guard.user_id(token)
        with self.db.session() as conn:
            owned(transactions.get(conn, user_id, transaction_id), "Transaction")
            transactions.delete(conn, user_id, transaction_id)
