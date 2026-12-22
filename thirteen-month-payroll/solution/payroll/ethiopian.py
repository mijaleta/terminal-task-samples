"""Ethiopian calendar dates."""

import re
from datetime import date, timedelta

# 1 Meskerem 2019 is 11 September 2026.
ANCHOR_YEAR = 2019
ANCHOR_DAY = date(2026, 9, 11)


def is_leap(year):
    return year % 4 == 3


def days_in_month(year, month):
    if month <= 12:
        return 30
    return 6 if is_leap(year) else 5


def new_year(year):
    """The Gregorian date of 1 Meskerem."""
    leap_days = year // 4 - ANCHOR_YEAR // 4
    return ANCHOR_DAY + timedelta(days=365 * (year - ANCHOR_YEAR) + leap_days)


def to_gregorian(year, month, day):
    return new_year(year) + timedelta(days=30 * (month - 1) + day - 1)


def from_gregorian(day):
    year = day.year - 7
    if day < new_year(year):
        year -= 1
    months, days = divmod((day - new_year(year)).days, 30)
    return year, months + 1, days + 1


def parse_date(text):
    """Turn an Ethiopian YYYY-MM-DD into a Gregorian date."""
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", text):
        raise ValueError(f"{text!r} is not an Ethiopian date")
    year, month, day = map(int, text.split("-"))
    if not 1 <= month <= 13 or not 1 <= day <= days_in_month(year, month):
        raise ValueError(f"{text} does not exist in the Ethiopian calendar")
    return to_gregorian(year, month, day)
