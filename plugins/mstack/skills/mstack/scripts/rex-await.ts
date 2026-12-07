#!/usr/bin/env bun
import { execFile, spawn } from "node:child_process";
import { statSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";
import { parseArgs, promisify } from "node:util";
import { pathToFileURL } from "node:url";

const exec = promisify(execFile);
const pollMs = 250;

type TerminalRecord = { state: "done" | "blocked"; kind: string | null };
type WaitOptions = { block: string; session: string; label: string; reportRoot: string; timeoutMs: number };
type Clock = (ms: number, signal: AbortSignal) => Promise<void>;

export class AwaitTimeout extends Error {}

function terminalRecord(record: unknown): TerminalRecord | undefined {
  if (!record || typeof record !== "object" || !("state" in record)) return;
  if ("id" in record && record.id) return;
  if (record.state !== "done" && record.state !== "blocked") return;
  return {
    state: record.state,
    kind: "kind" in record && typeof record.kind === "string" && record.kind ? record.kind : null,
  };
}

function eventRecord(line: string, block: string): TerminalRecord | undefined {
  const event = JSON.parse(line)?.payload?.event?.payload;
  if (event?.block_id === block && event.name === "program_status_changed") {
    return terminalRecord(event.payload?.record);
  }
}

function waitForEvent(rex: string, options: WaitOptions, signal: AbortSignal): Promise<TerminalRecord> {
  return new Promise((resolve, reject) => {
    const stream = spawn(rex, ["events", "-s", options.session, "--json"], {
      stdio: ["ignore", "pipe", "ignore"], signal, killSignal: "SIGKILL",
    });
    const lines = createInterface({ input: stream.stdout, crlfDelay: Infinity });
    lines.on("line", (line) => {
      try {
        const terminal = eventRecord(line, options.block);
        if (terminal) resolve(terminal);
      } catch {
        reject(new Error("rex events returned invalid JSON"));
      }
    });
    stream.once("error", () => reject(new Error("rex events could not run")));
    stream.once("close", () => reject(new Error("rex events ended before a terminal worker state")));
  });
}

export async function awaitWorker(
  options: WaitOptions,
  { rex = "rex", clock = (ms, signal) => sleep(ms, undefined, { signal }), signal }: {
    rex?: string; clock?: Clock; signal?: AbortSignal;
  } = {},
) {
  const deadline = new AbortController();
  const timer = new AbortController();
  const active = new AbortController();
  const running = AbortSignal.any([deadline.signal, active.signal, ...(signal ? [signal] : [])]);
  const timeout = new AwaitTimeout(`Timed out waiting for ${options.block}`);
  void clock(options.timeoutMs, timer.signal).then(() => deadline.abort(timeout), () => {});

  async function snapshot() {
    const { stdout } = await exec(rex, [
      "block", "call", "-b", options.block, "-s", options.session, "program_status",
    ], { signal: running, killSignal: "SIGKILL" }).catch(() => {
      throw new Error(`rex program_status failed for ${options.block}`);
    });
    let status;
    try {
      status = JSON.parse(stdout);
    } catch {
      throw new Error("rex program_status returned invalid JSON");
    }
    if (!Array.isArray(status?.records)) throw new Error("rex program_status returned invalid records");
    for (const record of status.records) {
      const terminal = terminalRecord(record);
      if (terminal) return terminal;
    }
  }

  async function reconcile() {
    // The CLI has no subscription acknowledgment. Recheck status while the stream starts.
    while (true) {
      await clock(pollMs, running);
      const terminal = await snapshot();
      if (terminal) return terminal;
    }
  }

  try {
    let terminal = await snapshot();
    if (!terminal) {
      terminal = await Promise.race([waitForEvent(rex, options, running), reconcile()]);
    }
    running.throwIfAborted();
    const reportPath = join(options.reportRoot, options.label, terminal.state === "done" ? "done.md" : "ask.md");
    const report = statSync(reportPath, { throwIfNoEntry: false })?.isFile() ? reportPath : null;
    return { block: options.block, ...terminal, report };
  } catch (error) {
    running.throwIfAborted();
    throw error;
  } finally {
    timer.abort();
    active.abort();
  }
}

const usage = "Usage: rex-await.ts --block FULL_BLOCK_ID --label w-TASK-N [--session SESSION] [--timeout SECONDS]";

async function main(signal: AbortSignal) {
  const { values } = parseArgs({ options: {
    block: { type: "string" },
    session: { type: "string" },
    label: { type: "string" },
    timeout: { type: "string", default: "300" },
    help: { type: "boolean", short: "h" },
  } });
  if (values.help) {
    console.log(usage);
    return;
  }
  const { block, label, session = block } = values;
  const timeoutMs = Number(values.timeout) * 1000;
  if (!block || !session || !label || !/^w-[a-z0-9][a-z0-9-]*-[1-9][0-9]*$/.test(label)
      || !Number.isFinite(timeoutMs) || timeoutMs < 1 || timeoutMs > 2_147_483_647) {
    throw new Error(usage);
  }
  const reportRoot = resolve(process.env.MSTACK_REPORT_ROOT || join(homedir(), ".local/state/mstack/workers"));
  console.log(JSON.stringify(await awaitWorker({ block, session, label, timeoutMs, reportRoot }, { signal })));
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  const interrupt = new AbortController();
  const stop = () => interrupt.abort(new Error("rex-await interrupted"));
  process.once("SIGINT", stop);
  process.once("SIGTERM", stop);
  main(interrupt.signal).catch((error) => {
    console.error(error instanceof Error ? error.message : "rex-await failed");
    process.exitCode = error instanceof AwaitTimeout ? 2 : 1;
  }).finally(() => {
    process.removeListener("SIGINT", stop);
    process.removeListener("SIGTERM", stop);
  });
}
