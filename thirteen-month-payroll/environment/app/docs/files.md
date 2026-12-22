# Files

Every file is a UTF-8 CSV file with a header row.

## Input folder

| File            | Columns                                                | Notes |
|-----------------|--------------------------------------------------------|-------|
| `employees.csv` | `employee_id,name`                                     | |
| `rates.csv`     | `employee_id,hourly_rate,from`                         | Rate in birr with two decimals. `from` is an Ethiopian date. Rows can be in any order. Everyone has a rate for every day they work. |
| `holidays.csv`  | `name,ethiopian_date,after_leap_year,gregorian_date`   | See below. |
| `gate.csv`      | `employee_id,in,out`                                   | From the gate machine. Gregorian date and 24-hour local time: `2025-11-10 08:00`. |
| `paper.csv`     | `employee_id,date,in,out`                              | Typed from paper sheets. Ethiopian date and Ethiopian clock, see below. |
| `hawassa.csv`   | `employee_id,start,end`                                | From the Hawassa site. UTC: `2025-11-10T05:00Z`. |

The attendance files can hold work from other months too. The program picks out
the month it was asked for.

### Holidays

A holiday with an `ethiopian_date` (`MM-DD`) comes back every year on that date.
If it also has an `after_leap_year` date, that one is used instead in the year
that follows a leap year. A holiday with a `gregorian_date` (`YYYY-MM-DD`)
happens once.

### Paper sheets

`date` is the work day on which the person came in.

A clock reading is a word and a time from 1:00 to 12:59, such as `ማታ 2:30`. The
Ethiopian clock counts twelve hours from 06:00 and twelve hours from 18:00.
ጠዋት and ቀን are the half that starts at 06:00. ማታ and ሌሊት are the half that
starts at 18:00. Each half begins at 12:00, then comes 1:00.

| Reading      | 24-hour time |
|--------------|--------------|
| `ጠዋት 2:00`  | 08:00        |
| `ቀን 6:00`   | 12:00        |
| `ማታ 12:00`  | 18:00        |
| `ሌሊት 8:15`  | 02:15        |

`out` is the first time after `in` that the clock shows that reading.

### Bad rows

The program checks every row of every input file, also when the row is about
another month. A row is bad when:

- a date or a clock reading in it does not exist
- the work does not end after it starts, or `in` and `out` on a paper sheet are
  the same time of day
- its employee is not in `employees.csv`

If there is a bad row, the program prints `FILE:LINE: reason` to standard error,
for example `paper.csv:7: ...`, exits with status 2 and leaves the output folder
as it was. The header is line 1.

## Output folder

The program creates the folder if needed and writes `payslips.csv`, with one row
for each employee in `employee_id` order, also for people with no work:

`employee_id,month,normal_min,ot_day_min,ot_night_min,rest_min,holiday_min,normal_pay,ot_day_pay,ot_night_pay,rest_pay,holiday_pay,gross`

Minutes are whole numbers. Pay is in birr with two decimals.
