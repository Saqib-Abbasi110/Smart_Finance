"""Log in and register."""
import streamlit as st

from finance.errors import AppError
from ui.design import show_hero


def show(app) -> None:
    st.title("Smart Finance")
    left, right = st.columns(2, gap="large")
    with left:
        show_hero()
    with right:
        _show_forms(app)


def _show_forms(app) -> None:
    login_tab, register_tab = st.tabs(["Log in", "Create account"])

    with login_tab, st.form("login_form"):
        username = st.text_input("Username", key="login_username")
        password = st.text_input("Password", type="password", key="login_password")
        if st.form_submit_button("Log in", type="primary"):
            _log_in(app, username, password)

    with register_tab, st.form("register_form"):
        full_name = st.text_input("Full name", key="register_name")
        username = st.text_input("Choose a username", key="register_username")
        password = st.text_input(
            "Choose a password", type="password", key="register_password",
            help="At least 8 characters, with a letter and a number.",
        )
        repeat = st.text_input("Repeat password", type="password", key="register_repeat")
        if st.form_submit_button("Create account", type="primary"):
            if password != repeat:
                st.error("The two passwords do not match.")
                return
            try:
                app.auth.register(username, full_name, password)
            except AppError as error:
                st.error(str(error))
                return
            _log_in(app, username, password)


def _log_in(app, username, password) -> None:
    try:
        token = app.auth.login(username, password)
    except AppError as error:
        st.error(str(error))
        return
    st.session_state.clear()
    st.session_state["token"] = token
    st.rerun()
