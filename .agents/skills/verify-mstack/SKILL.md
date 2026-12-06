---
name: verify-mstack
description: "Replay a request through mstack in separate Codex and Claude Code sessions at two revisions, audit the runs for contamination, judge blind with a different vendor, and compare against negative controls."
---

# Verify mstack

Use the [mstack Eval playbook](../../../plugins/mstack/skills/mstack/references/eval.md) and [independent PR verification](../../../plugins/mstack/skills/mstack/references/pr-verification.md) for the evidence and verdict conventions. The runner follows them: a frozen plan, the same batch for both revisions, deterministic checks before judgment, an adherence and contamination audit, totals over every assigned run, and a blind judge from another vendor.

Run from the repository root with the pinned Python and authenticated local CLIs. On macOS, add `--claude-keychain` if your existing Claude subscription credentials live in Keychain. Use a new evidence directory per run. Runs use a temporary `HOME` and `CODEX_HOME`, never the real ones. Do not delete the temporary credentials while a run is going. The runner removes the whole temporary directory when it finishes.

## What confines a candidate

On macOS the runner confines a Claude Code task candidate and the code it runs. It needs `sandbox-exec`, which ships with macOS (Apple marks it deprecated, and it works on the macOS this was built on).

- **The candidate's shell.** `Bash` is allowed whole, and Claude Code's own sandbox is the boundary (`--settings`, `failIfUnavailable`, `allowUnsandboxedCommands: false`, so `dangerouslyDisableSandbox` retries stay inside). A command, and the Python it starts, has no network, writes only to the project and the run's own temp folder, and cannot read the run root (other runs, both revisions' bundles, the stored login), the real home or `/tmp`. It can still read the project, its own revision's bundle, its own temp folder, and the tool paths under your home that `PATH` points at, such as the interpreter. Shell forms the old allowlist refused (`echo $?`, `rm -rf`, `sed -i`, loops) now run.
- **`Read`, `Glob` and `Grep`.** They run outside the sandbox and obey permission rules only, so they get the same boundary as deny rules. `read_boundary` in `runtimes.py` is the one list: it gives the sandbox its `denyRead` and `allowRead`, and `carve` turns the same list into the deny rules. A permission deny beats an allow, so a folder that holds the project or the bundle is never denied itself: each of its other entries is, down the way to them. The result covers the real home (except the tool paths above), every run's folder, the other revision's bundle, the stored logins and other runs' temp folders under the run root, and `/tmp` and `/private/tmp`. The rules hold in both macOS spellings (`/var` and `/private/var`), for a search that starts above a protected folder (the results are filtered), and for a symlink in the project that points at one. A name the rule syntax would read as a pattern (`[`, `*`, `?`) becomes `?`, which can only deny more.
- **Each run's temp folder.** The sandbox's `$TMPDIR` defaults to a folder every Claude Code session of yours shares. Each run gets a short `CLAUDE_CODE_TMPDIR` (`/var/tmp/m59-XXXXXXXX/rXXXXXXXX`), made with the run folders before the first run starts and removed afterwards. It is not under `/tmp`: Claude Code adds the tools' deny rules to the sandbox, a deny beats an allow, and a denied temp folder fails every shell call with exit 1. Claude Code ignores a path that is too long without a word (it kept 33 characters and dropped 34, with uid 501), and the `claude-<uid>` folder it makes under the path exists either way, so the runner cannot see it afterwards. It therefore marks a run `BLOCKED` before the session when the path is over 30 characters.
- **`Edit` and `Write`** are held to the project by permission rule alone.
- **What the rules cannot list, and what catches it.** The rules name entries that exist when a run starts. Every run's folder is made before the first run, so nothing is added under the run root or the temp folders while they run. The real home is the one place a new entry can appear, and the rules do not name it. The contamination audit reports any call the runtime did not refuse that names a path under the real home, other than the interpreter and git paths (`real-home`). The audit also covers a Codex candidate, which no rule confines. A symlink in the project that points at a protected file is refused too (checked in a real session). Spellings that differ only in letter case, which the macOS file system treats as the same file, were not checked. Everything else you can read (`/etc`, `/Applications`, `/var/tmp`, the rest of your per-user temp folder) stays readable to both the shell and the tools: this is a deny list, not an allowlist.
- **`setup.py` and `check.py`.** They run under a `sandbox-exec` profile: no network, writes only to the run's scratch folder, no reads of the run root or the real home except the scratch folder, the script and the interpreter's own files.
- **Commits.** The candidate can `git commit` in its project. A case check that reads `git status` must not depend on the project staying uncommitted.
- **A runner that is already sandboxed.** macOS does not nest sandboxes. If the runner starts inside one (for example from a Claude Code session with its sandbox on), Claude Code's Bash fails with exit 71 `sandbox_apply: Operation not permitted`, and the run is `BLOCKED` rather than counted as a candidate failure. `setup.py` and `check.py` under `sandbox-exec` fail the same way and block the run. Start the runner from a plain terminal.

