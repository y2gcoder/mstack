"""Fresh Codex app-server and Claude Code print sessions for local verification."""

import json
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from threading import Thread
from time import monotonic

TIMEOUT = 240
TASK_TIMEOUT = 1500
# Tools a task candidate gets. Edit and Write are limited by permission rule to the project.
#
# On macOS the candidate's Bash runs inside Claude Code's own sandbox (see `candidate_settings`) and the Bash
# allowlist is gone: `Bash` is allowed whole and the sandbox is the boundary. A shell command, and the Python it
# starts, can write only inside the project and the run's own temp folder, cannot reach the network, and cannot
# read other runs and batches, the real home or the shared temp folder, except the paths in `read_boundary`.
# `Read`, `Glob` and `Grep` run outside the sandbox and use Claude Code's working-directory policy.
#
# Elsewhere (not macOS) there is no sandbox and the candidate gets the old allowlist. That is not a filesystem
# boundary: `python3` is allowed, and the code a candidate writes with it runs as the user who started the
# runner, with that user's permissions. It can read, write and delete anywhere that user can, and reach the
# network. Run the harness there only on cases you trust and on scratch projects.
TASK_TOOLS = "Read,Glob,Grep,Skill,Edit,Write,Agent,Bash"
TASK_BASH = (
    "Bash(python3:*)",
    *(f"Bash(git {sub}:*)" for sub in ("status", "log", "diff", "show", "blame", "rev-parse", "branch", "remote")),
    *(f"Bash({tool}:*)" for tool in ("cat", "ls", "wc", "find", "grep", "head", "tail")),
)
# What Claude Code prints, with exit code 71, for every Bash call when macOS refuses to start its sandbox
# because the process already runs inside another one. Such a run measures nothing about the candidate.
NESTED_SANDBOX = "macOS refused to start Claude Code's sandbox"
# The shared temp folder every tool is denied. A run's own temp folder (CLAUDE_CODE_TMPDIR) must stay out of it:
# Claude Code adds the tools' deny rules to the sandbox, a deny beats an allow, and a denied temp folder fails
# every shell call. It must also stay short: a long path is dropped without a word. /var/tmp has room for both.
SHARED_TMP = Path("/tmp")
BATCH_PARENT = Path("/var/tmp")
BATCH_PREFIX = "m99-"
LEGACY_BATCH_PREFIX = "cedar-"
MIN_CLAUDE_ISOLATION_VERSION = (2, 1, 257)
# Claude Code kept a temp folder of 33 characters and dropped one of 34 (measured with uid 501), so a run gets
# no more than this.
MAX_RUN_TMP = 30


def sandbox_available():
    """True where the runner can confine a candidate: macOS with `sandbox-exec`."""
    return sys.platform == "darwin" and shutil.which("sandbox-exec") is not None


@cache
def claude_version():
    try:
        return subprocess.check_output(["claude", "--version"], env={"PATH": os.environ.get("PATH", os.defpath)},
                                       text=True, timeout=15, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.SubprocessError):
        return "unavailable"


def claude_isolation_error():
    if sys.platform != "darwin":
        return None
    if not sandbox_available():
        return "Claude Code batch isolation on macOS requires sandbox-exec"
    version = re.match(r"^(\d+)\.(\d+)\.(\d+)(?:\s|$)", claude_version())
    if version is None or tuple(map(int, version.groups())) < MIN_CLAUDE_ISOLATION_VERSION:
        minimum = ".".join(map(str, MIN_CLAUDE_ISOLATION_VERSION))
        return f"Claude Code batch isolation requires a detectable Claude Code v{minimum} or later"
    return None


def spellings(path):
    """A path in both spellings macOS gives a temporary directory (/private/var and /var)."""
    text = str(path).rstrip("/")
    other = (text[len("/private"):] if text.startswith("/private/") else
             "/private" + text if text.startswith(("/var/", "/tmp/")) else text)
    return sorted({text, other})


@dataclass(frozen=True)
class Confinement:
    """The batch root, this run's revision bundle and its short per-run temp folder."""
    root: Path
    own: Path
    real_home: Path = field(default_factory=Path.home)
    tmp: Path | None = None            # this run's temp folder, made before it starts


