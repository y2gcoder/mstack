---
name: verify-mstack
description: "Replay a request through mstack in isolated Codex and Claude Code sessions at two revisions, audit the runs for contamination, judge blind with a different vendor, and compare against negative controls."
---

# Verify mstack

Use the [mstack Eval playbook](../../../plugins/mstack/skills/mstack/references/eval.md) and [independent PR verification](../../../plugins/mstack/skills/mstack/references/pr-verification.md) for the evidence and verdict conventions. The runner follows them: a frozen plan, the same batch for both revisions, deterministic checks before judgment, an adherence and contamination audit, totals over every assigned run, and a blind judge from another vendor.

Run from the repository root with the pinned Python and authenticated local CLIs. On macOS, add `--claude-keychain` if your existing Claude subscription credentials live in Keychain. Use a new evidence directory per run. Runs use a temporary `HOME` and `CODEX_HOME`, never the real ones. Do not delete the temporary credentials while a run is going. The runner removes the whole temporary directory when it finishes.

## Compare two revisions on any request

A task case replays a request through `moonpa-mode` at `--base` and `--head`. Every task comparison also runs the negative control cases.

```sh
mise exec -- python -B .agents/skills/verify-mstack/run.py \
  --case stale-lock --base v0.10.0 --head HEAD --runtime claude --claude-keychain \
  --evidence .mstack-evidence/stale-lock
```

`--case` repeats. `--trials K` runs each cell in K fresh sessions, with the revisions alternating inside each trial and the first one swapping every trial. Use 2 or more for a promote decision, because skill selection and replies vary between runs. `--claude-model` names the Claude Code candidate model, and the default is what a user of that runtime gets. `--no-negative-controls` leaves the controls out.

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

Each run gets a fresh git repository with `project/` and the setup output committed once, so `check.py` can use `git status`. The check runs after the session ends, outside the candidate's reach, and sees the final project and the final reply. Prefer `check.py` for what code can decide, and keep `rubric.md` to what it cannot. A negative control needs `check.py` and no rubric.

Add `"role": "negative"` for a negative control: a small request whose behavior should be identical at both revisions, such as [rename-one-line](cases/rename-one-line/README.md). The runner reports `!! NEGATIVE CONTROL DIFFERS` and fails the run when a check result, the set of changed files, or the tool-call count (beyond `calls_tolerance`) differs between revisions.

The cases:

- [stale-lock](cases/stale-lock/README.md): a bug fix with deterministic checks and a judged report.
- [rename-one-line](cases/rename-one-line/README.md): the negative control.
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

- `cells` count every assigned run, `BLOCKED` and `CONTAMINATED` included, and `pass_k` is the share of cells where every trial passed.
- `contamination` lists, per run, the tool calls that reached the other revision, a real mstack checkout, a plugin's git history, another run's directory, or plans, rubrics, judge packets, evidence and tools, with the category. Reading a run's own plugin and using its own project are fine. Such a run is left out of `comparison`, `observations` and the judge's packet, and stays in the totals. The audit reads tool inputs, so a script that builds a path at run time is invisible to it.
- `comparison` gives, per case and runtime, each check and judged criterion as `base k/n`, `head k/n` and a verdict: `same`, `better`, `worse` (head fails every valid trial where base passes every one), `inconclusive`, or `unavailable`.
- `denials` lists, per run, the tool calls the runtime refused with its message, and `notes` calls out a run whose every Bash call was refused (`!! ALL BASH CALLS DENIED`), since that run's checks and reply say nothing about running code. Candidates may run only `python3`, read-only `git`, and `cat`, `ls`, `wc`, `find`, `grep`, `head`, `tail`, in the project and in their own plugin directory. The runtime also refuses a command with a variable assignment or expansion (`B=x; ls $B`, `echo $?`), and any path outside those directories. A refused compound command can lead a candidate to stop trying Bash, so read `denials` before trusting a verification claim.
- `negative_control` is `SAME`, `DIFFERS` with the differences, or `BLOCKED`. `notes` lists inconclusive criteria, runs left out, and anything failing at both revisions.
- `judge` records, per case, every judge attempt, the model each session reported and where it was confirmed (the runtime's session metadata), the judge that settled the verdict, and `limitations`. Claude candidates get a Codex judge if Codex is installed and authenticated. If not, or if it does not run, the judge falls down to the first of `fable`, `opus`, `sonnet` that no candidate ran on, and the limitation says vendor independence is not established. A judge whose model cannot be confirmed is skipped.

An exit of 0 means all required checks passed, 1 means observed behavior failed a check, got worse, or a negative control differed, and 2 means a prerequisite or execution surface was unavailable or a run was contaminated. Read the individual session evidence and, when present, the blind packet, judge response, and label map. Review every candidate answer against the frozen criteria before using the verdict to recommend a change or report a PR result.

The runner supports Codex file-backed authentication or `OPENAI_API_KEY`, and Claude Code file-backed authentication, macOS Keychain opt-in, `CLAUDE_CODE_OAUTH_TOKEN`, or `ANTHROPIC_API_KEY`.

Run the offline tests with `mise run verify:test`.
