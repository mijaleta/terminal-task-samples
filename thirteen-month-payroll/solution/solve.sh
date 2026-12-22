#!/bin/bash
set -euo pipefail

# Put the corrected program in the place of the broken one.
cp /solution/payroll/*.py /app/payroll/

# The month that accounts checked by hand must still come out the same.
cd /app
python -m payroll run --month 2018-03 --data samples/2018-03/input --out /tmp/check
diff samples/2018-03/payslips.csv /tmp/check/payslips.csv
