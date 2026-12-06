"""
The "period" data type (when something was made). Demo feedback: it should
not be any text, but a year, a range of years, an exact date, a century or
"unknown". I check the text here and bring it to one clean form, and I take
the first year out of it so the search can filter by years.
"""

import re
from datetime import datetime

KINDS = [
    ("", "Kind of date"),
    ("year", "A year"),
    ("range", "A range of years"),
    ("date", "An exact date"),
    ("century", "A century"),
    ("unknown", "Unknown"),
]

HELP = (
    "Write a year (1965), a range of years (1950-1970), an exact date (1965-04-23), "
    "a century (19th century) or choose Unknown."
)


def ordinal(n):
    if 10 <= n % 100 <= 20:
        return f"{n}th"
    return f"{n}" + {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")


def parse_period(text, kind=""):
    """Returns (clean text, error). An empty text stays empty."""
    text = (text or "").strip()
    if kind == "unknown" or text.lower() == "unknown":
        return "unknown", None
    if not text:
        return "", None
    if re.fullmatch(r"\d{3,4}", text):
        return text, None
    match = re.fullmatch(r"(\d{3,4})\s*[-–]\s*(\d{3,4})", text)
    if match:
        if int(match.group(1)) > int(match.group(2)):
            return text, "The first year must be before the second year."
        return f"{match.group(1)}-{match.group(2)}", None
    for pattern in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, pattern).strftime("%Y-%m-%d"), None
        except ValueError:
            pass
    match = re.fullmatch(r"(\d{1,2})\s*(?:st|nd|rd|th)?\.?\s*(?:century|c\.?)?", text, re.IGNORECASE)
    if match and (kind == "century" or "c" in text.lower()) and 1 <= int(match.group(1)) <= 21:
        return f"{ordinal(int(match.group(1)))} century", None
    return text, HELP


def period_kind(text):
    """The kind of a saved period text, to select it again on the edit form."""
    if text == "unknown":
        return "unknown"
    if "century" in text:
        return "century"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        return "date"
    if "-" in text:
        return "range"
    return "year" if text else ""


def period_year(text):
    """The first year of a period as a number (for the year filter), or None."""
    match = re.match(r"(\d{1,2})(?:st|nd|rd|th) century", text or "")
    if match:
        return (int(match.group(1)) - 1) * 100
    match = re.match(r"\d{3,4}", text or "")
    return int(match.group(0)) if match else None
