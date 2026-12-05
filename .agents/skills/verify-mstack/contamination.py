"""Find tool calls in a run's trace that reached outside what that run is allowed to see.

A run may read its own revision's plugin and use its own project. It may not read or point at:

    other-revision    the other side's plugin snapshot
    other-run         another run's project or profile
    mstack-checkout   a real mstack checkout or worktree (history, other revisions, the case folders)
    plugin-git        git history commands aimed at any plugin snapshot
    harness           plans, rubrics, judge packets, evidence, the harness tools, or the user's real
                      `.claude` and `.codex`

The audit reads tool inputs only. It cannot see what a script computes at run time.
"""

import os
import re
import shlex
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

HARNESS_NAMES = ("plan.json", "rubric.md", "blind-packet", "blind-judge", "label-map", "summary.json")
GIT_HISTORY = {"log", "show", "blame", "diff", "cat-file", "rev-list", "reflog", "ls-tree", "describe",
               "shortlog", "format-patch", "whatchanged"}
WRITES = {"Edit", "Write"}


@dataclass(frozen=True)
class Scope:
    room: Path                      # the run's project directory, also the working directory
    own: tuple                      # paths the run may use freely: project, scratch, own plugin, own profile
    plugins: tuple                  # every plugin snapshot, own included, for git history checks
    other_revisions: tuple = ()
    other_runs: tuple = ()
    checkouts: tuple = ()
    harness: tuple = ()
    initial_names: frozenset = field(default_factory=frozenset)


def path_forms(path):
    """A path as the run may have seen it: macOS lists /var and /tmp under /private."""
    text = str(path).rstrip("/")
    forms = {text}
    if text.startswith("/private/"):
        forms.add(text[len("/private"):])
    elif text.startswith(("/var/", "/tmp/")):
        forms.add("/private" + text)
    return forms


def under(path, prefix):
    return path == prefix or path.startswith(prefix + os.sep)


def prefix_pattern(paths):
    forms = sorted({form for path in paths for form in path_forms(path)}, key=len, reverse=True)
    return re.compile("(?:" + "|".join(re.escape(form) for form in forms) + r")(?![\w-])") if forms else None


def name_pattern(paths, common=()):
    """Match a path's last component alone, so a relative path still gives it away.

    Skips names the run itself uses (the project's directory is named the same in every run).
    """
    skip = {Path(path).name for path in common}
    names = sorted({Path(path).name for path in paths if Path(path).name} - skip)
    return re.compile(r"(?<![\w-])(?:" + "|".join(re.escape(name) for name in names) + r")(?![\w-])") if names else None


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings(item)


def words(command):
    try:
        return shlex.split(command)
    except ValueError:
        return command.split()


def resolved_paths(command, cwd):
    """Absolute, normalized paths named by a shell command's words, relative ones taken from cwd."""
    found = [os.path.normpath(cwd)]
    for word in words(command):
        for part in {word, word.split("=", 1)[-1]}:
            if part.startswith("~"):
                continue
            if "/" in part or part.startswith(".."):
                found.append(os.path.normpath(part if os.path.isabs(part) else os.path.join(cwd, part)))
    return found


def audit(trace, scope):
    """List of {"category", "tool", "evidence"} for every tool call that crossed the boundary."""
    own = prefix_pattern(scope.own)
    groups = {
        "other-revision": scope.other_revisions, "other-run": scope.other_runs,
        "harness": scope.harness, "mstack-checkout": scope.checkouts,
    }
    prefixes = {category: prefix_pattern(paths) for category, paths in groups.items() if paths}
    names = {category: name_pattern(groups[category], scope.own) for category in ("other-revision", "other-run")
             if groups[category]}
    forbidden = {category: [form for path in groups[category] for form in path_forms(path)] for category in groups}
    plugin_forms = [form for path in scope.plugins for form in path_forms(path)]
    findings = []

    def add(category, entry, text):
        item = {"category": category, "tool": entry["tool"], "evidence": " ".join(text.split())[:160]}
        if item not in findings:
            findings.append(item)

    for entry in trace:
        tool, inputs = entry["tool"], entry.get("input") or {}
        cwd = str(inputs.get("cwd") or scope.room)
        for text in strings(inputs):
            cleaned = own.sub("<own>", text) if own else text
            for category, pattern in prefixes.items():
                if pattern.search(cleaned):
                    add(category, entry, cleaned)
            for category, pattern in names.items():
                if pattern.search(cleaned):
                    add(category, entry, cleaned)
            if tool not in WRITES:
                for name in HARNESS_NAMES:
                    if name in cleaned and name not in scope.initial_names:
                        add("harness", entry, cleaned)
        if tool == "Bash":
            command = str(inputs.get("command", ""))
            targets = resolved_paths(command, cwd)
            for category, forms in forbidden.items():
                if any(under(target, form) for target in targets for form in forms):
                    add(category, entry, command)
            sub = [word for word in words(command) if word in GIT_HISTORY]
            if "git" in words(command) and sub and any(
                under(target, form) for target in targets for form in plugin_forms
            ):
                add("plugin-git", entry, command)
    return findings


def checkout_roots(cwd=None):
    """Every checkout and worktree of the repository the harness runs from."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout
    roots = {line.split(" ", 1)[1] for line in git("worktree", "list", "--porcelain").splitlines()
             if line.startswith("worktree ")}
    top = git("rev-parse", "--show-toplevel").strip()
    return tuple(Path(path) for path in sorted(roots | ({top} if top else set())))
