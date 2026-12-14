"""Resolve mstack roles and inspect or update the invoking runtime's profile."""

import argparse
from dataclasses import asdict, dataclass, replace
import json
import os
from pathlib import Path
import re

from model_profile_file import file_state, rewrite_profile
from worker_capabilities import catalog_runtime, claude_native_aliases, current_execution, discover


LADDER = ("xhigh", "high", "medium", "low")
BUDGETS = ("large", "medium", "small")
BUDGET_LINE = re.compile(r"^\s*#\s*budget\s*:\s*(.*)$")
IDENTIFIER = re.compile(r"[a-z][a-z0-9-]*\Z")
MODEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/@-]*(?:\[1m\])?\Z")
INHERIT = {"auto", "inherit-parent"}
PANELS = {"arena-runners", "arena-cross-judge-pool", "interrogate-reviewers"}
POOL = "arena-cross-judge-pool"
RETIRED = {"how-explorer", "how-explainer", "hardest-tasks", "architect-runners"}
DEFAULTS = {
    "feature-refactoring": ((1, "xhigh"),),
    "bug-fix": ((1, "xhigh"),),
    "perf-issue": ((1, "xhigh"),),
    "hillclimb": ((1, "xhigh"),),
    "judgment-prose": ((1, "xhigh"),),
    "swarm-workers": ((1, "high"),),
    "pr-verifier": ((1, "high"),),
    "arena-runners": ((0, "high"), (1, "high"), (2, "xhigh")),
    POOL: ((1, "high"), (2, "xhigh")),
    "interrogate-reviewers": ((0, "high"), (1, "high"), (2, "xhigh")),
}
FAMILIES = {
    "codex": ("sol", "astra", "terra"),
    "claude": ("fable", "opus", "sonnet"),
}
CONFIG = {"codex": ("CODEX_HOME", ".codex"), "claude": ("CLAUDE_CONFIG_DIR", ".claude")}


@dataclass(frozen=True)
class Route:
    runtime: str | None
    harness: str | None
    model: str
    effort: str


@dataclass(frozen=True)
class Seat:
    primary: Route
    fallbacks: tuple[Route, ...] = ()


def parse_route(runtime, harness, model, effort, parent):
    if not all(IDENTIFIER.fullmatch(value) for value in (runtime, harness, effort) if value is not None):
        raise ValueError("invalid runtime, harness, or effort identifier")
    if not MODEL.fullmatch(model):
        raise ValueError("invalid model identifier")
    if model in INHERIT or effort == "inherit":
        if model not in INHERIT or effort != "inherit" or (runtime not in (None, parent) or harness not in (None, "native")):
            raise ValueError("inheritance requires the current runtime and native delegation")
    return Route(runtime, harness, model, effort)


def parse_seat(fields, parent):
    if len(fields) < 2:
        raise ValueError("expected model and effort")
    model, effort, *options = fields
    settings = {"runtime": None, "harness": None}
    seen = set()
    fallbacks = []
    for option in options:
        name, sep, value = option.partition("=")
        if not sep or not value:
            raise ValueError("expected a named route option")
        if name == "fallback":
            parts = value.split("/", 3)
            if len(parts) != 4:
                raise ValueError("expected fallback=runtime/harness/effort/model")
            runtime, harness, fallback_effort, fallback_model = parts
            fallbacks.append(parse_route(runtime, harness, fallback_model, fallback_effort, parent))
        elif name in settings and name not in seen:
            settings[name] = value
            seen.add(name)
        else:
            raise ValueError("unknown or repeated route option")
    primary = parse_route(settings["runtime"], settings["harness"], model, effort, parent)
    return Seat(primary, tuple(fallbacks))


