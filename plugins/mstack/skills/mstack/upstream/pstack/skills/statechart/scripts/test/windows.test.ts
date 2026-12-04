import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import { once } from "node:events";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test, type TestContext } from "node:test";
import { setTimeout as sleep } from "node:timers/promises";
import { pathToFileURL } from "node:url";
import { extractFacts } from "../lean/run.ts";

const entry = path.join(import.meta.dirname, "../statechart.ts");
const read = (file: string) => fs.readFileSync(file, "utf8");
const fixture = path.join(import.meta.dirname, "corpus", "FirstRule");
const noTlc = !process.env.TLA2TOOLS && "set TLA2TOOLS to the pinned TLC jar";

function scratch(t: TestContext, label = "statechart & üé-") {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), label));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true, maxRetries: 5 }));
  const tmp = path.join(dir, "temp");
  fs.mkdirSync(tmp);
  const env: NodeJS.ProcessEnv = { ...process.env, TMPDIR: tmp, TEMP: tmp, TMP: tmp };
  return {
    dir,
    tmp,
    out: path.join(dir, "generated output"),
    env,
  };
}

function checksFromSpacedPath(t: TestContext, label?: string) {
  const { dir, out, tmp, env } = scratch(t, label);
  fs.mkdirSync(out);
  for (const file of ["FirstRule.tla", "FirstRule.cfg"]) {
    fs.copyFileSync(path.join(fixture, file), path.join(dir, file));
  }
  const result = spawnSync(process.execPath, [entry, path.join(dir, "FirstRule.tla"), "--out", out], {
    env,
    encoding: "utf8",
    timeout: 30_000,
  });
  assert.ifError(result.error);
  assert.equal(result.status, 1, result.stderr);
  assert.equal(read(path.join(out, "chart.mmd")), read(path.join(fixture, "chart.mmd")).replaceAll("\r\n", "\n"));
  assert.equal(read(path.join(out, "report.md")), read(path.join(fixture, "report.md")).replaceAll("\r\n", "\n"));
  assert.deepEqual(fs.readdirSync(tmp), []);
}

test("the Node entry point checks TLA+ from a path with spaces and Latin letters outside ASCII, and writes to an empty folder", { skip: noTlc }, (t) => {
  checksFromSpacedPath(t);
});

// Java decodes its command line with the ANSI code page. A path with characters outside it, such as
// Hangul on a Western Windows, reaches TLC as question marks.
test(
  "the Node entry point checks TLA+ from a path with characters outside the ANSI code page",
  { skip: noTlc, todo: process.platform === "win32" && "Java cannot take such characters in its arguments on Windows" },
  (t) => {
    checksFromSpacedPath(t, "statechart & 한글-");
  },
);

test("the Node entry point runs the Lean toolchain from a path with spaces", { skip: !process.env.LEAN_SYSROOT }, (t) => {
  const { dir, out, tmp, env } = scratch(t, "statechart & 한글-");
  delete env.STATECHART_LEAN_REPLAY;
  delete env.STATECHART_LEAN_EXTRACT_CMD;
  const lean = path.join(dir, "Clean.lean");
  fs.writeFileSync(lean, "theorem clean : True := by trivial\n");
  const result = spawnSync(process.execPath, [entry, lean, "clean", "--out", out], {
    env,
    encoding: "utf8",
    timeout: 30_000,
  });
  assert.ifError(result.error);
  assert.equal(result.status, 0, result.stderr);
  assert.ok(fs.existsSync(path.join(out, "lemmas.mmd")));
  assert.deepEqual(fs.readdirSync(tmp), []);
});

const isAlive = (pid: number) => {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return (error as NodeJS.ErrnoException).code !== "ESRCH";
  }
};

async function waitFor(check: () => boolean, message: string) {
  const deadline = Date.now() + 10_000;
  while (!check()) {
    assert.ok(Date.now() < deadline, message);
    await sleep(20);
  }
}

function slowLean(dir: string, marker: string) {
  const file = path.join(dir, "Slow.lean");
  const extractor = path.join(dir, "slow extractor.mjs");
  const grandchild = path.join(dir, "grandchild.mjs");
  fs.writeFileSync(file, "theorem slow : True := by trivial\n");
  fs.writeFileSync(grandchild, `
import fs from "node:fs";
fs.writeFileSync(${JSON.stringify(marker)}, JSON.stringify([+process.argv[2], process.ppid, process.pid]));
setTimeout(() => {}, 30_000);
`);
  fs.writeFileSync(extractor, `
import { spawn } from "node:child_process";
spawn(process.execPath, [${JSON.stringify(grandchild)}, String(process.ppid)], {
  detached: process.platform === "win32", stdio: "ignore", windowsHide: true,
});
setTimeout(() => {}, 30_000);
`);
  return { file, extractor };
}