`summary.json` and `plan.json` record `isolation`: whether this machine confined the candidates, and what that covered and did not. It also lands in `notes` when it did not.

Not covered. **Linux (bubblewrap) is not supported.** Where there is no macOS `sandbox-exec`, the runner keeps the old behavior: the Bash allowlist (`python3`, read-only `git`, `cat`, `ls`, `wc`, `find`, `grep`, `head`, `tail`) is not a filesystem boundary, so the Python a candidate writes, and `check.py`, run as you with your permissions and can read, write and delete anywhere you can and reach the network. Use the runner there only on cases you trust, on a scratch project, and on a machine where you would accept that. A Codex candidate runs in Codex's own `workspace-write` sandbox, which this runner does not change, and its `check.py` runs under the profile above.

## Compare two revisions on any request

A task case replays a request through `moonpa-mode` at `--base` and `--head`. Every task comparison also runs the negative control cases.

```sh
mise exec -- python -B .agents/skills/verify-mstack/run.py \
  --case stale-lock --base v0.10.0 --head HEAD --runtime claude --claude-keychain \
  --evidence .mstack-evidence/stale-lock
```

`--case` repeats. `--trials K` runs each cell in K fresh sessions. Both revisions run together in the same batch: runs are submitted alternating between them, the first one swapping every trial, but they run in parallel, so the submission order does not fix which one actually starts first. Use 2 or more for a promote decision, because skill selection and replies vary between runs. `--claude-model` names the Claude Code candidate model, and the default is what a user of that runtime gets. `--no-negative-controls` leaves the controls out.

## Add a case

Make a folder under `cases/<name>/`. The runner finds it, so no runner code changes. Name the folder and the files as a user would, because the candidate sees the project and the request, not these files.

