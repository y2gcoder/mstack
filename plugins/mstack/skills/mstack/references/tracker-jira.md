# Jira tracker adapter

Apply these mappings to the [tracker interface](tracker.md). Use `acli` by default. Use the Atlassian MCP server when `acli` is missing or not authenticated. Test with `command -v acli` and `acli jira auth status`.

The Jira site, project key, issue type, and status names or transitions differ per site, so they come from the project adapter's [Task tracker slot](project-adapter.md#slots). Never guess a status. When the slot names none, report it and skip the transition.

Atlassian documents the commands at <https://developer.atlassian.com/cloud/acli/reference/commands/> and says ACLI may be deprecated in favour of the Teamwork Graph CLI. Run `acli --version` and `acli jira workitem --help` before relying on a flag. Examples use the placeholder key `EX-123`. A site looks like `example.atlassian.net`.

| Operation | `acli` mapping |
| --- | --- |
| Fetch | `acli jira workitem view EX-123 --json --fields '*all'`. The key is positional. |
| Link | Put the Jira key in the branch name and the PR title. Jira's GitHub integration links by key. There is no closing keyword, so move the status with Notify. |
| Notify | `acli jira workitem comment create --key EX-123 --body-file <file>`. The documentation also shows `workitem comment --key` without `create`, so check `--help`. Transition with `acli jira workitem transition --key EX-123 --status "<status from the slot>" --yes`. |
| Create | `acli jira workitem create --project <key> --type <type> --summary <text> --description-file <file> [--parent EX-123] --json`. Take the project key and type from the slot. |

## Atlassian MCP fallback

Name the operations by function: get an issue, add a comment, get transitions and transition, create an issue. Tool names vary by server version. In the Atlassian Rovo MCP server observed on 2026-12-07 they are `getJiraIssue`, `addOrEditJiraIssueComment`, `transitionJiraIssue`, and `createJiraIssue`. Each takes a `cloudId`, which `getAccessibleAtlassianResources` returns. Codex needs the Atlassian MCP server connected too.

## Authentication

Log in with an API token by `acli jira auth login --site <site> --email <email> --token`, which reads the token from stdin, or with `--web`. Never print a token.
