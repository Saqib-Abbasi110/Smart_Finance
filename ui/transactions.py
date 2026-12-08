"""Add, find, edit and delete transactions."""
from datetime import date

import streamlit as st

from finance.services.budget_service import warning_text
from finance.validation import format_money
from ui.helpers import form_key, pick_date, pick_period, save, show_transactions


def show(app, token) -> None:
    add_tab, list_tab = st.tabs(["Add", "View, edit and delete"])
    with add_tab, st.container(border=True):
        _add(app, token)
    with list_tab:
        _browse(app, token)


def _warnings_for(app, token, type_, day, category_id) -> list[str]:
    """Budget warnings touched by an expense that was just saved."""
    if type_ != "expense":
        return []
    found = [
        warning_text(budget)
        for period in ("monthly", "weekly")
        for budget in app.budgets.overview(token, period, day)
        if budget["category_id"] in (None, category_id)
    ]
    return [message for message in found if message]


def _fields(app, token, key: str, current: dict | None = None) -> dict:
    """The inputs shared by the add and edit forms."""
    current = current or {}
    type_ = st.radio("Type", ["expense", "income"], horizontal=True, key=f"{key}_type",
                     index=1 if current.get("type") == "income" else 0)
    names = {c["id"]: c["name"] for c in app.categories.list_all(token, type_)}
    ids = list(names)
    selected = ids.index(current["category_id"]) if current.get("category_id") in ids else 0
    left, right = st.columns(2)
    category_id = left.selectbox("Category", ids, index=selected, format_func=names.get,
                                 key=f"{key}_category_{type_}")
    amount = right.text_input("Amount (Rs)", key=f"{key}_amount", placeholder="1250.50",
                              value=f"{current['amount'] / 100:.2f}" if current else "")
    start_day = date.fromisoformat(current["date"]) if current else date.today()
    left, right = st.columns(2)
    with left:
        day = pick_date("Date", start_day, f"{key}_date", max_value=date.today())
    description = right.text_input("Description (optional)", key=f"{key}_description",
                                   value=current.get("description", ""))
    return {"type_": type_, "amount": amount, "day": day,
            "category_id": category_id, "description": description}


def _add(app, token) -> None:
    key = form_key("add")
    values = _fields(app, token, key)
    if st.button("Add transaction", type="primary", key=f"{key}_save"):
        save(
            lambda: app.transactions.create(token, **values), "Transaction added.",
            lambda: _warnings_for(app, token, values["type_"], values["day"], values["category_id"]),
        )


def _browse(app, token) -> None:
    start, end = pick_period("transactions_period")
    left, middle, right = st.columns(3)
    with left:
        type_ = st.selectbox("Type", ["All", "expense", "income"], key="filter_type")
    names = {c["id"]: f"{c['name']} ({c['type']})" for c in app.categories.list_all(token)}
    with middle:
        category_id = st.selectbox("Category", [None, *names], key="filter_category",
                                   format_func=lambda i: names.get(i, "All"))
    with right:
        text = st.text_input("Search description", key="filter_text")
    rows = app.transactions.list_all(
        token, start, end, None if type_ == "All" else type_, category_id, text
    )
    if not rows:
        st.info("No transactions match.")
        return
    show_transactions(rows)

    st.subheader("Edit or delete")
    labels = {
        r["id"]: f"{r['date']} | {r['category']} | {format_money(r['amount'])} | {r['description']}"
        for r in rows
    }
    chosen = st.selectbox("Choose a transaction", [None, *labels], key=form_key("edit_choice"),
                          format_func=lambda i: labels.get(i, "Select..."))
    if chosen is None:
        return
    key = form_key(f"edit_{chosen}")
    values = _fields(app, token, key, app.transactions.get(token, chosen))
    if st.button("Save changes", type="primary", key=f"{key}_save"):
        save(
            lambda: app.transactions.update(token, chosen, **values), "Transaction updated.",
            lambda: _warnings_for(app, token, values["type_"], values["day"], values["category_id"]),
        )
    sure = st.checkbox("Yes, delete this transaction", key=f"{key}_sure")
    if st.button("Delete", disabled=not sure, key=f"{key}_delete"):
        save(lambda: app.transactions.delete(token, chosen), "Transaction deleted.")
