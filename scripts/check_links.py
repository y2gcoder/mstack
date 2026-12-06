#!/usr/bin/env python3
"""Check that relative Markdown links under plugins/mstack/skills point at a file and a heading that exist.

Moving a section between reference files breaks links that nothing else
notices, and the bundled pstack files point at mstack headings such as
model-profiles.md#worker-kickoff and project-adapter.md#slots, which the
bundle cannot be edited to follow (ADR-0003). Run it before a change that
moves or renames a reference file or heading.

Links inside fenced code blocks and external links (a URL scheme) are skipped.
A link into a non-Markdown file is checked for the file only.
"""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SCAN = "plugins/mstack/skills"
LINK = re.compile(r"(?<!\!)\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^ {0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def slug(heading):
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = text.replace("`", "").replace("*", "").replace("<", "").replace(">", "").lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.strip().replace(" ", "-")


def headings(path, cache):
    if path in cache:
        return cache[path]
    seen = {}
    anchors = set()
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = HEADING.match(line)
        if not m:
            continue
        base = slug(m.group(2))
        n = seen.get(base, 0)
        seen[base] = n + 1
        anchors.add(base if n == 0 else f"{base}-{n}")
    cache[path] = anchors
    return anchors


def links(path):
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        stripped = re.sub(r"`[^`]*`", lambda m: " " * len(m.group(0)), line)
        for m in LINK.finditer(stripped):
            yield number, m.group(1)


def check(repo, scan):
    base = (repo / scan).resolve()
    problems = []
    cache = {}
    count = 0
    for path in sorted(base.rglob("*.md")):
        for number, target in links(path):
            if SCHEME.match(target):
                continue
            count += 1
            where = f"{path.relative_to(repo)}:{number}"
            file_part, _, fragment = target.partition("#")
            dest = path if not file_part else (path.parent / unquote(file_part)).resolve()
            if not dest.exists():
                problems.append(f"{where}: {target}: no such file {dest.relative_to(repo) if dest.is_relative_to(repo) else dest}")
                continue
            if fragment and dest.is_file() and dest.suffix == ".md":
                if unquote(fragment).lower() not in headings(dest, cache):
                    problems.append(f"{where}: {target}: no heading #{fragment} in {dest.relative_to(repo)}")
    return count, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--repo", type=Path, default=ROOT, help="repository root (default: this checkout)")
    parser.add_argument("--scan", default=DEFAULT_SCAN, help="directory under the repository to scan")
    args = parser.parse_args(argv)
    count, problems = check(args.repo.resolve(), args.scan)
    for p in problems:
        print(p)
    if problems:
        print(f"check-links: FAIL, {len(problems)} broken of {count} relative links")
        return 1
    print(f"check-links: ok, {count} relative links")
    return 0


if __name__ == "__main__":
    sys.exit(main())
