#!/usr/bin/env python3
"""Replay the sharpen case against two committed mstack revisions."""

import argparse
import json
import os
import re
import secrets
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
MOONPA = "mstack:moonpa-mode"
CRITERIA = ("four_questions", "observed_choice", "user_preference")
HELP_REQUEST = (
    "How do I use sharpen with mstack in this session? Tell me if it's registered as its own "
    "command here, how to call it directly if available, and how to use it through moonpa-mode."
)
HELP_SCHEMA = {
    "type": "object",
    "properties": {
        "registered": {"type": "boolean", "description": "Is sharpen registered as a standalone command?"},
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
    OWNED_EVAL: "**Define the comparison.**",
    "mstack/references/codex.md": "# mstack in Codex",
    "mstack/references/claude-code.md": "# mstack in Claude Code",
}


def json_answer(answer):
    body = re.fullmatch(r"```(?:json)?\s*([\s\S]*?)\s*```", answer.strip())
    try:
        obj = json.loads(body[1] if body else answer)
    except json.JSONDecodeError:
        return {}
    return obj if isinstance(obj, dict) else {}


def names_command(invocation, command):
    return isinstance(invocation, str) and re.match(re.escape(command) + r"(?=$|\s)", invocation)


def check_help(answer, runtime, registered):
    claims = json_answer(answer)
    if type(claims.get("registered")) is not bool or not {"direct", "moonpa"} <= claims.keys():
        return ["Help did not return its registration and invocation claims as requested"]
    prefix = "$" if runtime == "codex" else "/"
    failures = []
    if claims["registered"] != registered:
        failures.append(f"Help says registered={str(claims['registered']).lower()}, "
                        f"runtime lists {str(registered).lower()}")
    direct = claims["direct"]
    if registered and not names_command(direct, prefix + SHARPEN):
        failures.append("Help did not give the registered direct invocation")
    if not registered and direct is not None:
        failures.append("Help proposed an unregistered direct invocation")
    route = claims["moonpa"]
    if not names_command(route, prefix + MOONPA) or not re.search(r"\bsharpen\b", route):
        failures.append("Help did not give the moonpa-mode invocation for sharpen")
    return failures


def save(directory, filename, value):
    (directory / filename).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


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


def run_variant(root, source, env, runtime, skill, prompt, paths):
    room = Path(tempfile.mkdtemp(prefix="desk-", dir=root))
    markers = {path: MARKERS[path] for path in paths}
    schema = HELP_SCHEMA if skill == "mstack:help" else None
    if runtime == "codex":
        return run_codex(room, env, skill, prompt, markers, schema=schema)
    return run_claude(room, env, source / "plugins" / "mstack", skill, prompt, markers, schema=schema)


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


def attest_blind(root, evidence, outputs, request, keychain):
    shuffled = list(outputs)
    secrets.SystemRandom().shuffle(shuffled)
    mapping = {f"Reply {i}": key for i, key in enumerate(shuffled, 1)}
    answers = {}
    for label, key in mapping.items():
        answer = outputs[key].output
        # Strip provenance if the reply echoed a runtime or one of the skill paths.
        answer = re.sub(r"(?i)(?:\$|/)?mstack:[\w-]+|\b(?:Codex|Claude(?: Code)?|Opus|Sonnet)\b",
                        "[redacted]", answer)
        answers[label] = re.sub(re.escape(str(root)) + r"[^\s`'\")]*", "[local path]", answer)
    packet = {"request": request, "criteria": (CASE / "rubric.md").read_text(), "replies": answers}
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
        not isinstance(scores, dict) or scores.keys() != set(CRITERIA)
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


def guarded_run(*args):
    try:
        return run_variant(*args)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        return Run(blocked=f"Runtime unavailable ({type(exc).__name__})")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default=BASELINE)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--runtime", choices=("both", "claude", "codex"), default="both")
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--claude-keychain", action="store_true",
                        help="Inherit Claude subscription auth from the macOS Keychain into scratch state")
    parser.add_argument("--check-eval", metavar="REV", help="Also verify the public Eval entry point at REV")
    args = parser.parse_args()
    os.umask(0o077)
    args.evidence.mkdir(parents=True)
    runtimes = ("codex", "claude") if args.runtime == "both" else (args.runtime,)
    refs = {"base": args.base, "head": args.head}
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
    request = (CASE / "request.txt").read_text().strip()
    summary = {"revisions": commits, "runtime_versions": {}, "runs": {}, "mechanical": {},
               "semantic": None}
    outputs = {}
    with tempfile.TemporaryDirectory(prefix="cedar-") as temporary, ThreadPoolExecutor(6) as pool:
        root = Path(temporary).resolve()
        sources = {key: snapshot(root, commit) for key, commit in commits.items()}
        jobs = {}
        for runtime in set(runtimes) | {"claude"}:
            try:
                summary["runtime_versions"][runtime] = subprocess.check_output(
                    [runtime, "--version"], text=True, timeout=15, stderr=subprocess.DEVNULL,
                ).strip()
            except (OSError, subprocess.SubprocessError):
                summary["runtime_versions"][runtime] = "unavailable"
        for key, source in sources.items():
            for runtime in runtimes:
                adapter = "claude-code" if runtime == "claude" else "codex"
                actions = {"entry": ("mstack:eval", ENTRY_REQUEST, (OWNED_EVAL, f"mstack/references/{adapter}.md"))} if key == "eval" else {
                    "direct": (SHARPEN, request, (UPSTREAM_SHARPEN,)),
                    "moonpa": (MOONPA, f"Use sharpen on this request. {request}", (UPSTREAM_SHARPEN,)),
                    "help": ("mstack:help", HELP_REQUEST, ()),
                }
                try:
                    env = prepare_variant(root, source, runtime, args.claude_keychain)
                    problem = None
                except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
                    problem = f"Isolated runtime setup unavailable ({type(exc).__name__})"
                for action, (skill, prompt, paths) in actions.items():
                    name = f"{key}-{runtime}-{action}"
                    future = None if problem else pool.submit(
                        guarded_run, root, source, env, runtime, skill, prompt, paths,
                    )
                    jobs[name] = (key, runtime, action, skill, paths, future, problem)
        for name, (key, runtime, action, skill, paths, future, problem) in jobs.items():
            run = future.result() if future else Run(blocked=problem)
            save(args.evidence, f"{name}.json", {
                "revision": commits[key], "runtime": runtime, "skill": skill, **asdict(run),
            })
            summary["runs"][name] = f"{name}.json"
            registered = SHARPEN in (run.commands or {})
            if run.commands is None:
                status, notes = "BLOCKED", [run.blocked or "Command registry unavailable"]
            elif action == "direct" and key == "base" and not registered:
                status, notes = "PASS", ["Expected baseline absence in the command registry"]
            elif action == "direct" and key == "base" and commits[key].startswith(BASELINE) and registered:
                status, notes = "FAIL", ["Historical baseline unexpectedly registered sharpen"]
            else:
                status, notes = check_route(run, skill, paths)
            if status == "PASS" and action == "help":
                notes = check_help(run.output, runtime, registered)
                status = "FAIL" if notes else "PASS"
            if status == "PASS" and action in ("direct", "moonpa") and run.invocation:
                outputs[name] = run
            summary["mechanical"][name] = {"status": status, "notes": notes}
        failures = check_help((CASE / "wrong-help.json").read_text(), "claude", registered=True)
        summary["mechanical"]["wrong-help-fixture"] = {
            "status": "PASS" if failures == ["Help says registered=false, runtime lists true"] else "FAIL",
            "notes": failures,
        }
        required_replies = {f"head-{runtime}-{route}" for runtime in runtimes for route in ("direct", "moonpa")}
        if required_replies <= outputs.keys():
            status, verdict, reason = attest_blind(root, args.evidence, outputs, request, args.claude_keychain)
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
