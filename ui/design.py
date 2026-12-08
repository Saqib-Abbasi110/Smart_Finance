"""Look and feel: colours, cards, progress bars and charts.

All text placed inside HTML is escaped, so user input can never run as code.
"""
from datetime import date
from html import escape

import altair as alt
import pandas as pd
import streamlit as st

from finance.validation import format_money

GREEN, BLUE, ORANGE, AMBER = "#1f7a5c", "#2a78d6", "#d9531e", "#e0a11b"

# status: (label, bar colour, badge background, badge text)
STATUS = {
    "ok": ("On track", GREEN, "#dff2e7", "#14573f"),
    "near": ("Nearly used", AMBER, "#fdf0cf", "#6b4a00"),
    "reached": ("Fully used", AMBER, "#fdf0cf", "#6b4a00"),
    "exceeded": ("Over budget", ORANGE, "#fbdfd6", "#8f2f0c"),
}

CSS = """<style>
.sf-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 16px; }
.sf-wide { grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); }
.sf-card { background: #fff; color: #1b2a26; border: 1px solid #dce7e2; border-radius: 14px; padding: 18px 20px; }
.sf-label { font-size: 14px; color: #4d5f59; }
.sf-value { font-size: 25px; font-weight: 700; line-height: 1.35; }
.sf-note { font-size: 13px; color: #4d5f59; }
.sf-row { display: flex; flex-wrap: wrap; gap: 8px; justify-content: space-between; align-items: center; }
.sf-badge { font-size: 13px; font-weight: 600; padding: 2px 10px; border-radius: 12px; }
.sf-track { height: 10px; background: #e3ece8; border-radius: 5px; margin: 10px 0 8px; overflow: hidden; }
.sf-fill { height: 10px; border-radius: 5px; }
.sf-hero { background: #0f4c3a; color: #fff; border-radius: 18px; padding: 44px 36px; }
.sf-hero-title { font-size: 38px; font-weight: 700; line-height: 1.2; margin-bottom: 14px; }
.sf-hero-text { font-size: 18px; line-height: 1.5; margin-bottom: 22px; color: #e3f1ea; }
.sf-hero-item { font-size: 16px; padding: 10px 0; border-top: 1px solid #2c6b56; }
</style>"""


def load_css() -> None:
    st.html(CSS)


def show_totals(totals: dict) -> None:
    net_colour = ORANGE if totals["net"] < 0 else GREEN
    cards = [
        ("Income", totals["income"], BLUE, "Money received"),
        ("Expenses", totals["expense"], ORANGE, "Money spent"),
        ("Net balance", totals["net"], net_colour, "Income minus expenses"),
        ("Savings", totals["savings"], GREEN, f"{totals['savings_rate']}% of income"),
    ]
    html = "".join(
        f'<div class="sf-card"><div class="sf-label">{label}</div>'
        f'<div class="sf-value" style="color:{colour}">{format_money(amount)}</div>'
        f'<div class="sf-note">{note}</div></div>'
        for label, amount, colour, note in cards
    )
    st.html(f'<div class="sf-grid">{html}</div>')


def _bar(percent: float, colour: str) -> str:
    width = max(0, min(percent, 100))
    return (f'<div class="sf-track"><div class="sf-fill" '
            f'style="width:{width}%;background:{colour}"></div></div>')


def budget_card(budget: dict) -> str:
    """HTML for one budget: name, status, bar and amounts."""
    label, colour, background, text = STATUS[budget["status"]]
    percent = budget["percent"]
    used = "Zero limit" if percent is None else f"{percent}% used"
    if budget["remaining"] < 0:
        left = f"{format_money(-budget['remaining'])} over"
    else:
        left = f"{format_money(budget['remaining'])} left"
    html = (
        f'<div class="sf-card"><div class="sf-row"><b>{escape(budget["category"])}</b>'
        f'<span class="sf-badge" style="background:{background};color:{text}">{label}</span></div>'
        f'{_bar(100 if percent is None else percent, colour)}'
        f'<div class="sf-row sf-note"><span>{format_money(budget["spent"])} of '
        f'{format_money(budget["amount"])}</span><span>{used}, {left}</span></div>'
    )
    if budget["savings_target"]:
        html += (f'<div class="sf-note">Saved {format_money(budget["saved"])} of the '
                 f'{format_money(budget["savings_target"])} target</div>')
    return html + "</div>"


def show_budget_cards(budgets: list[dict]) -> None:
    st.html(f'<div class="sf-grid sf-wide">{"".join(budget_card(b) for b in budgets)}</div>')


def show_hero() -> None:
    st.html(
        '<div class="sf-hero"><div class="sf-hero-title">Know where your money goes</div>'
        '<div class="sf-hero-text">Track income, expenses and budgets. '
        'Your data stays on this computer.</div>'
        '<div class="sf-hero-item">Warnings before you overspend</div>'
        '<div class="sf-hero-item">Clear charts for every category</div>'
        '<div class="sf-hero-item">Reminders for bills that repeat</div></div>'
    )


def show_category_chart(rows: list[dict]) -> None:
    frame = pd.DataFrame({
        "Category": [row["category"] for row in rows],
        "Spent": [row["total"] / 100 for row in rows],
        "Amount": [format_money(row["total"]) for row in rows],
        "Label": [f"{row['share']}%" for row in rows],
    })
    base = alt.Chart(frame).encode(
        x=alt.X("Spent:Q", axis=None),
        y=alt.Y("Category:N", sort="-x", title=None),
        tooltip=["Category:N", "Amount:N", "Label:N"],
    )
    bars = base.mark_bar(color=ORANGE, cornerRadiusEnd=5)
    labels = base.mark_text(align="left", dx=6).encode(text="Label:N")
    st.altair_chart((bars + labels).properties(height=max(150, 44 * len(rows))))


def show_trend_chart(rows: list[dict], group: str = "month") -> None:
    records = [
        {
            "Period": f"{date.fromisoformat(row['period']):%b %Y}" if group == "month" else row["period"],
            "Type": kind,
            "Rupees": row[key] / 100,
            "Amount": format_money(row[key]),
        }
        for row in rows
        for kind, key in (("Income", "income"), ("Expenses", "expense"))
    ]
    colours = alt.Scale(domain=["Income", "Expenses"], range=[BLUE, ORANGE])
    chart = alt.Chart(pd.DataFrame(records)).mark_bar(cornerRadiusEnd=4).encode(
        x=alt.X("Period:N", sort=None, title=None),
        xOffset=alt.XOffset("Type:N", sort=["Income", "Expenses"]),
        y=alt.Y("Rupees:Q", title="Rs"),
        color=alt.Color("Type:N", scale=colours, legend=alt.Legend(orient="top", title=None)),
        tooltip=["Period:N", "Type:N", "Amount:N"],
    ).properties(height=300)
    st.altair_chart(chart)
