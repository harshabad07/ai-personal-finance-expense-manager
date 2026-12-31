"""Formatting helpers for Indian Rupees (INR), numbers, and dates."""

from datetime import date, datetime
from typing import Union


def format_inr(amount: Union[int, float, None], decimals: int = 0) -> str:
    """Format a numeric amount using the Indian numbering system (e.g. ₹1,23,456)."""
    if amount is None:
        return f"₹0" if decimals == 0 else f"₹0.{'0' * decimals}"
    try:
        value = float(amount)
    except (TypeError, ValueError):
        return f"₹0"

    if value != value:  # NaN check
        return f"₹0"

    sign = "-" if value < 0 else ""
    value = abs(value)

    if decimals > 0:
        formatted = f"{value:.{decimals}f}"
        int_part, frac_part = formatted.split(".")
        frac_str = f".{frac_part}"
    else:
        int_part = str(int(round(value)))
        frac_str = ""

    if len(int_part) <= 3:
        grouped = int_part
    else:
        last_three = int_part[-3:]
        rest = int_part[:-3]
        chunks = []
        while len(rest) > 2:
            chunks.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            chunks.insert(0, rest)
        grouped = ",".join(chunks) + "," + last_three

    return f"{sign}₹{grouped}{frac_str}"


def format_pct(value: Union[int, float, None], decimals: int = 1, show_sign: bool = False) -> str:
    """Format a percentage value safely."""
    if value is None:
        return "0.0%"
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "0.0%"
    if num != num:
        return "0.0%"
    prefix = "+" if show_sign and num > 0 else ""
    return f"{prefix}{num:.{decimals}f}%"


def format_date_display(value: Union[str, date, datetime]) -> str:
    """Convert YYYY-MM-DD or date object to 'DD Mon YYYY'."""
    if isinstance(value, (date, datetime)):
        return value.strftime("%d %b %Y")
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%d %b %Y")
    except ValueError:
        return str(value)
