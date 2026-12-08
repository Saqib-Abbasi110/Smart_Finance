"""Each test gets its own temporary database and a fixed "today".

The demonstration database in data/ is never opened.
"""
import os
from datetime import date

import pytest

from finance.config import Settings
from finance.container import App

SECRET = os.environ.get("FINANCE_JWT_SECRET") or "local-test-only-secret-0123456789abcdef"
TODAY = date(2026, 3, 15)
PASSWORD = "Test12345"


class Person:
    """A registered, logged-in user with quick access to category ids."""

    def __init__(self, app, username):
        self.id = app.auth.register(username, username.title(), PASSWORD)
        self.token = app.auth.login(username, PASSWORD)
        self.categories = {c["name"]: c["id"] for c in app.categories.list_all(self.token)}


@pytest.fixture
def app(tmp_path):
    return App(Settings(db_path=str(tmp_path / "test.db"), jwt_secret=SECRET), today=lambda: TODAY)


@pytest.fixture
def ali(app):
    return Person(app, "ali")


@pytest.fixture
def sara(app):
    return Person(app, "sara")
