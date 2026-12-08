"""Pure date rules: budget periods, chart buckets and recurring occurrences."""
import calendar
from datetime import date, timedelta

FREQUENCIES = ("weekly", "monthly", "yearly")
BUDGET_PERIODS = ("monthly", "weekly")


def period_bounds(period: str, day: date) -> tuple[date, date]:
    """First and last day of the week (Monday-Sunday) or month holding `day`."""
    if period == "weekly":
        start = day - timedelta(days=day.weekday())
        return start, start + timedelta(days=6)
    last = calendar.monthrange(day.year, day.month)[1]
    return day.replace(day=1), day.replace(day=last)


def add_months(day: date, months: int) -> date:
    """Move by months. 31 January + 1 month becomes 28 or 29 February."""
    index = day.year * 12 + (day.month - 1) + months
    year, month = divmod(index, 12)
    month += 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def occurrence(start: date, frequency: str, n: int) -> date:
    """The n-th occurrence, always counted from the start date.

    Counting from the start keeps a "31st" rule on the 31st after February.
    """
    if frequency == "weekly":
        return start + timedelta(weeks=n)
    return add_months(start, n * (12 if frequency == "yearly" else 1))


def next_occurrence(start: date, frequency: str, after: date) -> date:
    """First occurrence strictly later than `after`."""
    n = 0
    while occurrence(start, frequency, n) <= after:
        n += 1
    return occurrence(start, frequency, n)


def bucket_start(day: date, group: str) -> date:
    """The day, week or month that `day` is grouped under in a trend."""
    if group == "day":
        return day
    return period_bounds("weekly" if group == "week" else "monthly", day)[0]


def next_bucket(start: date, group: str) -> date:
    if group == "month":
        return add_months(start, 1)
    return start + timedelta(days=7 if group == "week" else 1)
