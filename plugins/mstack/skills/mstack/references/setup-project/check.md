# Check a project adapter

Resolve as [`show`](../../../setup-project/SKILL.md#show) does. If the resolver rejects a file, report its diagnostic and end the check. Otherwise inspect the files in effect for this runtime and report each finding with its file and line.

- A `##` heading that is not exactly a slot name. mstack ignores it.
- A loosening outside a supported Approval stages slot. mstack ignores it.
- A loosening in Approval stages beyond [Changing a stage](../external-actions.md#changing-a-stage): a write visible to others without named targets, or a hard-to-reverse action that is not named explicitly.
- A skill, script, file, or command an effective slot names that does not exist. Use the file supplying that slot for slot-relative references, including [typed Verification surface references](../verification-skills.md#lookup) and the Review bot pattern file. Check that each target exists without running it.
- A runtime-specific skill, tool, command, or path in a shared slot. Identify the runtime assumption and whether it is supported here. Recommend a whole-slot override where the procedure is specific to this runtime. Report which runtime you checked and any assumptions you could not verify elsewhere.
- A Harness value other than `orca`, `rex`, or `native`, or a Task tracker value other than `github`, `jira`, or `none`.
- A `jira` Task tracker with no site or project key.
- A tracker CLI that is not installed: `gh` for `github`, or `acli` for `jira` with no Atlassian MCP server listed. Test that it exists. Do not run a write.

Change nothing.
