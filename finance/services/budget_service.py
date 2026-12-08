"""Budgets, utilization and overspending warnings (FR-05, FR-07)."""
import sqlite3
from datetime import date, timedelta

from finance.auth.guard import owned
from finance.config import BUDGET_WARNING_PERCENT
from finance.errors import ConflictError, ValidationError
from finance.periods import BUDGET_PERIODS, period_bounds
from finance.repositories import budgets, transactions
from finance.services.category_service import require_category
from finance.validation import clean_choice, clean_date, clean_range, format_money, to_paisa


def budget_status(spent: int, limit: int) -> dict:
    """Compare spending with a limit (both in paisa).

    ok        below the warning level
    near      warning level reached, still under the limit
    reached   exactly at the limit
    exceeded  over the limit

    A zero limit means "spend nothing": any spending is exceeded, and percent is
    None because dividing by zero has no meaning.
    """
    if limit == 0:
        percent = None if spent else 0.0
    else:
        percent = round(spent * 100 / limit, 1)
    if spent > limit:
        status = "exceeded"
    elif limit and spent == limit:
        status = "reached"
    elif limit and spent * 100 >= limit * BUDGET_WARNING_PERCENT:
        status = "near"
    else:
        status = "ok"
    return {"spent": spent, "remaining": limit - spent, "percent": percent, "status": status}


def warning_text(budget: dict) -> str:
    """One plain sentence for a budget, or an empty string when all is well."""
    name = budget["category"]
    if budget["status"] == "exceeded":
        return f"{name}: over budget by {format_money(-budget['remaining'])}."
    if budget["status"] == "reached":
        return f"{name}: budget fully used."
    if budget["status"] == "near":
        return f"{name}: {budget['percent']}% used, {format_money(budget['remaining'])} left."
    return ""


class BudgetService:
    def __init__(self, db, guard):
        self.db = db
        self.guard = guard

    @staticmethod
    def _clean_target(savings_target, category_id):
        if savings_target in (None, "", 0):
            return None
        if category_id is not None:
            raise ValidationError("A savings target belongs to the 'All spending' budget only.")
        return to_paisa(savings_target, field="Savings target")

    def create(self, token, period, day, amount, category_id=None, savings_target=None) -> int:
        """`day` can be any day inside the wanted week or month."""
        user_id = self.guard.user_id(token)
        period = clean_choice(period, BUDGET_PERIODS, "Period")
        start, _ = period_bounds(period, clean_date(day))
        amount = to_paisa(amount, allow_zero=True, field="Budget")
        target = self._clean_target(savings_target, category_id)
        try:
            with self.db.session() as conn:
                if category_id is not None:
                    require_category(conn, user_id, category_id, "expense")
                return budgets.insert(
                    conn, user_id, category_id, period, start.isoformat(), amount, target
                )
        except sqlite3.IntegrityError:
            raise ConflictError("A budget for this period and category already exists.") from None

    def update(self, token, budget_id, amount, savings_target=None) -> None:
        user_id = self.guard.user_id(token)
        amount = to_paisa(amount, allow_zero=True, field="Budget")
        with self.db.session() as conn:
            budget = owned(budgets.get(conn, user_id, budget_id), "Budget")
            target = self._clean_target(savings_target, budget["category_id"])
            budgets.update(conn, user_id, budget_id, amount, target)

    def delete(self, token, budget_id) -> None:
        user_id = self.guard.user_id(token)
        with self.db.session() as conn:
            owned(budgets.get(conn, user_id, budget_id), "Budget")
            budgets.delete(conn, user_id, budget_id)

    def overview(self, token, period, day) -> list[dict]:
        """Budgets of one week or month, with utilization from stored transactions."""
        user_id = self.guard.user_id(token)
        period = clean_choice(period, BUDGET_PERIODS, "Period")
        start, _ = period_bounds(period, clean_date(day))
        with self.db.session() as conn:
            rows = budgets.for_period(conn, user_id, period, start.isoformat())
            return [self._with_usage(conn, user_id, row) for row in rows]

    def overlapping(self, token, start, end) -> list[dict]:
        """Budgets whose week or month overlaps a date range (used by reports)."""
        user_id = self.guard.user_id(token)
        start, end = clean_range(start, end)
        with self.db.session() as conn:
            found = [
                self._with_usage(conn, user_id, row)
                for row in budgets.starting_by(conn, user_id, end.isoformat())
            ]
        return [budget for budget in found if budget["period_end"] >= start.isoformat()]

    def copy_previous(self, token, period, day) -> int:
        """Copy last period's budgets into this one, skipping any already set."""
        user_id = self.guard.user_id(token)
        period = clean_choice(period, BUDGET_PERIODS, "Period")
        start, _ = period_bounds(period, clean_date(day))
        previous, _ = period_bounds(period, start - timedelta(days=1))
        with self.db.session() as conn:
            existing = {
                row["category_id"]
                for row in budgets.for_period(conn, user_id, period, start.isoformat())
            }
            to_copy = [
                row for row in budgets.for_period(conn, user_id, period, previous.isoformat())
                if row["category_id"] not in existing
            ]
            for row in to_copy:
                budgets.insert(conn, user_id, row["category_id"], period, start.isoformat(),
                               row["amount"], row["savings_target"])
        return len(to_copy)

    @staticmethod
    def _with_usage(conn, user_id, row) -> dict:
        start, end = period_bounds(row["period"], date.fromisoformat(row["period_start"]))
        bounds = (start.isoformat(), end.isoformat())
        totals = transactions.totals_by_type(conn, user_id, *bounds)
        if row["category_id"] is None:
            spent = totals.get("expense", 0)
        else:
            spent = next(
                (c["total"] for c in transactions.expenses_by_category(conn, user_id, *bounds)
                 if c["category_id"] == row["category_id"]), 0,
            )
        saved = max(totals.get("income", 0) - totals.get("expense", 0), 0)
        return {**dict(row), "period_end": bounds[1], "saved": saved,
                **budget_status(spent, row["amount"])}
