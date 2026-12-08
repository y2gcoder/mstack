import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, type TestContext } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";
import { killGroup } from "../kill.ts";

const skip = process.platform === "win32" && "the fake taskkill is a POSIX shell script";

function asWindows(t: TestContext, taskkillExit: number) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "statechart-kill-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  const system32 = path.join(root, "System32");
  const called = path.join(root, "called");
  fs.mkdirSync(system32);
  fs.writeFileSync(
    path.join(system32, "taskkill.exe"),
    `#!/bin/sh\nprintf '%s\\n' "$@" > '${called}'\nexit ${taskkillExit}\n`,
    { mode: 0o755 },
  );
  const platform = Object.getOwnPropertyDescriptor(process, "platform");
  const systemRoot = process.env.SystemRoot;
  Object.defineProperty(process, "platform", { value: "win32" });
  process.env.SystemRoot = root;
  t.after(() => {
    if (platform) Object.defineProperty(process, "platform", platform);
    if (systemRoot === undefined) delete process.env.SystemRoot;
    else process.env.SystemRoot = systemRoot;
  });
  return called;
}

const sleeper = (t: TestContext) => {
  const child = spawn(process.execPath, ["-e", "setTimeout(() => {}, 30000)"], { stdio: "ignore" });
  t.after(() => child.kill("SIGKILL"));
  return child;
};

test("on Windows, killGroup asks taskkill by SystemRoot to end the whole tree and stops there when it succeeds", { skip }, async (t) => {
  const called = asWindows(t, 0);
  const child = sleeper(t);
  await killGroup(child.pid as number);
  assert.deepEqual(fs.readFileSync(called, "utf8").trim().split("\n"), [
    "/pid",
    String(child.pid),
    "/t",
    "/f",
  ]);
  assert.equal(child.exitCode, null);
  assert.equal(child.signalCode, null);
});

test("on Windows, killGroup kills the process itself when taskkill fails", { skip }, async (t) => {
  asWindows(t, 128);
  const child = sleeper(t);
  const exited = once(child, "exit");
  await killGroup(child.pid as number);
  const [, signal] = await exited;
  assert.equal(signal, "SIGKILL");
});

test("killGroup ignores a pid that is not a positive integer", async () => {
  for (const pid of [0, -1, 1.5, Number.NaN, Number.POSITIVE_INFINITY]) await killGroup(pid);
});

test("on POSIX, killGroup kills the whole process group of a detached child", { skip: process.platform === "win32" && "no process groups" }, async (t) => {
  const marker = path.join(os.tmpdir(), `statechart-kill-${process.pid}-${Date.now()}`);
  t.after(() => fs.rmSync(marker, { force: true }));
  const child = spawn(
    "/bin/sh",
    ["-c", `"${process.execPath}" -e "setTimeout(() => {}, 30000)" & echo $! > '${marker}'; wait`],
    { detached: true, stdio: "ignore" },
  );
  const exited = once(child, "exit");
  t.after(() => {
    try {
      process.kill(-(child.pid as number), "SIGKILL");
    } catch {}
  });
  for (let i = 0; i < 100 && !fs.existsSync(marker); i++) await sleep(20);
  const grandchild = Number(fs.readFileSync(marker, "utf8"));
  assert.ok(grandchild > 0);
  await killGroup(child.pid as number);
  const [, signal] = await exited;
  assert.equal(signal, "SIGKILL");
  for (let i = 0; i < 100; i++) {
    try {
      process.kill(grandchild, 0);
    } catch (error) {
      assert.equal((error as NodeJS.ErrnoException).code, "ESRCH");
      return;
    }
    await sleep(20);
  }
  assert.fail(`the grandchild ${grandchild} survived the group kill`);
});
