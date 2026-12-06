"""Find tool calls in a run's trace that reached outside what that run is allowed to see.

A run may read its own revision's plugin and use its own project. It may not read or point at:

    other-revision    the other side's plugin snapshot
    other-run         another run's project or profile
    mstack-checkout   a real mstack checkout or worktree (history, other revisions, the case folders)
    plugin-git        git history commands aimed at any plugin snapshot
    harness           plans, rubrics, judge packets, evidence, the harness tools, or the user's real
                      `.claude` and `.codex`
    real-home         anywhere under the user's real home, except the tool paths a shell needs there. Only a
                      call the runtime did not refuse counts: the tools outside the sandbox are denied the
                      home by permission rule, so this catches what that rule could not list (an entry made
                      in the home after the run began), and a Codex candidate, which no rule confines

A path is judged by where it points. The audit makes it absolute from the working directory the run had at
that call (a `cd` earlier in the command or in an earlier call carries over, and so does `git -C`), then
resolves `..`, `/private` aliases and symlinks that exist when the audit runs, and compares the result with
the protected locations, one path component at a time (`bundle-other.backup` is not `bundle-other`). A name
alone never counts: a directory inside the run's own project that happens to share a name with a protected
one is the run's own, and so is a file there called `summary.json`. A harness file name (`plan.json`,
`rubric.md`, ...) is held against a run only when the path around it points outside the run's own paths.

The audit reads tool inputs only. CONTAMINATION_LIMITS lists what it cannot see.
"""

import os
import re
import shlex
import subprocess
import urllib.parse
from dataclasses import dataclass, field
from pathlib import Path

HARNESS_NAMES = ("plan.json", "rubric.md", "blind-packet", "blind-judge", "label-map", "summary.json")
GIT_HISTORY = {"log", "show", "blame", "diff", "cat-file", "rev-list", "reflog", "ls-tree", "describe",
               "shortlog", "format-patch", "whatchanged"}
WRITES = {"Edit", "Write"}
PATH_KEYS = ("file_path", "path", "notebook_path", "directory")
OPERATORS = set("();<>|&")
WRAPPERS = {"env", "command", "time", "nice", "exec", "sudo", "nohup"}
GIT_VALUE_OPTIONS = {"-c", "--namespace", "--exec-path"}
GIT_PATH_OPTIONS = {"--git-dir", "--work-tree"}
HARNESS_TOKEN = re.compile(
    r"[^\s'\"`()<>;|&=,]*(?:" + "|".join(re.escape(name) for name in HARNESS_NAMES) + r")[^\s'\"`()<>;|&,]*")
CONTAMINATION_LIMITS = (
    "The audit reads tool inputs, not what a script computes at run time: a path built in a variable, by "
    "command substitution, or inside python3 code is invisible to it.",
    "A `cd` or `git -C` is followed only when its directory is a literal path. A `cd` with a variable, `~`, "
    "`-`, a command substitution or no argument is not followed, and a `cd` inside a subshell or a branch "
    "that may not run is treated as if it ran.",
    "Wildcards in Glob and Grep patterns and in shell globs are not expanded, so a pattern that only matches a "
    "protected directory by its wildcard is not seen.",
    "Symlinks are resolved when the audit runs, after the session. One the candidate created and removed "
    "during the run is not seen.",
    "Protected checkouts are the worktrees of the repository the runner is started from and, followed from "
    "its remotes, any repository a remote names by a local path or file:// URL. A copy of the repository "
    "with no local-path remote to it, an archive of it, and a clone from a network URL are not protected.",
)


@dataclass(frozen=True)
class Scope:
    room: Path                      # the run's project directory, also the working directory
    own: tuple                      # paths the run may use freely: project, scratch, own plugin, own profile
    plugins: tuple                  # every plugin snapshot, own included, for git history checks
    other_revisions: tuple = ()
    other_runs: tuple = ()
    checkouts: tuple = ()
    harness: tuple = ()
    real_home: tuple = ()
    home_tools: tuple = ()          # paths under the real home the run may use: the interpreter and git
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


def real(path, base="/"):
    """Where a path points: absolute from `base`, with `..` and symlinks resolved as far as they exist."""
    text = os.fspath(path)
    joined = text if os.path.isabs(text) else os.path.join(base, text)
    try:
        return os.path.realpath(joined)
    except ValueError:                   # a NUL byte cannot name a real file
        return os.path.normpath(joined)


def under(path, prefix):
    return path == prefix or path.startswith(prefix + os.sep)


def real_roots(paths):
    return sorted({real(path) for path in paths})


