"""Streamlit entry point. Run with: streamlit run app.py"""
import streamlit as st

from finance.container import App
from finance.errors import AuthError
from ui import analytics, auth, budgets, categories, dashboard, recurring, reports, transactions
from ui.design import load_css
from ui.helpers import show_flash

PAGES = {
    "Dashboard": dashboard.show,
    "Transactions": transactions.show,
    "Budgets": budgets.show,
    "Analytics": analytics.show,
    "Recurring": recurring.show,
    "Categories": categories.show,
    "Reports": reports.show,
}

ICONS = {
    "Dashboard": "dashboard", "Transactions": "receipt_long", "Budgets": "savings",
    "Analytics": "bar_chart", "Recurring": "event_repeat", "Categories": "category",
    "Reports": "description",
}


def end_session(message: str) -> None:
    """Forget everything from this login, so the next user starts clean."""
    st.session_state.clear()
    st.session_state["flash"] = [("info", message)]
    st.rerun()


def main() -> None:
    st.set_page_config(page_title="Smart Finance", page_icon="💰", layout="wide")
    load_css()
    app = App()
    token = st.session_state.get("token")
    if not token:
        show_flash()
        auth.show(app)
        return
    try:
        user = app.auth.current_user(token)
        with st.sidebar:
            st.title("Smart Finance")
            st.text(f"Logged in as {user['full_name']}")
            page = st.radio("Go to", list(PAGES), key="page",
                            format_func=lambda name: f":material/{ICONS[name]}: {name}")
            log_out = st.button("Log out", key="logout")
        if log_out:
            app.auth.logout(token)
            end_session("You have logged out.")
        st.title(page)
        show_flash()
        PAGES[page](app, token)
    except AuthError as error:
        end_session(str(error))


main()
