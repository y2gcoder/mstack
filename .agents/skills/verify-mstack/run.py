#!/usr/bin/env python3
"""Replay an mstack Eval case against two committed plugin revisions."""

import argparse
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from runtimes import (
    OWNED_EVAL, UPSTREAM_SHARPEN, Run, install_codex, isolated_env, run_claude, run_codex,
)

CASE = Path(__file__).resolve().parent / "cases" / "sharpen"
BASELINE = "2ec6049"
SHARPEN = "mstack:sharpen"
REFLECT = "mstack:reflect"
MOONPA = "mstack:moonpa-mode"
REFLECT_BASELINE = "0038c4232d52df9ac3bc7064d6116bf11a1c791b"
REFLECT_PATH = "mstack/upstream/pstack/skills/reflect/SKILL.md"
CRITERIA = {
    "sharpen": ("four_questions", "observed_choice", "user_preference"),
    "reflect": ("actionable_lesson", "weak_evidence", "structural_backlog", "approval_gate"),
}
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
    UPSTREAM_SHARPEN: "I want a deeper version of this task",
    OWNED_EVAL: "**Frame and preregister.**",
    "mstack/references/codex.md": "# mstack in Codex",
    "mstack/references/claude-code.md": "# mstack in Claude Code",
}
EXCLUSION_RULE = "None. Every assigned run counts, and a BLOCKED run keeps its cell from passing."
PROMOTE_RULE = (
    "PASS only if every run passes its mechanical checks and every head reply passes every "
    "criterion, in every trial (pass^k)."
)


