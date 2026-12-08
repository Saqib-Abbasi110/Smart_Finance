"""Small pieces shared by the pages. No business rules live in the UI."""
from datetime import date

import pandas as pd
import streamlit as st

from finance.errors import AppError, AuthError
from finance.periods import add_months, period_bounds
from finance.validation import EARLIEST_DATE, LATEST_DATE


def flash(kind: str, message: str) -> None:
    """Queue a message that survives the next page refresh."""
    st.session_state.setdefault("flash", []).append((kind, message))


def show_flash() -> None:
    for kind, message in st.session_state.pop("flash", []):
        getattr(st, kind)(message)


def form_key(name: str) -> str:
    """Widget key that changes after each save, which empties the form."""
    return f"{name}_{st.session_state.get('form_version', 0)}"


def save(action, success: str, warnings=None) -> None:
    """Run a service call and show its result. Bad input keeps the form as typed."""
    try:
        result = action()
    except AuthError:
        raise  # app.py ends the session
    except AppError as error:
        st.error(str(error))
        return
    flash("success", success.format(result=result))
    for message in warnings() if warnings else []:
        flash("warning", message)
    st.session_state["form_version"] = st.session_state.get("form_version", 0) + 1
    st.rerun()


def pick_date(label: str, value: date | None, key: str, max_value: date = LATEST_DATE):
    return st.date_input(label, value=value, min_value=EARLIEST_DATE, max_value=max_value, key=key)


def pick_period(key: str) -> tuple[date, date]:
    """Choose a day, month or custom range."""
    today = date.today()
    this_month = period_bounds("monthly", today)
    left, middle, right = st.columns(3)
    with left:
        choice = st.selectbox(
            "Period", ["This month", "Last month", "Last 6 months", "One day", "Custom"], key=key
        )
    if choice == "Last month":
        return period_bounds("monthly", add_months(this_month[0], -1))
    if choice == "Last 6 months":
        return add_months(this_month[0], -5), this_month[1]
    if choice == "One day":
        with middle:
            day = pick_date("Day", today, f"{key}_day")
        return day, day
    if choice == "Custom":
        with middle:
            start = pick_date("From", this_month[0], f"{key}_from")
        with right:
            end = pick_date("To", today, f"{key}_to")
        if start > end:
            st.error("'From' must be on or before 'To'.")
            st.stop()
        return start, end
    return this_month


def show_table(rows: list[dict], columns: dict) -> None:
    """Show chosen fields. Columns whose title ends in (Rs) are converted from paisa."""
    frame = pd.DataFrame(rows, columns=list(columns)).rename(columns=columns)
    config = {}
    for title in frame.columns:
        if title.endswith("(Rs)"):
            frame[title] = frame[title] / 100
            config[title] = st.column_config.NumberColumn(format="%.2f")
    st.dataframe(frame, hide_index=True, column_config=config)


def show_transactions(rows: list[dict]) -> None:
    show_table(rows, {"date": "Date", "type": "Type", "category": "Category",
                      "description": "Description", "amount": "Amount (Rs)"})
