"""Rent, salary, bills and other repeating items."""
from datetime import date

import streamlit as st

from finance.validation import format_money
from ui.helpers import form_key, pick_date, save, show_table


def show(app, token) -> None:
    expected = app.recurring.expected(token, days=30)
    due = [item for item in expected if item["due"]]
    st.subheader("Due now and in the next 30 days")
    if expected:
        rows = [{**item, "status": "Due" if item["due"] else "Upcoming"} for item in expected]
        show_table(rows, {"date": "Date", "status": "Status", "category": "Category",
                          "description": "Description", "amount": "Amount (Rs)"})
    else:
        st.info("Nothing expected.")
    if st.button(f"Post due items ({len(due)})", type="primary", disabled=not due, key="post_due"):
        save(lambda: app.recurring.post_due(token), "{result} transaction(s) added.")

    st.subheader("Your recurring rules")
    for rule in app.recurring.list_all(token):
        _show_rule(app, token, rule)

    st.subheader("Add a rule")
    key = form_key("rule")
    type_ = st.radio("Type", ["expense", "income"], horizontal=True, key=f"{key}_type")
    names = {c["id"]: c["name"] for c in app.categories.list_all(token, type_)}
    category_id = st.selectbox("Category", list(names), format_func=names.get,
                               key=f"{key}_category_{type_}")
    amount = st.text_input("Amount (Rs)", key=f"{key}_amount")
    frequency = st.selectbox("Repeats", ["monthly", "weekly", "yearly"], key=f"{key}_frequency")
    start = pick_date("First due date", date.today(), f"{key}_start")
    end = pick_date("End date (optional)", None, f"{key}_end")
    description = st.text_input("Description (optional)", key=f"{key}_description")
    if st.button("Add rule", key=f"{key}_save"):
        save(lambda: app.recurring.create(token, type_, amount, category_id, frequency,
                                          start, end, description), "Recurring rule added.")


def _show_rule(app, token, rule: dict) -> None:
    key = form_key(f"rule_{rule['id']}")
    ended = rule["end_date"] and rule["next_due"] > rule["end_date"]
    state = "paused" if not rule["active"] else "ended" if ended else f"next {rule['next_due']}"
    title = f"{rule['category']}: {format_money(rule['amount'])} {rule['frequency']}, {state}"
    with st.expander(title):
        amount = st.text_input("Amount (Rs)", value=f"{rule['amount'] / 100:.2f}", key=f"{key}_amount")
        description = st.text_input("Description", value=rule["description"], key=f"{key}_description")
        active = st.checkbox("Active", value=bool(rule["active"]), key=f"{key}_active")
        if st.button("Save changes", key=f"{key}_save"):
            save(lambda: app.recurring.update(token, rule["id"], amount, description, active),
                 "Rule updated.")
        sure = st.checkbox("Yes, delete this rule", key=f"{key}_sure")
        if st.button("Delete", disabled=not sure, key=f"{key}_delete"):
            save(lambda: app.recurring.delete(token, rule["id"]), "Rule deleted.")
