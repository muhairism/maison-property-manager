"""Explicit domain validation, money arithmetic, and maintenance transitions."""

from datetime import date
from decimal import Decimal, InvalidOperation
import re


class DomainError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def text(value, label, maximum=200):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > maximum:
        raise DomainError(
            f"{label} is required and must be at most {maximum} characters."
        )
    return value.strip()


def identifier(value, label="ID"):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise DomainError(f"{label} must be a positive integer.")
    return value


def money(value):
    """Parse dirhams into integer fils without floating-point rounding."""
    if isinstance(value, bool):
        raise DomainError("Amount must be positive with at most two decimal places.")
    try:
        amount = Decimal(str(value))
        if (
            not amount.is_finite()
            or amount <= 0
            or amount > 1_000_000
            or amount * 100 != (amount * 100).to_integral_value()
        ):
            raise InvalidOperation
    except (InvalidOperation, ValueError, TypeError):
        raise DomainError(
            "Amount must be positive, at most 1,000,000 dirhams, with at most two decimal places."
        ) from None
    return int(amount * 100)


def iso_date(value, label="Date"):
    try:
        if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise DomainError(f"{label} must be a valid YYYY-MM-DD date.") from None


def email(value):
    value = text(value, "Email", 254).lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
        raise DomainError("Enter a valid email address.")
    return value


TRANSITIONS = {
    "open": {"in_progress"},
    "in_progress": {"resolved", "open"},
    "resolved": {"open"},
}


def transition(old, new, resolution):
    if not isinstance(new, str) or new not in TRANSITIONS.get(old, set()):
        raise DomainError(
            f"Cannot move a {old.replace('_', ' ')} request to {str(new).replace('_', ' ')}.",
            409,
        )
    if new == "resolved":
        return text(resolution, "Resolution", 1000)
    return ""
