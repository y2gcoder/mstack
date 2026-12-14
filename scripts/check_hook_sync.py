#!/usr/bin/env python3
"""Check the external action table against the session hook and entry skill."""

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = "plugins/mstack/hooks/session-start.sh"
SKILL = "plugins/mstack/skills/moonpa-mode/SKILL.md"
SECTION = "## External writes"
TABLE = "plugins/mstack/skills/mstack/references/external-actions.md"
STAGES = {"Proceed", "After approval", "Only on explicit request"}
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


def stage_limits(text):
    """Read the default-stage table at the top of the reference."""
    preamble = text.split("\n## ", 1)[0]
    rows = []
    for line in preamble.splitlines():
        if not line.startswith("|"):
            continue
        columns = [part.strip() for part in line.strip("|").split("|")]
        if len(columns) == 2 and columns[0] in STAGES and columns[1]:
            rows.append(tuple(columns))
    if len(rows) != len(STAGES) or {stage for stage, _ in rows} != STAGES:
        raise ValueError(f"{TABLE}: expected one row per default stage")
    return [f"**{stage}.** {actions}" for stage, actions in rows]


def check(repo):
    try:
        expected = stage_limits((repo / TABLE).read_text(encoding="utf-8"))
    except ValueError as exc:
        return [str(exc)]

    limits = hook_limits((repo / HOOK).read_text(encoding="utf-8"))
    section = section_lines((repo / SKILL).read_text(encoding="utf-8"))
    problems = []
    if len(limits) != 4:
        problems.append(f"{HOOK}: expected four external-write limit lines, found {len(limits)}")
    if section is None:
        problems.append(f"{SKILL}: no '{SECTION}' section")
        return problems
    skill_limits = [line[2:] for line in section if line.startswith("- ")]
    for path, summary in ((HOOK, limits), (SKILL, skill_limits)):
        actual = [line for line in summary if line.startswith("**")]
        if actual != expected:
            for line in expected:
                if line not in actual:
                    problems.append(f"{path}: missing default stage from {TABLE}: {line}")
            for line in actual:
                if line not in expected:
                    problems.append(f"{path}: unexpected default stage: {line}")
            if set(actual) == set(expected):
                problems.append(f"{path}: default stages must appear once in table order")
    if skill_limits != limits:
        for line in limits:
            if line not in skill_limits:
                problems.append(f"{SKILL}: the '{SECTION}' section lacks the hook line: {line}")
        if set(limits) == set(skill_limits):
            problems.append(f"{SKILL}: limits must appear once in hook order")
        elif all(line in skill_limits for line in limits):
            problems.append(f"{SKILL}: the '{SECTION}' section has extra limit lines")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, default=ROOT, help="repository root (default: this checkout)")
    args = parser.parse_args(argv)
    problems = check(args.repo.resolve())
    for p in problems:
        print(p)
    if problems:
        print(f"check-hook-sync: FAIL, {len(problems)} problem(s)")
        return 1
    print("check-hook-sync: ok, the table, hook and skill agree")
    return 0


if __name__ == "__main__":
    sys.exit(main())
