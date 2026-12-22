"""Runs the payroll program on months and people that the agent has not seen.

The first tests are small cases worked out by hand, one rule at a time. They use
an hourly rate of 60 birr, so one normal minute is worth exactly 1 birr. The last
test makes up whole companies and compares every payslip with reference.py.
"""

import csv
import os
import random
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest
import reference

APP = Path("/app")
SAMPLE = Path(__file__).parent / "sample-2018-03"

LINES = ("normal", "ot_day", "ot_night", "rest", "holiday")
COLUMNS = [
    "employee_id",
    "month",
    *(f"{line}_min" for line in LINES),
    *(f"{line}_pay" for line in LINES),
    "gross",
]
HEADERS = {
    "employees.csv": ("employee_id", "name"),
    "rates.csv": ("employee_id", "hourly_rate", "from"),
    "holidays.csv": ("name", "ethiopian_date", "after_leap_year", "gregorian_date"),
    "gate.csv": ("employee_id", "in", "out"),
    "paper.csv": ("employee_id", "date", "in", "out"),
    "hawassa.csv": ("employee_id", "start", "end"),
}
HOLIDAYS = [
    ("Enkutatash", "01-01", "", ""),
    ("Meskel", "01-17", "", ""),
    ("Genna", "04-29", "04-28", ""),
    ("Timket", "05-11", "", ""),
    ("Adwa", "06-23", "", ""),
    ("Fasika 2018", "", "", "2026-04-12"),
]


def new_folder(mode):
    folder = Path(tempfile.mkdtemp(prefix="payroll-"))
    folder.chmod(mode)
    return folder


def write_folder(**files):
    """Write an input folder. Files that are not given only have a header."""
    folder = new_folder(0o755)
    files = {"employees": [("E1", "Almaz")], "rates": [("E1", "60.00", "2000-01-01")], "holidays": HOLIDAYS} | files
    for name, header in HEADERS.items():
        with open(folder / name, "w", encoding="utf-8", newline="") as file:
            csv.writer(file, lineterminator="\n").writerows([header, *files.get(name[:-4], [])])
    return folder


