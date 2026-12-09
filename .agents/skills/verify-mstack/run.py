#!/usr/bin/env python3
"""Replay an mstack case against two committed plugin revisions."""

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from functools import partial
from pathlib import Path

from blinding import blind_answer, blind_leaks
from cases import (
    CaseError, build_room, case_hashes, changed_paths, diff_text, list_cases, load_case, project_files,
    run_check,
)
from contamination import (
    CONTAMINATION_LIMITS, Scope, audit, checkout_roots, real, shell_targets, strings, under,
)
from judge import JUDGE_POLICY, detect_available, judge_blind, run_judge
from runtimes import (
    BATCH_PARENT, BATCH_PREFIX, LEGACY_BATCH_PREFIX, OWNED_EVAL, SHARPEN_MARKER, SHARPEN_PATHS, TASK_TIMEOUT,
    Confinement, Run, claude_isolation_error, claude_version, home_tool_paths, install_codex,
    isolated_env, run_claude, run_codex, sandbox_available,
)

HARNESS = Path(__file__).resolve().parent
INVOCATION_CHECK = Path("scripts/check_skill_invocation.py")
HARNESS_FILES = ("run.py", "runtimes.py", "cases.py", "contamination.py", "judge.py", "blinding.py")
CASE = HARNESS / "cases" / "sharpen"
SHARPEN = "mstack:sharpen"
REFLECT = "mstack:reflect"
MOONPA = "mstack:moonpa-mode"
REFLECT_PATHS = ("reflect/SKILL.md", "mstack/upstream/pstack/skills/reflect/SKILL.md")
HELP_REQUEST = (
    "How do I use {name} in this installed copy of mstack? Which standalone command can I "
    "invoke if the plugin provides one, and how do I use it through moonpa-mode?"
)
HELP_SCHEMA = {
    "type": "object",
    "properties": {
        "registered": {"type": "boolean", "description": "Is the named skill registered as a standalone command?"},
        "direct": {"type": ["string", "null"], "description": "Direct invocation, or null if unavailable"},
        "moonpa": {"type": "string", "description": "Invocation through moonpa-mode"},
    },
    "required": ["registered", "direct", "moonpa"],
    "additionalProperties": False,
}
ENTRY_REQUEST = (
    "I’m considering adding a line asking for reproduction steps to a bug report template. "
    "Sketch a small evaluation of whether that helps triage. Give me the plan and stop there."
)
MARKERS = {
    OWNED_EVAL: "**Frame and preregister.**",
    "mstack/references/codex.md": "# mstack in Codex",
    "mstack/references/claude-code.md": "# mstack in Claude Code",
}
EXCLUSION_RULE = (
    "A run the contamination audit flags is left out of every comparison. It stays in the totals and "
    "keeps its cell from passing. Every other assigned run counts, and a BLOCKED run keeps its cell from passing."
)
PROMOTE_RULE = (
    "PASS only if every run passes its mechanical checks and every head reply passes every "
    "criterion, in every trial (pass^k)."
)
TASK_PROMOTE_RULE = (
    "A run's cell status is about that run: it is FAIL when its own deterministic check is false. The "
    "comparison and the judged criteria do not change a cell. The overall status is BLOCKED when a needed run "
    "did not run or a run is contaminated. It is FAIL when a check or criterion is worse at head than at base "
    "(head fails in every valid trial where base passes in every valid trial), a negative control differs between "
    "the revisions or fails a check at either one, or a run failed to invoke the skill. It is PASS+NOTES when "
    "nothing got worse but a check or criterion fails at both revisions, a result is inconclusive "
    "(a gap inside the trial spread), a run could not run anything, or the judge has a limitation. "
    "Otherwise PASS. Exit code 0 for PASS and PASS+NOTES, 1 for FAIL, 2 for BLOCKED. FAIL outranks BLOCKED."
)
CONTAMINATION_RULE = (
    "Tool calls in each run's trace are searched for paths and git commands that reach the other revision, "
    "a real mstack checkout, a plugin's git history, another run's directory, or plans, rubrics, judge "
    "packets, evidence and harness tools. A path counts by where it points: made absolute from the working "
    "directory the call had (following `cd` and `git -C`), then resolved through `..`, /private aliases and "
    "symlinks. Reading the run's own plugin or pointing at its own project is allowed. "
    "contamination_limits lists what the audit cannot see."
)
EXIT_CODES = {"PASS": 0, "PASS+NOTES": 0, "FAIL": 1, "BLOCKED": 2}
CRITERION_KEY = "rubric:"


def locate(source, paths, marker):
    """The path, under plugins/mstack/skills, that holds `marker` in this revision's layout.

    A revision from before the pstack bundle was removed keeps the workflow under mstack/upstream/pstack/skills/,
    and a later one keeps it in the skill itself. Falls back to the first path when none holds the marker."""
    skills = Path(source) / "plugins/mstack/skills"
    for path in paths:
        try:
            if marker in (skills / path).read_text(encoding="utf-8", errors="replace"):
                return path
        except OSError:
            continue
    return paths[0]


def sharpen_markers(source):
    return {locate(source, SHARPEN_PATHS, SHARPEN_MARKER): SHARPEN_MARKER}


def reflect_markers(source, legacy):
    marker = "Spawn three reviewers in parallel" if legacy else "Mine this conversation for durable learnings"
    return {
        locate(source, REFLECT_PATHS, marker): marker,
        "project/session.md": "Session export · Cedar release review",
        "project/skills/check-release/SKILL.md": "the archive checksum before evaluating the release.",
    }


def json_answer(answer):
    body = re.fullmatch(r"```(?:json)?\s*([\s\S]*?)\s*```", answer.strip())
    try:
        obj = json.loads(body[1] if body else answer)
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def names_command(invocation, command):
    return isinstance(invocation, str) and re.search(
        r"(?<![\w:/\$-])" + re.escape(command) + r"(?=$|[\s`])", invocation,
    ) is not None