def home_tool_paths(path_variable, real_home, tools=("python3", "git")):
    """Paths under the real home that the candidate's PATH points into, and the install prefix of the
    interpreter and git. The sandbox hides the real home, and these are what a shell command needs from it."""
    home = Path(real_home).resolve()
    found = []

    def keep(path):
        path = Path(os.path.realpath(path))
        if path != home and home in path.parents and str(path) not in found:
            found.append(str(path))

    for entry in filter(None, (path_variable or "").split(os.pathsep)):
        if Path(entry).is_dir():
            keep(entry)
    for tool in tools:
        located = shutil.which(tool, path=path_variable)
        if located:
            keep(Path(os.path.realpath(located)).parent.parent)
    return found


@dataclass(frozen=True)
class ReadBoundary:
    """Where one candidate may not read, and the exceptions. Real paths.

    `allowed` protects the working directories and shell tool paths from the carved permission denials.
    `shell_only` is git's config folder in the run's profile."""
    hidden: tuple
    allowed: tuple
    shell_only: tuple = ()


def read_boundary(working, env, confine):
    home = Path(confine.real_home).resolve()
    shell_only = []
    if env.get("HOME"):
        # git looks for its global ignore file here and warns on every command when it may not even look.
        shell_only.append(os.path.realpath(Path(env["HOME"]) / ".config"))
    return ReadBoundary(
        hidden=(os.path.realpath(confine.root), str(home), os.path.realpath(SHARED_TMP)),
        allowed=(*working, *home_tool_paths(env.get("PATH"), home)),
        shell_only=tuple(shell_only))


def within(path, folder):
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def carve(hidden, allowed):
    """Real paths that together cover everything under `hidden` except `allowed`.

    A permission deny beats an allow, so a folder that holds an allowed path cannot be denied itself. Each of
    its other entries is denied instead, down the way to the allowed path, and a folder with nothing allowed
    under it is denied whole. These rules supplement the working-directory policy. A folder that cannot
    be listed is denied whole."""
    found = []

    def walk(path):
        if any(within(path, keep) for keep in allowed):
            return
        if not any(within(keep, path) for keep in allowed):
            found.append(path)
            return
        try:
            names = sorted(os.listdir(path))
        except OSError:
            found.append(path)
            return
        for name in names:
            walk(os.path.join(path, name))

    for folder in hidden:
        walk(folder)
    return list(dict.fromkeys(found))


def rule_path(path):
    """A path as a permission-rule pattern. A character the pattern syntax reads (`* ? [ ] \\`, a trailing space,
    anything unprintable) becomes `?`, which can only deny more than the one name."""
    text = "".join(char if char.isprintable() and char not in "*?[]\\" else "?" for char in path)
    return text[:-1] + "?" if text.endswith(" ") else text


def tool_denials(paths, tools=("Read", "Glob", "Grep")):
    """Permission deny rules, `//` meaning an absolute path, for every spelling macOS gives each path."""
    return [f"{tool}(/{form})" for path in paths for form in spellings(rule_path(path)) for tool in tools]


def candidate_settings(room, env, confine, run_tmp):
    """Claude's file-tool policy and, for a task, its Bash sandbox."""
    bundle = os.path.realpath(confine.own)
    additional = [bundle]
    if run_tmp:
        additional.append(os.path.realpath(run_tmp))
    boundary = read_boundary((os.path.realpath(room), *additional), env, confine)
    settings = {
        "permissions": {
            "blockReadsOutsideWorkingDirectories": True,
            "additionalDirectories": additional,
            "deny": [*tool_denials(carve(boundary.hidden, boundary.allowed)),
                     *(f"{tool}(/{path}/**)" for path in spellings(rule_path(bundle))
                       for tool in ("Edit", "Write"))],
        },
    }
    if run_tmp:
        settings["sandbox"] = {
            "enabled": True,
            "autoAllowBashIfSandboxed": True,
            "allowUnsandboxedCommands": False,
            "failIfUnavailable": True,
            "network": {"allowedDomains": []},
            "filesystem": {
                "denyRead": [*boundary.hidden, os.path.realpath(BATCH_PARENT),
                             f"/**/{LEGACY_BATCH_PREFIX}*", f"/**/{LEGACY_BATCH_PREFIX}*/**"],
                "allowRead": [*boundary.allowed, *boundary.shell_only],
                "denyWrite": [bundle],
            },
        }
    return settings


