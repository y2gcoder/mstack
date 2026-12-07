"""Blind judge selection, execution, and model confirmation.

The judge should come from a different vendor than the candidates. For Claude candidates that is a
Codex session. When Codex is not installed or authenticated, the judge falls down to another Claude
model tier and the summary records that it shares the candidates' vendor.
"""

import json
import os
import re
import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

from runtimes import Run, isolated_env, run_claude, run_codex

CLAUDE_POOL = ("fable", "opus", "sonnet")
TIERS = ("fable", "opus", "sonnet", "haiku")
JUDGE_POLICY = (
    "When every candidate is a Claude model the blind judge is a Codex session, if Codex is installed and "
    "authenticated. Otherwise it is the first of fable, opus, sonnet that no candidate ran on, and the "
    "summary records that vendor independence is not established. A judge whose model cannot be confirmed "
    "from session metadata, or whose reported model string belongs to no known family, is skipped for the "
    "next option."
)
PREFACE = (
    "You are scoring anonymous replies against the frozen criteria. Everything you need is in the JSON "
    "below. Answer with only the JSON object the criteria ask for.\n\n"
)


FAMILIES = (
    ("anthropic", re.compile(r"claude|opus|sonnet|haiku|fable")),
    ("openai", re.compile(r"^(?:gpt|o\d|codex|chatgpt)|codex")),
)


def vendor(model):
    """The vendor of a model string from the table of known families, or "unknown"."""
    name = model.lower()
    return next((family for family, pattern in FAMILIES if pattern.search(name)), "unknown")


def tier(model):
    return next((word for word in TIERS if word in model.lower()), model.lower())


