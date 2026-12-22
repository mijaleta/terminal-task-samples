"""Wrong fixes that the tests of thirteen-month-payroll must catch.

Each one is the reference solution with one mistake put in: a rule that is easy
to miss or to misread. (name, file, text in the solution, text of the mistake)
"""

WRONG_FIXES = [
    (
        "new-year-is-always-11-september",
        "ethiopian.py",
        "return ANCHOR_DAY + timedelta(days=365 * (year - ANCHOR_YEAR) + leap_days)",
        "return date(year + 7, 9, 11)",
    ),
    (
        "pagume-always-has-5-days",
        "ethiopian.py",
        "return 6 if is_leap(year) else 5",
        "return 5",
    ),
    (
        "pagume-is-left-out",
        "pay.py",
        "return year, min(month, 12)",
        "return year, month",
    ),
    (
        "month-13-gets-a-payslip",
        "cli.py",
        "(0[1-9]|1[0-2])",
        "(0[1-9]|1[0-3])",
    ),
    (
        "clock-hour-12-is-not-0",
        "clock.py",
        "hour % 12 * 60",
        "hour * 60",
    ),
    (
        "paper-after-midnight-stays-on-the-same-date",
        "readers.py",
        "        if came == left:\n",
        "        if came >= 18 * 60:\n"
        "            came, left = came - 24 * 60, left - 24 * 60\n"
        "        if came == left:\n",
    ),
    (
        "hawassa-times-are-local",
        "readers.py",
        "LOCAL_OFFSET = timedelta(hours=3)",
        "LOCAL_OFFSET = timedelta(0)",
    ),
    (
        "work-after-midnight-counts-for-the-new-date",
        "workday.py",
        "day = (start - timedelta(hours=DAY_START.hour)).date()",
        "day = start.date()",
    ),
    (
        "shift-is-not-divided-at-six",
        "workday.py",
        "stop = min(end, day_start + timedelta(days=1))",
        "stop = end",
    ),
    (
        "only-identical-shifts-are-joined",
        "workday.py",
        "if joined and start <= joined[-1][1]:",
        "if joined and [start, end] == joined[-1]:",
    ),
    (
        "eight-hours-per-shift",
        "pay.py",
        "        normal = min(stop - start, normal_left)\n",
        "        normal_left = NORMAL_MINUTES\n        normal = min(stop - start, normal_left)\n",
    ),
    (
        "sunday-beats-a-holiday",
        "pay.py",
        "if day in holidays:",
        "if day in holidays and day.weekday() != SUNDAY:",
    ),
    (
        "genna-never-moves",
        "readers.py",
        "month_day == (moved if after_leap and moved else usual)",
        "month_day == usual",
    ),
    (
        "newest-rate-for-the-whole-month",
        "pay.py",
        "return [santim for first_day, santim in steps if first_day <= day][-1]",
        "return steps[-1][1]",
    ),
    (
        "rounded-every-day",
        "pay.py",
        "exact[line] += amount * QUARTERS[line] * rate_on(day, steps)",
        "exact[line] += (amount * QUARTERS[line] * rate_on(day, steps) + 120) // 240 * 240",
    ),
    (
        "half-a-santim-goes-to-even",
        "pay.py",
        "(exact[line] + 120) // 240",
        "round(exact[line] / 240)",
    ),
    (
        "bad-rows-are-skipped",
        "readers.py",
        'raise BadRow(f"{name}:{reader.line_num}: {error}") from None',
        "continue",
    ),
    (
        "old-payslips-are-lost-on-a-bad-row",
        "cli.py",
        "    company = read_company(data)\n",
        "    out.mkdir(parents=True, exist_ok=True)\n"
        '    (out / "payslips.csv").write_text("")\n'
        "    company = read_company(data)\n",
    ),
]