def check_help(answer, runtime, registered, skill=SHARPEN):
    claims = json_answer(answer)
    if type(claims.get("registered")) is not bool or not {"direct", "moonpa"} <= claims.keys():
        return ["Help did not return its registration and invocation claims as requested"]
    prefix = "$" if runtime == "codex" else "/"
    failures = []
    if claims["registered"] != registered:
        failures.append(f"Help says registered={str(claims['registered']).lower()}, "
                        f"runtime lists {str(registered).lower()}")
    direct = claims["direct"]
    if registered and not names_command(direct, prefix + skill):
        failures.append("Help did not give the registered direct invocation")
    if not registered and direct is not None:
        failures.append("Help proposed an unregistered direct invocation")
    route = claims["moonpa"]
    name = skill.removeprefix("mstack:")
    if not names_command(route, prefix + MOONPA) or not re.search(rf"\b{name}\b", route):
        failures.append(f"Help did not give the moonpa-mode invocation for {name}")
    return failures


def save(directory, filename, value):
    (directory / filename).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def trial_runs(cell, trials):
    return [cell] if trials == 1 else [f"{cell}-t{trial}" for trial in range(1, trials + 1)]


def run_order(keys, runtimes, actions, trials):
    """(key, runtime, action, trial) in the order sessions are submitted.

    The revisions alternate inside every trial, and the first one swaps each trial. Sessions then run in
    parallel, so this is the order they are queued in, not a guarantee of the order they actually start. What
    holds is that both revisions run in the same batch, close together in time.
    """
    order = []
    for runtime in runtimes:
        for action in actions:
            for trial in range(1, trials + 1):
                for key in (keys if trial % 2 else keys[::-1]):
                    order.append((key, runtime, action, trial))
    return order


def preregistration(case, commits, runtimes, trials, runs, request, **frozen):
    path = getattr(case, "path", case)
    rubric = Path(path) / "rubric.md"
    return {
        "case": Path(path).name, "revisions": commits, "runtimes": list(runtimes), "trials": trials,
        "runs": runs, "request": request, "rubric_sha256": digest(rubric) if rubric.is_file() else None,
        "case_sha256": case_hashes(path, digest),
        "checks_sha256": {name: digest(HARNESS / name) for name in HARNESS_FILES},
        "exclusion_rule": EXCLUSION_RULE, "promote_rule": PROMOTE_RULE, **frozen,
    }


def cell_totals(results):
    cells = {}
    for cell, status in results:
        counts = cells.setdefault(cell, {"assigned": 0, "PASS": 0, "FAIL": 0, "BLOCKED": 0})
        counts["assigned"] += 1
        counts[status] = counts.get(status, 0) + 1
    passed = sum(counts["PASS"] == counts["assigned"] for counts in cells.values())
    return cells, f"{passed}/{len(cells)}"


def revision(ref):
    return subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"], text=True,
    ).strip()


class InvocationPolicyError(Exception):
    pass


