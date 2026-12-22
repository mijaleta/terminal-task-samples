"""Turns work days into payslip lines."""

from collections import Counter

from .ethiopian import from_gregorian
from .workday import NIGHT_START, by_day

NORMAL_MINUTES = 8 * 60
SUNDAY = 6

# Quarters of the hourly rate, so that every amount stays a whole number.
QUARTERS = {"normal": 4, "ot_day": 6, "ot_night": 7, "rest": 8, "holiday": 10}
LINES = tuple(QUARTERS)


def pay_month(day):
    """The payslip a work day belongs on. Pagume goes with Nehase."""
    year, month, _ = from_gregorian(day)
    return year, min(month, 12)


def lines_for_day(day, pieces, holidays):
    """Minutes per payslip line for one work day."""
    worked = sum(stop - start for start, stop in pieces)
    if day in holidays:
        return {"holiday": worked}
    if day.weekday() == SUNDAY:
        return {"rest": worked}

    lines = Counter()
    normal_left = NORMAL_MINUTES
    for start, stop in pieces:
        normal = min(stop - start, normal_left)
        lines["normal"] += normal
        normal_left -= normal
        start += normal
        lines["ot_day"] += max(0, min(stop, NIGHT_START) - start)
        lines["ot_night"] += max(0, stop - max(start, NIGHT_START))
    return lines


def rate_on(day, steps):
    """The hourly rate in santim that counts on a day."""
    return [santim for first_day, santim in steps if first_day <= day][-1]


def payslip(shifts, steps, holidays, month):
    """Minutes and santim per line, for one person and one pay month."""
    minutes = Counter()
    exact = Counter()  # in 1/240 santim: 60 minutes times 4 quarters
    for day, pieces in by_day(shifts).items():
        if pay_month(day) != month:
            continue
        for line, amount in lines_for_day(day, pieces, holidays).items():
            minutes[line] += amount
            exact[line] += amount * QUARTERS[line] * rate_on(day, steps)
    return minutes, {line: (exact[line] + 120) // 240 for line in LINES}
