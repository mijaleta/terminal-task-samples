"""Reads the input folder. All times come out as local time."""

import csv
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal

from .clock import parse_clock
from .ethiopian import from_gregorian, is_leap, parse_date
from .workday import DAY_START

LOCAL_OFFSET = timedelta(hours=3)


class BadRow(Exception):
    """A row that cannot be used, with the file and line it is on."""


@dataclass
class Company:
    employees: list
    rates: dict  # employee_id -> [(first day, santim per hour)], oldest first
    holidays: "Holidays"
    shifts: dict  # employee_id -> [(start, end)]


class Holidays:
    def __init__(self):
        self.yearly = []  # (month-day, month-day after a leap year)
        self.once = set()

    def __contains__(self, day):
        if day in self.once:
            return True
        year, month, day_of_month = from_gregorian(day)
        after_leap = is_leap(year - 1)
        month_day = f"{month:02}-{day_of_month:02}"
        return any(
            month_day == (moved if after_leap and moved else usual)
            for usual, moved in self.yearly
        )


def _each_row(folder, name, use):
    """Call use(row) for every row and say where it is if that fails."""
    with open(folder / name, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        for row in reader:
            try:
                use(row)
            except ValueError as error:
                raise BadRow(f"{name}:{reader.line_num}: {error}") from None


def read_company(folder):
    employees = []
    rates = {}
    holidays = Holidays()
    shifts = {}

    def known(row):
        if row["employee_id"] not in shifts:
            raise ValueError(f"{row['employee_id']} is not in employees.csv")
        return row["employee_id"]

    def add_employee(row):
        employees.append(row["employee_id"])
        rates[row["employee_id"]] = []
        shifts[row["employee_id"]] = []

    def add_rate(row):
        santim = int(Decimal(row["hourly_rate"]) * 100)
        rates[known(row)].append((parse_date(row["from"]), santim))

    def add_holiday(row):
        if row["gregorian_date"]:
            holidays.once.add(date.fromisoformat(row["gregorian_date"]))
            return
        for month_day in (row["ethiopian_date"], row["after_leap_year"]):
            if month_day:
                parse_date(f"2019-{month_day}")  # a leap year has every date
        holidays.yearly.append((row["ethiopian_date"], row["after_leap_year"]))

    def add_shift(employee, start, end):
        if end <= start:
            raise ValueError("the work does not end after it starts")
        shifts[employee].append((start, end))

    def add_gate(row):
        start, end = (datetime.strptime(row[key], "%Y-%m-%d %H:%M") for key in ("in", "out"))
        add_shift(known(row), start, end)

    def add_paper(row):
        day_start = datetime.combine(parse_date(row["date"]), DAY_START)
        came, left = parse_clock(row["in"]), parse_clock(row["out"])
        if came == left:
            raise ValueError("in and out are the same reading")
        if left < came:
            left += 24 * 60
        add_shift(known(row), day_start + timedelta(minutes=came), day_start + timedelta(minutes=left))

    def add_hawassa(row):
        start, end = (
            datetime.strptime(row[key], "%Y-%m-%dT%H:%MZ") + LOCAL_OFFSET for key in ("start", "end")
        )
        add_shift(known(row), start, end)

    _each_row(folder, "employees.csv", add_employee)
    _each_row(folder, "rates.csv", add_rate)
    _each_row(folder, "holidays.csv", add_holiday)
    _each_row(folder, "gate.csv", add_gate)
    _each_row(folder, "paper.csv", add_paper)
    _each_row(folder, "hawassa.csv", add_hawassa)

    for steps in rates.values():
        steps.sort()
    return Company(sorted(employees), rates, holidays, shifts)
