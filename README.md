# Terminal task samples

[![check](https://github.com/mijaleta/terminal-task-samples/actions/workflows/check.yml/badge.svg)](https://github.com/mijaleta/terminal-task-samples/actions/workflows/check.yml)

Sample coding tasks for AI agents that work in a terminal. Each task has a
problem, a Docker environment, a reference solution and tests that the agent
does not see. They use the [Harbor](https://docs.harborframework.com/tasks/overview)
task format.

## thirteen-month-payroll

A factory in Ethiopia moved its payroll program from Gregorian months to
Ethiopian months, and now people are paid the wrong amounts. The agent gets the
program, the written pay rules, a list of complaints and one month that was
checked by hand. It has to make the program follow the rules for any month. (The
factory and its people are made up.)

The hard part is that time in Ethiopia does not work the way most code expects:

| What is true in Ethiopia | What the program gets wrong |
|---|---|
| The year has 13 months. The last one has 5 days, or 6 in a leap year. | Days in the 13th month are not paid. |
| New Year is 11 September, or 12 September after a leap year. | Some years are off by one day. |
| The clock starts at 6 in the morning: "2:00 in the morning" is 08:00, and "12:30 in the morning" is 06:30. | A person who starts at 06:30 is paid from 18:30. |
| Genna (Christmas) is on 29 Tahsas, or 28 Tahsas after a leap year. | After a leap year it only comes out right because the New Year is wrong too. Fix the New Year and Genna breaks. |

On top of that come normal payroll problems: night shifts that run into the next
day, the same work recorded in two files, overtime over several shifts, raises in
the middle of a month, and rounding.

The month that was checked by hand passes from the start, so an agent that
trusts it stops too early.

### Files

| File or folder | What it is |
|---|---|
| [`instruction.md`](thirteen-month-payroll/instruction.md) | What the agent is asked to do |
| [`environment/`](thirteen-month-payroll/environment) | The container with the broken program, its docs and data |
| [`solution/`](thirteen-month-payroll/solution) | The reference solution |
| [`tests/`](thirteen-month-payroll/tests) | The hidden tests |

### How I know the tests are right

- **Two ways to the same answer.** The expected values are worked out by hand in
  small cases, one rule at a time. 30 made-up companies are then compared with
  [`reference.py`](thirteen-month-payroll/tests/reference.py), a slow program
  that goes through every worked minute and shares no code with the solution.
- **Wrong fixes fail.** [`wrong_fixes.py`](checks/wrong_fixes.py) has 18 versions
  of the solution with one mistake each. All of them fail, and so does doing
  nothing. Only the reference solution passes.
- **The calendar is checked.** The solution's dates are the same as those of
  [ICU](https://icu.unicode.org/), the library that browsers and phones use, for
  every day from 1 March 1900 to 27 February 2100.
- **The answers are out of reach.** The tests run in a separate container, and
  the agent's program runs there as a user who cannot read them.

I have not measured yet how often different models solve it.

### Run it

You need Docker and Python 3.12 or newer.

```
pip install harbor==0.31.0

# the reference solution
harbor run --path thirteen-month-payroll --agent oracle

# the reference solution, no fix, and all the wrong fixes
python checks/check_task.py
```

The solution and the tests are public here because this is a sample. A task that
is used to measure models should keep them private.