def run(month, folder, out=None):
    """Run the program, as a user who cannot read the tests."""
    out = out or new_folder(0o777) / "out"
    done = subprocess.run(
        [sys.executable, "-m", "payroll", "run", "--month", month, "--data", str(folder), "--out", str(out)],
        cwd=APP,
        env={"PATH": os.environ["PATH"], "PYTHONDONTWRITEBYTECODE": "1", "LANG": "C.UTF-8"},
        user="nobody" if os.geteuid() == 0 else None,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return done, out


def payslips(month, **files):
    """Payslips by employee, after checking the layout of the output."""
    done, out = run(month, write_folder(**files))
    assert done.returncode == 0, done.stderr
    with open(out / "payslips.csv", encoding="utf-8", newline="") as file:
        header, *rows = csv.reader(file)
    assert header == COLUMNS
    assert [row[0] for row in rows] == sorted(row[0] for row in rows)
    assert {row[1] for row in rows} == {month}
    return {row[0]: dict(zip(header, row)) for row in rows}


def minutes(month, **files):
    """The payslip lines of E1 that are not zero, in minutes."""
    row = payslips(month, **files)["E1"]
    return {line: int(row[f"{line}_min"]) for line in LINES if row[f"{line}_min"] != "0"}


# ----------------------------------------------------------------- calendar


def test_checked_sample_is_still_right():
    folder = new_folder(0o755)
    for file in (SAMPLE / "input").iterdir():
        shutil.copyfile(file, folder / file.name)
    done, out = run("2018-03", folder)
    assert done.returncode == 0, done.stderr
    assert (out / "payslips.csv").read_text().split() == (SAMPLE / "payslips.csv").read_text().split()


def test_year_after_a_leap_year_starts_a_day_later():
    # 2015 has 6 days of Pagume, so 1 Meskerem 2016 is 12 September 2023.
    gate = [("E1", "2023-09-11 08:00", "2023-09-11 12:00"), ("E1", "2023-09-12 08:00", "2023-09-12 11:00")]
    assert minutes("2015-12", gate=gate) == {"normal": 240}
    assert minutes("2016-01", gate=gate) == {"holiday": 180}


def test_sixth_of_pagume_exists_in_a_leap_year():
    # 6 Pagume 2019 is Saturday 11 September 2027.
    paper = [("E1", "2019-13-06", "ጠዋት 2:00", "ቀን 6:00")]
    assert minutes("2019-12", paper=paper) == {"normal": 240}


def test_pagume_is_paid_with_nehase():
    # 30 Nehase, 2 Pagume and 5 Pagume 2018, then 2 Meskerem 2019.
    days = ("2018-12-30", "2018-13-02", "2018-13-05", "2019-01-02")
    paper = [("E1", day, "ጠዋት 2:00", "ጠዋት 3:00") for day in days]
    assert minutes("2018-12", paper=paper) == {"normal": 180}
    assert minutes("2019-01", paper=paper) == {"normal": 60}


@pytest.mark.parametrize("month", ["2018-13", "2018-00", "2018-14"])
def test_month_without_a_payslip_is_an_error(month):
    done, out = run(month, write_folder())
    assert done.returncode != 0
    assert not (out / "payslips.csv").exists()


# -------------------------------------------------------------------- clock


@pytest.mark.parametrize(
    ("came", "left", "expected"),
    [
        # 06:30 to 12:30
        ("ጠዋት 12:30", "ቀን 6:30", {"normal": 360}),
        # 12:00 to 18:00
        ("ቀን 6:00", "ማታ 12:00", {"normal": 360}),
        # 18:45 to 00:15
        ("ማታ 12:45", "ሌሊት 6:15", {"normal": 330}),
        # 14:00 to 23:00: the ninth hour is after 22:00
        ("ቀን 8:00", "ማታ 5:00", {"normal": 480, "ot_night": 60}),
    ],
)
def test_ethiopian_clock(came, left, expected):
    # 20 Meskerem 2019 is Wednesday 30 September 2026.
    assert minutes("2019-01", paper=[("E1", "2019-01-20", came, left)]) == expected


def test_paper_reading_after_midnight_is_on_the_next_date():
    # In at 01:00, out at 05:00, on the sheet of Saturday 3 October 2026.
    assert minutes("2019-01", paper=[("E1", "2019-01-23", "ሌሊት 7:00", "ሌሊት 11:00")]) == {"normal": 240}
    # The same on the sheet of Sunday 4 October.
    assert minutes("2019-01", paper=[("E1", "2019-01-24", "ሌሊት 7:00", "ሌሊት 11:00")]) == {"rest": 240}


def test_paper_shift_can_end_in_the_next_work_day():
    # In at 05:00 on Sunday morning (still Saturday's work day), out at 07:00.
    paper = [("E1", "2019-01-23", "ሌሊት 11:00", "ጠዋት 1:00")]
    assert minutes("2019-01", paper=paper) == {"normal": 60, "rest": 60}


def test_hawassa_times_are_utc():
    # 21:30Z on Sunday 4 October is 00:30 on Monday, still Sunday's work day.
    hawassa = [("E1", "2026-10-04T21:30Z", "2026-10-05T04:00Z")]
    assert minutes("2019-01", hawassa=hawassa) == {"rest": 330, "normal": 60}


# ----------------------------------------------------------------- work day


def test_gate_time_after_midnight_belongs_to_the_day_before():
    # Early Sunday morning is Saturday's work, early Monday morning is Sunday's.
    assert minutes("2019-01", gate=[("E1", "2026-10-04 00:30", "2026-10-04 05:30")]) == {"normal": 300}
    assert minutes("2019-01", gate=[("E1", "2026-10-05 00:30", "2026-10-05 05:30")]) == {"rest": 300}


def test_shift_past_six_is_divided():
    # Saturday 22:00 to Sunday 10:00.
    gate = [("E1", "2026-10-03 22:00", "2026-10-04 10:00")]
    assert minutes("2019-01", gate=gate) == {"normal": 480, "rest": 240}


def test_shift_can_be_divided_between_two_months():
    # The night from 30 Meskerem to 1 Tikimt 2019, 23:00 to 08:00.
    gate = [("E1", "2026-10-10 23:00", "2026-10-11 08:00")]
    assert minutes("2019-01", gate=gate) == {"normal": 420}
    assert minutes("2019-02", gate=gate) == {"rest": 120}


def test_new_years_morning_before_six_is_still_pagume():
    # 1 Meskerem 2019 starts at 06:00 on 11 September 2026.
    gate = [("E1", "2026-09-11 03:00", "2026-09-11 08:00")]
    assert minutes("2018-12", gate=gate) == {"normal": 180}
    assert minutes("2019-01", gate=gate) == {"holiday": 120}


# ----------------------------------------------------------------- overtime


def test_eight_hours_count_over_the_whole_day():
    # 08:00-13:00 and 15:00-23:30. Eight hours are full at 18:00.
    gate = [("E1", "2026-09-30 15:00", "2026-09-30 23:30"), ("E1", "2026-09-30 08:00", "2026-09-30 13:00")]
    assert minutes("2019-01", gate=gate) == {"normal": 480, "ot_day": 240, "ot_night": 90}


def test_overtime_starts_again_at_six():
    # 20:00 to 09:00: ten hours on one day and three on the next.
    gate = [("E1", "2026-09-29 20:00", "2026-09-30 09:00")]
    assert minutes("2019-01", gate=gate) == {"normal": 660, "ot_night": 120}


def test_same_work_in_two_files_is_paid_once():
    # Gate 08:00-17:00, paper 08:10-17:20, Hawassa 12:00-13:00.
    files = {
        "gate": [("E1", "2026-09-30 08:00", "2026-09-30 17:00")],
        "paper": [("E1", "2019-01-20", "ጠዋት 2:10", "ቀን 11:20")],
        "hawassa": [("E1", "2026-09-30T09:00Z", "2026-09-30T10:00Z")],
    }
    assert minutes("2019-01", **files) == {"normal": 480, "ot_day": 80}


# ----------------------------------------------------------------- holidays


def test_genna_moves_in_the_year_after_a_leap_year():
    # 7 January is 29 Tahsas 2017 but 28 Tahsas 2016. 29 Tahsas 2016 is a Monday.
    gate = [
        ("E1", "2024-01-07 08:00", "2024-01-07 09:00"),
        ("E1", "2024-01-08 08:00", "2024-01-08 10:00"),
        ("E1", "2025-01-07 08:00", "2025-01-07 11:00"),
    ]
    assert minutes("2016-04", gate=gate) == {"holiday": 60, "normal": 120}
    assert minutes("2017-04", gate=gate) == {"holiday": 180}


def test_holiday_lasts_until_six_the_next_morning():
    # Fasika, Sunday 12 April 2026, 20:00 to 08:00. A holiday beats a Sunday.
    gate = [("E1", "2026-04-12 20:00", "2026-04-13 08:00")]
    assert minutes("2018-08", gate=gate) == {"holiday": 600, "normal": 120}


# -------------------------------------------------------------------- money


def test_pay_per_line():
    # 11:00-24:00 on Wednesday, 2 hours on Sunday and 1 hour on Meskel.
    gate = [
        ("E1", "2026-09-30 11:00", "2026-10-01 00:00"),
        ("E1", "2026-10-04 08:00", "2026-10-04 10:00"),
        ("E1", "2026-09-27 08:00", "2026-09-27 09:00"),
    ]
    row = payslips("2019-01", gate=gate)["E1"]
    assert [row[f"{line}_pay"] for line in LINES] == ["480.00", "270.00", "210.00", "240.00", "150.00"]
    assert row["gross"] == "1350.00"


def test_rounded_once_per_line():
    # 20 minutes a day at 10.10 is 3.3666... birr. Three days are 10.10 exactly.
    # Rounding each day first gives 10.11.
    gate = [("E1", f"2026-09-{day} 08:00", f"2026-09-{day} 08:20") for day in (28, 29, 30)]
    row = payslips("2019-01", gate=gate, rates=[("E1", "10.10", "2018-01-01")])["E1"]
    assert (row["normal_pay"], row["gross"]) == ("10.10", "10.10")


@pytest.mark.parametrize(("rate", "expected"), [("10.10", "5.05"), ("10.01", "5.01"), ("10.05", "5.03")])
def test_half_a_santim_rounds_up(rate, expected):
    # 30 minutes: 5.05, 5.005 and 5.025 birr.
    gate = [("E1", "2026-09-30 08:00", "2026-09-30 08:30")]
    row = payslips("2019-01", gate=gate, rates=[("E1", rate, "2018-01-01")])["E1"]
    assert row["normal_pay"] == expected


def test_new_rate_starts_with_its_work_day():
    # The rate changes on 21 Meskerem 2019, Thursday 1 October 2026, at 06:00.
    rates = [("E1", "90.00", "2019-01-21"), ("E1", "60.00", "2018-01-01"), ("E1", "120.00", "2019-02-01")]
    gate = [("E1", "2026-10-01 03:00", "2026-10-01 05:00"), ("E1", "2026-10-01 08:00", "2026-10-01 10:00")]
    row = payslips("2019-01", gate=gate, rates=rates)["E1"]
    assert (row["normal_min"], row["normal_pay"]) == ("240", "300.00")


def test_everyone_gets_a_row():
    employees = [("E3", "Chaltu"), ("E1", "Almaz"), ("E2", "Bekele")]
    rates = [(employee, "60.00", "2018-01-01") for employee, _ in employees]
    gate = [("E2", "2026-09-30 08:00", "2026-09-30 09:00")]
    rows = payslips("2019-01", employees=employees, rates=rates, gate=gate)
    assert {employee: row["gross"] for employee, row in rows.items()} == {"E1": "0.00", "E2": "60.00", "E3": "0.00"}


# ----------------------------------------------------------------- bad rows

GOOD_ROW = {
    "gate": ("E1", "2026-08-10 08:00", "2026-08-10 09:00"),
    "paper": ("E1", "2018-12-04", "ጠዋት 2:00", "ጠዋት 3:00"),
    "hawassa": ("E1", "2026-08-10T05:00Z", "2026-08-10T06:00Z"),
    "rates": ("E1", "60.00", "2018-01-01"),
}


@pytest.mark.parametrize(
    ("name", "row"),
    [
        ("paper", ("E1", "2018-13-06", "ጠዋት 2:00", "ጠዋት 3:00")),  # 2018 is not a leap year
        ("paper", ("E1", "2019-13-07", "ጠዋት 2:00", "ጠዋት 3:00")),
        ("paper", ("E1", "2018-03-31", "ጠዋት 2:00", "ጠዋት 3:00")),  # also not the month asked for
        ("paper", ("E1", "2018-14-01", "ጠዋት 2:00", "ጠዋት 3:00")),
        ("paper", ("E1", "2018-12-00", "ጠዋት 2:00", "ጠዋት 3:00")),
        ("paper", ("E1", "2018-12-05", "ጠዋት 13:00", "ቀን 9:00")),
        ("paper", ("E1", "2018-12-05", "ጠዋት 0:30", "ቀን 9:00")),
        ("paper", ("E1", "2018-12-05", "ጠዋት 2:60", "ቀን 9:00")),
        ("paper", ("E1", "2018-12-05", "AM 2:00", "ቀን 9:00")),
        ("paper", ("E1", "2018-12-05", "ጠዋት 2:00", "ጠዋት 2:00")),
        ("paper", ("E1", "2018-12-05", "ጠዋት 2:00", "ቀን 2:00")),  # two words, one time
        ("paper", ("E9", "2018-12-05", "ጠዋት 2:00", "ጠዋት 3:00")),
        ("gate", ("E1", "2026-02-29 08:00", "2026-02-29 09:00")),
        ("gate", ("E1", "2026-08-11 09:00", "2026-08-11 08:00")),
        ("gate", ("E1", "2026-08-11 09:00", "2026-08-11 09:00")),
        ("gate", ("E9", "2026-08-11 08:00", "2026-08-11 09:00")),
        ("hawassa", ("E1", "2026-08-11T06:00Z", "2026-08-11T05:00Z")),
        ("hawassa", ("E1", "2026-08-11T25:00Z", "2026-08-12T05:00Z")),
        ("rates", ("E1", "70.00", "2017-13-06")),
    ],
)
def test_bad_row_stops_the_run(name, row):
    folder = write_folder(**{name: [GOOD_ROW[name], row]})
    done, out = run("2018-12", folder)
    assert done.returncode == 2
    assert f"{name}.csv:3:" in done.stderr
    assert not (out / "payslips.csv").exists()


def test_bad_row_keeps_the_old_payslips():
    out = new_folder(0o777)
    (out / "payslips.csv").write_text("from the last run\n")
    (out / "payslips.csv").chmod(0o666)
    folder = write_folder(paper=[("E1", "2018-13-06", "ጠዋት 2:00", "ጠዋት 3:00")])
    done, _ = run("2018-12", folder, out)
    assert done.returncode == 2
    assert (out / "payslips.csv").read_text() == "from the last run\n"


# ---------------------------------------------------------- whole companies


def paper_row(employee, start, end):
    """Write a shift the way it would look on a paper sheet."""

    def reading(moment):
        since_six = (moment.hour * 60 + moment.minute - 6 * 60) % (24 * 60)
        word = ("ጠዋት", "ቀን", "ማታ", "ሌሊት")[since_six // 360]
        return f"{word} {since_six % 720 // 60 or 12}:{since_six % 60:02}"

    day = reference.TO_ETHIOPIAN[(start - timedelta(hours=6)).date()]
    return (employee, "{}-{:02}-{:02}".format(*day), reading(start), reading(end))


def gate_row(employee, start, end):
    return (employee, f"{start:%Y-%m-%d %H:%M}", f"{end:%Y-%m-%d %H:%M}")


def hawassa_row(employee, start, end):
    start, end = start - timedelta(hours=3), end - timedelta(hours=3)
    return (employee, f"{start:%Y-%m-%dT%H:%MZ}", f"{end:%Y-%m-%dT%H:%MZ}")


WRITERS = {"gate": gate_row, "paper": paper_row, "hawassa": hawassa_row}


@pytest.mark.parametrize("seed", range(3))
@pytest.mark.parametrize(
    "month",
    ["2015-12", "2016-01", "2016-04", "2017-04", "2018-08", "2018-12", "2019-05", "2019-12", "2020-01", "2020-04"],
)
def test_made_up_company(month, seed):
    rng = random.Random(f"{month}/{seed}")
    year, number = map(int, month.split("-"))
    first = reference.TO_GREGORIAN[year, number, 1]
    last = first + timedelta(days=36 if number == 12 else 30)

    employees = [(f"E{n:02}", f"Worker {n}") for n in range(1, 7)]
    files = {"employees": employees, "rates": [], "holidays": HOLIDAYS, "gate": [], "paper": [], "hawassa": []}
    expected = {}
    for employee, _ in employees:
        rates = [((2010, 1, 1), f"{rng.randint(2000, 9000) / 100:.2f}")]
        for _ in range(rng.randint(0, 2)):
            starts = first + timedelta(days=rng.randint(0, 29))
            if all(reference.TO_ETHIOPIAN[starts] != day for day, _ in rates):
                rates.append((reference.TO_ETHIOPIAN[starts], f"{rng.randint(2000, 9000) / 100:.2f}"))
        files["rates"] += [(employee, rate, "{}-{:02}-{:02}".format(*day)) for day, rate in rates]

        shifts = []
        midnight = datetime.combine(first - timedelta(days=2), datetime.min.time())
        while midnight.date() <= last:
            for _ in range(rng.choice([0, 1, 1, 1, 2])):
                start = midnight + timedelta(minutes=rng.randint(0, 1439))
                end = start + timedelta(minutes=rng.randint(30, 900))
                sources = rng.sample(list(WRITERS), rng.choice([1, 1, 2]))
                for source in sources:
                    shifts.append((start, end))
                    files[source].append(WRITERS[source](employee, start, end))
                    start += timedelta(minutes=rng.randint(-20, 20))
                    end += timedelta(minutes=rng.randint(-5, 20))
            midnight += timedelta(days=1)

        expected[employee] = {"employee_id": employee, "month": month} | reference.payslip(
            shifts,
            [(reference.TO_GREGORIAN[day], rate) for day, rate in rates],
            [holiday[1:] for holiday in HOLIDAYS],
            (year, number),
        )

    for rows in files.values():
        rng.shuffle(rows)
    assert payslips(month, **files) == expected