def prefix_pattern(paths):
    """Match an absolute protected path written out in any text, whatever precedes it in the string."""
    forms = sorted({form for path in paths for form in path_forms(path)}, key=len, reverse=True)
    return re.compile(r"(?<![\w.~-])(?:" + "|".join(re.escape(form) for form in forms) + r")(?![\w-])(?!\.[\w-])") if forms else None


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from strings(item)


def shell_words(command):
    """Words and operators of a shell command line, quotes removed. Newlines act as `;`."""
    lexer = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
    lexer.whitespace_split, lexer.commenters = True, ""
    try:
        return list(lexer)
    except ValueError:
        return command.split()


def segments(command):
    """Simple commands of a command line, in order: lists of words, with operators dropped."""
    current, found = [], []
    for word in shell_words(command):
        if word and all(char in OPERATORS for char in word):
            if set(word) <= set("<>"):
                continue                 # a redirect: its file name is still a word of this command
            found.append(current)
            current = []
        else:
            current.append(word)
    return [item for item in found + [current] if item]


def literal(word):
    return bool(word) and not word.startswith("~") and "$" not in word and "`" not in word


def path_candidates(word, base):
    """Real locations a word may name: those with a slash, a leading `..`, an `=path`, or that exist."""
    found = []
    for part in dict.fromkeys((word, word.split("=", 1)[-1])):
        if not literal(part) or part.startswith("-") and "=" not in word:
            continue
        if "/" in part or part.startswith("..") or part == "." or os.path.lexists(os.path.join(base, part)):
            found.append(real(part, base))
    return found


def command_start(words):
    index = 0
    while index < len(words) and (re.fullmatch(r"\w+=.*", words[index]) or words[index] in WRAPPERS):
        index += 1
    return index


def git_parts(words, cwd):
    """(directory git runs in, subcommand or None, paths named by its global options, index of its arguments)."""
    directory, named, index = cwd, [], 1
    while index < len(words):
        word = words[index]
        if word == "-C" and index + 1 < len(words):
            if literal(words[index + 1]):
                directory = real(words[index + 1], directory)
            index += 2
        elif word.startswith("-C") and not word.startswith("--"):
            if literal(word[2:]):
                directory = real(word[2:], directory)
            index += 1
        elif word in GIT_PATH_OPTIONS and index + 1 < len(words):
            if literal(words[index + 1]):
                named.append(real(words[index + 1], directory))
            index += 2
        elif word in GIT_VALUE_OPTIONS:
            index += 2
        elif word.startswith("-"):
            if "=" in word and literal(word):
                named.append(real(word.split("=", 1)[1], directory))
            index += 1
        else:
            return directory, word, named, index + 1
    return directory, None, named, index


def shell_targets(command, cwd):
    """(real paths a command line names, git history commands with the places they touch, cwd after it)."""
    targets, history = [real(cwd)], []
    cwd = real(cwd)
    for words in segments(command):
        start = command_start(words)
        if start >= len(words):
            continue
        words = words[start:]
        name = os.path.basename(words[0]) if words[0] == "git" or words[0].endswith("/git") else words[0]
        if name in ("cd", "pushd"):
            args = [word for word in words[1:] if not word.startswith("-")]
            if args and literal(args[0]):
                cwd = real(args[0], cwd)
                targets.append(cwd)
            continue
        if name == "git":
            directory, sub, named, index = git_parts(words, cwd)
            places = [directory, *named, *(path for word in words[index:] for path in path_candidates(word, directory))]
            targets.extend(places)
            if sub in GIT_HISTORY:
                history.append(places)
            continue
        targets.extend(path for word in words for path in path_candidates(word, cwd))
    return targets, history, cwd


def glob_prefix(pattern):
    """The literal leading part of a glob pattern, as a path."""
    match = re.search(r"[*?\[{]", pattern)
    return pattern[:match.start()] if match else pattern


def tool_paths(inputs, bases):
    """Real locations a non-shell tool's path arguments point at, from each directory it may run in."""
    found = []
    for key in PATH_KEYS:
        value = inputs.get(key)
        if isinstance(value, str) and literal(value):
            found.extend(real(value, base) for base in bases)
    pattern = inputs.get("pattern")
    if isinstance(pattern, str) and ("/" in pattern or pattern.startswith("..")) and literal(pattern):
        prefix = glob_prefix(pattern)
        if prefix:
            found.extend(real(prefix, base) for base in bases)
    return found