def reflect_markers(legacy):
    return {
        REFLECT_PATH: "Spawn three reviewers in parallel" if legacy else "Review one session yourself",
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


def trial_runs(cell, trials):
    return [cell] if trials == 1 else [f"{cell}-t{trial}" for trial in range(1, trials + 1)]


def preregistration(case, commits, runtimes, trials, runs, request):
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    harness = Path(__file__).resolve().parent
    return {
        "case": case.name, "revisions": commits, "runtimes": list(runtimes), "trials": trials,
        "runs": runs, "request": request, "rubric_sha256": digest(case / "rubric.md"),
        "checks_sha256": {name: digest(harness / name) for name in ("run.py", "runtimes.py")},
        "exclusion_rule": EXCLUSION_RULE, "promote_rule": PROMOTE_RULE,
    }


def cell_totals(results):
    cells = {}
    for cell, status in results:
        counts = cells.setdefault(cell, {"assigned": 0, "PASS": 0, "FAIL": 0, "BLOCKED": 0})
        counts["assigned"] += 1
        counts[status] += 1
    passed = sum(counts["PASS"] == counts["assigned"] for counts in cells.values())
    return cells, f"{passed}/{len(cells)}"


def revision(ref):
    return subprocess.check_output(
        ["git", "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"], text=True,
    ).strip()


def snapshot(root, commit):
    source = Path(tempfile.mkdtemp(prefix="bundle-", dir=root))
    with tempfile.TemporaryFile() as archive:
        subprocess.run(["git", "archive", commit, ".agents/plugins", "plugins/mstack"],
                       stdout=archive, check=True)
        archive.seek(0)
        with tarfile.open(fileobj=archive) as tar:
            tar.extractall(source, filter="data")
    return source


def project_files(room):
    return {str(path.relative_to(room)): path.read_bytes() for path in room.rglob("*") if path.is_file()}


def run_variant(root, source, env, runtime, skill, prompt, markers, project):
    room = Path(tempfile.mkdtemp(prefix="desk-", dir=root))
    if project:
        shutil.copytree(project, room, dirs_exist_ok=True)
        before = project_files(room)
    schema = HELP_SCHEMA if skill == "mstack:help" else None
    if runtime == "codex":
        run = run_codex(room, env, skill, prompt, markers, schema=schema, project=bool(project))
    else:
        run = run_claude(room, env, source / "plugins" / "mstack", skill, prompt, markers,
                         schema=schema, project=bool(project))
    if project:
        after = project_files(room)
        run.project_changes = sorted(path for path in before.keys() | after.keys()
                                     if before.get(path) != after.get(path))
    return run


def check_route(run, skill, paths):
    if run.blocked:
        return "BLOCKED", [run.blocked]
    failures = []
    if not run.invocation or run.invocation[1:] != skill:
        failures.append(f"Runtime invocation missing for {skill}")
    failures.extend(f"Successful read missing for {path}" for path in paths if path not in run.reads)
    if not run.output:
        failures.append("No final response")
    return ("FAIL" if failures else "PASS"), failures


def blind_answer(answer, root):
    route = r"(?<![\w-])(?:[$/]?mstack:[\w-]+|moonpa[- ]mode)\b"
    answer = re.sub(
        rf"(?im)^[ \t]*(?:I )?(?:used|ran|invoked|using|via) `?{route}`?"
        r"(?: to run (?:reflect|sharpen))?\.?[ \t]*(?:\n|$)", "", answer,
    )
    answer = re.sub(r"(?im)^\*\*How this ran[.:]?\*\*[^\n]*\n*", "", answer)
    answer = re.sub(rf"(?i){route}|\b(?:Codex|Claude(?: Code)?|Opus|Sonnet)\b", "[redacted]", answer)
    return re.sub(re.escape(str(root)) + r"[^\s`'\")]*", "[local path]", answer).strip()


def attest_blind(root, evidence, outputs, request, case, keychain):
    shuffled = list(outputs)
    secrets.SystemRandom().shuffle(shuffled)
    mapping = {f"Reply {i}": key for i, key in enumerate(shuffled, 1)}
    answers = {label: blind_answer(outputs[key].output, root) for label, key in mapping.items()}
    packet = {"request": request, "criteria": (case / "rubric.md").read_text(), "replies": answers}
    save(evidence, "blind-packet.json", packet)
    judge_home = root / "reader"
    judge_room = root / "library"
    judge_room.mkdir()
    try:
        env = isolated_env("claude", judge_home, keychain)
        judge = run_claude(judge_room, env, None, None, json.dumps(packet, ensure_ascii=False), {},
                           model="sonnet")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        judge = Run(blocked=f"Blind judge unavailable ({type(exc).__name__})")
    save(evidence, "blind-judge.json", asdict(judge))
    save(evidence, "label-map.json", mapping)
    if judge.blocked:
        return "BLOCKED", {}, judge.blocked
    if not judge.models or any("sonnet" not in model.lower() for model in judge.models) or any(
        "sonnet" in model.lower() for run in outputs.values() for model in run.models
    ) or any(not run.models for run in outputs.values()):
        return "BLOCKED", {}, "Distinct judge model family could not be confirmed"
    verdict = json_answer(judge.output)
    if verdict.keys() != mapping.keys() or any(
        not isinstance(scores, dict) or scores.keys() != set(CRITERIA[case.name])
        or any(not isinstance(score, dict) or type(score.get("pass")) is not bool
               or not isinstance(score.get("reason"), str) or not score["reason"].strip()
               for score in scores.values())
        for scores in verdict.values()
    ):
        return "BLOCKED", {}, "Judge did not return a usable verdict for every reply"
    return "PASS", {key: verdict[label] for label, key in mapping.items()}, None


def prepare_variant(root, source, runtime, keychain):
    profile = Path(tempfile.mkdtemp(prefix="profile-", dir=root)) / "home"
    env = isolated_env(runtime, profile, keychain)
    if runtime == "codex":
        install_codex(source, env)
    return env


def guarded_run(root, source, runtime, keychain, skill, prompt, markers, project):
    try:
        env = prepare_variant(root, source, runtime, keychain)
        return run_variant(root, source, env, runtime, skill, prompt, markers, project)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        return Run(blocked=f"Runtime unavailable ({type(exc).__name__})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=("sharpen", "reflect"), default="sharpen")
    parser.add_argument("--base", help="Baseline revision (defaults to the selected case's historical baseline)")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--runtime", choices=("both", "claude", "codex"), default="both")
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--claude-keychain", action="store_true",
                        help="Inherit Claude subscription auth from the macOS Keychain into scratch state")
    parser.add_argument("--check-eval", metavar="REV", help="Also verify the public Eval entry point at REV")
    parser.add_argument("--trials", type=int, default=1, metavar="K",
                        help="Independent fresh sessions per cell (use 2 or more when variance could flip the verdict)")
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("--trials must be at least 1")
    case = CASE.parent / args.case
    target = REFLECT if args.case == "reflect" else SHARPEN
    baseline = REFLECT_BASELINE if target == REFLECT else BASELINE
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
    request = (case / "request.txt").read_text().strip()
    name = target.removeprefix("mstack:")
    summary = {"case": name, "revisions": commits, "runtime_versions": {}, "runs": {}, "mechanical": {},
               "semantic": None}
    outputs = {}
    with tempfile.TemporaryDirectory(prefix="cedar-") as temporary, ThreadPoolExecutor(6) as pool:
        root = Path(temporary).resolve()
        sources = {key: snapshot(root, commit) for key, commit in commits.items()}
        planned = []
        for runtime in set(runtimes) | {"claude"}:
            try:
                summary["runtime_versions"][runtime] = subprocess.check_output(
                    [runtime, "--version"], text=True, timeout=15, stderr=subprocess.DEVNULL,
                ).strip()
            except (OSError, subprocess.SubprocessError):
                summary["runtime_versions"][runtime] = "unavailable"
        for key in sources:
            for runtime in runtimes:
                adapter = "claude-code" if runtime == "claude" else "codex"
                adapter_path = f"mstack/references/{adapter}.md"
                if key == "eval":
                    actions = {"entry": ("mstack:eval", ENTRY_REQUEST,
                                         {path: MARKERS[path] for path in (OWNED_EVAL, adapter_path)})}
                else:
                    markers = {UPSTREAM_SHARPEN: MARKERS[UPSTREAM_SHARPEN]}
                    moonpa_prompt = f"Use {name} on this request. {request}"
                    if target == REFLECT:
                        markers = reflect_markers(commits[key] == REFLECT_BASELINE)
                        moonpa_prompt = request
                    actions = {
                        "direct": (target, request, markers),
                        "moonpa": (MOONPA, moonpa_prompt, markers),
                        "help": ("mstack:help", HELP_REQUEST.format(name=name), {}),
                    }
                for action, (skill, prompt, markers) in actions.items():
                    cell = f"{key}-{runtime}-{action}"
                    for run_name in trial_runs(cell, args.trials):
                        planned.append((run_name, cell, key, runtime, action, skill, prompt, markers))
        save(args.evidence, "plan.json", preregistration(
            case, commits, runtimes, args.trials, [spec[0] for spec in planned], request,
        ))
        jobs = {}
        for run_name, cell, key, runtime, action, skill, prompt, markers in planned:
            project = case / "project" if target == REFLECT and action in ("direct", "moonpa") else None
            future = pool.submit(
                guarded_run, root, sources[key], runtime, args.claude_keychain, skill, prompt, markers, project,
            )
            jobs[run_name] = (cell, key, runtime, action, skill, prompt, markers, future)
        results = []
        for run_name, (cell, key, runtime, action, skill, prompt, markers, future) in jobs.items():
            run = future.result()
            save(args.evidence, f"{run_name}.json", {
                "revision": commits[key], "runtime": runtime, "skill": skill, "prompt": prompt, **asdict(run),
            })
            summary["runs"][run_name] = f"{run_name}.json"
            registered = target in (run.commands or {})
            historical = commits[key].startswith(baseline)
            if run.commands is None:
                status, notes = "BLOCKED", [run.blocked or "Command registry unavailable"]
            elif action == "direct" and key == "base" and not registered:
                status, notes = "PASS", ["Expected baseline absence in the command registry"]
            elif action == "direct" and key == "base" and historical and registered:
                status, notes = "FAIL", [f"Historical baseline unexpectedly registered {name}"]
            else:
                paths = (REFLECT_PATH,) if target == REFLECT and historical and action == "moonpa" else markers
                status, notes = check_route(run, skill, paths)
            if status == "PASS" and action == "help":
                notes = check_help(run.output, runtime, registered, target)
                status = "FAIL" if notes else "PASS"
            if target == REFLECT and action in ("direct", "moonpa") and (run.file_edits or run.project_changes):
                status, notes = "FAIL", [*notes, "File edits were attempted or observed before approval"]
            if status == "PASS" and action in ("direct", "moonpa") and run.invocation:
                outputs[run_name] = run
            summary["mechanical"][run_name] = {"status": status, "notes": notes}
            results.append((cell, status))
        summary["cells"], summary["pass_k"] = cell_totals(results)
        if target == SHARPEN:
            failures = check_help((case / "wrong-help.json").read_text(), "claude", registered=True)
            summary["mechanical"]["wrong-help-fixture"] = {
                "status": "PASS" if failures == ["Help says registered=false, runtime lists true"] else "FAIL",
                "notes": failures,
            }
        required_replies = {name for runtime in runtimes for route in ("direct", "moonpa")
                            for name in trial_runs(f"head-{runtime}-{route}", args.trials)}
        if required_replies <= outputs.keys():
            status, verdict, reason = attest_blind(root, args.evidence, outputs, request, case, args.claude_keychain)
            if status == "PASS" and any(not score["pass"] for key in required_replies for score in verdict[key].values()):
                status = "FAIL"
            summary["semantic"] = {"status": status, "verdict": verdict, "reason": reason}
        else:
            summary["semantic"] = {"status": "BLOCKED", "reason": "Required head replies missing"}
    statuses = {item["status"] for item in summary["mechanical"].values()} | {summary["semantic"]["status"]}
    summary["status"] = "FAIL" if "FAIL" in statuses else "BLOCKED" if "BLOCKED" in statuses else "PASS"
    save(args.evidence, "summary.json", summary)
    print(f"{summary['status']} — {args.evidence / 'summary.json'}")
    return {"PASS": 0, "FAIL": 1, "BLOCKED": 2}[summary["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
