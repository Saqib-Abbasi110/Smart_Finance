"""Open every Streamlit page as a demo user (FR-10). Skipped if Streamlit is missing."""
from pathlib import Path

import pytest

from finance.container import App
from scripts.seed_demo import PASSWORD, seed
from tests.conftest import SECRET

testing = pytest.importorskip("streamlit.testing.v1")
APP_FILE = str(Path(__file__).resolve().parents[2] / "app.py")


def test_login_every_page_and_logout(tmp_path, monkeypatch):
    monkeypatch.setenv("FINANCE_DB_PATH", str(tmp_path / "ui.db"))
    monkeypatch.setenv("FINANCE_JWT_SECRET", SECRET)
    seed(App())

    page = testing.AppTest.from_file(APP_FILE, default_timeout=60).run()
    assert not page.exception
    page.text_input(key="login_username").input("ali_demo")
    page.text_input(key="login_password").input(PASSWORD)
    next(button for button in page.button if button.label == "Log in").click().run()
    assert not page.exception

    for name in ("Dashboard", "Transactions", "Budgets", "Analytics",
                 "Recurring", "Categories", "Reports"):
        page.radio(key="page").set_value(name).run()
        assert not page.exception, name
        assert name in [title.value for title in page.title]

    page.button(key="logout").click().run()
    assert not page.exception
    assert "token" not in page.session_state
