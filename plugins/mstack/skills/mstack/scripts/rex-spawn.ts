#!/usr/bin/env bun
import { execFileSync } from "node:child_process";
import { mkdirSync, realpathSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { isAbsolute, join, relative, resolve, sep } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { parseArgs } from "node:util";

type Rex = (...args: string[]) => string;
type Clock = { now(): number; sleep(ms: number): Promise<void> };
type WorkerRuntime = "claude" | "codex";
type Block = { block_id: string; window_id: string; label?: string };
type Window = { window_id: string; label?: string };
type Status = { state: string; updated_at?: string; kind?: string; msg?: string };
type Options = {
  runtime: WorkerRuntime;
  coordinator: string;
  task: string;
  cwd: string;
  brief: string;
  worktreeRoot: string;
  reportRoot: string;
  timeoutMs: number;
  model?: string;
  effort?: string;
};

const runtimes = {
  claude: { app: "claude-code", mode: "/mstack:moonpa-mode" },
  codex: { app: "codex", mode: "mstack:moonpa-mode" },
};
const workerLabel = /^w-[a-z0-9][a-z0-9-]*-[1-9][0-9]*$/;
const claudeTrustExit = /^[ \t]*(?:[❯›][ \t]*)?No, exit[ \t]*$/im;
const claudeTrustAccept = /^[ \t]*(?:[❯›][ \t]*)?Yes, I trust this folder(?: and its repository)?[ \t]*$/im;
const trustRetryMs = 750;
const trustScreenMs = 2_000;

function reserveReport(root: string, task: string) {
  mkdirSync(root, { recursive: true, mode: 0o700 });
  for (let n = 1; ; n++) {
    const label = `w-${task}-${n}`;
    const dir = join(root, label);
    try {
      mkdirSync(dir, { mode: 0o700 });
      return { label, dir };
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== "EEXIST") throw error;
    }
  }
}

function underRoot(cwd: string, root: string) {
  if (!statSync(root, { throwIfNoEntry: false })?.isDirectory()) return false;
  const child = relative(realpathSync(root), cwd);
  return child !== "" && child !== ".." && !child.startsWith(`..${sep}`) && !isAbsolute(child);
}

function claudeTrustSelection(screen: string) {
  const exit = claudeTrustExit.exec(screen)?.[0].trim();
  const accept = claudeTrustAccept.exec(screen)?.[0].trim();
  if (!exit || !accept) return;
  if (/^[❯›]/.test(exit)) return "exit";
  if (/^[❯›]/.test(accept)) return "accept";
}

function startupKeys(runtime: WorkerRuntime, screen: string, status?: Status) {
  if (runtime === "claude") {
    if (!status && /Claude in Chrome|browser tools/i.test(screen) &&
        /press enter to continue/i.test(screen)) return { keys: ["enter"] };
  } else if (!status) {
    if (/Update available/i.test(screen) && /esc skip/i.test(screen)) return { keys: ["escape"] };
    if (/trust (?:the contents of|this folder|this directory)/i.test(screen) &&
        /[❯›]\s*1\. Trust and continue/i.test(screen)) return { keys: ["enter"], trust: true };
  }
}