def read_profile(contents, parent):
    budget_lines = []
    rows = {}
    issues = {}
    retired = {}
    routed_roles = set()
    for index, line in enumerate(contents.splitlines(), 1):
        if match := BUDGET_LINE.match(line):
            budget_lines.append(match[1].strip())
        fields = line.split()
        if not fields:
            continue
        role, *values = fields
        if role in RETIRED:
            retired[role] = retired.get(role, 0) + 1
        if role not in DEFAULTS:
            continue
        if any("=" in value for value in values):
            routed_roles.add(role)
        try:
            seat = parse_seat(values, parent)
        except ValueError as error:
            issues.setdefault(role, []).append(f"line {index}: {error}")
        else:
            rows.setdefault(role, []).append(seat)
    for role, seats in rows.items():
        if role not in PANELS and len(seats) > 1:
            issues.setdefault(role, []).append("expected one row")
    for role in issues.keys() & routed_roles:
        rows[role] = None
        issues[role].append("configured route is blocked until the profile row is corrected")
    budget_valid = not budget_lines or len(budget_lines) == 1 and budget_lines[0] in BUDGETS
    budget = budget_lines[0] if budget_lines and budget_valid else "large"
    return budget, budget_valid, rows, issues, retired


def default_seats(role, parent, budget, capabilities, execution):
    models = capabilities.get((parent, execution), {}).get("models", ())
    for family_index, effort in DEFAULTS[role]:
        family = FAMILIES[parent][family_index]
        rung = min(LADDER.index(effort) + BUDGETS.index(budget), len(LADDER) - 1)
        for level in LADDER[rung:]:
            match = next((entry for entry in models
                          if not entry.get("explicit_only") and entry["family"] == family and level in entry["efforts"]), None)
            if match:
                yield Seat(Route(parent, execution, match["model"], level)), None
                break
        else:
            route = Route(parent, "native", "inherit-parent", "inherit")
            yield Seat(route), f"no confirmed {family} pair at or below {LADDER[rung]} on {execution}"


def bind(route, parent, execution, capabilities):
    if route.model in INHERIT:
        return replace(route, runtime=parent, harness="native")
    runtime = route.runtime or catalog_runtime(route.model, parent, capabilities)
    return replace(route, runtime=runtime, harness=route.harness or execution)


def configured_pair(route, capabilities):
    return any(
        entry["model"] == route.model or entry["canonical"] == route.model
        for (runtime, _), capability in capabilities.items()
        if runtime == route.runtime
        for entry in capability["models"] if route.effort in entry["efforts"]
    )


def check(route, capabilities, required):
    capability = capabilities.get((route.runtime, route.harness))
    if not capability:
        return {"status": "unavailable", "reason": "runtime and harness combination is unknown"}
    if capability["status"] != "ready":
        return {"status": capability["status"], "reason": capability["reason"]}
    missing = sorted(required - set(capability["features"]))
    if missing:
        return {"status": "unavailable", "reason": f"unconfirmed capabilities: {', '.join(missing)}"}
    if route.model in INHERIT:
        return {"status": "ready", "resolved": None, "adapter_reference": capability.get("adapter_reference")}
    models = [entry for entry in capability["models"] if route.effort in entry["efforts"]]
    model = next((entry for entry in models if route.model == entry["model"]), None)
    if model is None and route.harness == "native":
        model = next((entry for entry in models if route.model == entry["canonical"]), None)
    if model is None:
        return {"status": "unconfirmed", "reason": "model and effort pair is unconfirmed for this route"}
    result = {
        "status": "ready",
        "adapter_reference": capability.get("adapter_reference"),
        "resolved": {key: model[key] for key in ("canonical", "family", "provider")},
    }
    launch_model = model.get("native_model", model["model"])
    if launch_model != route.model:
        result["launch_model"] = launch_model
    return result


def judge_eligibility(candidate, parent_model):
    if not candidate:
        return "judge model cannot be established"
    if not parent_model:
        return "parent model cannot be established"
    if candidate["provider"] != parent_model["provider"]:
        return None
    if not candidate["family"] or not parent_model["family"]:
        return "same-provider model family cannot be established"
    if candidate["canonical"] == parent_model["canonical"] or candidate["family"] == parent_model["family"]:
        return "same model family as the parent"
    return None


