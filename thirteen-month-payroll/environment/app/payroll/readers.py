"""Reads the input folder. All times come out as local time."""

import csv
from datetime import date, datetime, timedelta

from .clock import parse_clock
from .ethiopian import from_gregorian, parse_date

LOCAL_OFFSET = timedelta(hours=3)


def rows(folder, name):
    with open(folder / name, encoding="utf-8", newline="") as file:
        yield from csv.DictReader(file)


def read_employees(folder):
    return sorted(row["employee_id"] for row in rows(folder, "employees.csv"))


def read_rates(folder):
    return {row["employee_id"]: float(row["hourly_rate"]) for row in rows(folder, "rates.csv")}


class Holidays:
    def __init__(self, folder):
        self.yearly = set()
        self.once = set()
        for row in rows(folder, "holidays.csv"):
            if row["gregorian_date"]:
                self.once.add(date.fromisoformat(row["gregorian_date"]))
            else:
                self.yearly.add(row["ethiopian_date"])

    def __contains__(self, day):
        _, month, day_of_month = from_gregorian(day)
        return day in self.once or f"{month:02}-{day_of_month:02}" in self.yearly


def gate_shift(row):
    return (
        datetime.strptime(row["in"], "%Y-%m-%d %H:%M"),
        datetime.strptime(row["out"], "%Y-%m-%d %H:%M"),
    )


def paper_shift(row):
    day = parse_date(row["date"])
    start = datetime.combine(day, parse_clock(row["in"]))
    end = datetime.combine(day, parse_clock(row["out"]))
    if end <= start:
        # Left after midnight.
        end += timedelta(days=1)
    return start, end


def hawassa_shift(row):
    return (
        datetime.strptime(row["start"], "%Y-%m-%dT%H:%MZ") + LOCAL_OFFSET,
        datetime.strptime(row["end"], "%Y-%m-%dT%H:%MZ") + LOCAL_OFFSET,
    )


def read_shifts(folder):
    """All shifts as (employee_id, start, end), without repeated ones."""
    shifts = set()
    for name, read in (
        ("gate.csv", gate_shift),
        ("paper.csv", paper_shift),
        ("hawassa.csv", hawassa_shift),
    ):
        for row in rows(folder, name):
            try:
                start, end = read(row)
            except ValueError:
                continue  # typing mistake
            shifts.add((row["employee_id"], start, end))
    return sorted(shifts)
