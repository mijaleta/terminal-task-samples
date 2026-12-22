"""Readings of the Ethiopian clock, such as 'ማታ 2:30'."""

import re

# Minutes from the start of the work day (06:00) to the start of each half.
HALVES = {"ጠዋት": 0, "ቀን": 0, "ማታ": 12 * 60, "ሌሊት": 12 * 60}


def parse_clock(text):
    """Minutes from the start of the work day to a clock reading."""
    match = re.fullmatch(r"(\S+) ([0-9]{1,2}):([0-9]{2})", text)
    if not match or match[1] not in HALVES:
        raise ValueError(f"{text!r} is not an Ethiopian clock reading")
    hour, minute = int(match[2]), int(match[3])
    if not 1 <= hour <= 12 or minute > 59:
        raise ValueError(f"{text!r} is not an Ethiopian clock reading")
    # Each half starts at 12:00, so 12 counts as 0.
    return HALVES[match[1]] + hour % 12 * 60 + minute
