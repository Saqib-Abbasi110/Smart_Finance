"""Recurring transactions (FR-09).

Rules
1. Frequency is weekly, monthly or yearly, counted from the start date.
2. A monthly rule on the 29th-31st uses the last day of shorter months.
3. Nothing is posted silently: the user presses "Post due items".
4. Posting creates every occurrence due up to today, each one only once.
5. Occurrences missed while a rule is paused are skipped, not back-filled.
"""
from datetime import date, timedelta

from finance.auth.guard import owned
from finance.errors import ValidationError
from finance.periods import FREQUENCIES, next_occurrence
from finance.repositories import recurring, transactions
from finance.services.category_service import require_category
from finance.validation import TYPES, clean_choice, clean_date, clean_text, to_paisa


def due_dates(rule, until: date) -> list[date]:
    """Occurrences from next_due up to `until`, respecting the end date."""
    if not rule["active"]:
        return []
    start = date.fromisoformat(rule["start_date"])
    if rule["end_date"]:
        until = min(until, date.fromisoformat(rule["end_date"]))
    found, day = [], date.fromisoformat(rule["next_due"])
    while day <= until:
        found.append(day)
        day = next_occurrence(start, rule["frequency"], day)
    return found


class RecurringService:
    def __init__(self, db, guard, today=date.today):
        self.db = db
        self.guard = guard
        self.today = today

    def create(self, token, type_, amount, category_id, frequency, start,
               end=None, description="") -> int:
        user_id = self.guard.user_id(token)
        type_ = clean_choice(type_, TYPES, "Type")
        frequency = clean_choice(frequency, FREQUENCIES, "Frequency")
        amount = to_paisa(amount)
        description = clean_text(description, "Description", max_length=200)
        start = clean_date(start, "First due date")
        if start < self.today() - timedelta(days=366):
            raise ValidationError("First due date cannot be more than one year ago.")
        if end is not None:
            end = clean_date(end, "End date")
            if end < start:
                raise ValidationError("End date must be on or after the first due date.")
            end = end.isoformat()
        with self.db.session() as conn:
            require_category(conn, user_id, category_id, type_)
            return recurring.insert(conn, user_id, category_id, type_, amount, description,
                                    frequency, start.isoformat(), end)

    def list_all(self, token) -> list[dict]:
        user_id = self.guard.user_id(token)
        with self.db.session() as conn:
            return [dict(row) for row in recurring.list_all(conn, user_id)]

    def update(self, token, rule_id, amount, description="", active=True) -> None:
        user_id = self.guard.user_id(token)
        amount = to_paisa(amount)
        description = clean_text(description, "Description", max_length=200)
        with self.db.session() as conn:
            rule = owned(recurring.get(conn, user_id, rule_id), "Recurring rule")
            next_due = rule["next_due"]
            yesterday = self.today() - timedelta(days=1)
            resumed = active and not rule["active"]
            if resumed and next_due <= yesterday.isoformat():
                start = date.fromisoformat(rule["start_date"])
                next_due = next_occurrence(start, rule["frequency"], yesterday).isoformat()
            recurring.update(conn, user_id, rule_id, amount, description, active, next_due)

    def delete(self, token, rule_id) -> None:
        """Transactions that were already posted stay in the history."""
        user_id = self.guard.user_id(token)
        with self.db.session() as conn:
            owned(recurring.get(conn, user_id, rule_id), "Recurring rule")
            recurring.delete(conn, user_id, rule_id)

    def expected(self, token, days=30) -> list[dict]:
        """Overdue and upcoming occurrences, up to `days` from today."""
        until = self.today() + timedelta(days=days)
        items = [
            {"date": day.isoformat(), "type": rule["type"], "category": rule["category"],
             "description": rule["description"], "amount": rule["amount"],
             "due": day <= self.today()}
            for rule in self.list_all(token) for day in due_dates(rule, until)
        ]
        return sorted(items, key=lambda item: item["date"])

    def post_due(self, token) -> int:
        """Turn due occurrences into transactions. All are saved, or none."""
        user_id = self.guard.user_id(token)
        posted = 0
        with self.db.session() as conn:
            conn.execute("BEGIN IMMEDIATE")  # two open tabs cannot post the same item twice
            for rule in recurring.list_all(conn, user_id):
                days = due_dates(rule, self.today())
                for day in days:
                    iso = day.isoformat()
                    transactions.insert(conn, user_id, rule["category_id"], rule["type"],
                                        rule["amount"], iso, rule["description"], rule["id"], iso)
                if days:
                    start = date.fromisoformat(rule["start_date"])
                    following = next_occurrence(start, rule["frequency"], days[-1])
                    recurring.set_next_due(conn, user_id, rule["id"], following.isoformat())
                posted += len(days)
        return posted
