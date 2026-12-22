"""Command line: python -m payroll run --month YYYY-MM --data DIR --out DIR"""

import argparse
import csv
import re
import sys
from pathlib import Path

from .pay import LINES, payslip
from .readers import BadRow, read_company

COLUMNS = [
    "employee_id",
    "month",
    *(f"{line}_min" for line in LINES),
    *(f"{line}_pay" for line in LINES),
    "gross",
]


def pay_month(text):
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", text):
        raise argparse.ArgumentTypeError(f"{text} is not a pay month (YYYY-01 to YYYY-12)")
    return tuple(map(int, text.split("-")))


def birr(santim):
    return f"{santim // 100}.{santim % 100:02}"


def run(month, data, out):
    company = read_company(data)
    rows = []
    for employee in company.employees:
        minutes, pay = payslip(
            company.shifts[employee], company.rates[employee], company.holidays, month
        )
        rows.append(
            [
                employee,
                "{}-{:02}".format(*month),
                *(minutes[line] for line in LINES),
                *(birr(pay[line]) for line in LINES),
                birr(sum(pay.values())),
            ]
        )

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "payslips.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="payroll")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("run", help="write the payslips for one month")
    command.add_argument("--month", type=pay_month, required=True)
    command.add_argument("--data", type=Path, required=True)
    command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    try:
        run(args.month, args.data, args.out)
    except BadRow as error:
        print(error, file=sys.stderr)
        return 2
    return 0
