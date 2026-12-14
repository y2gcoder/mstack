"""Update the budget in an mstack model profile."""

import argparse
from pathlib import Path
import re
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "mstack/scripts"))
from model_profile_file import rewrite_profile


BUDGET_LINE = re.compile(rb"[ \t]*#[ \t]*budget[ \t]*:")


def update_budget(profile, budget):
    def edit(contents):
        other_lines = [line for line in contents.splitlines(keepends=True) if not BUDGET_LINE.match(line)]
        return f"# budget: {budget}\n".encode("ascii") + b"".join(other_lines)

    return rewrite_profile(profile, edit, create=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("budget", choices=("large", "medium", "small"))
    args = parser.parse_args()
    try:
        changed = update_budget(args.profile, args.budget)
    except OSError as error:
        parser.exit(1, f"Budget update failed: {error}\n")
    print(f"{'Saved' if changed else 'Already using'} budget {args.budget}.")


if __name__ == "__main__":
    main()
