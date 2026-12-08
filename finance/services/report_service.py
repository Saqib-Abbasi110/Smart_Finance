"""Period report and CSV export (FR-11).

Reports reuse the other services, so the same token and ownership checks apply.
"""
import csv
import io

from finance.validation import format_money


def safe_cell(text: str) -> str:
    """Stop a spreadsheet from running a description as a formula."""
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


class ReportService:
    def __init__(self, auth, transactions, budgets, analytics):
        self.auth = auth
        self.transactions = transactions
        self.budgets = budgets
        self.analytics = analytics

    def csv_export(self, token, start, end) -> str:
        out = io.StringIO()
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["Date", "Type", "Category", "Description", "Amount"])
        for row in self.transactions.list_all(token, start, end):
            writer.writerow([row["date"], row["type"], safe_cell(row["category"]),
                             safe_cell(row["description"]), f"{row['amount'] / 100:.2f}"])
        return out.getvalue()

    def text_report(self, token, start, end) -> str:
        user = self.auth.current_user(token)
        totals = self.analytics.summary(token, start, end)
        lines = [
            "SMART FINANCE REPORT",
            f"Prepared for: {user['full_name']} ({user['username']})",
            f"Period: {start} to {end}",
            "",
            f"Total income:   {format_money(totals['income'])}",
            f"Total expenses: {format_money(totals['expense'])}",
            f"Net balance:    {format_money(totals['net'])}",
            f"Savings:        {format_money(totals['savings'])} ({totals['savings_rate']}% of income)",
            "",
            "SPENDING BY CATEGORY",
        ]
        lines += [
            f"- {row['category']}: {format_money(row['total'])} ({row['share']}%)"
            for row in self.analytics.by_category(token, start, end)
        ] or ["- No expenses in this period"]
        lines += ["", "BUDGETS (figures cover each budget's full week or month)"]
        for row in self.budgets.overlapping(token, start, end):
            used = "zero limit" if row["percent"] is None else f"{row['percent']}% used"
            lines.append(
                f"- {row['period_start']} {row['period']}, {row['category']}: "
                f"{format_money(row['spent'])} of {format_money(row['amount'])}, "
                f"{used}, {row['status'].upper()}"
            )
        if lines[-1].startswith("BUDGETS"):
            lines.append("- No budgets in this period")
        return "\n".join(lines) + "\n"
