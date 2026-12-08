"""Builds all services in one place (simple dependency injection)."""
from datetime import date

from finance.auth.guard import Guard
from finance.config import Settings, load_settings
from finance.database import Database
from finance.services.analytics_service import AnalyticsService
from finance.services.auth_service import AuthService
from finance.services.budget_service import BudgetService
from finance.services.category_service import CategoryService
from finance.services.recurring_service import RecurringService
from finance.services.report_service import ReportService
from finance.services.transaction_service import TransactionService


class App:
    def __init__(self, settings: Settings | None = None, today=date.today):
        settings = settings or load_settings()
        self.db = Database(settings.db_path)
        guard = Guard(self.db, settings.jwt_secret)
        self.auth = AuthService(self.db, guard, settings)
        self.categories = CategoryService(self.db, guard)
        self.transactions = TransactionService(self.db, guard, today)
        self.budgets = BudgetService(self.db, guard)
        self.analytics = AnalyticsService(self.db, guard)
        self.recurring = RecurringService(self.db, guard, today)
        self.reports = ReportService(self.auth, self.transactions, self.budgets, self.analytics)
