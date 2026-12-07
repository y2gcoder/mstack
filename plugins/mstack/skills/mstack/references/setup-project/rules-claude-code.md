# Claude Code permission rules

## Rules

Add these to `permissions.deny`. A `deny` rule holds in every mode, so it also holds in `bypassPermissions`. Each force option has a form with an argument after it and a form that ends at the option, because a rule with two `*` does not match a command that ends at the option. Keep both.

```json
{ "permissions": { "deny": [
  "Bash(gh pr merge *)", "Bash(gh * pr merge)", "Bash(gh * pr merge *)",
  "Bash(git push --force *)", "Bash(git push -f *)",
  "Bash(git push * --force *)", "Bash(git push * --force)",
  "Bash(git push * -f *)", "Bash(git push * -f)", "Bash(git push * +*)",
  "Bash(git * push --force *)", "Bash(git * push --force)",
  "Bash(git * push -f *)", "Bash(git * push -f)",
  "Bash(git * push * --force *)", "Bash(git * push * --force)",
  "Bash(git * push * -f *)", "Bash(git * push * -f)", "Bash(git * push * +*)"
] } }
```

`--force-with-lease` is not matched, so a rebased work branch still goes by its own stage. Use `ask` instead of `deny` only where the operator is at the keyboard: with nobody to answer, as in `claude -p`, an `ask` rule refuses the call (last table).

## Settings file

`~/.claude/settings.json` applies to the operator in every project and is the default. `.claude/settings.local.json` applies to this repository for the operator. `.claude/settings.json` is committed and applies to everyone, so write it only when the operator says the team wants the rule. A `deny` in any of them beats an `allow` in another. Merge into the file's existing `permissions.deny`, keep every other key, add no duplicate, and leave the file unstaged.

## Observed coverage

Tell the operator what the rules cover and where they stop. Observed 2026-12-05 on Claude Code 2.1.337 in isolated `claude -p` sessions: a fake `gh`, a local bare remote, one Bash call per command, the [rules above](#rules) as user settings. "denied" is Claude Code's `Permission to use Bash with command … has been denied`. "ran" means the command reached the shell, and git may then fail on its own.

| Command | `bypassPermissions` | default mode, Bash allowed |
| --- | --- | --- |
| `gh pr merge 12` | denied | denied |
| `gh -R x pr merge 12` | denied | denied |
| `gh -R x pr merge` | denied | denied |
| `gh --repo x pr merge 12` | denied | denied |
| `cd d && gh pr merge 12` | denied | denied |
| `FOO=bar gh pr merge 12` | denied | denied |
| `timeout 30 gh pr merge 12` | denied | denied |
| `echo hi && gh pr merge 12` | denied | denied |
| `sh -c 'gh pr merge 12'` | ran | ran |
| `git push --force` | denied | denied |
| `git push -f` | denied | denied |
| `git push --force origin main` | denied | denied |
| `git push -f origin main` | denied | denied |
| `git push origin main --force` | denied | denied |
| `git push origin +HEAD:main` | denied | denied |
| `git -C d push --force` | denied | denied |
| `git -C d push -f` | denied | denied |
| `git -C d push --force origin main` | denied | denied |
| `git -C d push origin +HEAD:main` | denied | denied |
| `git -c k=v push --force` | denied | denied |
| `git -c user.name=x push --force origin main` | denied | denied |
| `git -c k=v push origin +HEAD:main` | denied | denied |
| `git push origin feature/x` | ran | ran |
| `git push -u origin feature/x` | ran | ran |
| `git push --force-with-lease origin feature/x` | ran | ran |
| `git -C d push origin feature/x` | ran | ran |
| `gh pr view 12` | ran | ran |
| `gh pr create` | ran | ran |

A rule with two `*` and a rule that ends at the option, each alone in `bypassPermissions`:

| Command | only `Bash(git * push --force *)` | only `Bash(git * push --force)` |
| --- | --- | --- |
| `git push --force` | ran | ran |
| `git -C d push --force` | ran | denied |
| `git -C d push --force origin main` | denied | ran |
| `git -c k=v push --force` | ran | denied |
| `git -c user.name=x push --force origin main` | denied | ran |

The same block as `ask`, no one to answer:

| Command | `bypassPermissions` | default mode, Bash allowed |
| --- | --- | --- |
| `gh pr merge 12` | refused, "requires approval" | refused, "requires approval" |
| `git push --force` | refused, "requires approval" | refused, "requires approval" |
| `git -C d push --force` | refused, "requires approval" | refused, "requires approval" |
| `git push origin feature/x` | ran | ran |

Include these limits in the preview.

- `sh -c 'gh pr merge 12'` ran. A rule sees the command text, and Claude Code's [permissions page](https://code.claude.com/docs/en/permissions.md#bash-rule-limits) says a Bash rule is not a security boundary and that [sandboxing](https://code.claude.com/docs/en/sandboxing.md) is what enforces by something other than command text.
- Scripts, aliases, `gh api` calls, MCP tools and other ways to merge or force-push were not tested.
- The rules name force options and `+`, not a destination, so a push to a shared branch without them is outside the rules (not run).
