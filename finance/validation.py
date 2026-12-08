"""Input rules shared by all services. Every function returns a clean value or
raises ValidationError with a message the user can act on."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from finance.config import CURRENCY, MAX_AMOUNT
from finance.errors import ValidationError

TYPES = ("income", "expense")
EARLIEST_DATE, LATEST_DATE = date(2000, 1, 1), date(2100, 12, 31)


def to_paisa(value, *, allow_zero: bool = False, field: str = "Amount") -> int:
    """Convert rupees ("1,250.50", 1250.5, Decimal) to whole paisa."""
    if value is None or isinstance(value, bool):
        raise ValidationError(f"{field} is required.")
    try:
        number = Decimal(str(value).replace(",", "").strip())
    except InvalidOperation:
        raise ValidationError(f"{field} must be a number.") from None
    if not number.is_finite():
        raise ValidationError(f"{field} must be a number.")
    if number < 0 or (number == 0 and not allow_zero):
        rule = "zero or more" if allow_zero else "greater than zero"
        raise ValidationError(f"{field} must be {rule}.")
    if number > MAX_AMOUNT:
        raise ValidationError(f"{field} cannot be more than {MAX_AMOUNT:,}.")
    paisa = number * 100
    if paisa != paisa.to_integral_value():
        raise ValidationError(f"{field} can have at most 2 decimal places.")
    return int(paisa)


def format_money(paisa: int) -> str:
    sign = "-" if paisa < 0 else ""
    return f"{sign}{CURRENCY} {Decimal(abs(paisa)) / 100:,.2f}"


def clean_date(value, field: str = "Date") -> date:
    """Accept a date object or an ISO string (YYYY-MM-DD)."""
    if isinstance(value, str):
        try:
            value = date.fromisoformat(value)
        except ValueError:
            raise ValidationError(f"{field} must be a valid date.") from None
    if type(value) is not date:
        raise ValidationError(f"{field} must be a valid date.")
    if not EARLIEST_DATE <= value <= LATEST_DATE:
        raise ValidationError(f"{field} must be between {EARLIEST_DATE} and {LATEST_DATE}.")
    return value


def clean_range(start, end) -> tuple[date, date]:
    start, end = clean_date(start, "Start date"), clean_date(end, "End date")
    if start > end:
        raise ValidationError("Start date must be on or before the end date.")
    return start, end


def clean_choice(value, allowed, field: str) -> str:
    if value not in allowed:
        raise ValidationError(f"{field} must be one of: {', '.join(allowed)}.")
    return value


def clean_text(value, field: str, *, max_length: int, required: bool = False) -> str:
    text = " ".join(str(value or "").split())
    if required and not text:
        raise ValidationError(f"{field} is required.")
    if len(text) > max_length:
        raise ValidationError(f"{field} can have at most {max_length} characters.")
    return text


def clean_category_name(value) -> str:
    name = clean_text(value, "Category name", max_length=40, required=True)
    if not all(ch.isalnum() or ch in " &-/'" for ch in name):
        raise ValidationError("Category name can use letters, numbers, spaces and & - / ' only.")
    return name


def clean_username(value) -> str:
    username = str(value or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9_]{3,30}", username):
        raise ValidationError(
            "Username must be 3 to 30 characters: letters, numbers or underscore."
        )
    return username


def check_password(value) -> str:
    password = str(value or "")
    if not 8 <= len(password) <= 128:
        raise ValidationError("Password must be 8 to 128 characters.")
    if not (any(c.isalpha() for c in password) and any(c.isdigit() for c in password)):
        raise ValidationError("Password must contain at least one letter and one number.")
    return password
