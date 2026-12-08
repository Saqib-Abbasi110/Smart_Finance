"""Application settings. Every value that may change lives here."""
import os
import secrets
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"

CURRENCY = "Rs"
TOKEN_LIFETIME_MINUTES = 60
BUDGET_WARNING_PERCENT = 80  # a budget is "near" its limit from this point
MAX_AMOUNT = 1_000_000_000   # largest single amount, in rupees

DEFAULT_CATEGORIES = {
    "income": ["Salary", "Freelance", "Other income"],
    "expense": [
        "Food", "Transport", "Rent", "Bills", "Education",
        "Shopping", "Health", "Entertainment", "Other",
    ],
}


@dataclass(frozen=True)
class Settings:
    db_path: str
    jwt_secret: str
    token_minutes: int = TOKEN_LIFETIME_MINUTES


def _local_secret() -> str:
    """Return this computer's JWT secret, creating it on first run.

    The file is git-ignored, so no secret is ever committed.
    """
    path = DATA_DIR / ".jwt_secret"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(secrets.token_hex(32), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip()


def load_settings() -> Settings:
    """Environment variables win; otherwise use safe local defaults."""
    return Settings(
        db_path=os.environ.get("FINANCE_DB_PATH") or str(DATA_DIR / "finance.db"),
        jwt_secret=os.environ.get("FINANCE_JWT_SECRET") or _local_secret(),
    )