export async function spawnWorker(rex: Rex, clock: Clock, options: Options) {
  const cwd = realpathSync(options.cwd);
  const brief = resolve(options.brief);
  if (/[\r\n]/.test(brief) || !statSync(brief).isFile() || !statSync(cwd).isDirectory()) {
    throw new Error("expected a directory and a one-line brief file path");
  }
  if (!/^[a-z0-9][a-z0-9-]*$/.test(options.task)) throw new Error("invalid task slug");

  const { coordinator, runtime } = options;
  const deadline = clock.now() + options.timeoutMs;
  const command: Rex = (...args) => {
    const remaining = Math.floor(deadline - clock.now());
    if (remaining <= 0) throw new Error("startup timed out");
    return rex("--timeout", `${Math.min(remaining, 10_000)}ms`, ...args);
  };
  const json = <T>(...args: string[]): T => JSON.parse(command(...args));
  const anchor = json<{ block: Block }>("block", "inspect", coordinator, "--json").block;
  const { blocks } = json<{ blocks: Block[] }>("block", "ls", "-s", coordinator, "--json");
  const nearby = blocks.filter((block) =>
    block.window_id === anchor.window_id && workerLabel.test(block.label ?? ""));
  const args = runtime === "claude" ? ["claude"] : ["codex", "--no-daemon"];
  if (options.model) args.push("--model", options.model);
  if (options.effort) {
    args.push(...(runtime === "claude"
      ? ["--effort", options.effort]
      : ["-c", `model_reasoning_effort=${JSON.stringify(options.effort)}`]));
  }

  let placement = ["split", "-b", coordinator];
  let window = anchor.window_id;
  let newWindow = false;
  if (nearby.length >= 2) {
    const { windows } = json<{ windows: Window[] }>("window", "ls", "-s", coordinator, "--json");
    const workers = windows.find((entry) => entry.label === "workers");
    const neighbor = blocks.find((block) => block.window_id === workers?.window_id);
    if (workers && neighbor) {
      placement = ["split", "-b", neighbor.block_id];
      window = workers.window_id;
    } else {
      placement = ["run"];
      newWindow = true;
    }
  }

  const { label, dir } = reserveReport(options.reportRoot, options.task);
  let blockId: string | undefined;
  try {
    const launch = json<{ block_ids: string[]; window_id?: string }>(
      ...placement, "-s", coordinator, "-c", cwd, "--label", label, "--focus=false",
      "--env", `MSTACK_REPORT_DIR=${dir}`, "--json", "--", ...args,
    );
    blockId = launch.block_ids[0];
    if (!blockId) throw new Error("Rex did not return a block ID");
    window = launch.window_id ?? window;
    if (newWindow) {
      if (!launch.window_id) throw new Error("Rex did not return the new window ID");
      command("window", "rename", "-s", coordinator, window, "workers");
    }

    const target = ["-s", coordinator, "-b", blockId];
    const { app, mode } = runtimes[runtime];
    const handled = new Set<string>();
    const statusOfWorker = () => {
      const { records } = json<{ records: (Status & { app: string; id?: string })[] }>(
        "block", "call", ...target, "program_status",
      );
      return records.find((record) => record.app === app && !record.id);
    };
    const ready = async (previous?: Status) => {
      let stable: { key: string; since: number } | undefined;
      let trustSeenAt: number | undefined;
      let trustMovedAt: number | undefined;
      let trustSubmittedAt: number | undefined;
      for (;;) {
        const status = statusOfWorker();
        if (!previous && (!status || status.state === "blocked")) {
          const screen = command("capture", ...target, "--trim", "--unwrap").split("\n").slice(-45).join("\n");
          if (runtime === "claude" && status?.kind === "permission" &&
              /trust this folder/i.test(status.msg ?? "")) {
            if (!underRoot(cwd, options.worktreeRoot)) {
              throw new Error("folder trust requires a path below the worktree root");
            }
            const now = clock.now();
            trustSeenAt ??= now;
            const selected = claudeTrustSelection(screen);
            if (trustSubmittedAt !== undefined) {
              if (now - trustSubmittedAt >= trustScreenMs) throw new Error("folder trust submission did not complete");
            } else if (selected === "accept") {
              command("send-key", ...target, "enter");
              trustSubmittedAt = clock.now();
            } else if (selected === "exit") {
              if (trustMovedAt === undefined || now - trustMovedAt >= trustRetryMs) {
                command("send-key", ...target, "down");
                trustMovedAt = clock.now();
              }
            } else if (now - trustSeenAt >= trustScreenMs) {
              throw new Error("folder trust screen could not be confirmed");
            }
            await clock.sleep(100);
            continue;
          }
          const action = startupKeys(runtime, screen, status);
          if (action) {
            const key = action.keys.join(" ");
            if (handled.has(key)) {
              await clock.sleep(100);
              continue;
            }
            if (action.trust && !underRoot(cwd, options.worktreeRoot)) {
              throw new Error("folder trust requires a path below the worktree root");
            }
            command("send-key", ...target, ...action.keys);
            handled.add(key);
            await clock.sleep(100);
            continue;
          }
        }
        if (status?.state === "blocked") {
          throw new Error(`worker blocked (${status.kind ?? "unknown"}); inspect the pane`);
        }
        // done also leaves an input prompt after the mode's first model turn.
        const readyState = status?.state === "idle" || (previous && status?.state === "done");
        if (status && readyState && JSON.stringify(status) !== JSON.stringify(previous)) {
          const key = JSON.stringify(status);
          if (stable?.key !== key) stable = { key, since: clock.now() };
          if (clock.now() - stable.since >= 1_000) return status;
        } else {
          stable = undefined;
        }
        await clock.sleep(100);
      }
    };

    const initial = await ready();
    command("send", ...target, "--submit", "--", mode);
    const modeReady = await ready(initial);
    command("send", ...target, "--submit", "--", `Read ${brief}`);
    // Await must not mistake the mode's completed turn for the brief's result.
    for (;;) {
      const status = statusOfWorker();
      if (status && JSON.stringify(status) !== JSON.stringify(modeReady)) break;
      await clock.sleep(100);
    }
    return { block_id: blockId, label, window };
  } catch (error) {
    const reason = error instanceof Error ? error.message.split("\n")[0] : "startup failed";
    throw new Error(`${reason}; label=${label} block=${blockId ?? "unknown"} workspace=${cwd} report=${dir}`);
  }
}

