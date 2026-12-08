---
name: share-verification-report
description: "Share an existing verification report through a link the intended viewer can open on another device. Use for '검증 보고서 공유', '검증보고서 공유', or an explicit share-verification-report invocation."
allowed-tools: Read(/${CLAUDE_PLUGIN_ROOT}/skills/mstack/**)
---

# Share a verification report

1. Select the supplied report, or identify the current task's report from its verification result, receipt, or handoff. Match the task and tested commit. If multiple reports still match, ask which one to share. If the source is missing, say what is needed. Keep the recorded verdict, tested revisions, and evidence tied to each run. Share the existing result without rerunning verification.
2. Resolve the [project adapter](../mstack/references/project-adapter.md) for the project the report covers. Follow [Share an existing report](../mstack/references/verification-report.md#share-an-existing-report) for source preparation and [Deliver the report](../mstack/references/verification-report.md#deliver-the-report) for the destination, approvals, and access checks.
3. Return the verified hosted URL with the audience and any sign-in or retention requirement. If hosting is blocked, give the local report or ZIP and the specific blocker.
