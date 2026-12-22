"""Checks that the tests of thirteen-month-payroll can tell right from wrong.

Runs the task in Docker with Harbor: once with the reference solution, which must
pass, once with no fix at all, and once with every wrong fix from wrong_fixes.py.
All of those must fail.

    pip install harbor==0.31.0
    python checks/check_task.py
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from wrong_fixes import WRONG_FIXES

TASK = Path(__file__).resolve().parent.parent / "thirteen-month-payroll"


def copy_task(folder, name):
    copy = folder / name
    shutil.copytree(TASK, copy)
    config = copy / "task.toml"
    config.write_text(config.read_text().replace(f"mijaleta/{TASK.name}", f"mijaleta/{name}"))
    return copy


def make_copies(folder):
    """Make one copy of the task for every solution. Returns {name: should it pass}."""
    copy_task(folder, "reference-solution")
    (copy_task(folder, "no-fix-at-all") / "solution" / "solve.sh").write_text("#!/bin/bash\n")
    for name, file, right, wrong in WRONG_FIXES:
        program = copy_task(folder, name) / "solution" / "payroll" / file
        text = program.read_text(encoding="utf-8")
        if text.count(right) != 1:
            sys.exit(f"{name}: the text to replace is not in {file} exactly once")
        program.write_text(text.replace(right, wrong), encoding="utf-8")
    return {copy.name: copy.name == "reference-solution" for copy in sorted(folder.iterdir())}


def main():
    with tempfile.TemporaryDirectory() as temporary:
        folder = Path(temporary) / "tasks"
        folder.mkdir()
        jobs = Path(temporary) / "jobs"
        expected = make_copies(folder)
        subprocess.run(
            ["harbor", "run", "--path", folder, "--agent", "oracle", "--n-concurrent", "4"]
            + ["--jobs-dir", jobs, "--job-name", "check", "--yes", "--quiet"],
            check=True,
        )
        rewards = {}
        for file in jobs.glob("check/*/result.json"):
            result = json.loads(file.read_text())
            if not result["exception_info"]:
                name = result["task_name"].split("/")[-1]
                rewards[name] = result["verifier_result"]["rewards"]["reward"]

    all_right = True
    for name, should_pass in expected.items():
        reward = rewards.get(name)
        right = reward == (1 if should_pass else 0)
        all_right &= right
        print(f"{'ok ' if right else 'BAD'}  {name:<46} reward {reward}")
    return 0 if all_right else 1


if __name__ == "__main__":
    sys.exit(main())
