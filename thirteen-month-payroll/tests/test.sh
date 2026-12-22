#!/bin/bash

# This container is not the one the agent worked in. Harbor copies only
# /app/payroll into it.
chmod -R a+rX /app

if pytest -p no:cacheprovider --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
