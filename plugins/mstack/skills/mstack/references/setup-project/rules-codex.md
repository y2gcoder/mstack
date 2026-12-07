# Codex permission rules

`~/.codex/rules/*.rules` can hold the two rules below ([Codex rules](https://developers.openai.com/codex/rules)). A rule matches an exact argument prefix and, per the documentation, governs which commands may run outside the sandbox. Checked with `codex execpolicy check` 0.173.0 against a rules file holding exactly these two rules; no Codex session was run. Test the proposed rules with `codex execpolicy check`. Codex otherwise follows the runtime's approval policy.

```python
prefix_rule(pattern = ["gh", "pr", "merge"], decision = "forbidden")
prefix_rule(pattern = ["git", "push", ["--force", "-f"]], decision = "forbidden")
```

| Command | `codex execpolicy check` |
| --- | --- |
| `gh pr merge 12` | forbidden |
| `gh -R x pr merge 12` | no match |
| `git push --force` | forbidden |
| `git push -f` | forbidden |
| `git push origin main --force` | no match |
| `git -C d push --force` | no match |
| `git push --force-with-lease origin feature/x` | no match |
| `git push origin feature/x` | no match |
