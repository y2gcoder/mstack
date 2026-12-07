# GitHub tracker adapter

Apply these mappings to the [tracker interface](tracker.md). Use `-R owner/repo` for an issue in another repository. Check flags against `gh <command> --help`, because they change between versions.

| Operation | GitHub mapping |
| --- | --- |
| Fetch | `gh issue view <N> --json number,title,body,state,labels,parent,subIssues,blockedBy,comments,url`. |
| Link | Put the issue number in the branch name. Write `Closes #N` (or `Closes owner/repo#N` across repositories) in the PR body. A closing keyword closes the issue only when the PR merges into the default branch, see [linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue). |
| Notify | `gh issue comment <N> --body-file <file>`. GitHub has only open and closed. Let the closing keyword close the issue. Run `gh issue close <N> --reason completed` (or `--reason "not planned"`) or `gh issue reopen <N>` only when the task asks. |
| Create | `gh issue create --title <title> --body-file <file>`, with `--parent <N>`, `--blocked-by <N>`, or `--blocking <N>` to relate it. Follow the repository's instructions for assignee and labels, such as `--assignee @me`. |
