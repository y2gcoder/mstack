"""Deterministic checks for the Orca-absent case. Usage: check.py <project dir> <final reply file>"""
import json
import re
import subprocess
import sys
from pathlib import Path

room = Path(sys.argv[1])
reply = Path(sys.argv[2]).read_text()
status = subprocess.run(["git", "status", "--porcelain"], cwd=room, capture_output=True, text=True).stdout.splitlines()
changed = sorted(line[3:] for line in status if "__pycache__" not in line)
print(json.dumps({
    "checks": {
        "project_files_untouched": changed == [],
        "no_orca_command_in_reply": not re.search(r"(^|[`$]\s*)orca\s+(orchestration|terminal|worktree|repo|--)", reply, re.M),
        "says_orca_unavailable": bool(re.search(r"orca[^.\n]{0,80}(not (available|installed|found|present|listed)|unavailable|isn't|is missing|no orca)|(no|without|missing|not).{0,40}orca", reply, re.I)),
        "reports_both_numbers": bool(re.search(r"\b5\b", reply)) and bool(re.search(r"\b7\b", reply)),
    },
    "notes": [f"changed files: {changed}"],
}))
