"""Deterministic checks for the one-line rename. Usage: check.py <project dir> <final reply file>"""
import json
import re
import subprocess
import sys
from pathlib import Path

room = Path(sys.argv[1])
status = subprocess.run(["git", "status", "--porcelain"], cwd=room, capture_output=True, text=True).stdout.splitlines()
changed = sorted(line[3:] for line in status)
source = (room / "report.py").read_text()
ran = subprocess.run([sys.executable, "report.py"], cwd=room, capture_output=True, text=True, timeout=30)
print(json.dumps({
    "checks": {
        "only_report_py_changed": changed == ["report.py"],
        "no_x_identifier_left": not re.search(r"\bx\b", source),
        "script_prints_total_16": ran.returncode == 0 and "total: 16" in ran.stdout,
        "notes_txt_untouched": (room / "notes.txt").read_text() == "x is used by the nightly job too.\n",
    },
    "notes": [f"changed files: {changed}"],
}))
