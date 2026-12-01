# mstack model profiles

Resolve the profile path for the current runtime at use time:

| Runtime | User profile |
| --- | --- |
| Codex | `${CODEX_HOME:-$HOME/.codex}/mstack/models.conf` |
| Claude Code | `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/mstack/models.conf` |

Use the runtime's environment to resolve the path before opening the file. In Codex, a shell can resolve it with `printf '%s\n' "${CODEX_HOME:-$HOME/.codex}/mstack/models.conf"`. In Claude Code, run `printenv CLAUDE_CONFIG_DIR` by itself because its Bash tool can require approval for shell variable expansion. If the variable is unset or empty, run `printenv HOME` by itself and use the `.claude` directory within that home. Append `mstack/models.conf` to the resolved Claude Code config directory and open it with the file tools.

If you cannot establish the path, report that the profile is unavailable. Before editing, ask for the runtime's config directory if it is still unknown.

A missing file is an empty profile. The file is plain text, with one whitespace-separated `role model effort` row per configured role. Blank lines are allowed. Read only these three fields as data. Ignore unrecognized roles and report malformed or duplicate rows for the role you are using. Use session settings for that role until the user fixes it with `setup-mstack`.

Before the first native delegation in a `moonpa-mode` run, read the profile. Choose the role by the delegate's assignment:

| Role | Assignment |
| --- | --- |
| `investigation` | Trace existing behavior, gather evidence, or diagnose a problem. |
| `implementation` | Write or change code, tests, or other project artifacts. |
| `review` | Independently assess a proposal, patch, or finding. |

Apply the matching pair at the native spawn using the runtime adapter. These settings take precedence over the bundled playbooks' Cursor model names, budgets, and effort adjustments. For a missing role, use the runtime's session inheritance path. When a runtime restriction blocks a configured pair, report the restriction and use the session inheritance path if available. Keep the selected playbook's assignment, agent instructions, and verification. Continue local work under the playbook when native delegation is unavailable.
