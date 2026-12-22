"""Command line: python -m payroll run --month YYYY-MM --data DIR --out DIR"""

import argparse
import csv
from pathlib import Path

from .ethiopian import from_gregorian
from .pay import LINES, payslip
from .readers import Holidays, read_employees, read_rates, read_shifts

COLUMNS = [
    "employee_id",
    "month",
    *(f"{line}_min" for line in LINES),
    *(f"{line}_pay" for line in LINES),
    "gross",
]


def run(month, data, out):
    out.mkdir(parents=True, exist_ok=True)
    rates = read_rates(data)
    holidays = Holidays(data)
    shifts = {}
    for employee, start, end in read_shifts(data):
        year, number, _ = from_gregorian(start.date())
        if f"{year}-{number:02}" == month:
            shifts.setdefault(employee, []).append((start, end))

    with open(out / "payslips.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(COLUMNS)
        for employee in read_employees(data):
            minutes, pay = payslip(shifts.get(employee, []), rates[employee], holidays)
            writer.writerow(
                [
                    employee,
                    month,
                    *(minutes[line] for line in LINES),
                    *(f"{pay[line]:.2f}" for line in LINES),
                    f"{sum(pay.values()):.2f}",
                ]
            )


def main(argv=None):
    parser = argparse.ArgumentParser(prog="payroll")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("run", help="write the payslips for one month")
    command.add_argument("--month", required=True)
    command.add_argument("--data", type=Path, required=True)
    command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    run(args.month, args.data, args.out)
    return 0
