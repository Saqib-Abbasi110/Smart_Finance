"""Services working together with a real (temporary) SQLite database."""
from datetime import date

import pytest

from finance.config import Settings
from finance.container import App
from finance.errors import ConflictError, ValidationError
from scripts.seed_demo import DEMO_USERS, PASSWORD, seed
from tests.conftest import SECRET, TODAY

MARCH = ("2026-03-01", "2026-03-31")


def spend(app, person, amount, day="2026-03-10", category="Food", text=""):
    return app.transactions.create(
        person.token, "expense", amount, day, person.categories[category], text
    )


def earn(app, person, amount, day="2026-03-01"):
    return app.transactions.create(person.token, "income", amount, day, person.categories["Salary"])


def test_register_login_and_use_a_protected_workflow(app):
    app.auth.register("newuser", "New User", "Test12345")
    token = app.auth.login("NewUser", "Test12345")
    food = next(c["id"] for c in app.categories.list_all(token) if c["name"] == "Food")
    created = app.transactions.create(token, "expense", "99.99", "2026-03-15", food, "Lunch")
    assert app.transactions.get(token, created)["amount"] == 9999


def test_transactions_persist_and_summary_is_correct(app, ali):
    earn(app, ali, 50000)
    spend(app, ali, "0.10")
    spend(app, ali, "0.20")
    reopened = App(Settings(app.db.path, SECRET), today=lambda: TODAY)  # like restarting the app
    result = reopened.analytics.summary(ali.token, *MARCH)
    assert result["income"] == 5_000_000
    assert result["expense"] == 30  # exact, no floating point error
    assert result["net"] == 4_999_970


def test_empty_period_gives_zero_totals(app, ali):
    assert app.analytics.summary(ali.token, *MARCH)["net"] == 0
    assert app.analytics.by_category(ali.token, *MARCH) == []


def test_date_filter_includes_both_ends(app, ali):
    for day in ("2026-02-28", "2026-03-01", "2026-03-10", "2026-03-11"):
        spend(app, ali, 100, day)
    assert app.analytics.summary(ali.token, "2026-03-01", "2026-03-10")["expense"] == 20000
    assert app.analytics.summary(ali.token, "2026-03-11", "2026-03-11")["expense"] == 10000


def test_category_totals_and_trend(app, ali):
    earn(app, ali, 1000)
    spend(app, ali, 300)
    spend(app, ali, 450, category="Bills")
    spend(app, ali, 50, "2026-01-05")
    rows = app.analytics.by_category(ali.token, *MARCH)
    assert [(r["category"], r["total"], r["share"]) for r in rows] == [
        ("Bills", 45000, 60.0), ("Food", 30000, 40.0),
    ]
    trend = app.analytics.trend(ali.token, "2026-01-01", "2026-03-31", "month")
    assert [(r["period"], r["net"]) for r in trend] == [
        ("2026-01-01", -5000), ("2026-02-01", 0), ("2026-03-01", 25000),
    ]


def test_edit_delete_and_search(app, ali):
    item = spend(app, ali, 100, text="Tea at cafe")
    app.transactions.update(
        ali.token, item, "expense", 250, "2026-03-11", ali.categories["Bills"], "Phone bill"
    )
    assert [r["id"] for r in app.transactions.list_all(ali.token, *MARCH, text="PHONE")] == [item]
    assert app.transactions.list_all(ali.token, *MARCH, category_id=ali.categories["Food"]) == []
    app.transactions.delete(ali.token, item)
    assert app.transactions.list_all(ali.token, *MARCH) == []


def test_transaction_rules(app, ali):
    with pytest.raises(ValidationError):
        spend(app, ali, 100, "2026-03-16")  # tomorrow
    with pytest.raises(ValidationError):
        spend(app, ali, 100, category="Salary")  # expense in an income category


def test_category_rules(app, ali):
    with pytest.raises(ConflictError):
        app.categories.create(ali.token, "food", "expense")
    with pytest.raises(ValidationError):
        app.categories.create(ali.token, "<b>", "expense")
    spend(app, ali, 100)
    with pytest.raises(ConflictError):
        app.categories.delete(ali.token, ali.categories["Food"])
    app.categories.delete(ali.token, ali.categories["Health"])
    assert "Health" not in [c["name"] for c in app.categories.list_all(ali.token)]


