"""Fresh Codex app-server and Claude Code print sessions for local verification."""

import json
import os
import queue
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from threading import Thread
from time import monotonic

TIMEOUT = 240
TASK_TIMEOUT = 1500
# Tools a task candidate gets. Reads are open. Edit and Write are limited by permission rule to the project,
# and Bash to the commands below, so the candidate cannot commit, push, or delete with them.
#
# These rules are an allowlist, not a filesystem boundary. `python3` is allowed, and the code a candidate
# writes with it runs as the user who started the runner, with that user's permissions. It can read, write
# and delete anywhere that user can, and reach the network. The same holds for `check.py`, which runs the
# project the candidate changed. Run this harness only on cases you trust and on scratch projects. Isolating
# the candidate in a sandbox is separate follow-up work and is not done here.
TASK_TOOLS = "Read,Glob,Grep,Skill,Edit,Write,Agent,Bash"
TASK_BASH = (
    "Bash(python3:*)",
    *(f"Bash(git {sub}:*)" for sub in ("status", "log", "diff", "show", "blame", "rev-parse", "branch", "remote")),
    *(f"Bash({tool}:*)" for tool in ("cat", "ls", "wc", "find", "grep", "head", "tail")),
)


def task_allowed(room):
    """The permission rules for a task candidate in project `room`.

    Edit and Write name the project by absolute path, in both spellings macOS gives a temporary directory
    (/private/var and /var). A relative `./**` follows the shell's current directory, so a candidate that ran
    `cd` into its plugin lost the right to edit its own project.
    """
    text = str(room).rstrip("/")
    forms = {text, text[len("/private"):] if text.startswith("/private/") else
             "/private" + text if text.startswith(("/var/", "/tmp/")) else text}
    writes = [f"{tool}(/{form}/**)" for form in sorted(forms) for tool in ("Edit", "Write")]
    return ",".join(("Read", "Glob", "Grep", "Skill", "Agent", *writes, *TASK_BASH))


UPSTREAM_SHARPEN = "mstack/upstream/pstack/skills/sharpen/SKILL.md"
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


def run_codex(room, env, skill, prompt, markers, schema=None, project=False, timeout=TIMEOUT,
              ephemeral=True):
    """Run one Codex turn. With no skill it is a plain chat turn, as the judge uses."""
    run = Run()
    events = queue.Queue()
    deadline = monotonic() + timeout
    args = ["codex", "app-server", "-c", "shell_environment_policy.inherit=none"]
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
                    if item["type"] == "commandExecution" and item.get("exitCode") == 0:
                        command = item["command"]
                        output = item.get("aggregatedOutput") or ""
                        from_bundle = bool(skill_directory) and (
                            str(skill_directory) in command or Path(item["cwd"]).is_relative_to(skill_directory))
                        for path, marker in markers.items():
                            if path.startswith("project/"):
                                nominal = path.removeprefix("project/")
                                from_project = str(room / nominal) in command or Path(item["cwd"]) == room
                                referenced = from_project and nominal in command
                            else:
                                referenced = from_bundle and path.removeprefix("mstack/") in command
                            if referenced and marker in output:
                                run.reads[path] = {"command": command, "excerpt": marker, "exit_code": 0}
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
               task=False, timeout=TIMEOUT, max_turns=None, budget=None):
    """Run one Claude Code print session. `task` gives the candidate the working tool set."""
    run = Run()
    args = [
        "claude", "-p", "--setting-sources", "", "--strict-mcp-config",
        "--no-session-persistence", "--verbose", "--output-format", "stream-json",
        "--permission-mode", "dontAsk",
    ]
    if plugin:
        tools = "Read,Skill,Edit,Write" if project else "Read,Skill"
        allowed = "Read,Skill,Edit(./**),Write(./**)" if project else tools
        if task:
            tools, allowed = TASK_TOOLS, task_allowed(room)
        args += ["--plugin-dir", str(plugin), "--tools", tools, "--allowedTools", allowed]
        if task:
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
    if process.returncode or not result or result["is_error"]:
        message = "" if not result else result.get("result", "")
        reason = "authentication unavailable" if "log in" in message.lower() or "logged in" in message.lower() else "could not complete the turn"
        run.blocked = f"Claude Code {reason} (exit {process.returncode})"
    else:
        run.output = json.dumps(result["structured_output"]) if "structured_output" in result else result.get("result", "")
    return run
