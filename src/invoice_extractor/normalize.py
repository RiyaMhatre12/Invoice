"""Turn OCR strings into comparable values. Return None when the string is not that type."""
import re
from datetime import date
from decimal import Decimal, InvalidOperation

MONTHS = {m: i for i, m in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), start=1)}


def year_of(text: str) -> int:
    year = int(text)
    if len(text) == 2:  # the archive is mostly 20th century
        year += 1900 if year >= 30 else 2000
    return year


def parse_date(text: str) -> str | None:
    """ISO date. Numeric dates are read as US month/day/year unless that is impossible."""
    t = text.strip().strip(".,;:").lower()
    try:
        if m := re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", t):
            return date(int(m[1]), int(m[2]), int(m[3])).isoformat()
        if m := re.fullmatch(r"(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4}|\d{2})", t):
            month, day = int(m[1]), int(m[2])
            if month > 12:
                month, day = day, month
            return date(year_of(m[3]), month, day).isoformat()
        if m := re.fullmatch(r"([a-z]{3,9})\.?\s*(\d{1,2}),?\s*(\d{4}|\d{2})", t):
            return date(year_of(m[3]), MONTHS[m[1][:3]], int(m[2])).isoformat()
        if m := re.fullmatch(r"(\d{1,2})[\s\-]*([a-z]{3,9})\.?,?[\s\-]*(\d{4}|\d{2})", t):
            return date(year_of(m[3]), MONTHS[m[2][:3]], int(m[1])).isoformat()
    except (ValueError, KeyError):
        return None
    return None


def parse_amount(text: str) -> str | None:
    """Two-decimal string. Requires cents or a currency mark, so bare integers are rejected."""
    t = text.strip().rstrip(".,;:")
    negative = t.startswith("-") or (t.startswith("(") and t.endswith(")"))
    t = t.strip("()-")
    has_currency = bool(re.match(r"^(\$|£|€|USD)", t))
    t = re.sub(r"^(\$|£|€|USD)\s*", "", t)
    if not re.fullmatch(r"(\d{1,3}(,\d{3})+|\d+)(\.\d{2})?", t):
        return None
    if "." not in t and not has_currency:
        return None
    try:
        value = Decimal(t.replace(",", "")).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None
    return str(-value if negative else value)


def parse_identifier(text: str) -> str | None:
    t = text.strip().strip(".,;:#()[]").upper()
    if len(t) < 3 or not any(c.isdigit() for c in t):
        return None
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9\-/.]*", t) or parse_date(t) or re.search(r"\.\d{2}$", t):
        return None
    return t


def normalize(field: str, text: str) -> str | None:
    from .config import AMOUNT_FIELDS, DATE_FIELDS
    if field in DATE_FIELDS:
        return parse_date(text)
    if field in AMOUNT_FIELDS:
        return parse_amount(text)
    return parse_identifier(text)


def compare_form(field: str, text: str) -> str:
    """Used for scoring: normalised value, or bare alphanumerics if it cannot be parsed."""
    return normalize(field, text) or re.sub(r"[^A-Z0-9]", "", text.upper())
