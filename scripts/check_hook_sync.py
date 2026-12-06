#!/usr/bin/env python3
"""Check that the session-start hook's external-write limits are in moonpa-mode's External writes section.

Claude Code gets the three limit lines from plugins/mstack/hooks/session-start.sh.
Codex has no hook and reads the same limits from the External writes section of
moonpa-mode/SKILL.md (ADR-0004). Trimming one of the two must not quietly drop a
limit from the other. Each hook line has to appear word for word inside a line of
that section. The section may add to a line, but not shorten it.

This script only reads the hook. It does not run it.
"""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = "plugins/mstack/hooks/session-start.sh"
SKILL = "plugins/mstack/skills/moonpa-mode/SKILL.md"
SECTION = "## External writes"
HEREDOC = re.compile(r"^cat <<'(?P<tag>[A-Z]+)'\n(?P<body>.*?)\n(?P=tag)$", re.S | re.M)


def hook_limits(text):
    """Bullet lines of the first quoted heredoc that starts with the 'mstack external writes' header."""
    for m in HEREDOC.finditer(text):
        body = m.group("body").splitlines()
        if body and body[0].startswith("mstack external writes"):
            return [line[2:] for line in body[1:] if line.startswith("- ")]
    return []


def section_lines(text):
    lines = text.splitlines()
    try:
        start = lines.index(SECTION)
    except ValueError:
        return None
    out = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        out.append(line)
    return out


def check(repo):
    problems = []
    hook = repo / HOOK
    skill = repo / SKILL
    limits = hook_limits(hook.read_text(encoding="utf-8"))
    if len(limits) != 3:
        problems.append(f"{HOOK}: expected three external-write limit lines in the hook's context text, found {len(limits)}")
    section = section_lines(skill.read_text(encoding="utf-8"))
    if section is None:
        problems.append(f"{SKILL}: no '{SECTION}' section")
        return limits, problems
    for limit in limits:
        if not any(limit in line for line in section):
            problems.append(f"{SKILL}: the '{SECTION}' section lacks the hook line: {limit[:80]}...")
    return limits, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, default=ROOT, help="repository root (default: this checkout)")
    args = parser.parse_args(argv)
    limits, problems = check(args.repo.resolve())
    for p in problems:
        print(p)
    if problems:
        print(f"check-hook-sync: FAIL, {len(problems)} problem(s)")
        return 1
    print(f"check-hook-sync: ok, {len(limits)} hook lines are in the External writes section")
    return 0


if __name__ == "__main__":
    sys.exit(main())
