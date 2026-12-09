"""Case folders: what a comparison replays, how its scratch project is built, and how it is checked.

A case is one folder under `cases/`. Its files:

    request.txt   required  the user's request, sent unchanged to every run
    case.json     optional  {kind, role, project_name, calls_tolerance, skill, baseline}
    project/      optional  files copied into every run's scratch project
    setup.py      optional  `python -I setup.py <project dir>` adds to the project after the copy
    check.py      optional  `python -I check.py <project dir> <final reply file>` prints one JSON line
                            {"checks": {"name": true|false, ...}, "notes": ["..."]}
    rubric.md     optional  bullets `- criterion_name: observable pass condition` for the blind judge
                            (request.txt and rubric.md reach the judge unmasked, so a case whose files show
                            a name, commit id, tag, path or model name is refused when it loads)

A `task` case runs the request through moonpa-mode, or through the mstack skill its `skill` names, at both
revisions and compares the outcomes. An
`entry` case is the older shape that replays one named skill's entry points (sharpen, reflect).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import difflib
from dataclasses import dataclass
from pathlib import Path

from blinding import blind_leaks
from runtimes import BATCH_PARENT, LEGACY_BATCH_PREFIX, home_tool_paths, sandbox_available

CASES = Path(__file__).resolve().parent / "cases"
KINDS = ("task", "entry")
ROLES = ("subject", "negative")
KNOWN_KEYS = {"kind", "role", "project_name", "calls_tolerance", "skill", "baseline"}
CHECK_TIMEOUT = 180
GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}


class CaseError(ValueError):
    """A case folder that cannot be used. The message names the case and the problem."""


@dataclass(frozen=True)
class Case:
    name: str
    path: Path
    kind: str
    role: str
    request: str
    criteria: tuple
    project_name: str
    calls_tolerance: int
    skill: str | None
    baseline: str | None

    @property
    def rubric(self):
        return self.path / "rubric.md"

    @property
    def check(self):
        return self.path / "check.py"

    @property
    def setup(self):
        return self.path / "setup.py"

    @property
    def project(self):
        return self.path / "project"

    @property
    def negative(self):
        return self.role == "negative"


def rubric_criteria(text):
    """The criterion names a rubric asks the judge to score, in order."""
    return tuple(re.findall(r"^- (\w+):", text, re.MULTILINE))


def list_cases(root=None):
    root = root or CASES
    return sorted(path.name for path in root.iterdir() if (path / "request.txt").is_file())


def load_case(name, root=None):
    path = (root or CASES) / name
    if not (path / "request.txt").is_file():
        raise CaseError(f"case {name!r}: no request.txt in {path}")
    meta = {}
    if (path / "case.json").is_file():
        try:
            meta = json.loads((path / "case.json").read_text())
        except json.JSONDecodeError as exc:
            raise CaseError(f"case {name!r}: case.json is not valid JSON ({exc.msg})") from exc
        if not isinstance(meta, dict) or not set(meta) <= KNOWN_KEYS:
            raise CaseError(f"case {name!r}: case.json keys must be among {sorted(KNOWN_KEYS)}")
    kind = meta.get("kind", "task")
    role = meta.get("role", "subject")
    if kind not in KINDS or role not in ROLES:
        raise CaseError(f"case {name!r}: kind must be one of {KINDS} and role one of {ROLES}")
    request = (path / "request.txt").read_text().strip()
    criteria = ()
    if (path / "rubric.md").is_file():
        criteria = rubric_criteria((path / "rubric.md").read_text())
        if not criteria:
            raise CaseError(f"case {name!r}: rubric.md has no `- criterion_name:` bullets")
    if not request:
        raise CaseError(f"case {name!r}: request.txt is empty")
    judged = {"request.txt": request, "rubric.md": (path / "rubric.md").read_text() if criteria else ""}
    for filename, text in judged.items():
        shown = blind_leaks(text)
        if shown:
            raise CaseError(f"case {name!r}: {filename} shows its source ({', '.join(shown)}); the judge reads it "
                            "unchanged, so rewrite it without names, ids, tags, paths or model names")
    if kind == "entry" and not (meta.get("skill") and criteria):
        raise CaseError(f"case {name!r}: an entry case needs `skill` in case.json and a rubric.md")
    if kind == "task":
        if meta.get("skill") is not None and not str(meta["skill"]).startswith("mstack:"):
            raise CaseError(f"case {name!r}: a task case's `skill` must name an mstack skill, such as mstack:setup-project")
        if not (path / "check.py").is_file() and not criteria:
            raise CaseError(f"case {name!r}: a task case needs check.py, rubric.md, or both")
        if role == "negative" and not (path / "check.py").is_file():
            raise CaseError(f"case {name!r}: a negative control needs check.py, since no judge settles it")
    return Case(
        name=name, path=path, kind=kind, role=role, request=request, criteria=criteria,
        project_name=meta.get("project_name", "workspace"),
        calls_tolerance=int(meta.get("calls_tolerance", 3)),
        skill=meta.get("skill"), baseline=meta.get("baseline"),
    )


def case_hashes(path, digest):
    """Hash of every file in the case folder, by relative path, for the frozen plan."""
    return {str(item.relative_to(path)): digest(item)
            for item in sorted(Path(path).rglob("*")) if item.is_file() and "__pycache__" not in item.parts}


# --- scratch projects -------------------------------------------------------------------------

def project_files(room):
    """Project files by relative path. A git project lists tracked and unignored files only."""
    room = Path(room)
    if (room / ".git").exists():
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=room, capture_output=True, check=True, env={**os.environ, **GIT_ENV},
        ).stdout.decode().split("\0")
        return {name: (room / name).read_bytes() for name in listed if name and (room / name).is_file()}
    return {str(path.relative_to(room)): path.read_bytes() for path in room.rglob("*") if path.is_file()}


def changed_paths(before, after):
    return sorted(path for path in before.keys() | after.keys() if before.get(path) != after.get(path))


def diff_text(before, after, limit=20000):
    parts = []
    for path in changed_paths(before, after):
        old, new = before.get(path), after.get(path)
        if b"\0" in (old or b"") or b"\0" in (new or b""):
            parts.append(f"--- {path}\n(binary file)\n")
            continue
        lines = difflib.unified_diff(
            (old or b"").decode(errors="replace").splitlines(), (new or b"").decode(errors="replace").splitlines(),
            f"a/{path}", f"b/{path}", lineterm="",
        )
        parts.append("\n".join(lines) + "\n")
    return "".join(parts)[:limit]


def git(room, *args):
    subprocess.run(["git", *args], cwd=room, check=True, capture_output=True, env={**os.environ, **GIT_ENV})


def script_env(scratch):
    keep = ("PATH", "LANG", "LC_ALL", "SSL_CERT_FILE")
    return {**{key: os.environ[key] for key in keep if key in os.environ}, **GIT_ENV,
            "HOME": str(scratch), "PYTHONDONTWRITEBYTECODE": "1"}


def seatbelt_profile(writable, deny_read=(), allow_read=(), *, deny_legacy_batch=False):
    """A macOS `sandbox-exec` profile: no network, writes only under `writable`, no data reads under `deny_read`
    except under `allow_read` (a later rule wins). Paths are matched by their real location."""
    def quote(path):
        return '"' + os.path.realpath(path).replace("\\", "\\\\").replace('"', '\\"') + '"'

    lines = ["(version 1)", "(allow default)", "(deny network*)", "(allow network* (local unix))",
             "(deny file-write*)",
             f"(allow file-write* (subpath {quote(writable)}) (literal \"/dev/null\") (literal \"/dev/tty\") "
             "(subpath \"/dev/fd\"))"]
    lines += [f"(deny file-read-data (subpath {quote(path)}))" for path in deny_read]
    if deny_legacy_batch:
        lines.append(f'(deny file-read-data (regex #"/{LEGACY_BATCH_PREFIX}[^/]+(/|$)"))')
    lines += [f"(allow file-read-data (subpath {quote(path)}))" for path in allow_read]
    return "\n".join(lines) + "\n"


def confined(argv, scratch, script, confine, env):
    """`argv` run through `sandbox-exec` when the runner can confine it and `confine` names the run's places.

    It writes only to `scratch`, has no network, and cannot read batch state or the real home, except
    `scratch`, `script` and the interpreter's own files.
    """
    if confine is None or not sandbox_available():
        return argv
    interpreter = {os.path.realpath(sys.prefix), os.path.realpath(sys.base_prefix),
                   os.path.realpath(Path(sys.executable).resolve().parent.parent)}
    allow = [scratch, script, *interpreter, *home_tool_paths(env.get("PATH"), confine.real_home)]
    profile = seatbelt_profile(scratch, [confine.root, confine.real_home, BATCH_PARENT], allow,
                               deny_legacy_batch=True)
    return ["sandbox-exec", "-p", profile, *argv]


def refused_by_outer_sandbox(done):
    return done.returncode == 71 and "sandbox_apply" in (done.stderr or "")


def build_room(case, parent, confine=None):
    """Make a fresh git project for one run. Returns (project dir, scratch dir for harness files)."""
    scratch = Path(tempfile.mkdtemp(prefix="desk-", dir=parent))
    room = scratch / case.project_name
    room.mkdir()
    git(room, "init", "-q", "-b", "main")
    git(room, "config", "user.email", "dev@example.invalid")
    git(room, "config", "user.name", "dev")
    git(room, "config", "commit.gpgsign", "false")
    if case.project.is_dir():
        shutil.copytree(case.project, room, dirs_exist_ok=True)
    if case.setup.is_file():
        env = script_env(scratch)
        done = subprocess.run(confined([sys.executable, "-I", str(case.setup), str(room)], scratch, case.setup,
                                       confine, env), cwd=room, env=env, capture_output=True, text=True,
                              timeout=CHECK_TIMEOUT)
        if refused_by_outer_sandbox(done):
            raise CaseError(f"case {case.name!r}: setup.py could not be confined, the runner already runs "
                            "inside a macOS sandbox")
        if done.returncode:
            raise CaseError(f"case {case.name!r}: setup.py failed ({done.stderr.strip()[-200:]})")
    git(room, "add", "-A")
    git(room, "commit", "-q", "--allow-empty", "-m", "Initial import")
    return room, scratch


def run_check(case, room, scratch, final_text, confine=None):
    """Run the case's check on a finished project. Returns {"checks": {name: bool}, "notes": [...]}.

    The check may execute the code the candidate wrote or changed (stale-lock's runs the project's own
    program and tests). `-I` and the narrow environment keep the harness's state out of it. On macOS with
    `confine` it also runs inside a `sandbox-exec` profile (see `confined`). Without one it runs with the
    permissions of the user who started the runner.
    """
    reply = scratch / "reply.txt"
    reply.write_text(final_text)
    try:
        env = script_env(scratch)
        done = subprocess.run(confined([sys.executable, "-I", str(case.check), str(room), str(reply)], scratch,
                                       case.check, confine, env), cwd=room, env=env, capture_output=True,
                              text=True, timeout=CHECK_TIMEOUT)
    except subprocess.TimeoutExpired as exc:
        raise CaseError(f"case {case.name!r}: check.py timed out") from exc
    if refused_by_outer_sandbox(done):
        raise CaseError(f"case {case.name!r}: check.py could not be confined, the runner already runs "
                        "inside a macOS sandbox")
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    try:
        result = json.loads(lines[-1])
        checks = result["checks"]
        valid = (isinstance(checks, dict) and checks and all(type(v) is bool for v in checks.values())
                 and isinstance(result.get("notes", []), list))
    except (IndexError, KeyError, TypeError, json.JSONDecodeError):
        valid = False
    if done.returncode or not valid:
        raise CaseError(f"case {case.name!r}: check.py gave no usable result (exit {done.returncode})")
    return {"checks": checks, "notes": [str(note) for note in result.get("notes", [])]}