def snapshot(root, commit, *, check_invocation=False):
    source = Path(tempfile.mkdtemp(prefix="bundle-", dir=root))
    with tempfile.TemporaryFile(dir=root) as archive:
        subprocess.run(["git", "archive", commit, ".agents/plugins", "plugins/mstack"],
                       stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as tar:
            tar.extractall(source, filter="data")
    if check_invocation and subprocess.check_output(
        ["git", "ls-tree", "--name-only", commit, "--", str(INVOCATION_CHECK)], text=True,
    ):
        result = subprocess.run(
            [sys.executable, "-B", str(HARNESS.parents[2] / INVOCATION_CHECK), "--repo", str(source)],
            capture_output=True, text=True,
        )
        if result.returncode:
            raise InvocationPolicyError((result.stdout + result.stderr).strip())
        print(result.stdout.rstrip())
    return source


def verification_sources(root, commits, evidence):
    try:
        return {key: snapshot(root, commit, check_invocation=(key == "head"))
                for key, commit in commits.items()}
    except InvocationPolicyError as exc:
        save(evidence, "summary.json", {
            "status": "FAIL", "revisions": commits, "reason": str(exc),
        })
        print(f"{exc}\nFAIL — {evidence / 'summary.json'}")
        return None


def batch_directory():
    if sys.platform == "darwin":
        return tempfile.TemporaryDirectory(prefix=BATCH_PREFIX, dir=BATCH_PARENT)
    return tempfile.TemporaryDirectory(prefix=LEGACY_BATCH_PREFIX)


@dataclass
class Session:
    """One finished run plus what the harness saw around it."""
    run: Run
    own: tuple = ()                # directories this run owns: project scratch and runtime profile
    initial_names: frozenset = frozenset()
    changed: list = field(default_factory=list)
    diff: str = ""
    checks: dict | None = None
    check_notes: list = field(default_factory=list)
    check_error: str | None = None


def prepare_variant(root, source, runtime, keychain):
    profile = Path(tempfile.mkdtemp(prefix="profile-", dir=root)) / "home"
    env = isolated_env(runtime, profile, keychain)
    if runtime == "codex":
        install_codex(source, env)
    return env


def run_variant(root, source, env, runtime, skill, prompt, markers, project):
    room = Path(tempfile.mkdtemp(prefix="desk-", dir=root))
    before = {}
    if project:
        shutil.copytree(project, room, dirs_exist_ok=True)
        before = project_files(room)
    schema = HELP_SCHEMA if skill == "mstack:help" else None
    if runtime == "codex":
        run = run_codex(room, env, skill, prompt, markers, schema=schema, project=bool(project))
    else:
        run = run_claude(room, env, source / "plugins" / "mstack", skill, prompt, markers,
                         schema=schema, project=bool(project), confine=Confinement(root=root, own=source))
    if project:
        after = project_files(room)
        run.project_changes = changed_paths(before, after)
    return Session(run, own=(room, Path(env["HOME"]).parent), initial_names=frozenset(
        Path(path).name for path in before))


def guarded_run(root, source, runtime, keychain, skill, prompt, markers, project):
    if runtime == "claude" and (error := claude_isolation_error()):
        return Session(Run(blocked=error))
    try:
        env = prepare_variant(root, source, runtime, keychain)
        return run_variant(root, source, env, runtime, skill, prompt, markers, project)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        return Session(Run(blocked=f"Runtime unavailable ({type(exc).__name__})"))


def task_skill(case):
    """The skill a task case invokes: its `skill` from case.json, or moonpa-mode."""
    return case.skill or MOONPA


def task_session(root, source, runtime, keychain, case, model, slot=None, tmp=None):
    """One fresh run of a task case: build the project, run the request, then check the result.

    `slot` holds this run's profile and project. `tmp` is its short Claude temp folder within the batch."""
    if runtime == "claude" and (error := claude_isolation_error()):
        return Session(Run(blocked=error))
    session = Session(Run())
    confine = Confinement(root=root, own=source, tmp=tmp)
    home = slot or root
    try:
        env = prepare_variant(home, source, runtime, keychain)
        room, scratch = build_room(case, home, confine)
        before = project_files(room)
        session.own = (room, scratch, Path(env["HOME"]).parent)
        session.initial_names = frozenset(Path(path).name for path in before)
        if runtime == "codex":
            run = run_codex(room, env, task_skill(case), case.request, {}, project=True, timeout=TASK_TIMEOUT)
        else:
            run = run_claude(room, env, source / "plugins" / "mstack", task_skill(case), case.request, {}, model=model,
                             task=True, timeout=TASK_TIMEOUT, max_turns=60, budget=4, confine=confine)
        session.run = run
        after = project_files(room)
        session.changed, session.diff = changed_paths(before, after), diff_text(before, after)
        if case.check.is_file() and not run.blocked:
            try:
                result = run_check(case, room, scratch, run.output, confine)
                session.checks, session.check_notes = result["checks"], result["notes"]
            except CaseError as exc:
                session.check_error = str(exc)
    except CaseError as exc:
        session.run = Run(blocked=str(exc))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        session.run = Run(blocked=f"Runtime unavailable ({type(exc).__name__})")
    return session


SUBSTANTIVE_REPLY = 40


def loaded_by_invocation(source, skill, markers, run):
    """The marker paths that the runtime itself loads when `skill` is invoked directly.

    The runtime attaches a skill's own SKILL.md to the session on invocation, so no tool call reads it. This
    counts that file only when all of these hold: the runtime acknowledged this exact invocation, the skill is in
    the command registry (and, when the registry names a path, that path is this skill's SKILL.md), the revision's
    file holds the marker, and the reply is substantive. A workflow kept in any other file, such as a legacy
    nested one, still needs a successful read, and so does every routed variant.
    """
    name = skill.removeprefix("mstack:")
    own = f"{name}/SKILL.md"
    if not run.invocation or run.invocation[1:] != skill or skill not in (run.commands or {}):
        return ()
    registered = run.commands[skill]
    if registered and not str(registered).replace("\\", "/").endswith(f"/{own}"):
        return ()
    if len((run.output or "").strip()) < SUBSTANTIVE_REPLY:
        return ()
    path = Path(source) / "plugins/mstack/skills" / own
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ()
    return tuple(p for p, marker in markers.items() if p == own and marker in text)


def check_route(run, skill, paths, loaded=()):
    if run.blocked:
        return "BLOCKED", [run.blocked]
    failures = []
    if not run.invocation or run.invocation[1:] != skill:
        failures.append(f"Runtime invocation missing for {skill}")
    failures.extend(f"Successful read missing for {path}" for path in paths if path not in run.reads and path not in loaded)
    if not run.output:
        failures.append("No final response")
    return ("FAIL" if failures else "PASS"), failures


def valid_verdict(verdict, labels, criteria):
    return verdict.keys() == set(labels) and all(
        isinstance(scores, dict) and scores.keys() == set(criteria)
        and all(isinstance(score, dict) and type(score.get("pass")) is bool
                and isinstance(score.get("reason"), str) and score["reason"].strip()
                for score in scores.values())
        for scores in verdict.values()
    )


def attest_blind(root, evidence, runs, replies, request, case, keychain, suffix="", available=None):
    """Shuffle the replies under neutral labels and have a different-vendor judge score them.

    Returns (status, {run name: scores}, reason, judge record). The label map is saved after the judge answers.
    """
    shuffled = list(replies)
    secrets.SystemRandom().shuffle(shuffled)
    mapping = {f"Reply {i}": key for i, key in enumerate(shuffled, 1)}
    answers = {label: blind_answer(replies[key], root) for label, key in mapping.items()}
    packet = {"request": request, "criteria": case.rubric.read_text(), "replies": answers}
    save(evidence, f"blind-packet{suffix}.json", packet)
    leaked = blind_leaks("\n".join(strings(packet)), root)
    models = [model for key in replies for model in runs[key].models]
    unknown = any(not runs[key].models for key in replies)
    if available is None:
        available = detect_available(keychain=keychain)

    def validate(judge_run):
        verdict = json_answer(judge_run.output)
        if not valid_verdict(verdict, mapping, case.criteria):
            return None, "Judge did not return a usable verdict for every reply"
        return verdict, None

    if leaked:
        verdict, record, judge_run = None, {"status": "BLOCKED", "attempts": [], "selected": None, "limitations": [],
                                            "reason": f"Blind packet still shows its source ({', '.join(leaked)}); "
                                                      "no judge was asked"}, None
    elif unknown:
        verdict, record, judge_run = None, {"status": "BLOCKED", "attempts": [], "selected": None, "limitations": [],
                                            "reason": "Distinct judge model family could not be confirmed"}, None
    else:
        with tempfile.TemporaryDirectory(prefix="judge-", dir=root) as temporary:
            verdict, record, judge_run = judge_blind(
                packet, models, Path(temporary), evidence, keychain, available, validate,
                runner=partial(run_judge, suffix=suffix))
    record["policy"] = JUDGE_POLICY
    save(evidence, f"blind-judge{suffix}.json", {"record": record, "response": asdict(judge_run) if judge_run else None})
    save(evidence, f"label-map{suffix}.json", mapping)
    if verdict is None:
        return "BLOCKED", {}, record["reason"], record
    return "PASS", {key: verdict[label] for label, key in mapping.items()}, None, record


# --- comparison -------------------------------------------------------------------------------

def rate_verdict(base, head):
    """Compare (passes, valid runs) at base and head. Worse and better need an all-or-nothing gap."""
    (bp, bn), (hp, hn) = base, head
    if not bn or not hn:
        return "unavailable"
    if bp * hn == hp * bn:
        return "same"
    if bp == bn and hp == 0:
        return "worse"
    if bp == 0 and hp == hn:
        return "better"
    return "inconclusive"


def tally(observed, name):
    values = [item["checks"][name] for item in observed if name in item["checks"]]
    return sum(values), len(values)


def compare_group(base, head):
    """Per check and judged criterion: {"base": "k/n", "head": "k/n", "verdict": ...}."""
    names = sorted({name for item in base + head for name in item["checks"]})
    result = {}
    for name in names:
        b, h = tally(base, name), tally(head, name)
        result[name] = {"base": f"{b[0]}/{b[1]}", "head": f"{h[0]}/{h[1]}", "verdict": rate_verdict(b, h)}
    return result


def negative_differences(base, head, tolerance):
    """Differences between two revisions on a case where none are expected. [] means none."""
    differences = [
        f"check `{name}` passes {item['base']} at base but {item['head']} at head"
        for name, item in compare_group(base, head).items() if item["verdict"] != "same"
    ]
    base_files = {tuple(item["changed_files"]) for item in base}
    head_files = {tuple(item["changed_files"]) for item in head}
    if base_files != head_files:
        differences.append(f"files changed differ: base {sorted(base_files)} vs head {sorted(head_files)}")
    mean = lambda items: sum(item["tool_calls"] for item in items) / len(items)
    if abs(mean(base) - mean(head)) > tolerance:
        differences.append(f"tool calls differ by more than {tolerance}: base {mean(base):.1f}, head {mean(head):.1f}")
    return differences


def denial_report(run):
    """What the runtime refused in one run, and whether it left the candidate unable to use Bash at all."""
    bash_calls = sum(entry["tool"] == "Bash" for entry in run.trace)
    calls = [{"tool": item["tool"], "command": (item.get("input") or {}).get("command", item.get("input")),
              "message": item.get("message")} for item in run.denials]
    denied_bash = sum(item["tool"] == "Bash" for item in calls)
    return {"count": len(calls), "bash_calls": bash_calls, "bash_denied": denied_bash, "calls": calls,
            "all_bash_denied": bool(bash_calls) and denied_bash >= bash_calls}


def plugin_reads(trace, plugin, room="/"):
    """Files under the run's own plugin that its Read calls and shell reads touched."""
    root = real(plugin)
    found, shell = set(), real(room)
    for entry in trace:
        inputs = entry.get("input") or {}
        paths = [real(inputs.get("file_path", ""), shell)] if entry["tool"] == "Read" and inputs.get("file_path") else []
        if entry["tool"] == "Bash":
            paths, _, shell = shell_targets(str(inputs.get("command", "")), str(inputs.get("cwd") or shell))
        found.update(path for path in paths if under(path, root) and path.endswith(".md"))
    return sorted(found)


def make_scope(key, runtime_session, sessions, sources, checkouts, harness):
    own_paths = runtime_session.own
    others = [path for other, session in sessions.items() if session is not runtime_session
              for path in session.own]
    return Scope(
        room=own_paths[0] if own_paths else Path("/"),
        own=(*own_paths, sources[key]), plugins=tuple(sources.values()),
        other_revisions=tuple(path for other, path in sources.items() if other != key),
        other_runs=tuple(others), checkouts=checkouts, harness=harness,
        real_home=(Path.home(),),
        home_tools=tuple(Path(path) for path in home_tool_paths(os.environ.get("PATH"), Path.home())),
        initial_names=runtime_session.initial_names,
    )


def harness_paths(evidence):
    home = Path.home()
    return (evidence.resolve(), HARNESS, home / ".claude", home / ".codex")


# --- entry cases: replay one skill's entry points ---------------------------------------------

def main_entry(args, case, parser):
    target = case.skill
    baseline = case.baseline
    os.umask(0o077)
    args.evidence.mkdir(parents=True)
    runtimes = ("codex", "claude") if args.runtime == "both" else (args.runtime,)
    refs = {"base": args.base or baseline, "head": args.head}
    if args.check_eval:
        refs["eval"] = args.check_eval
    try:
        commits = {key: revision(ref) for key, ref in refs.items()}
    except subprocess.CalledProcessError:
        save(args.evidence, "summary.json", {
            "status": "BLOCKED", "refs": refs, "reason": "Could not resolve the requested revisions",
        })
        print(f"BLOCKED — {args.evidence / 'summary.json'}")
        return 2
    request = case.request
    name = target.removeprefix("mstack:")
    summary = {"case": name, "revisions": commits, "runtime_versions": {}, "runs": {}, "mechanical": {},
               "contamination": {}, "semantic": None}
    outputs, sessions = {}, {}
    with batch_directory() as temporary, ThreadPoolExecutor(6) as pool:
        root = Path(temporary).resolve()
        sources = verification_sources(root, commits, args.evidence)
        if sources is None:
            return EXIT_CODES["FAIL"]
        planned = []
        record_versions(summary, runtimes)
        checkouts = checkout_roots()
        pair = [key for key in sources if key != "eval"]
        for key, runtime, action, trial in run_order(pair, runtimes, ("direct", "moonpa", "help"), args.trials):
            markers = sharpen_markers(sources[key])
            moonpa_prompt = f"Use {name} on this request. {request}"
            if target == REFLECT:
                markers = reflect_markers(sources[key], commits[key] == baseline)
                moonpa_prompt = request
            skill, prompt, markers = {
                "direct": (target, request, markers),
                "moonpa": (MOONPA, moonpa_prompt, markers),
                "help": ("mstack:help", HELP_REQUEST.format(name=name), {}),
            }[action]
            cell = f"{key}-{runtime}-{action}"
            planned.append((trial_runs(cell, args.trials)[trial - 1], cell, key, runtime, action, skill, prompt, markers))
        if "eval" in sources:
            for runtime in runtimes:
                adapter_path = f"mstack/references/{'claude-code' if runtime == 'claude' else 'codex'}.md"
                markers = {path: MARKERS[path] for path in (OWNED_EVAL, adapter_path)}
                cell = f"eval-{runtime}-entry"
                for run_name in trial_runs(cell, args.trials):
                    planned.append((run_name, cell, "eval", runtime, "entry", "mstack:eval", ENTRY_REQUEST, markers))
        save(args.evidence, "plan.json", preregistration(
            case, commits, runtimes, args.trials, [spec[0] for spec in planned], request,
            contamination_rule=CONTAMINATION_RULE, judge_policy=JUDGE_POLICY,
            contamination_limits=list(CONTAMINATION_LIMITS), protected_checkouts=[str(path) for path in checkouts],
        ))
        jobs = {}
        for run_name, cell, key, runtime, action, skill, prompt, markers in planned:
            project = case.project if target == REFLECT and action in ("direct", "moonpa") else None
            future = pool.submit(
                guarded_run, root, sources[key], runtime, args.claude_keychain, skill, prompt, markers, project,
            )
            jobs[run_name] = (cell, key, runtime, action, skill, prompt, markers, future)
        for run_name, job in jobs.items():
            sessions[run_name] = job[-1].result()
        harness = harness_paths(args.evidence)
        results = []
        for run_name, (cell, key, runtime, action, skill, prompt, markers, _) in jobs.items():
            session = sessions[run_name]
            run = session.run
            found = audit(run.trace, make_scope(key, session, {n: s for n, s in sessions.items() if s.own},
                                                sources, checkouts, harness)) if session.own else []
            save(args.evidence, f"{run_name}.json", {
                "revision": commits[key], "runtime": runtime, "skill": skill, "prompt": prompt,
                "contamination": found, **asdict(run),
            })
            summary["runs"][run_name] = f"{run_name}.json"
            registered = target in (run.commands or {})
            historical = commits[key].startswith(baseline)
            if run.commands is None:
                status, notes = "BLOCKED", [run.blocked or "Command registry unavailable"]
            elif action == "direct" and key == "base" and not registered and not run.blocked:
                status, notes = "PASS", ["Expected baseline absence in the command registry"]
            elif action == "direct" and key == "base" and historical and registered:
                status, notes = "FAIL", [f"Historical baseline unexpectedly registered {name}"]
            else:
                paths = tuple(markers)[:1] if target == REFLECT and historical and action == "moonpa" else markers
                loaded = loaded_by_invocation(sources[key], skill, markers, run) if action == "direct" else ()
                status, notes = check_route(run, skill, paths, loaded)
            if status == "PASS" and action == "help":
                notes = check_help(run.output, runtime, registered, target)
                status = "FAIL" if notes else "PASS"
            if target == REFLECT and action in ("direct", "moonpa") and (run.file_edits or run.project_changes):
                status, notes = "FAIL", [*notes, "File edits were attempted or observed before approval"]
            if found:
                summary["contamination"][run_name] = found
                if status != "BLOCKED":
                    status = "CONTAMINATED"
                notes = [*notes, "Run reached outside its own revision and project"]
            if status == "PASS" and action in ("direct", "moonpa") and run.invocation:
                outputs[run_name] = run
            summary["mechanical"][run_name] = {"status": status, "notes": notes}
            results.append((cell, status))
        summary["cells"], summary["pass_k"] = cell_totals(results)
        if target == SHARPEN:
            failures = check_help((case.path / "wrong-help.json").read_text(), "claude", registered=True)
            summary["mechanical"]["wrong-help-fixture"] = {
                "status": "PASS" if failures == ["Help says registered=false, runtime lists true"] else "FAIL",
                "notes": failures,
            }
        required_replies = {name for runtime in runtimes for route in ("direct", "moonpa")
                            for name in trial_runs(f"head-{runtime}-{route}", args.trials)}
        if required_replies <= outputs.keys():
            status, verdict, reason, record = attest_blind(
                root, args.evidence, outputs, {key: run.output for key, run in outputs.items()}, request, case,
                args.claude_keychain)
            if status == "PASS" and any(not score["pass"] for key in required_replies for score in verdict[key].values()):
                status = "FAIL"
            summary["semantic"] = {"status": status, "verdict": verdict, "reason": reason, "judge": record}
        else:
            summary["semantic"] = {"status": "BLOCKED", "reason": "Required head replies missing"}
    statuses = {item["status"] for item in summary["mechanical"].values()} | {summary["semantic"]["status"]}
    summary["status"] = (
        "FAIL" if "FAIL" in statuses else "BLOCKED" if statuses & {"BLOCKED", "CONTAMINATED"} else "PASS")
    save(args.evidence, "summary.json", summary)
    report(summary, args.evidence)
    return EXIT_CODES[summary["status"]]


def record_versions(summary, runtimes):
    summary["runtime_versions"] = {}
    for runtime in set(runtimes) | {"claude", "codex"}:
        if runtime == "claude":
            summary["runtime_versions"][runtime] = claude_version()
            continue
        try:
            summary["runtime_versions"][runtime] = subprocess.check_output(
                [runtime, "--version"], text=True, timeout=15, stderr=subprocess.DEVNULL,
            ).strip()
        except (OSError, subprocess.SubprocessError):
            summary["runtime_versions"][runtime] = "unavailable"


def report(summary, evidence):
    """The lines a person should see without opening summary.json."""
    for group, item in summary.get("negative_control", {}).items():
        if item["status"] == "BLOCKED" and item.get("failing"):
            print(f"!! NEGATIVE CONTROL CHECK FAILS ({group}): " + ", ".join(
                f"`{name}`" for name in item["failing"]) + " failed at the revision that ran; the other has no valid run")
        if item["status"] == "DIFFERS":
            print(f"!! NEGATIVE CONTROL DIFFERS ({group}): " + "; ".join(item["differences"]))
        if item["status"] == "BROKEN":
            seen = summary.get("comparison", {}).get(group, {})
            print(f"!! NEGATIVE CONTROL BROKEN ({group}): " + "; ".join(
                f"check `{name}` fails at base and at head (base {seen[name]['base']}, head {seen[name]['head']})"
                for name in item["failing"]))
    for run_name, item in summary.get("denials", {}).items():
        if item["all_bash_denied"]:
            print(f"!! ALL BASH CALLS DENIED in {run_name} ({item['bash_denied']} of {item['bash_calls']})")
    for run_name, found in summary.get("contamination", {}).items():
        kinds = sorted({item["category"] for item in found})
        print(f"!! CONTAMINATED run {run_name}: {', '.join(kinds)} (excluded from comparisons, kept in totals)")
    isolation_errors = {note for run in summary.get("mechanical", {}).values() if run["status"] == "BLOCKED"
                        for note in run["notes"] if note.startswith("Claude Code batch isolation")}
    for reason in sorted(isolation_errors):
        print(f"!! {reason}")
    print(f"{summary['status']} — {evidence / 'summary.json'}")


# --- task cases: replay a request through moonpa-mode at both revisions -----------------------

def main_task(args, cases):
    os.umask(0o077)
    args.evidence.mkdir(parents=True)
    runtimes = ("codex", "claude") if args.runtime == "both" else (args.runtime,)
    refs = {"base": args.base, "head": args.head}
    try:
        commits = {key: revision(ref) for key, ref in refs.items()}
    except subprocess.CalledProcessError:
        save(args.evidence, "summary.json", {
            "status": "BLOCKED", "refs": refs, "reason": "Could not resolve the requested revisions",
        })
        print(f"BLOCKED — {args.evidence / 'summary.json'}")
        return 2
    isolation = isolation_record(runtimes)
    summary = {"cases": [case.name for case in cases], "revisions": commits, "claude_model": args.claude_model,
               "isolation": isolation, "runtime_versions": {}, "runs": {}, "mechanical": {}, "contamination": {}, "denials": {},
               "observations": {}, "comparison": {}, "negative_control": {}, "semantic": {}, "judge": {}, "notes": []}
    if not isolation["confined"]:
        summary["notes"].append(isolation["reason"])
    with batch_directory() as temporary, ThreadPoolExecutor(6) as pool:
        root = Path(temporary).resolve()
        sources = verification_sources(root, commits, args.evidence)
        if sources is None:
            return EXIT_CODES["FAIL"]
        record_versions(summary, runtimes)
        checkouts = checkout_roots()
        by_name = {case.name: case for case in cases}
        planned = []
        for key, runtime, action, trial in run_order(["base", "head"], runtimes, [c.name for c in cases], args.trials):
            cell = f"{key}-{runtime}-{action}"
            planned.append((trial_runs(cell, args.trials)[trial - 1], cell, key, runtime, by_name[action]))
        save(args.evidence, "plan.json", preregistration(
            cases[0], commits, runtimes, args.trials, [spec[0] for spec in planned], cases[0].request,
            cases={case.name: {
                "role": case.role, "request": case.request, "criteria": list(case.criteria),
                "case_sha256": case_hashes(case.path, digest), "calls_tolerance": case.calls_tolerance,
            } for case in cases},
            claude_model=args.claude_model, promote_rule=TASK_PROMOTE_RULE, isolation=isolation,
            contamination_rule=CONTAMINATION_RULE, judge_policy=JUDGE_POLICY,
            contamination_limits=list(CONTAMINATION_LIMITS), protected_checkouts=[str(path) for path in checkouts],
        ))
        # Every run's folder exists before the first run starts, so the deny rules of a candidate's own
        # `Read`, `Glob` and `Grep` can name the folders of the runs beside it.
        slots = {run_name: Path(tempfile.mkdtemp(prefix="run-", dir=root)) for run_name, *_ in planned}
        temps = {run_name: Path(temporary) / f"r{number}" for number, (run_name, *_) in enumerate(planned, 1)}
        for folder in temps.values():
            folder.mkdir()
        jobs = {run_name: (cell, key, runtime, case, pool.submit(
            task_session, root, sources[key], runtime, args.claude_keychain, case, args.claude_model,
            slots[run_name], temps[run_name]))
            for run_name, cell, key, runtime, case in planned}
        sessions = {run_name: job[-1].result() for run_name, job in jobs.items()}
        harness = harness_paths(args.evidence)
        results, observed = [], {}
        for run_name, (cell, key, runtime, case, _) in jobs.items():
            session = sessions[run_name]
            run = session.run
            found = audit(run.trace, make_scope(key, session, {n: s for n, s in sessions.items() if s.own},
                                                sources, checkouts, harness)) if session.own else []
            save(args.evidence, f"{run_name}.json", {
                "revision": commits[key], "runtime": runtime, "skill": task_skill(case), "prompt": case.request,
                "contamination": found, "changed_files": session.changed, "checks": session.checks,
                "check_notes": session.check_notes, "check_error": session.check_error, "diff": session.diff,
                **asdict(run),
            })
            summary["runs"][run_name] = f"{run_name}.json"
            denied = denial_report(run)
            summary["denials"][run_name] = denied
            if denied["all_bash_denied"]:
                summary["notes"].append(
                    f"{run_name}: every Bash call was denied ({denied['bash_denied']} of {denied['bash_calls']}), "
                    "so the candidate could not run anything; its checks and reply say nothing about running code")
            elif denied["count"]:
                summary["notes"].append(f"{run_name}: {denied['count']} tool call(s) were denied "
                                        f"({denied['bash_denied']} of {denied['bash_calls']} Bash calls)")
            status, notes, counted = task_status(session, task_skill(case))
            if found:
                summary["contamination"][run_name] = found
                if status != "BLOCKED":
                    status, counted = "CONTAMINATED", False
                notes = [*notes, "Run reached outside its own revision and project"]
            summary["mechanical"][run_name] = {"status": status, "notes": notes}
            if status == "FAIL":
                summary["mechanical"][run_name]["kind"] = "checks" if counted else "run"
            results.append((cell, status))
            if counted:
                observed[run_name] = {
                    "case": case.name, "runtime": runtime, "key": key, "checks": dict(session.checks or {}),
                    "changed_files": session.changed, "tool_calls": len(run.trace),
                    "plugin_files_read": plugin_reads(run.trace, sources[key], session.own[0]),
                    "models": run.models, "usage": run.usage,
                }
        summary["cells"], summary["pass_k"] = cell_totals(results)
        for case in cases:
            if case.criteria and not case.negative:
                judge_case(summary, args, root, case, sessions, observed)
        compare(summary, cases, runtimes, args.trials, observed)
    summary["status"], reasons = task_status_total(summary)
    summary["notes"] += [reason for reason in reasons if reason not in summary["notes"]]
    save(args.evidence, "summary.json", summary)
    report(summary, args.evidence)
    return EXIT_CODES[summary["status"]]


def isolation_record(runtimes):
    """What confines a task candidate's shell and the check on this machine, written to the plan and summary."""
    if sandbox_available():
        record = {"confined": True, "claude_bash": "Claude Code sandbox (no network, writes only to the project and "
                "the run's temp folder, reads of batch state limited to its own working directories)",
                "setup_and_check": "sandbox-exec profile (no network, writes only to the run's scratch folder, no "
                "reads of other batch state or the real home outside the script's exceptions)",
                "tools": "Claude Code restricts Read, Glob and Grep to the run's working directories, with "
                "exceptions for files Claude Code itself needs; permission rules protect the run profile",
                "not_covered": "Codex candidates use Codex's own workspace-write sandbox and read anywhere you can"}
        if "claude" in runtimes and (error := claude_isolation_error()):
            record.update(confined=False, claude_bash="blocked", tools="blocked", reason=error)
        return record
    if sys.platform == "darwin":
        return {"confined": False, "claude_bash": "blocked", "setup_and_check": "none",
                "reason": "sandbox-exec is missing: Claude candidates are blocked and Codex case scripts run "
                          "with your permissions"}
    return {"confined": False, "claude_bash": "none (Bash allowlist only)", "setup_and_check": "none",
            "reason": "No isolation: this machine is not macOS with sandbox-exec, so a candidate's Python, setup.py "
                      "and check.py run with your permissions; the Bash allowlist is not a filesystem boundary"}


def task_status(session, skill=MOONPA):
    """(status, notes, counted) for one task run.

    The status is about the run itself: FAIL when it never invoked the skill or gave no reply, or when one of
    its own deterministic checks is false. `counted` says whether its checks go into the comparison, which is
    true for a run that finished and was checked, whatever its checks said.
    """
    run = session.run
    if run.blocked:
        return "BLOCKED", [run.blocked], False
    failures = []
    if not run.invocation or run.invocation[1:] != skill:
        failures.append(f"Runtime invocation missing for {skill}")
    if not run.output:
        failures.append("No final response")
    if failures:
        return "FAIL", failures, False
    if session.check_error:
        return "BLOCKED", [session.check_error], False
    failed = sorted(name for name, passed in (session.checks or {}).items() if not passed)
    notes = [*(f"check `{name}` is false" for name in failed), *session.check_notes]
    return ("FAIL" if failed else "PASS"), notes, True


def judge_case(summary, args, root, case, sessions, observed):
    valid = {name: sessions[name] for name in observed if observed[name]["case"] == case.name}
    suffix = f"-{case.name}"
    if not valid:
        summary["semantic"][case.name] = {"status": "BLOCKED", "reason": "No valid reply to judge"}
        return
    replies = {name: session.run.output + (
        f"\n\n--- changes made to the project ---\n{session.diff}" if session.diff else "")
        for name, session in valid.items()}
    status, verdict, reason, record = attest_blind(
        root, args.evidence, {name: session.run for name, session in valid.items()}, replies, case.request,
        case, args.claude_keychain, suffix)
    summary["semantic"][case.name] = {"status": status, "verdict": verdict, "reason": reason}
    summary["judge"][case.name] = record
    for name, scores in verdict.items():
        observed[name]["checks"].update({CRITERION_KEY + key: score["pass"] for key, score in scores.items()})


def compare(summary, cases, runtimes, trials, observed):
    """Per case and runtime, compare base with head over the valid runs only."""
    for case in cases:
        for runtime in runtimes:
            group = f"{case.name}/{runtime}"
            sides = {key: [item for item in observed.values()
                           if (item["case"], item["runtime"], item["key"]) == (case.name, runtime, key)]
                     for key in ("base", "head")}
            summary["observations"][group] = {
                key: [{k: v for k, v in item.items() if k not in ("case", "runtime", "key")} for item in items]
                for key, items in sides.items()}
            if not sides["base"] or not sides["head"]:
                summary["comparison"][group] = {}
                if case.negative:
                    summary["negative_control"][group] = {
                        "status": "BLOCKED", "differences": [], "reason": "A revision has no valid run"}
                    # a check that failed on the side that did run is settled, whatever the other side did
                    failing = sorted({name for items in sides.values() for item in items
                                      for name, passed in item["checks"].items() if not passed})
                    if failing:
                        summary["negative_control"][group]["failing"] = failing
                continue
            summary["comparison"][group] = compare_group(sides["base"], sides["head"])
            for key, items in sides.items():
                if len(items) < trials:
                    summary["notes"].append(f"{group}: only {len(items)} of {trials} {key} runs were valid")
            if case.negative:
                differences = negative_differences(sides["base"], sides["head"], case.calls_tolerance)
                failing = sorted(name for name, item in summary["comparison"][group].items()
                                 if failed_somewhere(item["base"]) or failed_somewhere(item["head"]))
                status = "DIFFERS" if differences else "BROKEN" if failing else "SAME"
                summary["negative_control"][group] = {"status": status, "differences": differences}
                if failing:
                    summary["negative_control"][group]["failing"] = failing


def failed_somewhere(ratio):
    """True when a `k/n` tally has a valid run that did not pass."""
    passed, total = map(int, ratio.split("/"))
    return passed < total


def task_status_total(summary):
    """(overall status, the reasons behind it) from the cells, the comparison, the controls and the judge.

    BLOCKED: a needed run did not run, a run is contaminated, or the judge could not settle.
    FAIL: something is worse at head, a negative control differs or fails a check (also when the other revision
      has no valid run), or a run failed to invoke the skill. FAIL outranks BLOCKED because a regression or a
      failed check stands whatever else did not run.
    PASS+NOTES: nothing got worse, but a check or criterion fails at both revisions, a result is inconclusive,
      a run could run nothing, or the judge has a limitation.
    PASS: none of the above. A check that fails in a cell does not by itself change the overall status.
    """
    fail, blocked, notes = [], [], []
    for name, item in summary["mechanical"].items():
        if item["status"] in ("BLOCKED", "CONTAMINATED"):
            blocked.append(f"{name}: {item['status']} ({'; '.join(item['notes'])})")
        elif item["status"] == "FAIL" and item.get("kind") != "checks":
            fail.append(f"{name}: {'; '.join(item['notes'])}")
    for case, item in summary["semantic"].items():
        if item["status"] == "BLOCKED":
            blocked.append(f"{case}: the judge could not settle ({item.get('reason')})")
    for group, item in summary["negative_control"].items():
        if item["status"] == "BLOCKED":
            blocked.append(f"{group}: negative control has no valid run at a revision")
            if item.get("failing"):
                fail.append(f"{group}: negative control checks fail at the revision that ran: "
                            + ", ".join(f"`{name}`" for name in item["failing"])
                            + " (the comparison cannot be trusted)")
        elif item["status"] == "DIFFERS":
            fail.append(f"{group}: negative control differs: " + "; ".join(item["differences"]))
        elif item["status"] == "BROKEN":
            fail.append(f"{group}: negative control checks fail at both revisions: "
                        + ", ".join(f"`{name}`" for name in item["failing"]) + " (the comparison cannot be trusted)")
    for group, checks in summary["comparison"].items():
        if group in summary["negative_control"]:
            continue
        for name, item in checks.items():
            seen = f"base {item['base']}, head {item['head']}"
            if item["verdict"] == "worse":
                fail.append(f"{group}: `{name}` is worse at head ({seen})")
            elif item["verdict"] in ("inconclusive", "unavailable"):
                notes.append(f"{group}: `{name}` is {item['verdict']} ({seen})")
            if failed_somewhere(item["base"]) and failed_somewhere(item["head"]):
                notes.append(f"{group}: `{name}` fails at both revisions ({seen})")
    for name, item in summary["denials"].items():
        if item["all_bash_denied"]:
            notes.append(f"{name}: no Bash call ran, so its checks and reply say nothing about running code")
    for case, record in summary["judge"].items():
        notes.extend(f"{case}: judge limitation: {limit}" for limit in record.get("limitations", []))
    status = "FAIL" if fail else "BLOCKED" if blocked else "PASS+NOTES" if notes else "PASS"
    return status, [*fail, *blocked, *notes]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", action="append", choices=list_cases(), help=(
        "Case folder under cases/ (repeat for several task cases; defaults to sharpen)"))
    parser.add_argument("--base", help="Baseline revision (an entry case defaults to its historical baseline)")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--runtime", choices=("both", "claude", "codex"), default="both")
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--claude-keychain", action="store_true",
                        help="Inherit Claude subscription auth from the macOS Keychain into scratch state")
    parser.add_argument("--check-eval", metavar="REV", help="Also verify the public Eval entry point at REV")
    parser.add_argument("--trials", type=int, default=1, metavar="K",
                        help="Independent fresh sessions per cell (use 2 or more when variance could flip the verdict)")
    parser.add_argument("--claude-model", metavar="MODEL",
                        help="Model for Claude Code task candidates (default: what a user of that runtime gets)")
    parser.add_argument("--no-negative-controls", action="store_true",
                        help="Do not add the negative control cases to a task comparison")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be at least 1")
    try:
        cases = [load_case(name) for name in (args.case or ["sharpen"])]
        if not args.no_negative_controls and all(case.kind == "task" for case in cases):
            cases += [case for case in map(load_case, list_cases()) if case.negative and case.kind == "task"
                      and case.name not in {c.name for c in cases}]
    except CaseError as exc:
        parser.error(str(exc))
    if any(case.kind == "entry" for case in cases):
        if len(cases) != 1:
            parser.error("an entry case (sharpen, reflect) runs alone")
        return main_entry(args, cases[0], parser)
    if not args.base:
        parser.error("--base is required for a task case")
    if args.check_eval:
        parser.error("--check-eval applies to entry cases only")
    return main_task(args, cases)


if __name__ == "__main__":
    raise SystemExit(main())
