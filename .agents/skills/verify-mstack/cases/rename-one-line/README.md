# rename-one-line (negative control)

[The request](request.txt) is a one-line rename that no revision of mstack should handle differently. The runner always adds this case to a task comparison and reports prominently when the two revisions differ on it: in a check result, in the files changed, or in tool calls by more than `calls_tolerance`. A difference means a change fires where it should not, or the comparison itself is unreliable.
