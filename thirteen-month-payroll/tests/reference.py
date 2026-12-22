"""A slow second opinion that works out payslips one minute at a time.

It shares no code and no formulas with the solution. The calendar is a list made
by counting days one by one, and every worked minute is put on a payslip line on
its own.
"""

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from fractions import Fraction

EPOCH = datetime(2000, 1, 1)
DAY = 24 * 60
RATE_TIMES = {
    "normal": Fraction(1),
    "ot_day": Fraction(3, 2),
    "ot_night": Fraction(7, 4),
    "rest": Fraction(2),
    "holiday": Fraction(5, 2),
}


def count_calendar(first_year=2005, last_year=2030):
    """Match every Ethiopian date to a Gregorian date by counting."""
    ethiopian = []
    for year in range(first_year, last_year + 1):
        for month in range(1, 14):
            length = 30 if month < 13 else 6 if year % 4 == 3 else 5
            ethiopian += [(year, month, day) for day in range(1, length + 1)]
    anchor = ethiopian.index((2019, 1, 1))
    first = date(2026, 9, 11) - timedelta(days=anchor)
    return {first + timedelta(days=i): day for i, day in enumerate(ethiopian)}


TO_ETHIOPIAN = count_calendar()
TO_GREGORIAN = {ethiopian: gregorian for gregorian, ethiopian in TO_ETHIOPIAN.items()}


def is_holiday(day, holidays):
    year, month, number = TO_ETHIOPIAN[day]
    leap_year_before = (year - 1, 13, 6) in TO_GREGORIAN
    for usual, after_leap_year, once in holidays:
        if once:
            if day.isoformat() == once:
                return True
        else:
            this_year = after_leap_year if leap_year_before and after_leap_year else usual
            if f"{month:02}-{number:02}" == this_year:
                return True
    return False


def payslip(shifts, rates, holidays, month):
    """One person's payslip.

    shifts: [(start, end)] in local time. rates: [(first day, birr as text)].
    holidays: [(MM-DD, MM-DD after a leap year, Gregorian date)]. month: (year, month).
    """
    worked = set()
    for start, end in shifts:
        worked.update(
            range(int((start - EPOCH).total_seconds()) // 60, int((end - EPOCH).total_seconds()) // 60)
        )

    days = defaultdict(list)
    for minute in sorted(worked):
        days[(minute - 6 * 60) // DAY].append((minute - 6 * 60) % DAY)

    minutes = Counter()  # (line, hourly rate) -> minutes
    for number, minutes_of_day in days.items():
        day = (EPOCH + timedelta(days=number)).date()
        year, day_month, _ = TO_ETHIOPIAN[day]
        if (year, 12 if day_month == 13 else day_month) != month:
            continue
        rate = max(row for row in rates if row[0] <= day)[1]
        holiday = is_holiday(day, holidays)
        for already_worked, minute in enumerate(minutes_of_day):
            if holiday:
                line = "holiday"
            elif day.strftime("%A") == "Sunday":
                line = "rest"
            elif already_worked < 8 * 60:
                line = "normal"
            elif minute < 16 * 60:
                line = "ot_day"
            else:
                line = "ot_night"
            minutes[line, rate] += 1

    row = {}
    santim = {}
    for line, times in RATE_TIMES.items():
        on_line = {rate: count for (name, rate), count in minutes.items() if name == line}
        pay = sum(count * Fraction(rate) * times / 60 for rate, count in on_line.items())
        santim[line] = int(pay * 100 + Fraction(1, 2))
        row[f"{line}_min"] = str(sum(on_line.values()))
    row |= {f"{line}_pay": f"{amount / 100:.2f}" for line, amount in santim.items()}
    row["gross"] = f"{sum(santim.values()) / 100:.2f}"
    return row
