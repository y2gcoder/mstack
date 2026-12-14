#!/usr/bin/env python3
"""Require a verification case or a reason when a PR changes an external-write rule."""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from check_hook_sync import HOOK, SKILL, TABLE

RULES = {HOOK, SKILL, TABLE}
CASES = ".agents/skills/verify-mstack/cases/"
WAIVER = re.compile(r"^Verify-case: none — [^\S\r\n]*\S[^\r\n]*$", re.MULTILINE)


def missing_cases(diff, body):
    """Return affected rule files from a NUL-delimited git name-status diff."""
    if WAIVER.search(body.replace("\r\n", "\n")):
        return []
    fields = diff.rstrip("\0").split("\0") if diff else []
    changed = list(zip(fields[::2], fields[1::2], strict=True))
    if any(status != "D" and path.startswith(CASES) for status, path in changed):
        return []
    return sorted({path for _, path in changed} & RULES)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--event", type=Path, help="GitHub pull_request event JSON")
    source.add_argument("--base", help="base revision for a local check")
    parser.add_argument("--head", help="head revision for a local check (default: HEAD)")
    parser.add_argument("--body-file", type=Path, help="PR body for a local check")
    args = parser.parse_args(argv)
    if (args.head or args.body_file) and not args.base:
        parser.error("--head and --body-file require --base")

    event = args.event
    if not args.base and not event and os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
        event_path = os.environ.get("GITHUB_EVENT_PATH")
        if not event_path:
            parser.error("GITHUB_EVENT_PATH is required for pull_request")
        event = Path(event_path)

    try:
        if event:
            pr = json.loads(event.read_text(encoding="utf-8"))["pull_request"]
            base, head, body = pr["base"]["sha"], pr["head"]["sha"], pr["body"] or ""
        elif args.base:
            base, head = args.base, args.head or "HEAD"
            body = args.body_file.read_text(encoding="utf-8") if args.body_file else ""
        else:
            print("check-rule-case: skipped (no pull request or --base)")
            return 0

        diff = subprocess.check_output([
            "git", "diff", "--name-status", "--no-renames", "-z",
            "--end-of-options", f"{base}...{head}", "--",
        ]).decode("utf-8", errors="surrogateescape")
        missing = missing_cases(diff, body)
    except (OSError, KeyError, ValueError, TypeError, AttributeError, subprocess.CalledProcessError) as exc:
        print(f"check-rule-case: could not read PR diff or body ({type(exc).__name__})", file=sys.stderr)
        return 1

    if missing:
        print("check-rule-case: FAIL, external-write rules changed without a verification case:")
        for path in missing:
            print(f"  {path}")
        print(f"Update a case under {CASES} or add 'Verify-case: none — <reason>' to the PR body.")
        return 1
    print("check-rule-case: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
