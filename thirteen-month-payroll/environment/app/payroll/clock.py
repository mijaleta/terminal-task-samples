"""Readings of the Ethiopian clock, such as 'ማታ 2:30'."""

from datetime import time

NIGHT = ("ማታ", "ሌሊት")


def parse_clock(text):
    """Turn a clock reading into 24-hour time."""
    word, reading = text.split(" ")
    hour, minute = map(int, reading.split(":"))
    # The Ethiopian clock is six hours behind.
    hour += 6
    if word in NIGHT:
        hour += 12
    return time(hour % 24, minute)