def resolve_role(role, parent, budget, rows, issues, capabilities, required, parent_model=None, execution="native"):
    if role in rows and rows[role] is None:
        return []
    saved = rows.get(role) if role not in issues else None
    seats = ((seat, None) for seat in saved) if saved else default_seats(role, parent, budget, capabilities, execution)
    result = []
    for position, (seat, note) in enumerate(seats, 1):
        attempts = []
        selected = None
        for preference in (seat.primary, *seat.fallbacks):
            try:
                route = bind(preference, parent, execution, capabilities)
            except ValueError as error:
                attempts.append({"route": asdict(preference), "status": "unconfirmed", "reason": str(error)})
                continue
            status = check(route, capabilities, required)
            attempt = {"route": asdict(route), **status}
            if "launch_model" in status:
                attempt["requested"] = asdict(route)
                attempt["route"]["model"] = attempt.pop("launch_model")
            if attempt["status"] == "ready" and role == POOL:
                if reason := judge_eligibility(attempt["resolved"], parent_model):
                    attempt.update(status="ineligible", reason=reason)
            attempts.append(attempt)
            if attempt["status"] == "ready" and selected is None:
                selected = attempt
        result.append({
            "position": position,
            "source": "saved" if saved else "default",
            "requested": asdict(seat.primary),
            "selected": selected,
            "attempts": attempts,
            "note": note,
        })
    return result


def update_rows(path, role, fields):
    role_bytes = role.encode("ascii")
    replacement = [(" ".join([role, *row]) + "\n").encode() for row in fields]

    def edit(contents):
        lines = contents.splitlines(keepends=True)
        indices = [i for i, line in enumerate(lines) if line.split()[:1] == [role_bytes]]
        if indices:
            removed = set(indices)
            first = indices[0]
            tail = [line for i, line in enumerate(lines[first:], first) if i not in removed]
            return b"".join(lines[:first] + replacement + tail)
        if replacement and contents and not contents.endswith(b"\n"):
            contents += b"\n"
        return contents + b"".join(replacement)

    return rewrite_profile(path, edit, create=bool(replacement))


def native_capability(rows, isolation=False):
    if not isinstance(rows, list):
        raise ValueError("native evidence must be an array")
    for row in rows:
        if not isinstance(row, dict) or not all(isinstance(row.get(key), str) and row[key]
                                                for key in ("model", "canonical", "family", "provider")):
            raise ValueError("invalid native evidence model metadata")
        if not isinstance(row.get("efforts"), list) or not all(isinstance(e, str) for e in row["efforts"]):
            raise ValueError("invalid native evidence effort levels")
    features = ["start", "await", "read"]
    if rows:
        features.extend(("model", "effort"))
    if isolation:
        features.append("isolate")
    return {"status": "ready", "reason": "active session evidence", "models": rows, "features": features}


