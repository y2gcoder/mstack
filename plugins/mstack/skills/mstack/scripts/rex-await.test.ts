import { afterEach, expect, test } from "bun:test";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import { awaitWorker, AwaitTimeout } from "./rex-await.ts";

const scratch: string[] = [];
const block = "block:worker";
const label = "w-check-1";

afterEach(() => {
  for (const dir of scratch.splice(0)) rmSync(dir, { recursive: true, force: true });
});

function fixture(scenario: string) {
  const dir = mkdtempSync(join(tmpdir(), "mstack-await-"));
  scratch.push(dir);
  mkdirSync(join(dir, label));
  const status = '{"records":[{"state":"done","kind":"success"}]}';
  const event = (id: string, state: string, kind: string, activity?: string) => JSON.stringify({
    type: "session_event",
    payload: { event: { type: "block_event", payload: {
      block_id: id, name: "program_status_changed", payload: { record: { state, kind, id: activity } },
    } } },
  });
  const rex = join(dir, "rex");
  writeFileSync(rex, `#!/bin/sh
case "$1" in
block)
  [ "$2 $3 $4 $5 $6 $7" = 'call -b block:worker -s block:worker program_status' ] || exit 8
  case '${scenario}' in
  finished) printf '%s\\n' '${status}' ;;
  missed)
    if [ -e '${dir}/poll' ]; then printf '%s\\n' '${status}'; else printf '%s\\n' '{"records":[]}'; fi ;;
  snapshot-error) exit 4 ;;
  *) printf '%s\\n' '{"records":[{"state":"idle"}]}' ;;
  esac ;;
events)
  [ "$2 $3 $4" = '-s block:worker --json' ] || exit 8
  case '${scenario}' in
  finished) touch '${dir}/unexpected-stream'; exit 7 ;;
  event)
    printf '%s\\n' '${event("block:other", "done", "success")}' '${event(block, "idle", "")}' \
      '${event(block, "done", "success", "tool-activity")}' \
      '${event(block, "blocked", "permission")}' '${event(block, "done", "success")}' ;;
  disconnect) exit 9 ;;
  esac
  exec sleep 30 ;;
*) exit 8 ;;
esac
`, { mode: 0o755 });
  return { rex, dir, options: { block, session: block, label, timeoutMs: 5000, reportRoot: dir } };
}

test("returns a terminal snapshot without subscribing", async () => {
  const { rex, dir, options } = fixture("finished");
  const report = join(dir, label, "done.md");
  writeFileSync(report, "done");
  expect(await awaitWorker(options, { rex })).toEqual({ block, state: "done", kind: "success", report });
  expect(existsSync(join(dir, "unexpected-stream"))).toBe(false);
});

test("recovers a completion that occurred before the stream was listening", async () => {
  const { rex, dir, options } = fixture("missed");
  const clock = async (ms: number, signal: AbortSignal) => {
    if (ms === options.timeoutMs) await sleep(ms, undefined, { signal });
    else writeFileSync(join(dir, "poll"), "");
  };
  expect(await awaitWorker(options, { rex, clock })).toEqual({
    block, state: "done", kind: "success", report: null,
  });
});

test("ignores other blocks, idle and tool activities before the first worker terminal event", async () => {
  const { rex, dir, options } = fixture("event");
  const report = join(dir, label, "ask.md");
  writeFileSync(report, "approve?");
  expect(await awaitWorker(options, { rex })).toEqual({
    block, state: "blocked", kind: "permission", report,
  });
});

test("times out when the injected deadline fires with no event", async () => {
  const { rex, options } = fixture("idle");
  let advance!: () => void;
  const clock = (ms: number, signal: AbortSignal) => {
    if (ms !== options.timeoutMs) {
      advance();
      return sleep(ms, undefined, { signal });
    }
    return new Promise<void>((resolve) => { advance = resolve; });
  };
  await expect(awaitWorker(options, { rex, clock })).rejects.toBeInstanceOf(AwaitTimeout);
});

test("reports stream disconnect as an error", async () => {
  const { rex, options } = fixture("disconnect");
  await expect(awaitWorker(options, { rex })).rejects.toThrow("rex events");
});

test("CLI uses one JSON line and exit codes 0, 1, and 2", () => {
  for (const [scenario, exit, timeout] of [
    ["finished", 0, "3"],
    ["snapshot-error", 1, "3"],
    ["idle", 2, "0.05"],
  ] as const) {
    const { dir } = fixture(scenario);
    const result = spawnSync(process.execPath, [
      fileURLToPath(new URL("./rex-await.ts", import.meta.url)),
      "--block", block, "--label", label, "--timeout", timeout,
    ], {
      encoding: "utf8",
      env: { ...process.env, PATH: `${dir}:${process.env.PATH}`, MSTACK_REPORT_ROOT: dir },
      timeout: 3000,
    });
    expect(result.status).toBe(exit);
    if (exit === 0) expect(result.stdout).toBe(JSON.stringify({ block, state: "done", kind: "success", report: null }) + "\n");
    else expect(result.stdout).toBe("");
  }
});
