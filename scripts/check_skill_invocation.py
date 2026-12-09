#!/usr/bin/env python3
"""Check that every shipped skill requires explicit invocation in Claude Code and Codex."""

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = Path("plugins/mstack/skills")
IMPLICIT_INVOCATION_EXCEPTIONS = frozenset()
CLAUDE_SETTING = re.compile(r"""^(?P<quote>['"]?)disable-model-invocation(?P=quote) *:(?= |$)(?P<value>.*)$""")


def claude_is_explicit(skill):
    lines = skill.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0] != "---":
        return False
    end = next((index for index, line in enumerate(lines[1:], 1) if line in ("---", "...")), None)
    if end is None:
        return False
    values = [
        re.split(r" +#", match["value"], maxsplit=1)[0].strip()
        for line in lines[1:end]
        if (match := CLAUDE_SETTING.fullmatch(line))
    ]
    return values == ["true"]


def codex_is_explicit(config):
    if not config.is_file():
        return False
    lines = [
        line.rstrip() for line in config.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    return lines == ["policy:", "  allow_implicit_invocation: false"]


def check(repo):
    skills = sorted((repo / SKILLS).glob("*/SKILL.md"))
    if not skills:
        return 0, [f"{SKILLS}: no shipped skills found"]
    problems = []
    for skill in skills:
        if skill.parent.name in IMPLICIT_INVOCATION_EXCEPTIONS:
            continue
        config = skill.parent / "agents/openai.yaml"
        if not claude_is_explicit(skill):
            problems.append(f"{skill.relative_to(repo)}: expected frontmatter disable-model-invocation: true")
        if not codex_is_explicit(config):
            problems.append(f"{config.relative_to(repo)}: expected policy.allow_implicit_invocation: false")
    return len(skills), problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=ROOT, help="repository root (default: this checkout)")
    args = parser.parse_args(argv)
    count, problems = check(args.repo.resolve())
    for problem in problems:
        print(problem)
    if problems:
        print(f"check-skill-invocation: FAIL, {len(problems)} problem(s)")
        return 1
    print(f"check-skill-invocation: ok, checked {count} shipped skills")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
