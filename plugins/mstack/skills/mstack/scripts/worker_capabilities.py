"""Read-only discovery for role execution."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from shutil import which
import subprocess
import sys
from typing import Literal, NotRequired, TypedDict


Status = Literal["ready", "unconfirmed", "unavailable"]
FEATURES = ("isolate", "start", "await", "read", "model", "effort")


class Model(TypedDict):
    model: str
    canonical: str
    family: str
    provider: str
    efforts: list[str]
    explicit_only: NotRequired[bool]
    native_model: NotRequired[str]


@dataclass(frozen=True)
class Check:
    status: Status
    reason: str

    def report(self):
        return {"status": self.status, "reason": self.reason}


def command(*args, input=None, env=None):
    try:
        return subprocess.run(
            args, input=input, env=env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def mapping(value):
    return value if isinstance(value, dict) else {}


def sequence(value):
    return value if isinstance(value, list) else []


def decode(value):
    try:
        return mapping(json.loads(value))
    except (TypeError, ValueError):
        return {}


def json_command(*args, env=None):
    result = command(*args, env=env)
    return decode(result.stdout) if result and result.returncode == 0 else {}


def catalog_model(model, canonical, family, provider, efforts):
    if not isinstance(model, str) or not model or not isinstance(canonical, str) or not canonical:
        return None
    levels = [effort for effort in efforts if isinstance(effort, str)] if isinstance(efforts, list) else []
    if not levels:
        return None
    return Model(model=model, canonical=canonical, family=family, provider=provider, efforts=levels)


def codex_catalog(_parent_model):
    auth = command("codex", "login", "status")
    if not auth:
        return Check("unconfirmed", "Codex login status could not be checked"), []
    if auth.returncode != 0:
        status = (auth.stdout + auth.stderr).strip().lower()
        if "not logged in" in status:
            return Check("unavailable", "Codex is not signed in"), []
        return Check("unconfirmed", "Codex login status could not be confirmed"), []
    catalog = json_command("codex", "debug", "models")
    models = []
    for row in sequence(catalog.get("models")):
        if not isinstance(row, dict):
            continue
        visibility = row.get("visibility")
        if visibility != "list" and not (visibility == "hide" and row.get("supported_in_api") is True):
            continue
        slug = row.get("slug")
        family = re.fullmatch(r"gpt-[\d.]+-([a-z]+)", slug) if isinstance(slug, str) else None
        levels = [mapping(level).get("effort") for level in sequence(row.get("supported_reasoning_levels"))]
        model = catalog_model(slug, slug, family[1] if family else "", "openai", levels)
        if model:
            if visibility == "hide":
                model["explicit_only"] = True
            models.append(model)
    if not any(not model.get("explicit_only") for model in models):
        return Check("unconfirmed", "Codex authentication is confirmed; model catalog is unavailable"), []
    return Check("ready", "Codex authentication and model catalog confirmed"), models


CLAUDE_FAMILIES = ("fable", "opus", "sonnet", "haiku")
CLAUDE_EXPLICIT_MODES = ("default", "best", "opusplan")


def claude_model_options(requested_model, env):
    request_id = "mstack-models"
    request = json.dumps({
        "type": "control_request", "request_id": request_id, "request": {"subtype": "initialize"},
    })
    args = [
        "claude", "-p", "--verbose", "--input-format", "stream-json", "--output-format", "stream-json",
        "--no-session-persistence", "--strict-mcp-config", "--settings", '{"disableAllHooks":true}',
    ]
    if requested_model:
        args.extend(["--model", requested_model])
    result = command(*args, input=request + "\n", env=env)
    response_data = {}
    if result and result.returncode == 0:
        for line in result.stdout.splitlines():
            item = decode(line)
            response = mapping(item.get("response"))
            if item.get("type") == "control_response" and response.get("request_id") == request_id:
                response_data = mapping(response.get("response"))
                break
    models = {}
    for row in sequence(response_data.get("models")):
        row = mapping(row)
        alias = row.get("value")
        canonical = row.get("resolvedModel")
        family = re.match(r"claude-(fable|opus|sonnet|haiku)(?:-|$)", canonical) if isinstance(canonical, str) else None
        model = catalog_model(alias, canonical, family[1] if family else "", "anthropic", row.get("supportedEffortLevels"))
        if model:
            models[model["model"]] = model
    version = re.match(r"(\d+)\.(\d+)\.(\d+)", str(response_data.get("claude_code_version", "")))
    return models, tuple(map(int, version.groups())) if version else ()


def claude_context_alias(models, family, env):
    base = models.get(family)
    alias = f"{family}[1m]"
    if not base or alias in models or env.get("CLAUDE_CODE_DISABLE_1M_CONTEXT") == "1":
        return
    explicit = models.get(f'{base["canonical"]}[1m]')
    version = re.fullmatch(rf"claude-{family}-(\d+)(?:-(\d+))?(?:-\d{{8}})?", base["canonical"])
    # Claude Code omits these aliases when the selected model already has a 1M context.
    native = version and (int(version[1]), int(version[2] or 0)) >= ((4, 7) if family == "opus" else (5, 0))
    if explicit or native:
        models[alias] = {**(explicit or base), "model": alias, "explicit_only": True}


def claude_catalog(parent_model):
    login = command("claude", "auth", "status", "--json")
    auth = decode(login.stdout) if login else {}
    if auth.get("loggedIn") is not True:
        if auth.get("loggedIn") is False:
            return Check("unavailable", "Claude Code is not signed in"), []
        return Check("unconfirmed", "Claude Code login status could not be confirmed"), []
    env = {key: value for key, value in os.environ.items() if key != "CLAUDECODE"}
    models, version = claude_model_options(parent_model, env)
    if not models:
        return Check("unconfirmed", "Claude Code authentication is confirmed; model catalog is unavailable"), []
    canonicals = {choice["canonical"]: choice["family"] for choice in models.values()}
    for alias in CLAUDE_FAMILIES:
        if alias not in models and alias in canonicals.values():
            choices, _ = claude_model_options(alias, env)
            choice = choices.get(alias)
            if choice and canonicals.get(choice["canonical"]) == alias:
                models[alias] = choice
    if "best" not in models and version:
        # Claude Code 2.1.321 changed the alias from Fable to Opus.
        best = models.get("opus" if version >= (2, 1, 321) else "fable")
        if best:
            models["best"] = {**best, "model": "best"}
    if "opusplan" not in models and all(family in models for family in ("opus", "sonnet")):
        choices, _ = claude_model_options("opusplan", env)
        plan = choices.get("opusplan")
        if plan and plan["canonical"] == models["sonnet"]["canonical"]:
            models["opusplan"] = plan
    for alias in CLAUDE_EXPLICIT_MODES:
        if alias in models:
            models[alias]["explicit_only"] = True
    for family in ("opus", "sonnet"):
        claude_context_alias(models, family, env)
    for model in list(models.values()):
        canonical = model["canonical"]
        if model["model"] not in CLAUDE_EXPLICIT_MODES:
            models.setdefault(canonical, {**model, "model": canonical})
    return Check("ready", "Claude Code authentication and model catalog confirmed"), list(models.values())


RUNTIMES = {
    "codex": ("codex", codex_catalog),
    "claude": ("claude", claude_catalog),
}



def catalog_runtime(model, parent, capabilities):
    owners = {
        runtime for (runtime, _), capability in capabilities.items()
        if any(model in (entry["model"], entry["canonical"]) for entry in capability["models"])
    }
    if len(owners) > 1:
        raise ValueError(f"{model} matches multiple runtimes; use a canonical model ID")
    if owners:
        return owners.pop()
    if model.startswith("claude-") or model in (*CLAUDE_FAMILIES, *CLAUDE_EXPLICIT_MODES, "opus[1m]", "sonnet[1m]"):
        return "claude"
    if model.startswith("gpt-"):
        return "codex"
    return parent


def rex_path(rex_target):
    if not which("rex"):
        return Check("unavailable", "Rex is not installed"), ()
    if not which("bun"):
        node = command("node", "--version")
        version = re.match(r"v(\d+)", node.stdout) if node and node.returncode == 0 else None
        if not version or int(version[1]) < 24:
            return Check("unavailable", "Rex launch scripts require Bun or Node 24+"), ()
    if not rex_target:
        return Check("unconfirmed", "Rex is installed; supply an explicit full block ID to check the launch target"), ()
    if not re.fullmatch(r"block:[\da-fA-F]{8}(?:-[\da-fA-F]{4}){3}-[\da-fA-F]{12}", rex_target):
        return Check("unavailable", "Rex launch requires a full block ID"), ()
    args = ("rex", "--autostart=false", "-s", rex_target)
    inspect = (*args, "block", "inspect", rex_target, "--json")
    result = json_command(*inspect)
    block = mapping(result.get("block"))
    if block.get("block_id") != rex_target or not result.get("session_id") or not block.get("window_id"):
        return Check("unavailable", "Rex server or explicit block could not be reached"), ()
    if os.environ.get("REX_SERVER"):
        local_env = {key: value for key, value in os.environ.items() if key != "REX_SERVER"}
        local = json_command(*inspect, env=local_env)
        local_block = mapping(local.get("block"))
        if (local.get("session_id") != result["session_id"]
                or local_block.get("block_id") != rex_target or local_block.get("host_id") != block.get("host_id")):
            return Check("unconfirmed", "Local authentication and model checks do not cover the selected Rex server"), ()
    status = json_command(*args, "-b", rex_target, "block", "call", "program_status")
    if not isinstance(status.get("records"), list):
        return Check("unconfirmed", "Rex block is reachable; program status access could not be confirmed"), ()
    return Check("ready", "Rex block and program status access confirmed"), FEATURES


def orca_executable():
    if executable := os.environ.get("ORCA_CLI_COMMAND"):
        return executable
    if os.environ.get("ORCA_DEV_REPO_ROOT"):
        return "orca-dev"
    if sys.platform.startswith("linux") and not (
        os.environ.get("ORCA_TERMINAL_HANDLE") or os.environ.get("ORCA_AGENT_SESSION_ID")
    ):
        return "orca-ide"
    return "orca"


def orca_path(executable):
    if not which(executable):
        return Check("unavailable", "Orca is not installed"), ()
    status = mapping(json_command(executable, "status", "--environment", "local", "--json").get("result"))
    runtime = mapping(status.get("runtime"))
    if runtime.get("state") != "ready" or runtime.get("reachable") is not True:
        return Check("unavailable", "The local Orca runtime is not reachable and ready"), ()
    skills = sequence(mapping(json_command(executable, "skills", "installed", "--json").get("result")).get("skills"))
    if not any(mapping(skill).get("name") == "orchestration" for skill in skills):
        return Check("unconfirmed", "Could not confirm that the Orca orchestration skill is installed"), ()
    schema = json_command(executable, "agent-context", "--json")
    start = next((row for row in sequence(schema.get("commands"))
                  if mapping(row).get("command") == "orchestration worker-start"), {})
    if not {"model", "effort", "worktree"}.issubset(sequence(start.get("flags"))):
        return Check("unconfirmed", "Could not confirm Orca worktree, model, and effort launch options"), ()
    current = json_command(executable, "worktree", "current", "--environment", "local", "--json")
    worktree = mapping(mapping(current.get("result")).get("worktree"))
    path = worktree.get("path")
    if (worktree.get("hostId") != "local" or not isinstance(path, str) or not path
            or not Path.cwd().resolve().is_relative_to(Path(path).resolve())):
        return Check("unconfirmed", "Orca is ready; no local Orca worktree matches this checkout"), ()
    workers = json_command(executable, "orchestration", "worker-list", "--environment", "local", "--limit", "1", "--json")
    if workers.get("ok") is not True:
        return Check("unconfirmed", "Orca worker-list permission could not be confirmed"), ()
    return Check("ready", "Orca orchestration, local worktree, and worker-list access confirmed"), FEATURES


def rex_paths(_parent, rex_target):
    route = rex_path(rex_target)
    return dict.fromkeys(("codex", "claude"), route)


def orca_paths(_parent, target):
    executable = orca_executable()
    route = orca_path(executable)
    routes = dict.fromkeys(("codex", "claude"), route)
    if route[0].status != "ready":
        return routes
    if target and not orca_terminal(executable, target):
        return dict.fromkeys(routes, (Check("unavailable", "Explicit local Orca target could not be confirmed"), ()))
    for runtime in routes:
        accounts = json_command(executable, "account", "list", "--agent", runtime, "--json")
        if accounts.get("ok") is not True:
            routes[runtime] = Check("unconfirmed", "Could not confirm which account Orca uses"), route[1]
            continue
        result = mapping(accounts.get("result"))
        selected = [result.get("activeAccountId"), *mapping(result.get("activeAccountIdsByRuntime")).values()]
        if any(account and account != "system" for account in selected):
            routes[runtime] = Check("unconfirmed", "Catalog for the selected Orca-managed account was not checked"), route[1]
        elif mapping(result.get("systemDefault")).get("hasAuth") is False:
            routes[runtime] = Check("unavailable", "Orca reports no authentication for this runtime"), route[1]
    return routes


def native_paths(parent, _rex_target):
    return {parent: (Check("unconfirmed", "Check the active native delegation tool, permissions, and model overrides"), ())}


HARNESSES = {
    "native": (native_paths, None),
    "rex": (rex_paths, "harness-rex.md"),
    "orca": (orca_paths, "harness-orca.md"),
}
NATIVE_REFERENCES = {"codex": "codex.md", "claude": "claude-code.md"}


def native_catalog(runtime, models, parent_model):
    if runtime != "claude" or not parent_model:
        return models
    family = re.match(r"claude-(fable|opus|sonnet|haiku)(?:-|$)", parent_model)
    if not family:
        return models
    exact = next((model for model in models if model["model"] == parent_model), None)
    return [
        {**exact, "model": model["model"]} if model["model"] == family[1] else model
        for model in models if exact or model["model"] != family[1]
    ]


def claude_native_aliases(native_models, cli_models):
    rows = {model["model"]: model for model in native_models}
    for model in cli_models:
        alias = model["model"]
        if alias not in ("best", "default") or alias in rows:
            continue
        target = rows.get(model["family"])
        if target and target["canonical"] == model["canonical"]:
            rows[alias] = {**target, "model": alias, "native_model": target["model"], "explicit_only": True}
    return list(rows.values())



def discover(parent, rex_target=None, *, parent_model=None, targets=None):
    """Inspect local runtimes and registered worker paths without starting workers."""
    targets = {"rex": rex_target, **(targets or {})}
    catalogs = {}
    for runtime, (executable, probe) in RUNTIMES.items():
        if which(executable):
            catalogs[runtime] = probe(parent_model if runtime == parent else None)
        else:
            catalogs[runtime] = Check("unavailable", f"{executable} CLI is not installed"), []

    results = {}
    for harness, (probe, reference) in HARNESSES.items():
        paths = probe(parent, targets.get(harness))
        for runtime, (catalog, models) in catalogs.items():
            route, features = paths.get(runtime, (
                Check("unavailable", "Native delegation uses the current runtime" if harness == "native"
                      else "Execution path does not support this runtime"), (),
            ))
            if "unavailable" in (catalog.status, route.status):
                status = "unavailable"
            elif "unconfirmed" in (catalog.status, route.status):
                status = "unconfirmed"
            else:
                status = "ready"
            options = native_catalog(runtime, models, parent_model) if harness == "native" and runtime == parent else models
            results[runtime, harness] = {
                "status": status,
                "adapter_reference": reference or NATIVE_REFERENCES.get(runtime),
                "reason": f"{catalog.reason}. {route.reason}.",
                "models": options,
                "features": list(features),
                "checks": {"runtime": catalog.report(), "execution": route.report()},
            }
    return results


def confirm_rex_caller(target):
    return target


def orca_terminal(executable, target):
    result = json_command(executable, "terminal", "show", "--terminal", target, "--environment", "local", "--json")
    terminal = mapping(mapping(result.get("result")).get("terminal"))
    handle = terminal.get("handle")
    if (terminal.get("connected") is True and terminal.get("orphaned") is not True
            and terminal.get("executionHostId") == "local"
            and handle == target):
        return terminal
    return {}


def confirm_orca_caller(target):
    target = target or os.environ.get("ORCA_TERMINAL_HANDLE")
    if not target:
        return None
    terminal = orca_terminal(orca_executable(), target)
    path = terminal.get("worktreePath")
    if isinstance(path, str) and path and Path.cwd().resolve().is_relative_to(Path(path).resolve()):
        return terminal["handle"]
    return None


CALLER_PROBES = {"rex": confirm_rex_caller, "orca": confirm_orca_caller}


def current_execution(capabilities, caller=None):
    """Select a caller's execution adapter using confirmed session context."""
    candidates = [caller] if caller else [(adapter, None) for adapter in CALLER_PROBES]
    for adapter, target in candidates:
        probe = CALLER_PROBES.get(adapter)
        ready = any(data["checks"]["execution"]["status"] == "ready"
                    for (_, name), data in capabilities.items() if name == adapter)
        if probe and ready and (verified := probe(target)):
            return {"adapter": adapter, "target": verified, "reason": "verified caller session"}
    return {"adapter": "native", "target": None, "reason": "no confirmed external caller session"}
