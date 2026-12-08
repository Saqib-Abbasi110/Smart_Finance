"""Totals, category spending and trends (FR-06, FR-08).

Nothing is cached or stored: every figure is calculated from saved transactions.
"""
from datetime import date

from finance.periods import bucket_start, next_bucket
from finance.repositories import transactions
from finance.validation import clean_choice, clean_range

GROUPS = ("day", "week", "month")


def summarize(income: int, expense: int) -> dict:
    """Net balance can be negative. Savings is the part left over, so never below zero."""
    net = income - expense
    savings = max(net, 0)
    rate = round(savings * 100 / income, 1) if income else 0.0
    return {"income": income, "expense": expense, "net": net,
            "savings": savings, "savings_rate": rate}


class AnalyticsService:
    def __init__(self, db, guard):
        self.db = db
        self.guard = guard

    def summary(self, token, start, end) -> dict:
        """For a single day, pass the same date twice."""
        user_id = self.guard.user_id(token)
        start, end = clean_range(start, end)
        with self.db.session() as conn:
            totals = transactions.totals_by_type(conn, user_id, start.isoformat(), end.isoformat())
        return summarize(totals.get("income", 0), totals.get("expense", 0))

    def by_category(self, token, start, end) -> list[dict]:
        """Expense categories, largest first, each with its share of all spending."""
        user_id = self.guard.user_id(token)
        start, end = clean_range(start, end)
        with self.db.session() as conn:
            rows = transactions.expenses_by_category(
                conn, user_id, start.isoformat(), end.isoformat()
            )
        total = sum(row["total"] for row in rows)
        return [{**dict(row), "share": round(row["total"] * 100 / total, 1)} for row in rows]

    def trend(self, token, start, end, group="month") -> list[dict]:
        """Income, expense and net per day, week or month. Empty periods show as zero."""
        user_id = self.guard.user_id(token)
        start, end = clean_range(start, end)
        group = clean_choice(group, GROUPS, "Group")
        totals = {}
        bucket = bucket_start(start, group)
        while bucket <= end:
            totals[bucket] = {"income": 0, "expense": 0}
            bucket = next_bucket(bucket, group)
        with self.db.session() as conn:
            rows = transactions.daily_totals(conn, user_id, start.isoformat(), end.isoformat())
        for row in rows:
            day = date.fromisoformat(row["date"])
            totals[bucket_start(day, group)][row["type"]] += row["total"]
        return [
            {"period": bucket.isoformat(), **values, "net": values["income"] - values["expense"]}
            for bucket, values in totals.items()
        ]
