"""Create two FICTIONAL demo users with about four months of data.

    python -m scripts.seed_demo           create them if they do not exist
    python -m scripts.seed_demo --reset   delete and recreate ONLY the demo users

Dates are relative to today, so the dashboard always has current data.
"""
import random
import sys
from datetime import date

from finance.container import App
from finance.periods import add_months, period_bounds
from finance.repositories import users

PASSWORD = "Demo12345"

# Past months: (category, description, lowest, highest, day of month)
# This month: (category, description, amount, day) - chosen to show every budget status.
DEMO_USERS = {
    "ali_demo": {
        "name": "Ali Raza (fictional)",
        "income": [("Salary", "Monthly salary", 85000, 1), ("Freelance", "Logo design", 12000, 12)],
        "past": [
            ("Rent", "House rent", 25000, 25000, 2), ("Food", "Monthly groceries", 11000, 15000, 4),
            ("Food", "Dinner with friends", 1500, 3500, 16), ("Transport", "Petrol", 5000, 7500, 6),
            ("Bills", "Electricity and gas", 6000, 10500, 10), ("Bills", "Internet", 2500, 2500, 11),
            ("Shopping", "Clothes", 2000, 8000, 19), ("Health", "Medicines", 800, 3000, 22),
            ("Entertainment", "Cricket match tickets", 1000, 3000, 25),
        ],
        "current": [
            ("Rent", "House rent", 25000, 1), ("Food", "Monthly groceries", 14500, 2),
            ("Food", "Dinner with friends", 4300, 4), ("Transport", "Petrol", 6800, 3),
            ("Bills", "Electricity and gas", 7200, 5), ("Shopping", "Shoes", 3500, 6),
        ],
        "budgets": [(None, 75000, 20000), ("Rent", 25000, None), ("Food", 16000, None),
                    ("Transport", 8000, None), ("Shopping", 10000, None)],
        "recurring": ("Bills", "Internet bill", 2500),
    },
    "sara_demo": {
        "name": "Sara Khan (fictional)",
        "income": [("Other income", "Allowance from home", 30000, 1),
                   ("Freelance", "Home tuition", 15000, 5)],
        "past": [
            ("Education", "Books and printing", 1500, 5000, 3), ("Food", "University cafe", 4000, 6500, 8),
            ("Transport", "Rickshaw and van", 3500, 5000, 5), ("Bills", "Mobile package", 1200, 1200, 7),
            ("Shopping", "Clothes", 2000, 6000, 18), ("Entertainment", "Outing", 1000, 2500, 21),
            ("Health", "Doctor visit", 1000, 2500, 24),
        ],
        "current": [
            ("Education", "Semester project printing", 4500, 2), ("Food", "University cafe", 3100, 4),
            ("Transport", "Rickshaw and van", 2200, 3), ("Shopping", "Winter jacket", 6200, 6),
        ],
        "budgets": [(None, 25000, 12000), ("Food", 6000, None), ("Education", 5000, None),
                    ("Shopping", 5000, None)],
        "recurring": ("Bills", "Mobile package", 1200),
    },
}


def seed_user(app: App, username: str, data: dict, today: date) -> None:
    app.auth.register(username, data["name"], PASSWORD)
    token = app.auth.login(username, PASSWORD)
    ids = {(c["type"], c["name"]): c["id"] for c in app.categories.list_all(token)}
    rng = random.Random(username)  # same username, same amounts every time
    this_month, _ = period_bounds("monthly", today)

    for months_ago in (3, 2, 1, 0):
        month = add_months(this_month, -months_ago)
        for category, text, amount, day in data["income"]:
            when = min(month.replace(day=day), today)
            app.transactions.create(token, "income", amount, when, ids["income", category], text)
        for category, text, low, high, day in data["past"] if months_ago else []:
            amount = round(rng.randint(low, high), -2)
            app.transactions.create(
                token, "expense", amount, month.replace(day=day), ids["expense", category], text
            )
        for category, amount, target in data["budgets"] if months_ago < 2 else []:
            category_id = ids["expense", category] if category else None
            app.budgets.create(token, "monthly", month, amount, category_id, target)

    for category, text, amount, day in data["current"]:
        when = min(this_month.replace(day=day), today)
        app.transactions.create(token, "expense", amount, when, ids["expense", category], text)

    category, text, amount = data["recurring"]
    app.recurring.create(
        token, "expense", amount, ids["expense", category], "monthly", today, description=text
    )
    app.auth.logout(token)


def seed(app: App, reset: bool = False, today: date | None = None) -> list[str]:
    created = []
    for username, data in DEMO_USERS.items():
        with app.db.session() as conn:
            existing = users.get_by_username(conn, username)
            if existing and reset:
                users.delete(conn, existing["id"])
        if existing and not reset:
            continue
        seed_user(app, username, data, today or date.today())
        created.append(username)
    return created


if __name__ == "__main__":
    made = seed(App(), reset="--reset" in sys.argv)
    print(f"Created: {', '.join(made)}" if made else "Demo users already exist (use --reset to recreate).")
    print(f"Log in as {' or '.join(DEMO_USERS)} with password {PASSWORD}")
