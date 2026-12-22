"""Turns shifts into payslip lines."""

from datetime import datetime, time, timedelta

NORMAL_MINUTES = 8 * 60
NIGHT_START = time(22)
SUNDAY = 6

TIMES = {"normal": 1, "ot_day": 1.5, "ot_night": 1.75, "rest": 2, "holiday": 2.5}
LINES = tuple(TIMES)


def minutes_between(start, end):
    return max(0, int((end - start) / timedelta(minutes=1)))


def lines_for_shift(start, end, holidays):
    """Minutes per payslip line for one shift."""
    day = start.date()
    worked = minutes_between(start, end)
    if day in holidays:
        return {"holiday": worked}
    if day.weekday() == SUNDAY:
        return {"rest": worked}

    normal = min(worked, NORMAL_MINUTES)
    overtime = worked - normal
    at_night = minutes_between(max(start, datetime.combine(day, NIGHT_START)), end)
    ot_night = min(overtime, at_night)
    return {"normal": normal, "ot_day": overtime - ot_night, "ot_night": ot_night}


def payslip(shifts, rate, holidays):
    """Minutes and pay per line for one person."""
    minutes = dict.fromkeys(LINES, 0)
    pay = dict.fromkeys(LINES, 0.0)
    for start, end in shifts:
        for line, amount in lines_for_shift(start, end, holidays).items():
            minutes[line] += amount
            pay[line] += round(amount / 60 * rate * TIMES[line], 2)
    return minutes, pay