function interruptPreload(dir: string, marker: string, interrupt: string) {
  const hook = path.join(dir, "watch processes.mjs");
  fs.writeFileSync(hook, `
import fs from "node:fs";
import path from "node:path";
import cp from "node:child_process";
import { syncBuiltinESMExports } from "node:module";

if (path.basename(process.argv[1]) === "worker.ts") {
  const { spawn } = cp;
  cp.spawn = (file, args, options) => {
    const child = spawn(file, args, options);
    if (args.includes("tlc2.TLC")) child.once("spawn", () => {
      fs.writeFileSync(${JSON.stringify(marker)}, JSON.stringify([process.pid, child.pid]));
    });
    return child;
  };
  syncBuiltinESMExports();
}
if (process.platform === "win32" && path.basename(process.argv[1]) === "statechart.ts") {
  const poll = setInterval(() => {
    if (!fs.existsSync(${JSON.stringify(interrupt)})) return;
    clearInterval(poll);
    process.emit("SIGINT");
  }, 20);
  poll.unref();
}
`);
  return pathToFileURL(hook).href;
}

for (const mode of ["TLA+", "Lean"] as const) {
  for (const action of ["interrupt", "forced exit"] as const) {
    test(`${mode} stops its process tree after ${action}`, { skip: mode === "TLA+" && noTlc, timeout: 30_000 }, async (t) => {
      const { dir, out, tmp, env } = scratch(t);
      const marker = path.join(dir, "running.json");
      const interrupt = path.join(dir, "interrupt");
      const hook = interruptPreload(dir, marker, interrupt);
      let args: string[];
      if (mode === "TLA+") {
        const file = path.join(dir, "Slow.tla");
        fs.writeFileSync(file, "---- MODULE Slow ----\nEXTENDS Naturals\nVARIABLE n\nInit == n = 0\nNext == n' = n + 1\n====\n");
        fs.writeFileSync(path.join(dir, "Slow.cfg"), "INIT Init\nNEXT Next\n");
        args = [file];
      } else {
        const { file, extractor } = slowLean(dir, marker);
        env.STATECHART_LEAN_EXTRACT_CMD = extractor;
        delete env.STATECHART_LEAN_REPLAY;
        args = [file, "slow"];
      }
      const child = spawn(process.execPath, ["--import", hook, entry, ...args, "--out", out], {
        env,
        stdio: ["ignore", "ignore", "pipe"],
        windowsHide: true,
      });
      let stderr = "";
      child.stderr.setEncoding("utf8").on("data", (text: string) => (stderr += text));
      const closed = once(child, "close");
      t.after(() => {
        if (child.exitCode === null && child.signalCode === null) child.kill("SIGKILL");
      });
      await waitFor(() => fs.existsSync(marker) && fs.statSync(marker).size > 0, `tool did not start: ${stderr}`);
      const pids: number[] = JSON.parse(read(marker));
      if (action === "forced exit") {
        assert.ok(child.kill("SIGKILL"));
      } else if (process.platform === "win32") {
        fs.writeFileSync(interrupt, "");
      } else {
        assert.ok(child.kill("SIGINT"));
      }
      const [status] = await closed;
      if (action === "interrupt") {
        assert.equal(status, 130, stderr);
        assert.match(stderr, /SIGINT stopped the check/);
      }
      await waitFor(() => pids.every((pid) => !isAlive(pid)), `tool processes survived: ${pids.join(", ")}`);
      await waitFor(() => fs.readdirSync(tmp).length === 0, "the scratch directory was not cleaned");
      assert.deepEqual(fs.readdirSync(dir).filter((name) => name.includes(".statechart-")), []);
      assert.equal(fs.existsSync(out), false);
    });
  }
}

test("aborting Lean extraction stops its child processes", { timeout: 25_000 }, async (t) => {
  const { dir } = scratch(t);
  const marker = path.join(dir, "running.json");
  const { file, extractor } = slowLean(dir, marker);
  const previous = process.env.STATECHART_LEAN_EXTRACT_CMD;
  const previousReplay = process.env.STATECHART_LEAN_REPLAY;
  process.env.STATECHART_LEAN_EXTRACT_CMD = extractor;
  delete process.env.STATECHART_LEAN_REPLAY;
  t.after(() => {
    if (previous === undefined) delete process.env.STATECHART_LEAN_EXTRACT_CMD;
    else process.env.STATECHART_LEAN_EXTRACT_CMD = previous;
    if (previousReplay !== undefined) process.env.STATECHART_LEAN_REPLAY = previousReplay;
  });
  const abort = new AbortController();
  t.after(() => abort.abort());
  const pending = extractFacts({ file, theorem: "slow", signal: abort.signal });
  await waitFor(() => fs.existsSync(marker) && fs.statSync(marker).size > 0, "extractor did not start");
  const [, ...pids]: number[] = JSON.parse(read(marker));
  t.after(() => {
    for (const pid of pids) {
      try {
        process.kill(pid, "SIGKILL");
      } catch {}
    }
  });
  abort.abort();
  await assert.rejects(pending);
  await waitFor(() => pids.every((pid) => !isAlive(pid)), `extractor processes survived: ${pids.join(", ")}`);
});
