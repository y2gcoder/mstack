"""Update the budget in an mstack model profile."""

import argparse
import os
from pathlib import Path
import re
import stat
import tempfile


BUDGET_LINE = re.compile(rb"[ \t]*#[ \t]*budget[ \t]*:")


def read_profile(profile):
    try:
        with profile.open("rb") as file:
            return file.read(), stat.S_IMODE(os.fstat(file.fileno()).st_mode)
    except FileNotFoundError:
        return None, None


def update_budget(profile, budget):
    profile = profile.resolve()
    original, mode = read_profile(profile)
    other_lines = [
        line for line in (original or b"").splitlines(keepends=True)
        if not BUDGET_LINE.match(line)
    ]
    updated = f"# budget: {budget}\n".encode("ascii") + b"".join(other_lines)
    if updated == original:
        return False

    profile.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=profile.parent, delete=False) as file:
        staged = Path(file.name)
        try:
            file.write(updated)
            file.close()
            if mode is not None:
                staged.chmod(mode)
            if read_profile(profile) != (original, mode):
                raise OSError("profile changed during the update")
            staged.replace(profile)
        finally:
            staged.unlink(missing_ok=True)
    return True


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
