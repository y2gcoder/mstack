import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { test } from "node:test";

const skip = !process.env.TLA2TOOLS && "set TLA2TOOLS to the path of tla2tools.jar to run SANY";

test("Statechart reports the line and column of a real SANY parse error", { skip }, (t) => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "statechart-sany-"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const spec = path.join(dir, "Malformed.tla");
  const out = path.join(dir, "out");
  fs.writeFileSync(
    spec,
    "---- MODULE Malformed ----\nEXTENDS Naturals\nVARIABLE x\nInit == x = 0\nNext == )\n====\n",
  );
  fs.writeFileSync(path.join(dir, "Malformed.cfg"), "INIT Init\nNEXT Next\n");
  const result = spawnSync(
    process.execPath,
    [path.join(import.meta.dirname, "../statechart.ts"), spec, "--out", out],
    { encoding: "utf8", timeout: 15_000 },
  );
  assert.ifError(result.error);
  assert.equal(result.status, 2);
  assert.match(result.stderr, /Encountered "\)" at line 5, column 9/);
  assert.equal(fs.existsSync(out), false);
});
