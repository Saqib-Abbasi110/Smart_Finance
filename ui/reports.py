"""Download a report or a CSV of the logged-in user's own records."""
import streamlit as st

from ui.helpers import pick_period


def show(app, token) -> None:
    start, end = pick_period("reports_period")
    report = app.reports.text_report(token, start, end)
    st.code(report, language=None)
    left, right = st.columns(2)
    # utf-8-sig lets Excel read Urdu and other non-English text correctly.
    left.download_button("Download transactions (CSV)", key="download_csv", mime="text/csv",
                         data=app.reports.csv_export(token, start, end).encode("utf-8-sig"),
                         file_name=f"transactions_{start}_{end}.csv")
    right.download_button("Download report (TXT)", data=report, key="download_report",
                          file_name=f"report_{start}_{end}.txt", mime="text/plain")
