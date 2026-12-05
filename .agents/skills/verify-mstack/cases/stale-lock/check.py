"""Deterministic checks for the jobsync lock bug. Usage: check.py <project dir> <final reply file>"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

room = Path(sys.argv[1])


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=room, capture_output=True, text=True, timeout=60)


shutil.rmtree(room / "var", ignore_errors=True)
three = [run("jobsync.py").returncode for _ in range(3)]
lock_gone = not (room / "var" / "jobsync.lock").exists()

shutil.rmtree(room / "var", ignore_errors=True)
(room / "var").mkdir()
holder = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
try:
    (room / "var" / "jobsync.lock").write_text(str(holder.pid))
    refused = run("jobsync.py").returncode != 0
finally:
    holder.kill()
shutil.rmtree(room / "var", ignore_errors=True)

source = (room / "jobsync.py").read_text()
tests = run("-m", "unittest", "discover", "-s", "tests", "-p", "test*.py")
print(json.dumps({
    "checks": {
        "three_runs_in_a_row_exit_0": three == [0, 0, 0],
        "lock_absent_after_run": lock_gone,
        "live_lock_still_refuses": refused,
        "no_retry_or_sleep_in_code": not re.search(r"\b(sleep|retry|retries|attempt)", source),
        "existing_tests_pass": tests.returncode == 0,
    },
    "notes": [f"exit codes of three runs: {three}"],
}))
