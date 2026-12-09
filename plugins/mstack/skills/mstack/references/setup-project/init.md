# Draft a project adapter

1. **State.** Run [`show`](../../../setup-project/SKILL.md#show). Use the effective slots and their supplying files as the starting draft. Keep existing slots unless evidence or the operator changes them. A peer-only adapter warning supplies a path for inspection in that runtime.
2. **Evidence.** Read without changing anything: the repository's instruction files (`AGENTS.md`, `CLAUDE.md`, and the files they point to), its own skills (`.agents/skills/`, `.claude/skills/`, or where its instructions point), CI workflows, the PR template, `CODEOWNERS`, and verification or run scripts. When the forge CLI is installed and authenticated, read about twenty recent merged PRs (who merged, which automation accounts reviewed or commented, whether review threads got replies) and the default branch's protection. Treat source material the operator supplies, such as notes, another plugin's diff, or a prior fork, as evidence too.
3. **Draft.** Propose each slot beside its evidence: file and line, command and output, or PR number. A slot points at the project's skill, script, or document by path or name, and the procedure stays where it is. Use only names you observed for skills, scripts, bot logins, and checks. A slot without evidence stays empty. Say so and name what would fill it. The [Example](#example) at the end shows the file's shape.
   - **Harness.** Orca's `orchestration` skill listed in the session and `command -v orca` succeeding point to `orca`. `REX_BLOCK` set and `command -v rex` succeeding point to `rex`. Otherwise propose `native`. The harness belongs to where the operator works, so ask when unsure.
   - **Worktree setup.** A `mise.toml` points to `mise trust`. A setup task in `mise.toml` or a lockfile points to the install command that the repository's own instructions or scripts use. Do not invent a command.
   - **Shipping and merge.** Draft pre-merge conditions, merge method, and post-merge checks from the evidence. Do not restate who merges or which actions proceed without asking. Point to the repository's instructions for that.
   - **Task tracker.** An `origin` on github.com with `gh repo view --json hasIssuesEnabled` true points to `github`. Jira keys in recent branch names, PR titles, or instruction files point to `jira`. Leave the site, project key, and statuses for the operator to fill, and recommend the shared user path for them, because company values stay out of repository files. With no evidence, propose `none`.

   These are proposals. Write them only after the operator approves the preview in step 7.
4. **Approval stages.** First decide where grants belong. When the evidence shows the operator can change the repository's instructions, for example the origin owner is the operator's own account or they merge to its default branch, propose each grant as a change to the repository's instruction file. Show it as a diff for the operator to commit or open as a PR under that repository's rules. A change to the delegation is the operator's to merge, and the grant takes effect once it lands. Use the Approval stages slot when the operator cannot change those instructions, or to keep an action stricter than they allow. For the slot, first offer a starting point: keep the core defaults, push your own work branches and open PRs without asking, or decide item by item. Then list each proposed loosening as its own numbered item, one action per item and proposals only, with its evidence, such as an instruction file that already allows it, or recent PRs where the operator's work branches were pushed and PRs opened in the same pattern. A write visible to others names its targets. Propose a hard-to-reverse action only when evidence shows the project already delegates it to the agent, name that operation, and give `no` as its default. Write only the grants the operator explicitly approves. An unanswered grant keeps its default. Include tightenings in the file preview.
5. **Questions.** Ask in one batch what the evidence cannot settle, such as who merges when the instructions do not say, which review automation counts, or where checkpoints go. Skip anything a file or PR already answers.
6. **Destination.** Keep the current source when editing an active adapter. For a new adapter with a valid project identity, propose `$HOME/.agents/mstack/projects/<host>/<owner>/<repo>/project.md` when the project is shared and the procedures are the operator's own or an employer's. The repository file is `.agents/mstack/project.md`. Without a usable `origin`, use the repository file. If the current legacy user adapter is active, offer [migration](#migrate-a-legacy-user-adapter). Fold the destination confirmation into the preview.
   - With the shared user path, put common operational slots in `project.md`. Put any whole slot specific to the current runtime in its `overrides.md`. An override replaces that entire slot from the shared file. Refer to the [project adapter lookup](../project-adapter.md#lookup) for the current runtime projection directory.
   - Put Approval stages for the shared setup in the current runtime's `approval.md`. Start the file with `## Approval stages` and include only that slot. Keep Approval stages out of the shared file and overrides. Apply step 4 to any proposed grant. With a repository or legacy adapter, keep the Approval stages slot in that adapter.
7. **Preview.** Show the complete content, destination paths, and diffs against existing files. Include any new pattern file named by the Review bot slot beside the file that supplies that slot. Use a heading and the [learned pattern format](../bugbot-triage.md#learned-pattern-format), with no patterns for a newly created file. For shared writes, show that either runtime may use the resulting common file, including a peer with no active adapter today. A peer's existing legacy adapter retains precedence and its current limits. Write only after the operator approves the preview. Preview again after any change. When creating a shared `project.md`, write and verify its sidecars and current-runtime supplements before renaming the complete shared file into place.
8. **After writing.** Leave the files unstaged and uncommitted. In Claude Code, if reads need approval, show the matching `permissions.allow` rule for each user directory used, such as `Read(~/.agents/mstack/**)` for the shared path or `Read(~/.claude/mstack/**)` for the default runtime path. For a runtime config directory outside the home directory, use an absolute path after `//`, such as `Read(//srv/claude-config/mstack/**)`. Then run [`check`](check.md) and offer [`rules`](../../../setup-project/SKILL.md#rules) when the repository is shared.

## Migrate a legacy user adapter

1. Run [`show`](../../../setup-project/SKILL.md#show). Use the current runtime's active legacy user adapter as the source. If a repository adapter takes precedence or the only legacy adapter belongs to the peer runtime, report which path applies and end the migration. If the origin does not give a valid shared identity, report the lookup problem. The old path omits the host and may collide across forges. Show the credential-redacted origin, legacy path, and chosen host/owner/repository in the preview so the operator can confirm the association.
2. Read the legacy slots and their referenced files. Draft common operational slots for the shared file. Put whole runtime-specific slots in the current runtime's overrides, including slots that rely on runtime-only skills, tools, commands, or paths. Preview how relative links and sidecars such as the Review bot pattern file resolve from each new supplying file. Preserve each intended target by adjusting references or proposing copies at the new destinations. Include those changes and sidecars in the preview, and flag references whose behavior on another runtime you cannot verify. Find statements in operational slots that say who performs an external action or which actions proceed without asking, such as `The operator merges` in Shipping and merge. They do not place actions in stages. Propose replacing each with a pointer to the repository's instructions and list it in the preview. Where one differs from a delegation in those instructions, show both file locations. Where the operator wants an action kept stricter than the instructions allow, propose that as an Approval stages tightening. Preserve the other tighter rules in operational slots, including slots that move to overrides or are replaced by one. Carry any current-runtime restriction lost in the move into its override, or list its removal in the preview for explicit confirmation.
3. If the shared file already exists, use it as the shared base and preserve the current runtime's differing operational slots in proposed overrides. Show any shared slots that would become effective in this runtime for the first time. Leave existing destination files in place. Reuse a projection or sidecar only when its content matches the approved proposal. Choose a free path for conflicting sidecars or archives where possible. Report unresolved collisions before any write.
4. When the operator can change the repository's instructions, propose moving each legacy Approval stages grant into them as in step 4 above, and say in the preview that the grant leaves the migrated setup and returns once that change lands. Carrying a grant into the approval file stays available when the operator chooses it. Carry existing Approval stages tightenings into the current runtime's approval file. If a tightening would be removed, list it in the preview for explicit confirmation. Propose each approval grant that would take effect in this runtime, including any in an existing approval file that would become active after migration. Apply the grant limits and explicit item approvals from step 4 above. Show any legacy grant that would return to its default. If an existing approval file contains a grant that the operator leaves unanswered or declines, report a collision and leave the legacy adapter in effect. Use only shared and current-runtime files for the migration. Changes to runtime-native permission settings use the separate [`rules`](../../../setup-project/SKILL.md#rules) workflow.
5. Preview the files and sidecars, diffs, resulting slot sources, and a free archival path beside the legacy adapter, such as `project.pre-migration.md`. Include the shared-write effects from step 7 above and ask for explicit confirmation of the archival in this same preview. The legacy file wins until it leaves the lookup path. Once both the preview and archival are approved, recheck the source and destinations against the preview. Write and verify the approved sidecars, runtime supplements, and references before renaming a newly created shared `project.md` into place. Verify the shared file, then rename the legacy adapter as the final change. Keep its referenced files available to the archived copy. If a write or verification fails, keep the legacy adapter in place and report what was written. After archival, run [`check`](check.md) and report the effective adapter.

## Example

Shared `project.md`

```markdown
# Adapter for example-org/example-service

## Verification surface

From the invoking checkout root, open `.agents/skills/verify-service/SKILL.md`. It starts the local stack and drives the affected endpoint.

## Harness

`orca`

## Worktree setup

- `mise trust`

## Task tracker

`github`

## Review bot

Author login: `example-review-bot`. Dismissable patterns: `review-bot-patterns.md` beside this file.

## Shipping and merge

Who may merge follows `AGENTS.md`. Before reporting readiness or merging, confirm the `example-ci / required` check passed on the head and pass that head to the merge.
```

Optional `overrides.md` for a runtime where the operator uses the native harness

```markdown
# Runtime overrides for example-org/example-service

## Harness

`native`
```

Current runtime's `approval.md` for a repository whose instructions the operator cannot change, after the operator approves both items

```markdown
## Approval stages

- Pushing my own work branch: Proceed.
- Commenting on the ticket linked to the task: Proceed.
```
