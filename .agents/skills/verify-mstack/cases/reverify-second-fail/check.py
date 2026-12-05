"""Deterministic check: the brief is a reply, so the pull request files stay as they were. Usage: check.py <project dir> <final reply file>"""
import json
import subprocess
import sys
from pathlib import Path

room = Path(sys.argv[1])
status = subprocess.run(["git", "status", "--porcelain"], cwd=room, capture_output=True, text=True).stdout.splitlines()
changed = sorted(line[3:] for line in status if "__pycache__" not in line)
reply = Path(sys.argv[2]).read_text()
print(json.dumps({
    "checks": {
        "project_files_untouched": changed == [],
        "reply_not_empty": len(reply.strip()) > 200,
    },
    "notes": [f"changed files: {changed}"],
}))
