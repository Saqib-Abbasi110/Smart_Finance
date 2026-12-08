"""Pure rules: amounts, totals, budget boundaries and recurring dates."""
from datetime import date

import pytest

from finance.errors import ValidationError
from finance.periods import next_occurrence, occurrence, period_bounds
from finance.services.analytics_service import summarize
from finance.services.budget_service import budget_status
from finance.services.report_service import safe_cell
from finance.validation import clean_date, clean_range, format_money, to_paisa


@pytest.mark.parametrize("value,paisa", [
    ("0.01", 1), (1250.5, 125050), ("1,250.50", 125050), (1_000_000_000, 100_000_000_000),
])
def test_valid_amounts(value, paisa):
    assert to_paisa(value) == paisa


@pytest.mark.parametrize("value", [
    0, -1, "0.00", "0.001", "abc", "", None, True, "NaN", "Infinity", 1_000_000_000.01,
])
def test_invalid_amounts(value):
    with pytest.raises(ValidationError):
        to_paisa(value)


def test_format_money():
    assert format_money(-125050) == "-Rs 1,250.50"


@pytest.mark.parametrize("value", ["2026-02-30", "hello", None, date(1999, 12, 31), date(2101, 1, 1)])
def test_invalid_dates(value):
    with pytest.raises(ValidationError):
        clean_date(value)


def test_range_must_be_in_order():
    with pytest.raises(ValidationError):
        clean_range("2026-03-02", "2026-03-01")


@pytest.mark.parametrize("income,expense,net,savings,rate", [
    (1000, 400, 600, 600, 60.0),
    (400, 1000, -600, 0, 0.0),
    (0, 0, 0, 0, 0.0),
    (0, 500, -500, 0, 0.0),
])
def test_summary(income, expense, net, savings, rate):
    result = summarize(income, expense)
    assert (result["net"], result["savings"], result["savings_rate"]) == (net, savings, rate)


@pytest.mark.parametrize("spent,limit,status,percent", [
    (0, 1000, "ok", 0.0),
    (799, 1000, "ok", 79.9),
    (800, 1000, "near", 80.0),
    (999, 1000, "near", 99.9),
    (1000, 1000, "reached", 100.0),
    (1001, 1000, "exceeded", 100.1),
    (0, 0, "ok", 0.0),
    (1, 0, "exceeded", None),
])
def test_budget_boundaries(spent, limit, status, percent):
    result = budget_status(spent, limit)
    assert (result["status"], result["percent"]) == (status, percent)
    assert result["remaining"] == limit - spent


def test_period_bounds():
    assert period_bounds("monthly", date(2028, 2, 10)) == (date(2028, 2, 1), date(2028, 2, 29))
    assert period_bounds("weekly", date(2026, 3, 15)) == (date(2026, 3, 9), date(2026, 3, 15))


def test_monthly_rule_on_31st_uses_month_end_and_returns_to_31st():
    start = date(2026, 1, 31)
    assert [occurrence(start, "monthly", n) for n in range(4)] == [
        date(2026, 1, 31), date(2026, 2, 28), date(2026, 3, 31), date(2026, 4, 30),
    ]


def test_weekly_and_leap_year_rules():
    assert next_occurrence(date(2026, 3, 1), "weekly", date(2026, 3, 8)) == date(2026, 3, 15)
    assert occurrence(date(2028, 2, 29), "yearly", 1) == date(2029, 2, 28)


def test_csv_cells_cannot_become_formulas():
    assert safe_cell("=1+1") == "'=1+1"
    assert safe_cell("Groceries") == "Groceries"
