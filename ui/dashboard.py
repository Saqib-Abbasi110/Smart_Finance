"""This month at a glance."""
from datetime import date

import streamlit as st

from finance.periods import add_months, period_bounds
from finance.services.budget_service import warning_text
from ui.design import show_budget_cards, show_category_chart, show_totals, show_trend_chart
from ui.helpers import show_transactions


def show(app, token) -> None:
    today = date.today()
    start, end = period_bounds("monthly", today)
    st.caption(f"Your money in {today:%B %Y}")
    show_totals(app.analytics.summary(token, start, end))

    due = app.recurring.expected(token, days=0)
    if due:
        st.info(f"{len(due)} recurring item(s) due. Open Recurring to post them.")

    st.subheader("Budgets")
    monthly = app.budgets.overview(token, "monthly", today)
    weekly = app.budgets.overview(token, "weekly", today)
    over = [budget for budget in monthly + weekly if budget["status"] == "exceeded"]
    for budget in over:
        st.error(f"{warning_text(budget)} ({budget['period']} budget)")
    if monthly:
        show_budget_cards(monthly)
    if weekly:
        st.caption("This week")
        show_budget_cards(weekly)
    if not monthly and not weekly:
        st.info("No budgets yet. Add one on the Budgets page.")

    left, right = st.columns(2)
    with left, st.container(border=True):
        st.subheader("Where the money went")
        rows = app.analytics.by_category(token, start, end)
        if rows:
            show_category_chart(rows)
        else:
            st.info("No expenses yet this month. Add one on the Transactions page.")
    with right, st.container(border=True):
        st.subheader("Last 6 months")
        show_trend_chart(app.analytics.trend(token, add_months(start, -5), end, "month"))

    recent = app.transactions.list_all(token, start, end)[:5]
    if recent:
        st.subheader("Latest transactions")
        show_transactions(recent)
