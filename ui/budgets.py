"""Set budgets and watch how much is used."""
from datetime import date

import streamlit as st

from finance.periods import period_bounds
from ui.design import show_budget_cards
from ui.helpers import form_key, pick_date, save


def show(app, token) -> None:
    left, right = st.columns(2)
    with left:
        period = st.radio("Budget period", ["monthly", "weekly"], horizontal=True, key="budget_period")
    with right:
        day = pick_date("Any day in that month or week", date.today(), "budget_day")
    start, end = period_bounds(period, day)
    st.caption(f"Showing {start:%d %b %Y} to {end:%d %b %Y}")

    budgets = app.budgets.overview(token, period, day)
    if not budgets:
        st.info("No budgets for this period yet. Add one below.")
    for budget in budgets:
        _show_budget(app, token, budget)

    if st.button("Copy budgets from the previous period", key="copy_budgets"):
        save(lambda: app.budgets.copy_previous(token, period, day), "{result} budget(s) copied.")

    st.subheader("Add a budget")
    key = form_key("budget")
    names = {c["id"]: c["name"] for c in app.categories.list_all(token, "expense")}
    category_id = st.selectbox("Category", [None, *names], key=f"{key}_category",
                               format_func=lambda i: names.get(i, "All spending"))
    amount = st.text_input("Budget (Rs)", key=f"{key}_amount")
    target = ""
    if category_id is None:
        target = st.text_input("Savings target (Rs, optional)", key=f"{key}_target")
    if st.button("Add budget", type="primary", key=f"{key}_save"):
        save(lambda: app.budgets.create(token, period, day, amount, category_id, target),
             "Budget added.")


def _show_budget(app, token, budget: dict) -> None:
    show_budget_cards([budget])
    key = form_key(f"budget_{budget['id']}")
    with st.expander(f"Edit or delete: {budget['category']}"):
        amount = st.text_input("Budget (Rs)", value=f"{budget['amount'] / 100:.2f}",
                               key=f"{key}_amount")
        target = ""
        if budget["category_id"] is None:
            saved_target = budget["savings_target"]
            target = st.text_input("Savings target (Rs, optional)", key=f"{key}_target",
                                   value=f"{saved_target / 100:.2f}" if saved_target else "")
        if st.button("Save changes", key=f"{key}_save"):
            save(lambda: app.budgets.update(token, budget["id"], amount, target), "Budget updated.")
        sure = st.checkbox("Yes, delete this budget", key=f"{key}_sure")
        if st.button("Delete", disabled=not sure, key=f"{key}_delete"):
            save(lambda: app.budgets.delete(token, budget["id"]), "Budget deleted.")
