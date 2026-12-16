"""Run a flaky-demo file N times with a different (seeded) test order each run.

Usage: python tools/flaky_repeat.py flaky_demo/flaky_before.py [runs]
"""
import os
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
target = sys.argv[1]
runs = int(sys.argv[2]) if len(sys.argv) > 2 else 10
passes = 0
for seed in range(1, runs + 1):
    env = dict(os.environ, DEMO_SEED=str(seed), PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", target],
                          cwd=ROOT, env=env, capture_output=True, text=True)
    order = [m.split("::")[1] for m in re.findall(r"^(\S+::\S+) (?:PASSED|FAILED)", proc.stdout, re.M)]
    failed = re.findall(r"::(\S+) FAILED", proc.stdout)
    ok = proc.returncode == 0
    passes += ok
    print(f"run {seed:2}  seed={seed:<2}  {'PASS' if ok else 'FAIL'}  order={' > '.join(order)}"
          + (f"  failed={','.join(failed)}" if failed else ""))
print(f"\n{target}: {passes}/{runs} runs passed, {runs - passes}/{runs} failed")