const usage = "Usage: rex-spawn.ts --runtime claude|codex --task SLUG --cwd DIR --brief FILE [--coordinator BLOCK] [--timeout SECONDS] [--model MODEL] [--effort EFFORT]";

async function main() {
  const { values } = parseArgs({ options: {
    runtime: { type: "string" }, coordinator: { type: "string" }, task: { type: "string" },
    cwd: { type: "string" }, brief: { type: "string" }, timeout: { type: "string", default: "120" },
    model: { type: "string" }, effort: { type: "string" }, help: { type: "boolean", short: "h" },
  } });
  if (values.help) {
    console.log(usage);
    return;
  }
  const { runtime, task, cwd, brief, model, effort } = values;
  const coordinator = values.coordinator ?? process.env.REX_BLOCK;
  const timeoutMs = Number(values.timeout) * 1_000;
  if ((runtime !== "claude" && runtime !== "codex") || !coordinator || !task || !cwd || !brief ||
      !Number.isSafeInteger(timeoutMs) || timeoutMs <= 0 || timeoutMs > 2_147_483_647) {
    throw new Error(usage);
  }
  const result = await spawnWorker((...args) => {
    const timeout = Number(args[1].slice(0, -2));
    return execFileSync("rex", args, {
      encoding: "utf8", timeout, killSignal: "SIGKILL", maxBuffer: 70 * 1024 * 1024,
      stdio: ["ignore", "pipe", "pipe"],
    });
  }, { now: () => performance.now(), sleep: delay }, {
    runtime, coordinator, task, cwd, brief, timeoutMs, model, effort,
    worktreeRoot: resolve(process.env.MSTACK_WORKTREE_ROOT ?? join(homedir(), "dev/worktrees")),
    reportRoot: resolve(process.env.MSTACK_REPORT_ROOT ?? join(homedir(), ".local/state/mstack/workers")),
  });
  console.log(JSON.stringify(result));
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(new URL(import.meta.url))) {
  main().catch((error: Error) => { console.error(error.message); process.exitCode = 1; });
}
