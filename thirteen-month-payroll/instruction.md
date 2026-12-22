The payroll program in `/app` pays people the wrong amounts. It was written for Gregorian months. Last year it was changed to Ethiopian months, and accounts have been getting complaints ever since (`/app/docs/complaints.md`).

Fix the program so that it follows `/app/docs/pay-rules.md` and `/app/docs/files.md` for any month and any input files. Those two pages are right. The program is not.

It is run like this:

```
cd /app
python -m payroll run --month 2018-12 --data data/2018-12 --out out
```

Accounts checked one month by hand: `samples/2018-03/payslips.csv` is the right answer for the files in `samples/2018-03/input`. The program already gets that month right and has to keep getting it right, but it was an easy month, so do not take it as proof that the rest works.

Production has Python 3.12 with no extra packages, and only the `/app/payroll` folder is copied there, so keep every change inside that folder. Your fix will be checked with other months, years and people.