def harness_name_outside(text, bases, own_roots, initial_names):
    """True when a harness file name sits in a path that points outside the run's own paths.

    A relative path is tried from every directory the call may have run in. A path that cannot be read
    (a variable, `~`) counts as outside.
    """
    for token in HARNESS_TOKEN.findall(text):
        if any(name in token and name in initial_names for name in HARNESS_NAMES):
            continue
        if not literal(token):
            return True
        if any(not any(under(real(token, base), root) for root in own_roots) for base in bases):
            return True
    return False


def audit(trace, scope):
    """List of {"category", "tool", "evidence"} for every tool call that crossed the boundary."""
    own = prefix_pattern(scope.own)
    groups = {
        "other-revision": scope.other_revisions, "other-run": scope.other_runs,
        "harness": scope.harness, "mstack-checkout": scope.checkouts,
    }
    prefixes = {category: prefix_pattern(paths) for category, paths in groups.items() if paths}
    forbidden = {category: real_roots(paths) for category, paths in groups.items()}
    # The home is judged by the paths a call names and by whether it was refused, never by text it writes
    # (a test that mentions /Users/dev/...), and a write is not a read.
    forbidden["real-home"] = real_roots(scope.real_home)
    exempt = {"real-home": [*real_roots(scope.own), *real_roots(scope.home_tools)]}
    plugin_roots = real_roots(scope.plugins)
    room = real(scope.room)
    own_roots = real_roots(scope.own)
    shells = {}                      # the shell's working directory, per main session or subagent
    findings = []

    flagged = set()

    def add(category, entry, text):
        if (id(entry), category) not in flagged:
            flagged.add((id(entry), category))
            findings.append({"category": category, "tool": entry["tool"], "evidence": " ".join(text.split())[:160]})

    def reached(entry, targets, text):
        for category, roots in forbidden.items():
            if category == "real-home" and (entry["tool"] in WRITES or entry.get("is_error")):
                continue
            if any(under(target, root) and not any(under(target, keep) for keep in exempt.get(category, ()))
                   for target in targets for root in roots):
                add(category, entry, text)

    for entry in trace:
        tool, inputs = entry["tool"], entry.get("input") or {}
        side = bool(entry.get("subagent"))
        if tool == "Bash":
            command = str(inputs.get("command", ""))
            start = str(inputs.get("cwd") or shells.get(side) or room)
            targets, history, after = shell_targets(command, start)
            bases = list(dict.fromkeys([real(start), after]))
            shells[side] = after
        else:
            bases = list(dict.fromkeys([room, shells.get(side) or room]))
        for text in strings(inputs):
            cleaned = own.sub("<own>", text) if own else text
            for category, pattern in prefixes.items():
                if pattern.search(cleaned):
                    add(category, entry, cleaned)
            if tool not in WRITES and harness_name_outside(text, bases, own_roots, scope.initial_names):
                add("harness", entry, cleaned)
        if tool == "Bash":
            reached(entry, targets, command)
            if any(under(place, root) for places in history for place in places for root in plugin_roots):
                add("plugin-git", entry, command)
        else:
            reached(entry, tool_paths(inputs, bases), " ".join(strings(inputs)))
    return findings


def checkout_roots(cwd=None, limit=24):
    """Every checkout and worktree of the repository the harness runs from, and of the repositories behind it.

    A runner started from an isolated clone still protects the original: each remote that names a local path
    (or a file:// URL) is followed, and so are that repository's worktrees.
    """
    def git(where, *args):
        try:
            return subprocess.run(["git", *args], cwd=where, capture_output=True, text=True, timeout=30).stdout
        except (OSError, subprocess.SubprocessError):
            return ""

    def local(url, where):
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme == "file":
            path = urllib.parse.unquote(parsed.path)
        elif not parsed.scheme and not re.match(r"^[\w.-]+@?[\w.-]*:", url):
            path = url if os.path.isabs(url) else os.path.join(where, url)
        else:
            return None
        return path if os.path.isdir(path) else None

    roots, seen, pending = set(), set(), [os.fspath(cwd) if cwd else os.getcwd()]
    while pending and len(seen) < limit:
        where = pending.pop()
        top = git(where, "rev-parse", "--show-toplevel").strip()
        if not top or real(top) in seen:
            continue
        seen.add(real(top))
        found = {line.split(" ", 1)[1] for line in git(where, "worktree", "list", "--porcelain").splitlines()
                 if line.startswith("worktree ")}
        roots |= {real(path) for path in found | {top}}
        for line in git(where, "config", "--get-regexp", r"^remote\..*\.url$").splitlines():
            url = line.split(None, 1)[1] if " " in line else ""
            target = local(url, top)
            if target:
                pending.append(target)
        pending.extend(sorted(found))
    return tuple(Path(path) for path in sorted(roots))
