#!/usr/bin/env python3
"""Tell rounding from real changes after a rerun.

Compares the changed CSV, JSON and text files with the last commit.

python3 compare_results.py        run inside the repository; exit code 1 if a number really changed
"""

import re
import subprocess

NUMBER = r"-?\d+\.?\d*(?:e[-+]?\d+)?"


def git(*args):
    """Return the output of a git command."""
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


worst = 0
for name in git("diff", "--name-only", "--", "*.csv", "*.json", "*.txt").splitlines():
    old, new = git("show", f"HEAD:{name}"), open(name, encoding="utf-8").read()
    if re.sub(NUMBER, "", old) != re.sub(NUMBER, "", new):
        largest = float("inf")
    else:
        pairs = zip(re.findall(NUMBER, old), re.findall(NUMBER, new))
        largest = max((abs(float(a) - float(b)) for a, b in pairs), default=0)
    worst = max(worst, largest)
    print(f"{largest:.1e} largest difference  {name}")
print("ONLY ROUNDING" if worst < 1e-9 else "REAL DIFFERENCES")
raise SystemExit(worst >= 1e-9)
