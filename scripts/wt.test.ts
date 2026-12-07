import { afterEach, beforeEach, expect, test } from "bun:test";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const script = fileURLToPath(new URL("../plugins/mstack/skills/mstack/scripts/wt.sh", import.meta.url));
let temp: string;
let repo: string;
let env: NodeJS.ProcessEnv;

function run(cwd: string, command: string, ...args: string[]) {
  const result = spawnSync(command, args, { cwd, env, encoding: "utf8" });
  if (result.error) throw result.error;
  return result;
}

function git(cwd: string, ...args: string[]) {
  const result = run(cwd, "git", ...args);
  if (result.status !== 0) throw new Error(result.stderr);
  return result.stdout.trim();
}

function wt(...args: string[]) {
  return run(repo, "bash", script, ...args);
}

function create(name: string) {
  const result = wt("new", name);
  if (result.status !== 0) throw new Error(result.stderr);
  return result.stdout.trim();
}

function commit(cwd: string, file: string) {
  writeFileSync(join(cwd, file), file);
  git(cwd, "add", file);
  git(cwd, "commit", "-m", file);
}

beforeEach(() => {
  temp = realpathSync(mkdtempSync(join(tmpdir(), "mstack wt ")));
  const bin = join(temp, "bin");
  const remote = join(temp, "origin.git");
  repo = join(temp, "coordinator");
  mkdirSync(bin);
  mkdirSync(repo);
  env = {
    ...process.env,
    PATH: bin + ":" + process.env.PATH,
    MSTACK_WORKTREE_ROOT: join(temp, "trees"),
    GIT_CONFIG_GLOBAL: "/dev/null",
    GIT_CONFIG_NOSYSTEM: "1",
    GIT_TERMINAL_PROMPT: "0",
    MSTACK_TEST_PR: join(temp, "pr"),
    MSTACK_TEST_TRUST: join(temp, "trust"),
  };
  writeFileSync(join(bin, "gh"), '#!/bin/sh\nif [ -f "$MSTACK_TEST_PR" ]; then cat "$MSTACK_TEST_PR"; fi\n', { mode: 0o755 });
  writeFileSync(join(bin, "mise"), '#!/bin/sh\n[ "$1" = trust ] && [ -f mise.toml ] && pwd > "$MSTACK_TEST_TRUST"\n', { mode: 0o755 });
  git(temp, "init", "--bare", "--initial-branch=main", remote);
  git(repo, "init", "--initial-branch=main");
  git(repo, "config", "user.name", "mstack test");
  git(repo, "config", "user.email", "mstack-test@example.invalid");
  git(repo, "remote", "add", "origin", "git@github.com:acme/widgets.git");
  git(repo, "config", `url.${remote}.insteadOf`, "git@github.com:acme/widgets.git");
  commit(repo, "README");
  git(repo, "push", "origin", "main");
});

afterEach(() => {
  rmSync(temp, { recursive: true, force: true });
});

test("new fetches the requested revision, records branch metadata and trusts mise.toml", () => {
  git(repo, "switch", "-c", "integration");
  commit(repo, "mise.toml");
  const expectedHead = git(repo, "rev-parse", "HEAD");
  git(repo, "push", "origin", "integration");
  git(repo, "update-ref", "-d", "refs/remotes/origin/integration");
  git(repo, "switch", "main");
  git(repo, "config", "mstack.branchPrefix", "worker");

  const result = wt("new", "build-docs", "--issue", "73", "--base", "origin/integration");
  if (result.status !== 0) throw new Error(result.stderr);
  const path = result.stdout.trim();
  expect(path).toBe(join(env.MSTACK_WORKTREE_ROOT!, "github.com", "acme", "widgets", "build-docs"));
  expect(git(path, "rev-parse", "HEAD")).toBe(expectedHead);
  expect(git(path, "branch", "--show-current")).toBe("worker/build-docs");
  expect(git(repo, "config", "branch.worker/build-docs.mstackParent")).toBe("origin/integration");
  expect(git(repo, "config", "branch.worker/build-docs.mstackIssue")).toBe("73");
  expect(readFileSync(env.MSTACK_TEST_TRUST!, "utf8").trim()).toBe(path);
});

test("ls shows dirty and ahead state, and rm preserves untracked files and unpushed commits", () => {
  const path = create("worker");
  writeFileSync(join(path, "untracked"), "local only");
  expect(wt("ls").stdout).toContain("dirty\t0");
  expect(wt("rm", "worker").status).not.toBe(0);
  expect(existsSync(join(path, "untracked"))).toBe(true);

  git(path, "add", "untracked");
  git(path, "commit", "-m", "local work");
  expect(wt("ls").stdout).toContain("clean\t1");
  expect(wt("rm", "worker").status).not.toBe(0);
  expect(existsSync(path)).toBe(true);

  git(path, "push", "origin", "HEAD");
  expect(wt("rm", "worker").status).toBe(0);
  expect(existsSync(path)).toBe(false);
  expect(git(repo, "branch", "--list", "acme/worker")).toContain("acme/worker");
});

test("gc previews squash-merged candidates and removes only the approved unchanged PR tip", () => {
  const path = create("squashed");
  commit(path, "work");
  const tip = git(path, "rev-parse", "HEAD");
  git(path, "push", "origin", "HEAD");
  git(repo, "merge", "--squash", "acme/squashed");
  git(repo, "commit", "-m", "squash");
  git(repo, "push", "origin", "main");
  git(repo, "push", "origin", "--delete", "acme/squashed");

  writeFileSync(env.MSTACK_TEST_PR!, `73\tMERGED\t${tip}\n`);
  expect(wt("ls").stdout).toContain("#73/MERGED");
  expect(wt("gc", "--merged").stdout).toContain(path);
  expect(existsSync(path)).toBe(true);

  const scratch = join(path, "untracked");
  writeFileSync(scratch, "local only");
  expect(wt("gc", "--merged").stdout).not.toContain(path);
  expect(wt("gc", "--merged", "--confirm", "squashed").status).not.toBe(0);
  expect(existsSync(scratch)).toBe(true);
  rmSync(scratch);

  commit(path, "after-merge");
  expect(wt("gc", "--merged", "--confirm", "squashed").status).not.toBe(0);
  expect(existsSync(path)).toBe(true);

  git(path, "reset", "--hard", tip);
  expect(wt("gc", "--merged", "--confirm", "squashed").status).toBe(0);
  expect(existsSync(path)).toBe(false);
});

test("rm rejects a stale remote-tracking tip after the remote branch is rewound", () => {
  const path = create("rewound");
  commit(path, "work");
  git(path, "push", "origin", "HEAD");
  // Use a separate repository to rewrite the remote without refreshing the worker's tracking ref.
  const other = join(temp, "other");
  git(temp, "clone", join(temp, "origin.git"), other);
  git(other, "push", "--force", "origin", "main:acme/rewound");

  expect(wt("rm", "rewound").status).not.toBe(0);
  expect(existsSync(path)).toBe(true);
});

test("cleanup leaves Git worktrees without mstack metadata alone", () => {
  const managed = create("managed");
  const unmanaged = join(managed, "..", "unmanaged");
  git(repo, "worktree", "add", "-b", "acme/unmanaged", unmanaged, "main");
  expect(wt("ls").stdout).not.toContain(unmanaged);
  expect(wt("rm", "unmanaged").status).not.toBe(0);
  expect(existsSync(unmanaged)).toBe(true);
});
