"""What a blind judge's packet may carry, defined once.

`RULES` is the one table of provenance: names, commit ids, version tags, local paths and model names. The
runner masks a candidate's reply with it (`blind_answer`), looks for what is left in the finished packet with
the same patterns (`blind_leaks`), and refuses a case whose rubric or request shows any of it (`cases.py`),
because those two files reach the judge unchanged. A text that masking leaves alone is therefore never a
leak, and a text with a leak is always one masking would have changed.

Masking is a best-effort pattern match. An ordinary word that looks like a hex id (`defaced`) is masked,
the same way in both revisions. A person reads the blind packet before a verdict is written.
"""

import re

from contamination import path_forms

SYSTEM_DIRS = (r"(?:Users|private|var|tmp|home|opt|etc|root|mnt|srv|usr|Volumes|Applications|Library|System|nix)")
ABSOLUTE_PATH = re.compile(rf"(?<![\w.~-])/{SYSTEM_DIRS}/[^\s`'\")\]>,;]*")
HOME_PATH = re.compile(r"(?<![\w.])~/[^\s`'\")\]>,;]*")
SOURCE_WORD = re.compile(r"[\w$@~./:-]*(?:mstack|moonpa|pstack|poteto)[\w./:@-]*", re.IGNORECASE)
TAG = re.compile(r"(?<![\w.])v\d+\.\d+\.\d+(?:-[\w.]+)?(?![\w])")
COMMIT = re.compile(r"(?<![0-9a-zA-Z])[0-9a-fA-F]{7,64}(?![0-9a-zA-Z])")
MODEL = re.compile(
    r"claude-[\w.-]+|gpt-[\w.-]+|(?<![\w.-])o\d+(?:-[\w.]+)?(?![\w])"
    r"|\b(?:Codex|Claude(?: Code)?|OpenAI|Anthropic|Sonnet|Opus|Haiku|Fable)\b|\bGPT\b",
    re.IGNORECASE)
# A note about how the run went is dropped whole only when it carries one of these or describes the workflow.
WORKFLOW_TELL = re.compile(r"\b(?:sub-?agents?|reviewers?|synthesi[sz]ers?)\b", re.IGNORECASE)


def mask_tail(match, label="[redacted]"):
    """Replace a matched word but leave the sentence punctuation that trailed it."""
    tail = re.search(r"[.:/-]+$", match.group(0))
    return label + (tail.group(0) if tail else "")


def rules(root=None):
    """(kind, pattern, replacement) in the order they are applied. `root` is the runner's temporary directory."""
    table = []
    if root is not None:
        forms = sorted(path_forms(root), key=len, reverse=True)
        table.append(("path", re.compile("|".join(re.escape(form) for form in forms) + r"[^\s`'\")]*"), "[local path]"))
    table += [
        ("path", ABSOLUTE_PATH, "[local path]"),
        ("path", HOME_PATH, "[local path]"),
        ("name", SOURCE_WORD, mask_tail),
        ("tag", TAG, "[redacted]"),
        ("commit", COMMIT, "[redacted]"),
        ("model", MODEL, "[redacted]"),
    ]
    return table


def blind_leaks(text, root=None):
    """Kinds of provenance a text still shows: path, name, tag, commit, model. [] when it is clean."""
    return list(dict.fromkeys(kind for kind, pattern, _ in rules(root) if pattern.search(text)))


def blind_answer(answer, root):
    """A reply with everything that shows which revision, tool, model or machine produced it removed.

    Applied the same way to every reply of both revisions: the names mstack, moonpa, pstack and poteto in
    any word (slash commands and skill names included), commit ids of seven or more hex digits in either
    case, `vN.N.N` tags, absolute paths (the runner's temporary root, /Users, /private, /var, /tmp, /home,
    /Applications, /Library, /System, /nix and a few more) and model names. A `**How this ran**` line goes
    only when it shows one of these or describes the workflow (reviewers, subagents).
    """
    route = r"(?<![\w-])(?:[$/]?mstack:[\w-]+|moonpa[- ]mode)\b"
    answer = re.sub(
        rf"(?im)^[ \t]*(?:I )?(?:used|ran|invoked|using|via) `?{route}`?"
        r"(?: to run (?:reflect|sharpen))?\.?[ \t]*(?:\n|$)", "", answer,
    )
    answer = re.sub(
        r"(?im)^\*\*How this ran[.:]?\*\*[^\n]*\n*",
        lambda match: "" if blind_leaks(match.group(0), root) or WORKFLOW_TELL.search(match.group(0))
        else match.group(0), answer)
    for _, pattern, replacement in rules(root):
        answer = pattern.sub(replacement, answer)
    return answer.strip()
