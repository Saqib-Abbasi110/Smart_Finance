"""NFR-08: Sara must never reach Ali's data, even when she knows the record ids."""
import sqlite3

import pytest

from finance.errors import NotFoundError
from finance.repositories import transactions

MARCH = ("2026-03-01", "2026-03-31")


@pytest.fixture
def records(app, ali):
    food = ali.categories["Food"]
    return {
        "food": food,
        "transaction": app.transactions.create(
            ali.token, "expense", 777, "2026-03-10", food, "ALI-PRIVATE"
        ),
        "budget": app.budgets.create(ali.token, "monthly", "2026-03-10", 1000, food),
        "rule": app.recurring.create(ali.token, "expense", 50, food, "monthly", "2026-03-10"),
    }


ATTACKS = {
    "read transaction": lambda app, s, r: app.transactions.get(s.token, r["transaction"]),
    "edit transaction": lambda app, s, r: app.transactions.update(
        s.token, r["transaction"], "expense", 1, "2026-03-10", s.categories["Food"]),
    "delete transaction": lambda app, s, r: app.transactions.delete(s.token, r["transaction"]),
    "edit budget": lambda app, s, r: app.budgets.update(s.token, r["budget"], 1),
    "delete budget": lambda app, s, r: app.budgets.delete(s.token, r["budget"]),
    "edit rule": lambda app, s, r: app.recurring.update(s.token, r["rule"], 1),
    "delete rule": lambda app, s, r: app.recurring.delete(s.token, r["rule"]),
    "rename category": lambda app, s, r: app.categories.rename(s.token, r["food"], "Hacked"),
    "delete category": lambda app, s, r: app.categories.delete(s.token, r["food"]),
    "use category in transaction": lambda app, s, r: app.transactions.create(
        s.token, "expense", 1, "2026-03-10", r["food"]),
    "use category in budget": lambda app, s, r: app.budgets.create(
        s.token, "monthly", "2026-03-10", 1, r["food"]),
    "use category in rule": lambda app, s, r: app.recurring.create(
        s.token, "expense", 1, r["food"], "monthly", "2026-03-10"),
}


@pytest.mark.parametrize("attack", ATTACKS.values(), ids=ATTACKS.keys())
def test_other_users_records_are_out_of_reach(app, ali, sara, records, attack):
    with pytest.raises(NotFoundError) as error:
        attack(app, sara, records)
    assert "ALI-PRIVATE" not in str(error.value)
    assert app.transactions.get(ali.token, records["transaction"])["amount"] == 77700


def test_lists_totals_and_exports_hold_only_own_data(app, sara, records):
    assert app.transactions.list_all(sara.token, *MARCH) == []
    assert app.transactions.list_all(sara.token, *MARCH, category_id=records["food"]) == []
    assert app.budgets.overview(sara.token, "monthly", "2026-03-10") == []
    assert app.recurring.expected(sara.token) == []
    assert app.recurring.post_due(sara.token) == 0
    assert app.analytics.summary(sara.token, *MARCH)["expense"] == 0
    export = app.reports.csv_export(sara.token, *MARCH) + app.reports.text_report(sara.token, *MARCH)
    assert "ALI-PRIVATE" not in export and "777" not in export


def test_owner_export_contains_the_record(app, ali, records):
    assert "2026-03-10,expense,Food,ALI-PRIVATE,777.00" in app.reports.csv_export(ali.token, *MARCH)


def test_database_itself_blocks_cross_user_category(app, ali, sara):
    """Second line of defence, in case a future service forgets the check."""
    with pytest.raises(sqlite3.IntegrityError), app.db.session() as conn:
        transactions.insert(
            conn, sara.id, ali.categories["Food"], "expense", 100, "2026-03-10", ""
        )


def test_failed_unit_of_work_leaves_nothing_behind(app, ali):
    with pytest.raises(sqlite3.IntegrityError), app.db.session() as conn:
        food = ali.categories["Food"]
        transactions.insert(conn, ali.id, food, "expense", 100, "2026-03-10", "first")
        transactions.insert(conn, ali.id, food, "expense", -5, "2026-03-10", "invalid")
    assert app.transactions.list_all(ali.token, *MARCH) == []