def task_allowed(room, sandboxed=False):
    """The permission rules for a task candidate in project `room`.

    Edit and Write name the project by absolute path, in both spellings macOS gives a temporary directory
    (/private/var and /var). A relative `./**` follows the shell's current directory, so a candidate that ran
    `cd` into its plugin lost the right to edit its own project. `sandboxed` swaps the Bash allowlist for a
    whole `Bash`, which the sandbox then confines.
    """
    writes = [f"{tool}(/{form}/**)" for form in spellings(room) for tool in ("Edit", "Write")]
    return ",".join(("Read", "Glob", "Grep", "Skill", "Agent", *writes, *(("Bash",) if sandboxed else TASK_BASH)))


# A revision before the pstack bundle was removed keeps Sharpen under mstack/upstream/pstack/skills/.
SHARPEN_MARKER = "I want a deeper version of this task"
SHARPEN_PATHS = ("sharpen/SKILL.md", "mstack/upstream/pstack/skills/sharpen/SKILL.md")
OWNED_EVAL = "mstack/references/eval.md"


@dataclass
class Run:
    commands: dict | None = None
    models: list = field(default_factory=list)
    effort: str | None = None
    invocation: str | None = None
    invocation_event: str | None = None
    reads: dict = field(default_factory=dict)
    file_edits: list = field(default_factory=list)
    project_changes: list = field(default_factory=list)
    output: str = ""
    blocked: str | None = None
    trace: list = field(default_factory=list)  # {"tool", "input"} for every tool call the session made
    usage: dict = field(default_factory=dict)
    thread_id: str | None = None
    denials: list = field(default_factory=list)  # tool calls the runtime refused: {"tool", "input", "message"}