def parent_metadata(requested):
    if requested is None:
        return None
    canonical, family, provider = requested
    return {"canonical": canonical, "family": family, "provider": provider}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", required=True, choices=CONFIG)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--rex-target", help="explicit full Rex coordinator block ID for an override")
    parser.add_argument("--caller", nargs=2, metavar=("ADAPTER", "TARGET"),
                        help="coordinator identity confirmed by the active session")
    parser.add_argument("--target", nargs=2, action="append", metavar=("ADAPTER", "TARGET"),
                        help="explicit target for a route override")
    parser.add_argument("--native-evidence", type=Path, help="confirmed model rows for the current native session")
    parser.add_argument("--native-isolation", action="store_true", help="confirmed access to a separate checkout")
    parser.add_argument("--parent-model", nargs=3, metavar=("CANONICAL", "FAMILY", "PROVIDER"))
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("show")
    resolve = commands.add_parser("resolve")
    resolve.add_argument("role", choices=DEFAULTS)
    resolve.add_argument("--require", action="append", default=[])
    set_cmd = commands.add_parser("set")
    set_cmd.add_argument("role", choices=DEFAULTS)
    set_cmd.add_argument("pairs", nargs="*", metavar="MODEL EFFORT")
    set_cmd.add_argument("--seat", action="append", help="quoted model effort and named route options")
    clear = commands.add_parser("clear")
    clear.add_argument("role", choices=sorted(DEFAULTS.keys() | RETIRED))
    args = parser.parse_args()

    try:
        env, default = CONFIG[args.parent]
        profile = (args.profile or Path(os.environ.get(env) or Path.home() / default) / "mstack/models.conf").resolve()
        original, _ = file_state(profile)
        budget, budget_valid, rows, issues, retired = read_profile((original or b"").decode(), args.parent)
        canonical = args.parent_model[0] if args.parent_model else None
        targets = dict(args.target or ())
        if args.rex_target:
            targets.setdefault("rex", args.rex_target)
        if args.caller:
            adapter, target = args.caller
            if targets.setdefault(adapter, target) != target:
                raise ValueError("the caller and explicit target must agree for the same adapter")
        capabilities = discover(args.parent, parent_model=canonical, targets=targets)
        execution = current_execution(capabilities, args.caller)
        if args.native_evidence:
            native = native_capability(json.loads(args.native_evidence.read_text()), args.native_isolation)
            detected = capabilities.get((args.parent, "native"), {})
            if args.parent == "claude":
                native["models"] = claude_native_aliases(native["models"], detected.get("models", ()))
            native["adapter_reference"] = detected.get("adapter_reference")
            native["checks"] = {
                **detected.get("checks", {}),
                "execution": {"status": "ready", "reason": native["reason"]},
            }
            capabilities[args.parent, "native"] = native
        changed = None
        if args.action in {"set", "clear"}:
            fields = []
            if args.action == "set":
                pairs = args.pairs
                if pairs and args.seat or len(pairs) % 2:
                    raise ValueError("use complete legacy model/effort pairs or one --seat per row")
                fields = [seat.split() for seat in args.seat] if args.seat else [
                    pairs[index:index + 2] for index in range(0, len(pairs), 2)
                ]
                if not fields or args.role not in PANELS and len(fields) != 1:
                    raise ValueError("invalid number of seats for role")
                for values in fields:
                    seat = parse_seat(values, args.parent)
                    for preference in (seat.primary, *seat.fallbacks):
                        route = bind(preference, args.parent, execution["adapter"], capabilities)
                        if route.model in INHERIT:
                            continue
                        if preference.harness:
                            status = check(route, capabilities, set())
                            if status["status"] != "ready":
                                raise ValueError(f"{route.runtime}/{route.harness} {route.model} {route.effort}: {status['reason']}")
                        elif not configured_pair(route, capabilities):
                            raise ValueError(f"{route.model} {route.effort}: model and effort pair is unconfirmed")
            changed = update_rows(profile, args.role, fields)
            updated = (file_state(profile)[0] or b"").decode()
            budget, budget_valid, rows, issues, retired = read_profile(updated, args.parent)
        output = {"profile": str(profile), "budget": budget, "budget_valid": budget_valid,
                  "execution": execution, "targets": targets}
        if changed is not None:
            output["changed"] = changed
        roles = [args.role] if hasattr(args, "role") and args.role in DEFAULTS else list(DEFAULTS)
        parent_model = parent_metadata(args.parent_model)
        required = set(getattr(args, "require", ()))
        output["roles"] = {
            role: {
                "issues": issues.get(role, []),
                "seats": resolve_role(role, args.parent, budget, rows, issues, capabilities, required, parent_model, execution["adapter"]),
            }
            for role in roles
        }
        if args.action == "show":
            output["retired"] = retired
            output["capabilities"] = [
                {"runtime": runtime, "harness": harness, **data}
                for (runtime, harness), data in capabilities.items()
            ]
            for role in roles:
                output["roles"][role]["defaults"] = {
                    budget_name: resolve_role(role, args.parent, budget_name, {}, {}, capabilities, required, parent_model, execution["adapter"])
                    for budget_name in BUDGETS
                }
        print(json.dumps(output, ensure_ascii=False, indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