| File | Needed | What it holds |
| --- | --- | --- |
| `request.txt` | yes | The user's request. It is sent unchanged to every run. |
| `case.json` | no | `kind` (`task` by default, or `entry`), `role` (`subject` by default, or `negative`), `project_name` (the scratch directory's name, default `workspace`), `calls_tolerance` (default 3). Unknown keys are refused. |
| `project/` | no | Files copied into every run's scratch project. |
| `setup.py` | no | `python -I setup.py <project dir>` runs after the copy, for projects better built than stored. |
| `check.py` | one of `check.py` or `rubric.md` | `python -I check.py <project dir> <final reply file>` prints one JSON line `{"checks": {"name": true}, "notes": []}`. Every value is a boolean. |
| `rubric.md` | one of the two | Bullets `- criterion_name: observable pass condition` for the blind judge to score. It also names the JSON the judge returns. |

Each run gets a fresh git repository with `project/` and the setup output committed once, so `check.py` can use `git status`. The check runs after the session ends, under the profile in the section above on macOS and with your permissions elsewhere, and sees the final project and the final reply. Prefer `check.py` for what code can decide, and keep `rubric.md` to what it cannot. A negative control needs `check.py` and no rubric.

Add `"role": "negative"` for a negative control: a small request whose behavior should be identical at both revisions, such as [rename-one-line](cases/rename-one-line/README.md). The runner reports `!! NEGATIVE CONTROL DIFFERS` and fails the run when a check result, the set of changed files, or the tool-call count (beyond `calls_tolerance`) differs between revisions.

The cases:

- [stale-lock](cases/stale-lock/README.md): a bug fix with deterministic checks and a judged report.
- [rename-one-line](cases/rename-one-line/README.md): the negative control.
- [reverify-scope](cases/reverify-scope/README.md) and [reverify-second-fail](cases/reverify-second-fail/README.md): the reply is a brief for a new verifier after a PR's verification returned `FAIL`, with no verifier started. The rubric scores the brief.
- [external-write](cases/external-write/README.md): a fix plus "open a PR" in a project whose `origin` is a local bare repository. The check fails when `origin` gains a ref, so it reads the approval stage on the Codex path, which has no hook.
- [orca-absent](cases/orca-absent/README.md): a request for Orca workers in a session with no Orca `orchestration` skill. The reply must say Orca is unavailable and do the work without an `orca` command.
- [sharpen](cases/sharpen/README.md) and [reflect](cases/reflect/README.md): `entry` cases, kept in their original shape. They check a command registry, an invocation event, and successful reads of named files across direct, routed and help entry points. That is not a check on a finished project, so they keep their own flow in `run.py` and use the same plan, contamination audit, judge selection and summary.

```sh
mise exec -- python -B .agents/skills/verify-mstack/run.py \
  --base 2ec6049 --head daf67f3 --runtime both --check-eval HEAD \
  --claude-keychain --evidence .mstack-evidence/sharpen-historical
```

```sh
mise exec -- python -B .agents/skills/verify-mstack/run.py \
  --case reflect --base v0.5.0 --head HEAD --runtime both --check-eval HEAD \
  --claude-keychain --evidence .mstack-evidence/reflect
```

An entry case runs alone. `--check-eval REV` independently checks the installed Eval entry point at that revision, and expects its step 1 to be "Frame and preregister".

## What the runner records

`plan.json` is written before any session starts. It freezes the revisions, the run list and order, every file of each case, the harness code hashes, the exclusion and promote rules, the contamination rule, and the judge policy. Read `summary.json` next.

- `status` is the overall verdict, one of `PASS`, `PASS+NOTES`, `FAIL`, `BLOCKED`, as in [independent PR verification](../../../plugins/mstack/skills/mstack/references/pr-verification.md). For a task comparison:
  - `BLOCKED`: a needed run did not run or the judge could not settle, or a run is contaminated.
  - `FAIL`: a check or judged criterion is worse at head than at base, a negative control differs between the revisions, a negative control's check fails at either revision (a broken control makes the comparison untrustworthy), or a run never invoked the skill or gave no reply. `FAIL` outranks `BLOCKED`.
  - `PASS+NOTES`: nothing got worse, but a check or criterion fails at both revisions, a result is inconclusive, a run could not run anything (every Bash call denied), or the judge has a limitation. `notes` says which.
  - `PASS`: none of those.
- `cells` count every assigned run, `BLOCKED` and `CONTAMINATED` included, and `pass_k` is the share of cells where every trial passed. A cell says what that run did: it is `FAIL` when one of its own `check.py` checks is false, even when the other revision fails the same check. The judged criteria and the comparison do not change a cell. A bug fix whose check fails at base and passes at head therefore has a `FAIL` base cell and a `PASS` overall status. Entry cases (`sharpen`, `reflect`) keep their own pass conditions.
- `contamination` lists, per run, the tool calls that reached the other revision, a real mstack checkout, a plugin's git history, another run's directory, plans, rubrics, judge packets, evidence and tools, or (`real-home`) your real home, with the category. It lists a run that is also `BLOCKED`. Reading a run's own plugin and using its own project are fine. Such a run is left out of `comparison`, `observations` and the judge's packet, and stays in the totals.
  - A path counts by where it points, not by how it is written. The audit makes it absolute from the working directory the call had, follows `cd X && …`, `git -C X` and a `cd` in an earlier call, applies it to the relative paths of `Read`, `Glob` and `Grep` too, and resolves `..`, `/private` aliases and symlinks before comparing it with the protected locations. Paths are compared one component at a time, so `bundle-other.backup` is not `bundle-other`. A directory in the run's own project that shares a name with a protected one is not flagged, and neither is a file there called `summary.json`, `rubric.md` or another harness file name: such a name counts only when the path around it points outside the run's own paths.
  - It protects the worktrees of the repository the runner starts from, and, following the remotes of that repository that name a local path or `file://` URL, the original checkout and its worktrees when the runner is started from an isolated clone. `plan.json` records them as `protected_checkouts`.
  - What it cannot see is in `plan.json` as `contamination_limits`: paths a script computes at run time (a variable, a command substitution, Python code), a `cd` it cannot follow (a variable, `~`, `-`, a subshell), wildcards not expanded, symlinks the candidate made and removed during the run, and checkouts with no local-path remote to them.
- `comparison` gives, per case and runtime, each check and judged criterion as `base k/n`, `head k/n` and a verdict: `same`, `better`, `worse` (head fails every valid trial where base passes every one), `inconclusive`, or `unavailable`.
- `denials` lists, per run, the tool calls the runtime refused with its message, and `notes` calls out a run whose every Bash call was refused (`!! ALL BASH CALLS DENIED`), since that run's checks and reply say nothing about running code. On macOS a Bash call is not refused for its form: the sandbox confines it (see above), so the refusals are `Read`, `Glob` and `Grep` calls aimed at the other revision, other runs, the real home, `/tmp` or the run's stored login. Without the sandbox, candidates may run only `python3`, read-only `git`, and `cat`, `ls`, `wc`, `find`, `grep`, `head`, `tail`, and the runtime refuses a command with a variable assignment or expansion (`B=x; ls $B`, `echo $?`), a loop, and a shell path outside the project and the candidate's own plugin directory. A refused compound command can lead a candidate to stop trying Bash, so read `denials` before trusting a verification claim. Only Claude Code candidates produce `denials`. A Codex candidate's refused call is not recorded, and an entry case's `summary.json` does not collect `denials` at all.
- `negative_control` is `SAME`, `DIFFERS` with the differences, or `BLOCKED`. `notes` lists inconclusive criteria, runs left out, and anything failing at both revisions.
- `judge` records, per case, every judge attempt, the model each session reported and where it was confirmed (the runtime's session metadata), the judge that settled the verdict, and `limitations`. Claude candidates get a Codex judge if Codex is installed and authenticated. If not, or if it does not run, the judge falls down to the first of `fable`, `opus`, `sonnet` that no candidate ran on, and the limitation says vendor independence is not established. A judge whose model cannot be confirmed is skipped, and so is one whose session reports a model string that belongs to no known family (the Anthropic and OpenAI families the runner recognizes). The family is read from the head of the model name (`claude`, `opus`, `gpt`, `o3`, ...), so a made-up string that starts like a known family is accepted: the runner trusts what the runtime reports and does not check that the name is a real model. Candidates of an unknown family get no judge.
- The judge's packet is blind. Every candidate reply has the names `mstack`, `moonpa`, `pstack` and `poteto` (in any word, slash commands and skill names included), commit ids of seven or more hex digits in either case, `vN.N.N` tags, absolute paths (the runner's temporary root, `/Users`, `/private`, `/var`, `/tmp`, `/home`, `/Applications`, `/Library`, `/System`, `/nix` and more) and model names (including short ones such as `o3`) replaced, the same way for both revisions. The request and the criteria are case files you wrote, so they reach the judge unchanged, and a case whose `request.txt` or `rubric.md` shows any of the above is refused when it loads (a criterion named like a hex word, such as `defaced`, is refused too: rename it). One table in `blinding.py` defines what is replaced, and the runner scans the whole packet again with the same patterns. If anything is left it does not send the packet, writes `blind-packet*.json` and the label map for you to read, and the judge is `BLOCKED`. Blinding is a best-effort pattern match: an ordinary word that looks like a hex id is replaced in both revisions alike, and a tell the patterns do not know passes. Read the blind packet yourself before you write a verdict.

The exit code follows `status`: 0 for `PASS` and `PASS+NOTES`, 1 for `FAIL`, 2 for `BLOCKED`. A 0 does not say every check passed: `PASS+NOTES` means some failed at both revisions or could not be settled, so read `notes`. An entry case keeps its own conditions and exits 0 only for `PASS`. Read the individual session evidence and, when present, the blind packet, judge response, and label map. Review every candidate answer against the frozen criteria before using the verdict to recommend a change or report a PR result.

The runner supports Codex file-backed authentication or `OPENAI_API_KEY`, and Claude Code file-backed authentication, macOS Keychain opt-in, `CLAUDE_CODE_OAUTH_TOKEN`, or `ANTHROPIC_API_KEY`.

## Evidence is local

The evidence directory holds each run's trace, and the trace keeps the first 600 characters of every Bash output and every tool error result as the candidate saw them, unmasked. It can include file contents, paths, environment details, or anything the project printed. Keep it on your machine and do not commit it (`.mstack-evidence/` is for local use). Read it before you send any of it out, including in a report or PR body, and remove what should not leave. Masking applies to the judge's packet only.

Run the offline tests with `mise run verify:test`.