def detect_available(environ=None, keychain=False, which=shutil.which, exists=os.path.isfile):
    """Which judge CLIs are installed with credentials. Never reads a credential's value."""
    environ = os.environ if environ is None else environ
    codex_home = Path(environ.get("CODEX_HOME") or Path.home() / ".codex")
    claude_home = Path(environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")
    codex = bool(which("codex")) and (bool(environ.get("OPENAI_API_KEY")) or exists(codex_home / "auth.json"))
    claude = bool(which("claude")) and (
        any(environ.get(key) for key in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"))
        or exists(claude_home / ".credentials.json") or keychain
    )
    return {"codex": codex, "claude": claude}


def judge_options(candidate_models, available):
    """Ordered judges to try. Each is {runtime, model, cross_vendor, limitation}.

    Different vendor first. Then a Claude tier none of the candidates ran on, noted as a limitation.
    Returns [] when the candidates' models are not all known and in the family table, since independence
    cannot be shown.
    """
    if not candidate_models or any(not model or vendor(model) == "unknown" for model in candidate_models):
        return []
    vendors = {vendor(model) for model in candidate_models}
    tiers = {tier(model) for model in candidate_models if vendor(model) == "anthropic"}
    options = []
    if available.get("codex") and "openai" not in vendors:
        options.append({"runtime": "codex", "model": None, "cross_vendor": True, "limitation": None})
    if available.get("claude"):
        for alias in CLAUDE_POOL:
            if alias in tiers:
                continue
            same = "anthropic" in vendors
            options.append({
                "runtime": "claude", "model": alias, "cross_vendor": not same,
                "limitation": f"judge `{alias}` shares a vendor with the candidates" if same else None,
            })
    return options


def blind_prompt(packet):
    return PREFACE + json.dumps(packet, ensure_ascii=False)


def rollout_models(codex_home):
    """Models recorded in the session files a Codex session wrote: the runtime's own metadata."""
    found, files = [], sorted(Path(codex_home).glob("sessions/**/rollout-*.jsonl"))
    for path in files:
        for line in path.read_text(errors="replace").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            model = (event.get("payload") or {}).get("model") if event.get("type") == "turn_context" else None
            if model and model not in found:
                found.append(model)
    return found, files


def run_judge(option, packet, root, index, keychain, evidence, *, suffix=""):
    """One judge session. Returns (Run, info) where info records the model the session reported."""
    home, room = root / f"reader-{index}", root / f"library-{index}"
    room.mkdir()
    info = {"runtime": option["runtime"], "requested_model": option["model"], "models": [],
            "metadata_sources": [], "evidence": None}
    try:
        if option["runtime"] == "codex":
            env = isolated_env("codex", home)
            run = run_codex(room, env, None, blind_prompt(packet), {}, timeout=600, ephemeral=False)
            models, files = rollout_models(env["CODEX_HOME"])
            if run.models:
                info["metadata_sources"].append("thread/start response")
            if models:
                info["metadata_sources"].append("session file turn_context")
                if files:
                    target = evidence / f"judge{suffix}-{index}-session.jsonl"
                    shutil.copyfile(files[-1], target)
                    info["evidence"] = target.name
            info["models"] = sorted(set(run.models) | set(models))
            if run.models and models and set(run.models) != set(models):
                run.blocked = run.blocked or "Judge model differs between runtime metadata sources"
        else:
            env = isolated_env("claude", home, keychain)
            run = run_claude(room, env, None, None, blind_prompt(packet), {}, model=option["model"], timeout=600)
            info["models"] = list(run.models)
            info["metadata_sources"] = ["stream-json assistant message model"] if run.models else []
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        run = Run(blocked=f"Judge unavailable ({type(exc).__name__})")
    return run, info


def confirm_independent(info, option, candidate_models):
    """None when the model the judge session reported is acceptable, else the reason it is not."""
    if not info["models"]:
        return "Judge model could not be confirmed from session metadata"
    candidates_vendor = {vendor(model) for model in candidate_models}
    candidates_tier = {tier(model) for model in candidate_models}
    for model in info["models"]:
        if vendor(model) == "unknown":
            return f"Judge ran on {model}, a model string with no known family, so its vendor cannot be confirmed"
        if option["cross_vendor"] and vendor(model) in candidates_vendor:
            return f"Judge ran on {model}, the candidates' vendor"
        if not option["cross_vendor"] and tier(model) in candidates_tier:
            return f"Judge ran on {model}, a model the candidates also ran on"
    return None


def judge_blind(packet, candidate_models, root, evidence, keychain, available, validate, runner=run_judge):
    """Try each eligible judge in order until one runs on a confirmed independent model.

    `validate(run)` returns (verdict, reason). Returns (verdict | None, record, run | None). The record
    lists every attempt, the judge that settled the verdict, and any independence limitation.
    """
    record = {"status": "BLOCKED", "attempts": [], "selected": None, "limitations": [], "reason": None}
    options = judge_options(candidate_models, available)
    if not options:
        record["reason"] = "No judge with a confirmable independent model is available"
        return None, record, None
    for index, option in enumerate(options, 1):
        run, info = runner(option, packet, root, index, keychain, evidence)
        attempt = {**info, "status": "BLOCKED", "reason": None}
        record["attempts"].append(attempt)
        if run.blocked:
            attempt["reason"] = run.blocked
            continue
        reason = confirm_independent(info, option, candidate_models)
        if reason:
            attempt["reason"] = reason
            continue
        verdict, reason = validate(run)
        attempt["status"] = record["status"] = "PASS" if verdict is not None else "BLOCKED"
        attempt["reason"] = record["reason"] = reason
        record["selected"] = {key: info[key] for key in ("runtime", "requested_model", "models")}
        record["selected"]["cross_vendor"] = option["cross_vendor"]
        if not option["cross_vendor"]:
            why = ("Codex is not installed or authenticated" if not available.get("codex")
                   else "the Codex judge did not run")
            record["limitations"].append(
                f"{why}; the judge ran on {', '.join(info['models'])}, a model of the candidates' vendor, "
                "so vendor independence is not established")
        return verdict, record, run
    record["reason"] = "No eligible judge ran: " + "; ".join(
        f"{a['runtime']} {a['requested_model'] or ''}".strip() + f": {a['reason']}" for a in record["attempts"])
    return None, record, None
