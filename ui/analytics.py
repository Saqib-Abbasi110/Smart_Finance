"""Totals, category spending and trends for any period."""
import streamlit as st

from ui.design import show_category_chart, show_totals, show_trend_chart
from ui.helpers import pick_period, show_table


def show(app, token) -> None:
    start, end = pick_period("analytics_period")
    st.caption(f"{start:%d %b %Y} to {end:%d %b %Y}")
    show_totals(app.analytics.summary(token, start, end))

    st.subheader("Spending by category")
    rows = app.analytics.by_category(token, start, end)
    if rows:
        show_category_chart(rows)
        show_table(rows, {"category": "Category", "total": "Spent (Rs)", "share": "Share (%)"})
    else:
        st.info("No expenses in this period.")

    st.subheader("Income and expenses over time")
    group = st.radio("Group by", ["day", "week", "month"], index=1, horizontal=True, key="trend_group")
    trend = app.analytics.trend(token, start, end, group)
    show_trend_chart(trend, group)
    show_table(trend, {"period": "Starting", "income": "Income (Rs)",
                       "expense": "Expenses (Rs)", "net": "Net (Rs)"})
