# Check a project adapter

Resolve as [`show`](../../../setup-project/SKILL.md#show) does and report each finding with its file and line:

- A `##` heading that is not exactly a slot name. mstack ignores it.
- A loosening outside Approval stages. mstack ignores it.
- A loosening in Approval stages beyond [Changing a stage](../external-actions.md#changing-a-stage): a write visible to others without named targets, or a hard-to-reverse action that is not named explicitly.
- A skill, script, file, or command a slot names that does not exist. Resolve typed Verification surface references [relative to the active adapter](../verification-skills.md#lookup). Test that each target exists. Do not run it.
- A missing pattern file for the Review bot slot.
- A Harness value other than `orca`, `rex`, or `native`, or a Task tracker value other than `github`, `jira`, or `none`.
- A `jira` Task tracker with no site or project key.
- A tracker CLI that is not installed: `gh` for `github`, or `acli` for `jira` with no Atlassian MCP server listed. Test that it exists. Do not run a write.
- User-path copies under both runtime config directories that differ, adapters or pattern files. Show the diff.

Change nothing.
