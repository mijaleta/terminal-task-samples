"""Work days run from 06:00 to 06:00 the next morning."""

from collections import defaultdict
from datetime import datetime, time, timedelta

DAY_START = time(6)
NIGHT_START = 16 * 60  # 22:00, in minutes from the start of the work day


def join(shifts):
    """Join shifts that overlap, so that no minute is counted twice."""
    joined = []
    for start, end in sorted(shifts):
        if joined and start <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], end)
        else:
            joined.append([start, end])
    return joined


def by_day(shifts):
    """Divide shifts over work days.

    Returns {day: [(from, to), ...]} in time order, in minutes from the start of
    each work day.
    """
    days = defaultdict(list)
    for start, end in join(shifts):
        while start < end:
            day = (start - timedelta(hours=DAY_START.hour)).date()
            day_start = datetime.combine(day, DAY_START)
            stop = min(end, day_start + timedelta(days=1))
            days[day].append((_minutes(start - day_start), _minutes(stop - day_start)))
            start = stop
    return days


def _minutes(length):
    return length // timedelta(minutes=1)
