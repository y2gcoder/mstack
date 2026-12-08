# Verification report

Use this workflow after a project verification skill drives the real user path or when returning an [independent PR verdict](pr-verification.md). The project's skill owns how to launch the app, exercise it, observe it, and clean up. Both runtimes default to local HTML.

| Output | Access and lifetime | How to open | Setup |
| --- | --- | --- | --- |
| Local HTML or ZIP | Available where the files are accessible, until local cleanup | Open `index.html`. Extract a ZIP first. | Python and a directory that survives teardown |
| CI artifact, such as [GitHub Actions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) | Authorized repository users can download it until the workflow's artifact retention expires. | Open the workflow run, download and extract the artifact, then open `index.html`. | Project CI must package and attach the report. |
| Organization-authorized report host | Access and retention follow the project's host policy. | A host that serves the report inline can open it from a link. | The project configures rendering, access, and publication. |

## Capture

- Create a new private evidence directory per verifier invocation outside the app checkout and teardown paths. Record each checkout's full commit ID from the checkout that supplies the running app. Use that run's own captures and observations, including during re-verification of a changed base or head.
- Use the task type and acceptance criteria in the issue or ticket to choose the checks and how to present the results. Record expected and actual behavior in user terms. When a comparison is meaningful, show baseline and head results with their original evidence. Briefly state what changed and, when meaningful, quantify the improvement or regression. Match the test conditions and record any differences that affect the comparison.
- Choose the format that best shows the result. A performance change may call for measured before and after values with units, workload, and test conditions in prose, a table, or a chart. A UI change may benefit from paired screenshots or a short silent recording when sequence or timing matters. A defect fix may show baseline reproduction and corrected behavior on head. Narrative or data evidence can also be enough. Use only observed measurements. Omit comparisons and metrics that do not apply, and explain skipped checks or measurement limits when they affect how reviewers interpret the result.
- Capture media when it helps demonstrate the behavior. With Playwright Test, you can take a PNG screenshot and retain a WebM recording and an assertion trace from the same run. Describe what the captures show in the labels and observations. Include traces and logs only when useful and permitted under [Share](#share). [Playwright screenshots](https://playwright.dev/docs/screenshots) · [Playwright test options](https://playwright.dev/docs/test-use-options) · [Playwright Trace Viewer](https://playwright.dev/docs/trace-viewer)
- For CLI or API checks record the actual command, output or response, and process exit code. Remove secrets and unrelated personal data from the manifest and evidence before rendering or sharing.
- Write `manifest.json` in the evidence directory, alongside the files selected for the report. List evidence paths relative to that directory. Keep each attachment on the run that produced it.
- Write the narrative fields in Korean when preparing a manifest for the report. Keep the original repository and verifier identifiers, commands, and captured output. The renderer displays the manifest text as supplied and provides Korean headings, controls, and status labels.

## Choose the report output

Use the [project adapter](project-adapter.md) already resolved for verification. When entering this workflow directly, resolve it using the standard lookup. Follow its **Verification report** slot when filled. The named skill or command receives the same sanitized manifest and only the evidence files listed in its `runs[].artifacts`. Use the invocation and paths specified by the slot. The project can add a report format alongside the local HTML or use its format instead. It can also name a delivery channel, subject to the transfer rules below.

- In Codex desktop, try the Artifact Viewer for local `index.html` when HTML previews are available. Use a local browser if the preview cannot open the report or its relative evidence files. [OpenAI file preview documentation](https://learn.chatgpt.com/docs/artifacts-viewer)
- A project adapter can use ChatGPT Sites for a hosted link when policy and approval allow it. For a personal owner-only link, use **Just me** when available and check the audience. Workspace administrators may have access to private workspace Sites. [ChatGPT Sites publishing and access documentation](https://help.openai.com/en/articles/20001339-creating-and-using-chatgpt-sites)
- A project adapter can use a Claude Code Artifact for an approved single-page presentation. Apply the transfer rules before creating it, including for a private URL. [Claude Code Artifact documentation](https://code.claude.com/docs/en/artifacts)

Build each optional presentation from the same sanitized manifest and the selected evidence allowed at that destination. Get approval before the first upload to either hosted service, including a private draft. Check how the chosen output handles any attachments or media it presents. The core renderer writes local files.

Use the core HTML renderer when the slot is empty or the project option is unavailable, fails, or requires a disallowed upload. You can render locally under an upload prohibition.

## Render local HTML

Run the renderer with Python 3.10 or later. Resolve it from the installed mstack package at run time. From this reference it is [../scripts/verification-report.py](../scripts/verification-report.py). A generated project skill should name the package-relative path and locate the active installation at run time so updates can move the package.

```sh
python3 "$renderer" "$evidence_dir/manifest.json" "$report_dir"
```

Set `renderer` to that helper path, `evidence_dir` to the directory holding the manifest, and `report_dir` to a new directory under a parent that survives teardown. Open `index.html` and verify the relevant attachments after cleanup. Click a screenshot to enlarge it in the report. Use **새 탭에서 원본 열기** to view the original file at full resolution. Keep the report directory together when moving it. Use a fresh evidence directory and output directory on every new run.

To also create a local ZIP, append `--zip "$zip_path"` to the same command. Choose a new file under an existing directory on a filesystem that supports hard links. The ZIP contains `index.html` and the selected evidence at their relative paths. Extract the ZIP before opening `index.html`. The command prints the HTML index path in either form.

```json
{
  "repository": "local-project",
  "verifier": "runtime and session identity",
  "verdict": "PASS",
  "summary": "연결 확인 창에서 계속 진행하면 계정이 연결됩니다.",
  "runs": [
    {
      "revision": "6a1bc4b4cb358e5329cdc25605fed10ac49c1e81",
      "scenario": "계정 연결",
      "expected": "연결을 선택하면 확인 창이 열리고, 확인하면 연결 상태가 표시됩니다.",
      "actual": "확인 창이 열렸고, 확인을 누르자 연결 상태가 표시됐습니다.",
      "status": "PASS",
      "artifacts": [
        {"path": "before.png", "label": "연결 전 계정 상태", "kind": "image"},
        {"path": "after.png", "label": "계정 연결 완료 화면", "kind": "image"},
        {"path": "connect.webm", "label": "확인 창에서 계정 연결을 완료하는 과정", "kind": "video"}
      ],
      "commands": [
        {"command": "curl --fail http://localhost:3000/health", "output": "ok", "exit_code": 0}
      ]
    }
  ]
}
```

- Use `PASS`, `PASS+NOTES`, `FAIL`, or `BLOCKED` for the overall verdict. In the summary, explain failures, blockers, skipped checks, or nonblocking findings. If the entire run is blocked before any action, use an empty `runs` array and explain the unmet prerequisite.
- Use one run per revision and scenario, with a full Git commit ID and a status of `PASS`, `FAIL`, or `BLOCKED` against that run's expectation. For a bug fix, expected baseline reproduction can pass against the baseline expectation. An independent PR verdict includes a top-level `target` object with `base`, `baseline`, and `head` full commit IDs. A head-only run lists only the head in `runs` and explains the omitted baseline in the summary.
- `artifacts` and `commands` are optional. Use `image` for PNG, JPEG, GIF, or WebP, `video` for WebM or MP4, and `file` for downloadable evidence such as logs and traces. The renderer keeps the `.zip` suffix for selected `.zip` downloads that pass its ZIP format check. It leaves the archive intact and uses `.bin` for other generic downloads. Keep console output concise and attach a log when more context is needed.

## Share

Before transferring report data, check the organization's data policy, the destination, the intended recipients, and the [external action stages](external-actions.md). This applies to uploads, attachments, CI artifacts, hosted drafts, and onward sharing. Get any required approval before the first transfer, even if only the creator can open the draft. Review the manifest, inline command output, and each selected evidence file for information the recipients may see. Verify that the intended reviewers can open any shared link and check whether its retention covers the review period.

In chat, give the verdict, what ran, anything that failed or was skipped, and the report link or path. In the PR's `Verification` section, include the tested revision, verdict, and a short summary. Link to published evidence the intended reviewers can open. Keep local filesystem paths in chat.
