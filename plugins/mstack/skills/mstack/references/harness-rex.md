# Rex harness adapter

Load the installed Rex skill and follow its version-matched guide. Run the
bundled scripts from the mstack skill’s [scripts directory](../scripts) with
Bun or Node 24 (use Bash for `wt.sh`). Apply these mappings to the
[harness interface](harness.md).

| Operation | Rex mapping |
| --- | --- |
| Isolate | In the repository, run `wt.sh new NAME [--issue N] [--base origin/main]`. Use the returned absolute directory as the worker workspace and complete Worktree setup there before Start. |
| Start | Run `bun rex-spawn.ts --runtime claude\|codex --task SLUG --cwd DIR --brief FILE --coordinator FULL_BLOCK`. Pass the resolved `--model` and `--effort`. Save the returned `{block_id,label,window}` and the workspace path. |
| Await | Run `bun rex-await.ts --block BLOCK --label LABEL [--session SESSION] [--timeout SECONDS]`. Exit 0 returns `{block,state,kind,report}`, exit 2 means timeout, and exit 1 means error. The full block ID can also select the session. A missing kind or report is JSON `null`. |
| Read | Read `done.md` or `ask.md` at the reported path. For status and blocker details, use `rex block call -s SESSION -b BLOCK program_status` and `rex capture -s SESSION -b BLOCK --trim --unwrap`. Inspect `git -C DIR status` and the diff or commits separately. |
| Instruct | Use `rex send --submit -s SESSION -b BLOCK -- "MESSAGE"` for another prompt, and `rex send-key -s SESSION -b BLOCK KEY` for a separately authorized answer to a known screen. Check the receipt and pane before retrying. |
| Release/clean | Close the specific worker pane with `rex block close BLOCK`. From the repository, use `wt.sh ls` to inspect worktrees and `wt.sh rm NAME` to remove a clean worktree with no unpublished commits. `wt.sh gc --merged` previews clean squash-merged candidates. After operator confirmation, remove one candidate with `wt.sh gc --merged --confirm NAME`. |

Use the coordinator block confirmed by the resolver. In a shared Rex server, get the session and full block ID from the intended target or the receipt for a new session. `REX_BLOCK` and `rex whoami` can belong to another pane. Use explicit targets through Start, Await, Read, and Instruct.

After `wt.sh new` returns, read the resolved [project adapter](project-adapter.md#slots) for
its **Worktree setup** commands. Run them with the new workspace as the working
directory. Continue to Start only after they succeed. If setup fails, report the
error and workspace path as an isolation failure so the coordinator can recover.
With no slot, `wt.sh new` provides the default setup, including `mise trust` when
the worktree contains `mise.toml`.

Use a lowercase task slug made of letters, digits and hyphens. Start workers
serially so placement uses a current pane list. The first two worker panes
open beside the coordinator in its tab. Further workers go in a tab named
`workers`, which is reused. Rex returns a full block ID and window ID.
The launcher keeps the coordinator focused and reserves a unique
`w-<task>-<n>` label and report directory for each start.

Worktrees live at `~/dev/worktrees/<host>/<owner>/<repo>/<name>`. The branch
prefix defaults to the origin owner and can be set with
`git config mstack.branchPrefix PREFIX`. The worker
receives `MSTACK_REPORT_DIR` for
`~/.local/state/mstack/workers/<label>/done.md` or `ask.md`.
For local verification, set `MSTACK_WORKTREE_ROOT` in the worktree and
launcher commands and `MSTACK_REPORT_ROOT` consistently in the launcher and
awaiter. Make the brief visible from the worker workspace. Ask the worker to
write its report before ending the turn, and to replace or remove an old
`ask.md` when the question is resolved.

The launcher handles known startup screens and requires a second of stable
idle before activating moonpa-mode. It waits for the activation turn to finish
before submitting `Read <brief path>`. Folder trust is only accepted below
the resolved worktree root. Other permission requests surface as blockers.
The default startup deadline is 120 seconds and can be set with
`--timeout SECONDS`. On failure, inspect the reported pane and workspace
before trying another launch.

Rex's `done` status means the runtime ended a turn. Confirm that the
worker's report describes the current assignment and inspect the changes before
accepting them. After sending another instruction or answering a question,
confirm the previous status has cleared before awaiting a new result. A worker
that exits or a lost event stream requires a state check.

## Identify the caller

Use the installed Rex guide's pane-identification procedure. When the active session independently confirms which block owns the request, pass its full ID as `--caller rex`. The resolver checks the block and returns it as the launch target. A separately named explicit block can be checked with `--target rex FULL_BLOCK` for an override. In a shared server where the caller is unknown, leave the caller target unset. Do not infer it from `REX_BLOCK`, `rex whoami`, the focused pane, or a matching working directory.
