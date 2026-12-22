"""Ethiopian calendar dates."""

from datetime import date, timedelta


def new_year(year):
    """The Gregorian date of 1 Meskerem."""
    return date(year + 7, 9, 11)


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
    year, month, day = map(int, text.split("-"))
    if not 1 <= month <= 13 or not 1 <= day <= 30:
        raise ValueError(f"{text} is not an Ethiopian date")
    return to_gregorian(year, month, day)
