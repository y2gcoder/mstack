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
UPSTREAM_SHARPEN = "mstack/upstream/pstack/skills/sharpen/SKILL.md"
OWNED_EVAL = "mstack/references/eval.md"


@dataclass
class Run:
    commands: dict | None = None
    models: list = field(default_factory=list)
    effort: str | None = None
    invocation: str | None = None
    reads: dict = field(default_factory=dict)
    output: str = ""
    blocked: str | None = None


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


def run_codex(room, env, skill, prompt, markers, schema=None):
    run = Run()
    events = queue.Queue()
    deadline = monotonic() + TIMEOUT
    with subprocess.Popen(
        ["codex", "app-server", "-c", "shell_environment_policy.inherit=none"],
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
            listed = request("skills/list", {"cwds": [str(room)], "forceReload": True}, 2)
            run.commands = {
                item["name"]: item["path"]
                for data in listed["data"] for item in data["skills"]
                if item["name"].startswith("mstack:") and item.get("enabled", True)
            }
            if skill not in run.commands:
                return run
            thread = request("thread/start", {
                "cwd": str(room), "sandbox": "read-only", "approvalPolicy": "never", "ephemeral": True,
            }, 3)
            run.effort = thread.get("reasoningEffort")
            if thread.get("model"):
                run.models = [thread["model"]]
            skill_directory = Path(run.commands[skill]).parents[1]
            send("turn/start", {
                "threadId": thread["thread"]["id"],
                **({"outputSchema": schema} if schema else {}),
                "input": [
                    {"type": "text", "text": f"${skill} {prompt}"},
                    {"type": "skill", "name": skill, "path": run.commands[skill]},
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
                    if item["type"] == "userMessage" and any(
                        entry.get("type") == "skill" and entry.get("path") == run.commands[skill]
                        for entry in item["content"]
                    ):
                        run.invocation = f"${skill}"
                    if item["type"] == "agentMessage" and item.get("phase") != "commentary":
                        run.output = item["text"]
                    if item["type"] == "commandExecution" and item.get("exitCode") == 0:
                        command = item["command"]
                        output = item.get("aggregatedOutput") or ""
                        from_bundle = str(skill_directory) in command or Path(item["cwd"]).is_relative_to(skill_directory)
                        for path, marker in markers.items():
                            nominal = path.removeprefix("mstack/")
                            if from_bundle and nominal in command and marker in output:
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


def run_claude(room, env, plugin, skill, prompt, markers, model=None, schema=None):
    run = Run()
    args = [
        "claude", "-p", "--setting-sources", "", "--strict-mcp-config",
        "--no-session-persistence", "--verbose", "--output-format", "stream-json",
        "--permission-mode", "dontAsk",
    ]
    if plugin:
        args += ["--plugin-dir", str(plugin), "--tools", "Read,Skill", "--allowedTools", "Read,Skill"]
    else:
        args += ["--tools", ""]
    if schema:
        args += ["--json-schema", json.dumps(schema)]
    if model:
        args += ["--model", model]
    if skill:
        prompt = f"/{skill} {prompt}"
    try:
        process = subprocess.run([*args, "--", prompt], cwd=room, env=env, capture_output=True,
                                 text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        run.blocked = "Claude Code timed out"
        return run
    reads = {}
    result = None
    for line in process.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "system" and event["subtype"] == "init":
            if "slash_commands" in event:
                run.commands = {name: None for name in event["slash_commands"] if name.startswith("mstack:")}
            if skill and skill in (run.commands or {}):
                run.invocation = f"/{skill}"
        if event["type"] == "assistant":
            message = event["message"]
            resolved = message.get("model")
            if resolved and not resolved.startswith("<") and resolved not in run.models:
                run.models.append(resolved)
            for block in message["content"]:
                if block["type"] == "tool_use" and block["name"] == "Read":
                    reads[block["id"]] = block["input"].get("file_path", "")
        if event["type"] == "user" and isinstance(event["message"]["content"], list):
            for block in event["message"]["content"]:
                if block.get("type") == "tool_result" and not block.get("is_error"):
                    tool_id = block["tool_use_id"]
                    source = Path(reads.get(tool_id, "")).resolve()
                    for path, marker in markers.items():
                        if source == plugin / "skills" / path and marker in str(block.get("content", "")):
                            run.reads[path] = {"path": str(source), "tool_id": tool_id, "excerpt": marker}
        if event["type"] == "result":
            result = event
    if process.returncode or not result or result["is_error"]:
        message = "" if not result else result.get("result", "")
        reason = "authentication unavailable" if "log in" in message.lower() or "logged in" in message.lower() else "could not complete the turn"
        run.blocked = f"Claude Code {reason} (exit {process.returncode})"
    else:
        run.output = json.dumps(result["structured_output"]) if "structured_output" in result else result.get("result", "")
    return run