def test_budget_warnings_and_report_follow_saved_transactions(app, ali):
    food = ali.categories["Food"]
    app.budgets.create(ali.token, "monthly", "2026-03-20", 1000, food)
    app.budgets.create(ali.token, "monthly", "2026-03-20", 5000, None, 2000)
    earn(app, ali, 6000)

    def food_status():
        rows = app.budgets.overview(ali.token, "monthly", "2026-03-02")
        return next(b["status"] for b in rows if b["category"] == "Food")

    seen = [food_status()]
    for amount in (800, 200, 1):
        spend(app, ali, amount)
        seen.append(food_status())
    assert seen == ["ok", "near", "reached", "exceeded"]

    overall = app.budgets.overview(ali.token, "monthly", "2026-03-02")[0]
    assert (overall["spent"], overall["saved"]) == (100100, 499900)
    report = app.reports.text_report(ali.token, *MARCH)
    assert "Food: Rs 1,001.00 of Rs 1,000.00, 100.1% used, EXCEEDED" in report


def test_budget_duplicates_edits_and_copy(app, ali):
    budget = app.budgets.create(ali.token, "weekly", "2026-03-10", 500)
    with pytest.raises(ConflictError):
        app.budgets.create(ali.token, "weekly", "2026-03-15", 900)  # same Monday-Sunday week
    with pytest.raises(ValidationError):
        app.budgets.create(ali.token, "weekly", "2026-03-10", 500, ali.categories["Food"], 100)
    app.budgets.update(ali.token, budget, 700)
    assert app.budgets.copy_previous(ali.token, "weekly", "2026-03-16") == 1
    assert app.budgets.copy_previous(ali.token, "weekly", "2026-03-16") == 0
    assert app.budgets.overview(ali.token, "weekly", "2026-03-16")[0]["amount"] == 70000


def test_recurring_posts_each_due_item_once(app, ali):
    app.recurring.create(
        ali.token, "expense", 1000, ali.categories["Rent"], "monthly", "2026-01-31"
    )
    assert [i["date"] for i in app.recurring.expected(ali.token)] == [
        "2026-01-31", "2026-02-28", "2026-03-31",
    ]
    assert app.recurring.post_due(ali.token) == 2
    assert app.recurring.post_due(ali.token) == 0
    assert app.recurring.list_all(ali.token)[0]["next_due"] == "2026-03-31"


def test_paused_rule_skips_missed_items_and_end_date_is_respected(app, ali):
    rent = ali.categories["Rent"]
    rule = app.recurring.create(ali.token, "expense", 10, rent, "weekly", "2026-03-02")
    app.recurring.update(ali.token, rule, 10, active=False)
    assert app.recurring.post_due(ali.token) == 0
    app.recurring.update(ali.token, rule, 10, active=True)
    assert app.recurring.list_all(ali.token)[0]["next_due"] == "2026-03-16"
    app.recurring.create(ali.token, "expense", 10, rent, "weekly", "2026-03-01", "2026-03-08")
    assert app.recurring.post_due(ali.token) == 2


def test_deleting_a_rule_keeps_posted_transactions(app, ali):
    rule = app.recurring.create(
        ali.token, "income", 500, ali.categories["Salary"], "monthly", "2026-03-01"
    )
    app.recurring.post_due(ali.token)
    app.recurring.delete(ali.token, rule)
    assert len(app.transactions.list_all(ali.token, *MARCH)) == 1


@pytest.mark.parametrize("today", [date(2026, 3, 1), date(2026, 12, 31)])
def test_demo_data_works_on_any_day_and_reset_keeps_real_users(tmp_path, today):
    app = App(Settings(str(tmp_path / "demo.db"), SECRET), today=lambda: today)
    app.auth.register("realuser", "Real User", "Test12345")
    assert seed(app, today=today) == list(DEMO_USERS)
    assert seed(app, today=today) == []
    assert seed(app, reset=True, today=today) == list(DEMO_USERS)
    assert app.auth.login("realuser", "Test12345")
    seen = set()
    for username in DEMO_USERS:
        token = app.auth.login(username, PASSWORD)
        months = {r["date"][:7] for r in app.transactions.list_all(token, "2025-01-01", today)}
        assert len(months) == 4
        seen |= {b["status"] for b in app.budgets.overview(token, "monthly", today)}
    assert seen == {"ok", "near", "reached", "exceeded"}