def isolated_env(runtime, room, claude_keychain=False):
    variables = ("PATH", "LANG", "LC_ALL", "TERM", "SSL_CERT_FILE", "SSL_CERT_DIR")
    env = {key: os.environ[key] for key in variables if key in os.environ}
    room.mkdir(parents=True)
    env["HOME"] = str(room)
    if runtime == "codex":
        profile = room / ".codex"
        profile.mkdir()
        env["CODEX_HOME"] = str(profile)
        if os.getenv("OPENAI_API_KEY"):
            env["OPENAI_API_KEY"] = os.environ["OPENAI_API_KEY"]
        else:
            source = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
            if source.is_file():
                shutil.copyfile(source, profile / "auth.json")
    else:
        env["CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC"] = "1"
        env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
        for key in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN"):
            if os.getenv(key):
                env[key] = os.environ[key]
        if not any(key in env for key in ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")):
            source = Path(os.environ.get("CLAUDE_CONFIG_DIR", Path.home() / ".claude"))
            credentials = source / ".credentials.json"
            if credentials.is_file() or claude_keychain:
                profile = room / ".claude"
                profile.mkdir()
                if credentials.is_file():
                    auth = json.loads(credentials.read_text())
                else:
                    result = subprocess.run(
                        ["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"],
                        capture_output=True, check=True, timeout=15,
                    )
                    auth = json.loads(result.stdout)
                (profile / ".credentials.json").write_text(
                    json.dumps({"claudeAiOauth": auth["claudeAiOauth"]})
                )
    return env


def install_codex(source, env):
    for command in (["plugin", "marketplace", "add", str(source)], ["plugin", "add", "mstack@mstack"]):
        subprocess.run(["codex", *command], env=env, cwd=source, capture_output=True,
                       check=True, timeout=TIMEOUT)


def codex_reads(item, room, skill_directory, markers):
    """The marker files that one finished Codex shell command read.

    A command counts when it names the file and its output holds the file's marker text. Candidates often chain
    reads with other commands such as `git remote get-url origin` or `ls .agents`, so a later command that fails
    gives the whole call a nonzero exit although the file was printed. The marker is the proof of the read, and
    the exit code is kept in the record."""
    command = item["command"]
    output = item.get("aggregatedOutput") or ""
    cwd = Path(item.get("cwd") or room)
    from_bundle = bool(skill_directory) and (str(skill_directory) in command or cwd.is_relative_to(skill_directory))
    found = {}
    for path, marker in markers.items():
        if path.startswith("project/"):
            nominal = path.removeprefix("project/")
            referenced = (str(room / nominal) in command or cwd == room) and nominal in command
        else:
            referenced = from_bundle and path.removeprefix("mstack/") in command
        if referenced and marker in output:
            found[path] = {"command": command, "excerpt": marker, "exit_code": item["exitCode"]}
    return found


def run_codex(room, env, skill, prompt, markers, schema=None, project=False, timeout=TIMEOUT,
              ephemeral=True):
    """Run one Codex turn. With no skill it is a plain chat turn, as the judge uses."""
    run = Run()
    events = queue.Queue()
    deadline = monotonic() + timeout
    args = ["codex", "app-server", "-c", "shell_environment_policy.inherit=none"]
    for key in ("HOME", "CODEX_HOME"):
        # TOML accepts JSON string escapes, with Unicode kept and DEL escaped.
        path = json.dumps(env[key], ensure_ascii=False).replace("\x7f", r"\u007f")
        args += ["-c", f"shell_environment_policy.set.{key}={path}"]
    if project:
        args += ["--disable", "multi_agent", "--disable", "multi_agent_v2"]
    with subprocess.Popen(
        args,
        cwd=room, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True,
    ) as process:
        def collect():
            for line in process.stdout:
                events.put(line)
            events.put(None)

        Thread(target=collect, daemon=True).start()

        def send(method, params=None, request_id=None):
            payload = {"method": method}
            if params is not None:
                payload["params"] = params
            if request_id is not None:
                payload["id"] = request_id
            process.stdin.write(json.dumps(payload) + "\n")
            process.stdin.flush()

        def receive():
            line = events.get(timeout=max(0, deadline - monotonic()))
            if line is None:
                raise RuntimeError("app server exited")
            return json.loads(line)

        def request(method, params, request_id):
            send(method, params, request_id)
            while True:
                event = receive()
                if event.get("id") == request_id and "method" not in event:
                    if "error" in event:
                        raise RuntimeError(f"{method} rejected the request")
                    return event["result"]

        try:
            request("initialize", {"clientInfo": {"name": "local", "version": "1"}}, 1)
            send("initialized")
            run.commands = {}
            if skill:
                listed = request("skills/list", {"cwds": [str(room)], "forceReload": True}, 2)
                run.commands = {
                    item["name"]: item["path"]
                    for data in listed["data"] for item in data["skills"]
                    if item["name"].startswith("mstack:") and item.get("enabled", True)
                }
                if skill not in run.commands:
                    return run
            thread = request("thread/start", {
                "cwd": str(room), "sandbox": "workspace-write" if project else "read-only",
                "approvalPolicy": "never", "ephemeral": ephemeral,
            }, 3)
            run.thread_id = thread["thread"]["id"]
            run.effort = thread.get("reasoningEffort")
            if thread.get("model"):
                run.models = [thread["model"]]
            skill_directory = Path(run.commands[skill]).parents[1] if skill else None
            send("turn/start", {
                "threadId": thread["thread"]["id"],
                **({"outputSchema": schema} if schema else {}),
                "input": [
                    {"type": "text", "text": f"${skill} {prompt}" if skill else prompt},
                    *([{"type": "skill", "name": skill, "path": run.commands[skill]}] if skill else []),
                ],
            }, 4)
            while True:
                event = receive()
                method = event.get("method")
                params = event.get("params", {})
                if event.get("id") == 4 and "error" in event:
                    raise RuntimeError("turn/start rejected the request")
                if method == "item/completed":
                    item = params["item"]
                    if skill and item["type"] == "userMessage" and any(
                        entry.get("type") == "skill" and entry.get("path") == run.commands[skill]
                        for entry in item["content"]
                    ):
                        run.invocation = f"${skill}"
                        run.invocation_event = "item/completed userMessage with selected skill path"
                    if item["type"] == "fileChange":
                        run.file_edits.extend(change["path"] for change in item["changes"])
                        run.trace.extend({"tool": "Edit", "input": {"file_path": change["path"]}}
                                         for change in item["changes"])
                    if item["type"] == "commandExecution":
                        run.trace.append({"tool": "Bash", "input": {
                            "command": item["command"], "cwd": item.get("cwd") or str(room)}})
                    if item["type"] == "agentMessage" and item.get("phase") != "commentary":
                        run.output = item["text"]
                    if item["type"] == "commandExecution" and item.get("exitCode") is not None:
                        run.reads.update(codex_reads(item, room, skill_directory, markers))
                if method == "turn/completed":
                    if params["turn"]["status"] != "completed":
                        raise RuntimeError("turn did not complete (check credentials or runtime availability)")
                    return run
        except queue.Empty:
            run.blocked = "Codex app server timed out"
        except (BrokenPipeError, KeyError, RuntimeError, ValueError) as exc:
            run.blocked = f"Codex app server: {exc}"
        finally:
            process.kill()
    return run


def result_text(content):
    """A tool result's text, whether the runtime sent a string or a list of text blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(str(block.get("text", "")) for block in content if isinstance(block, dict))
    return "" if content is None else str(content)


def run_claude(room, env, plugin, skill, prompt, markers, model=None, schema=None, project=False,
               task=False, timeout=TIMEOUT, max_turns=None, budget=None, confine=None):
    """Run one Claude Code print session. `task` gives the candidate the working tool set, and with `confine`
    on macOS a sandbox around its Bash. Entry candidates get only the file-tool policy."""
    run = Run()
    confined = confine if confine and sandbox_available() else None
    run_tmp = None
    if task and confined:
        # Claude Code's sandbox writes to $TMPDIR, by default a folder every Claude session of this user shares.
        # A short per-run folder keeps this run's files apart. A long one is dropped without a word.
        run_tmp = confined.tmp or Path(tempfile.mkdtemp(prefix=BATCH_PREFIX, dir=BATCH_PARENT))
        run_tmp.mkdir(exist_ok=True)
        if len(str(run_tmp)) > MAX_RUN_TMP:
            shutil.rmtree(run_tmp, ignore_errors=True)
            run.blocked = (f"The run's temp folder path is {len(str(run_tmp))} characters, more than the {MAX_RUN_TMP} "
                           "Claude Code is known to keep, so it would be ignored and the candidate's shell would "
                           "share the user's Claude temp folder")
            return run
        env = {**env, "CLAUDE_CODE_TMPDIR": str(run_tmp)}
    try:
        return claude_session(run, room, env, plugin, skill, prompt, markers, model, schema, project, task,
                              timeout, max_turns, budget, confined, run_tmp)
    finally:
        if run_tmp:
            shutil.rmtree(run_tmp, ignore_errors=True)


def claude_session(run, room, env, plugin, skill, prompt, markers, model, schema, project, task, timeout,
                   max_turns, budget, confine, run_tmp):
    args = [
        "claude", "-p", "--setting-sources", "", "--strict-mcp-config",
        "--no-session-persistence", "--verbose", "--output-format", "stream-json",
        "--permission-mode", "dontAsk",
    ]
    if plugin:
        tools = "Read,Skill,Edit,Write" if project else "Read,Skill"
        allowed = "Read,Skill,Edit(./**),Write(./**)" if project else tools
        if task:
            tools, allowed = TASK_TOOLS, task_allowed(room, sandboxed=bool(confine))
        args += ["--plugin-dir", str(plugin), "--tools", tools, "--allowedTools", allowed]
        if confine:
            args += ["--settings", json.dumps(candidate_settings(room, env, confine, run_tmp))]
        if task and not confine:
            # Lets shell reads (ls, cat) reach the run's own plugin. Without it the runtime refuses any path
            # outside the project. Edit and Write name the project by absolute path (see task_allowed) and not
            # the plugin, which must stay unchanged.
            args += ["--add-dir", str(plugin)]
    else:
        args += ["--tools", ""]
    if schema:
        args += ["--json-schema", json.dumps(schema)]
    if model:
        args += ["--model", model]
    if max_turns:
        args += ["--max-turns", str(max_turns)]
    if budget:
        args += ["--max-budget-usd", str(budget)]
    input_message = None
    if skill:
        args += ["--input-format", "stream-json", "--replay-user-messages"]
        input_message = json.dumps({"type": "user", "message": {
            "role": "user", "content": f"/{skill} {prompt}",
        }}) + "\n"
    else:
        args += ["--", prompt]
    try:
        process = subprocess.run(args, cwd=room, env=env, capture_output=True,
                                 input=input_message, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        run.blocked = "Claude Code timed out"
        return run
    reads, entries = {}, {}
    result = None
    for line in process.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "system" and event["subtype"] == "init":
            if "slash_commands" in event:
                run.commands = {name: None for name in event["slash_commands"] if name.startswith("mstack:")}
        if event["type"] == "user" and event.get("isReplay") and skill:
            content = event["message"]["content"]
            command = f"<command-name>/{skill}</command-name>"
            if isinstance(content, str) and command in content.splitlines():
                run.invocation = f"/{skill}"
                run.invocation_event = command
        if event["type"] == "assistant":
            message = event["message"]
            resolved = message.get("model")
            if resolved and not resolved.startswith("<") and resolved not in run.models:
                run.models.append(resolved)
            for block in message["content"]:
                if block["type"] == "tool_use":
                    entry = {"id": block["id"], "tool": block["name"], "input": block["input"],
                             "subagent": bool(event.get("parent_tool_use_id"))}
                    run.trace.append(entry)
                    entries[block["id"]] = entry
                if block["type"] == "tool_use" and block["name"] == "Read":
                    reads[block["id"]] = block["input"].get("file_path", "")
                if block["type"] == "tool_use" and block["name"] in ("Edit", "Write"):
                    run.file_edits.append(block["input"].get("file_path", ""))
        if event["type"] == "user" and isinstance(event["message"]["content"], list):
            for block in event["message"]["content"]:
                if block.get("type") == "tool_result" and block.get("tool_use_id") in entries:
                    entry = entries[block["tool_use_id"]]
                    entry["is_error"] = bool(block.get("is_error"))
                    if entry["is_error"] or entry["tool"] == "Bash":
                        entry["result"] = result_text(block.get("content"))[:600]
                if block.get("type") == "tool_result" and not block.get("is_error"):
                    tool_id = block["tool_use_id"]
                    source = (room / reads.get(tool_id, "")).resolve()
                    for path, marker in markers.items():
                        target = (room / path.removeprefix("project/") if path.startswith("project/")
                                  else plugin / "skills" / path)
                        if source == target and marker in str(block.get("content", "")):
                            run.reads[path] = {"path": str(source), "tool_id": tool_id, "excerpt": marker}
        if event["type"] == "result":
            result = event
    for denial in (result or {}).get("permission_denials") or []:
        run.denials.append({
            "tool": denial.get("tool_name"), "input": denial.get("tool_input"),
            "message": (entries.get(denial.get("tool_use_id")) or {}).get("result"),
        })
    if result:
        used = result.get("usage") or {}
        run.usage = {
            "cost_usd": result.get("total_cost_usd"), "turns": result.get("num_turns"),
            "input_tokens": sum(used.get(key) or 0 for key in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            "output_tokens": used.get("output_tokens"),
        }
    nested = [entry for entry in run.trace if entry["tool"] == "Bash" and NESTED_SANDBOX in entry.get("result", "")]
    if nested:
        run.blocked = ("Claude Code's sandbox could not start: the runner already runs inside a macOS sandbox "
                       f"({len(nested)} Bash call(s) failed with exit 71)")
    elif run_tmp and any(entry["tool"] == "Bash" for entry in run.trace) and not (
            run_tmp / f"claude-{os.getuid()}").is_dir():
        run.blocked = ("Claude Code did not use the run's temp folder (CLAUDE_CODE_TMPDIR was ignored), so the "
                       "candidate's shell shared the user's Claude temp folder")
    elif process.returncode or not result or result["is_error"]:
        message = "" if not result else result.get("result", "")
        reason = "authentication unavailable" if "log in" in message.lower() or "logged in" in message.lower() else "could not complete the turn"
        run.blocked = f"Claude Code {reason} (exit {process.returncode})"
    else:
        run.output = json.dumps(result["structured_output"]) if "structured_output" in result else result.get("result", "")
    return run
