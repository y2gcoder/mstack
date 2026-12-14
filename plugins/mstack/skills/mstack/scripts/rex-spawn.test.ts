import { afterEach, expect, test } from "bun:test";
import { mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { tmpdir } from "node:os";
import { spawnWorker } from "./rex-spawn.ts";

const roots: string[] = [];
afterEach(() => {
  for (const dir of roots.splice(0)) rmSync(dir, { force: true, recursive: true });
});

type Sample = { state: string; updated_at?: string; kind?: string; msg?: string };
function fixture(runtime: "claude" | "codex" = "codex", nearby = 0, clockJitter = 0) {
  const folder = mkdtempSync(join(tmpdir(), "rex-spawn-"));
  roots.push(folder);
  const worktreeRoot = join(folder, "worktrees");
  const cwd = join(worktreeRoot, "job");
  const brief = join(folder, "brief.md");
  mkdirSync(cwd, { recursive: true });
  writeFileSync(brief, "Read-only task");
  let time = 0;
  let phase = 0;
  const calls: { time: number; args: string[]; timeout: string }[] = [];
  const options = {
    runtime, coordinator: "anchor", task: "test", cwd, brief, worktreeRoot,
    reportRoot: join(folder, "reports"), timeoutMs: 6_000,
  };
  const app = runtime === "codex" ? "codex" : "claude-code";

  const run = (start: (now: number) => Sample | undefined, screen = () => "") =>
    spawnWorker((...input) => {
      const args = input.slice(2);
      const [cmd, sub] = args;
      calls.push({ time, args, timeout: input[1] });
      if (cmd === "block" && sub === "inspect") {
        return JSON.stringify({ block: { block_id: "anchor", window_id: "main" } });
      }
      if (cmd === "block" && sub === "ls") {
        return JSON.stringify({ blocks: Array.from({ length: nearby }, (_, i) =>
          ({ label: `w-task-${i + 1}`, window_id: "main" })) });
      }
      if (cmd === "window" && sub === "ls") return JSON.stringify({ windows: [] });
      if (cmd === "run") return JSON.stringify({ block_ids: ["worker"], window_id: "overflow" });
      if (cmd === "split") return JSON.stringify({ block_ids: ["worker"] });
      if (cmd === "block" && sub === "call") {
        const record = phase === 0 ? start(time) :
          { state: phase === 1 ? "done" : "working", updated_at: String(phase) };
        return JSON.stringify({ records: record ? [{ app, ...record }] : [] });
      }
      if (cmd === "capture") return screen();
      if (cmd === "send") phase++;
      return "";
    }, { now: () => time, sleep: async (ms) => { time += ms + clockJitter; } }, options);

  return { folder, options, calls, run };
}

test("flicker resets idle, and the brief waits for the mode turn", async () => {
  const f = fixture();
  expect(await f.run((time) => ({
    state: time >= 400 && time < 500 ? "working" : "idle",
    updated_at: time < 400 ? "before" : "after",
  }))).toEqual({ block_id: "worker", label: "w-test-1", window: "main" });
  const launch = f.calls.find(({ args }) => args[0] === "split")!;
  expect(launch.args.slice(-2)).toEqual(["codex", "--no-daemon"]);
  expect(launch.args).toContain(`MSTACK_REPORT_DIR=${f.options.reportRoot}/w-test-1`);
  expect(f.calls.filter(({ args }) => args[0] === "send").map(({ time, args }) =>
    [time, args.at(-1)])).toEqual([[1500, "mstack:moonpa-mode"], [2500, `Read ${f.options.brief}`]]);
});

test("skips the Codex update, then trusts the selected startup option inside the root", async () => {
  const f = fixture();
  const keys = () => f.calls.filter(({ args }) => args[0] === "send-key");
  await f.run(() => keys().length < 2 ? undefined : { state: "idle" }, () =>
    keys().length === 0 ? "Update available\nenter continue · esc skip"
      : "Trust this folder?\n› 1. Trust and continue\n  2. Back to Agent Command Center");
  expect(keys().map(({ args }) => args.at(-1))).toEqual(["escape", "enter"]);
});

test("starts overflow workers in the workers tab and handles the measured Claude trust prompt", async () => {
  const f = fixture("claude", 2);
  const keys = () => f.calls.filter(({ args }) => args[0] === "send-key");
  const result = await f.run(() => keys().length === 2 ? { state: "idle" } :
    { state: "blocked", kind: "permission", msg: "trust this folder" }, () => keys().length
      ? "  No, exit\n❯ Yes, I trust this folder and its repository"
      : "❯ No, exit\n  Yes, I trust this folder and its repository");
  expect(result.window).toBe("overflow");
  expect(f.calls.find(({ args }) => args[1] === "rename")?.args.slice(-2)).toEqual(["overflow", "workers"]);
  expect(keys().map(({ args }) => args.at(-1))).toEqual(["down", "enter"]);
  expect(f.calls.slice(f.calls.indexOf(keys()[0]) + 1, f.calls.indexOf(keys()[1]))
    .some(({ args }) => args[0] === "capture")).toBe(true);
});

test("waits for the Claude trust screen and retries an unobserved selection", async () => {
  const f = fixture("claude");
  const keys = () => f.calls.filter(({ args }) => args[0] === "send-key");
  await f.run(() => keys().length === 3 ? { state: "idle" } :
    { state: "blocked", kind: "permission", msg: "trust this folder" }, () => {
    if (f.calls.at(-1)!.time < 300) return "Accessing workspace";
    return keys().length < 2 ? "❯ No, exit\n  Yes, I trust this folder" : "  No, exit\n❯ Yes, I trust this folder";
  });
  expect(keys().map(({ time, args }) => [time, args.at(-1)])).toEqual([
    [300, "down"], [1100, "down"], [1200, "enter"],
  ]);
});

test("does not send a key when a permission event has no confirmed Claude trust screen", async () => {
  const f = fixture("claude");
  await expect(f.run(() => ({ state: "blocked", kind: "permission", msg: "trust this folder" }),
    () => "Accessing workspace")).rejects.toThrow("folder trust screen could not be confirmed");
  expect(f.calls.some(({ args }) => args[0] === "send-key")).toBe(false);
});

test("rejects trust for a symlink escape and leaves other approvals alone", async () => {
  const f = fixture("claude");
  f.options.cwd = join(f.options.worktreeRoot, "link");
  symlinkSync(f.folder, f.options.cwd);
  await expect(f.run(() => ({ state: "blocked", kind: "permission", msg: "trust this folder" }),
    () => "❯ No, exit\n  Yes, I trust this folder")).rejects.toThrow("below the worktree root");
  await expect(f.run(() => ({ state: "blocked", kind: "permission", msg: "run a command" })))
    .rejects.toThrow("worker blocked");
  expect(f.calls.some(({ args }) => args[0] === "send-key")).toBe(false);
});

test("times out without submitting text and retains the block ID", async () => {
  const f = fixture("codex", 0, 0.25);
  await expect(f.run(() => ({ state: "working" }))).rejects.toThrow(/timed out.*block=worker/);
  expect(f.calls.every(({ timeout }) => /^[1-9]\d*ms$/.test(timeout))).toBe(true);
  expect(f.calls.some(({ args }) => args[0] === "send")).toBe(false);
});
