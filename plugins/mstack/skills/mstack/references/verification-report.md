# Verification report

Use this workflow after a project verification skill drives the real user path or when returning an [independent PR verdict](pr-verification.md). The project's skill owns how to launch the app, exercise it, observe it, and clean up. Both runtimes default to local HTML.

| Output | Access and lifetime | How to open | Setup |
| --- | --- | --- | --- |
| Local HTML or ZIP | Available where the files are accessible, until local cleanup | Open `index.html`. Extract a ZIP first. | Python and a directory that survives teardown |
| CI artifact, such as [GitHub Actions](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/download-workflow-artifacts) | Authorized repository users can download it until the workflow's artifact retention expires. | Open the workflow run, download and extract the artifact, then open `index.html`. | Project CI must package and attach the report. |
| Organization-authorized report host | Access and retention follow the project's host policy. | A host that serves the report inline can open it from a link. | The project configures rendering, access, and publication. |

## Capture

- Create a new private evidence directory per verifier invocation outside the app checkout and teardown paths. Record each checkout's full commit ID from the checkout that supplies the running app. Use that run's own captures and observations, including during re-verification of a changed base or head.
- Record expected and actual behavior in user terms. Capture before and after states when a change is visible, and a short recording when the order or timing matters. Describe what the screenshots and recording show in the labels and observations. Use silent recordings of the relevant interaction. Attach a trace or log when it helps explain a failure. For CLI or API checks record the actual command, output or response, and process exit code. Remove secrets and unrelated personal data from the manifest and evidence before rendering or sharing.
- Write `manifest.json` in the evidence directory, alongside the files selected for the report. List evidence paths relative to that directory. Keep each attachment on the run that produced it.
- Write the narrative fields in Korean when preparing a manifest for the report. Keep the original repository and verifier identifiers, commands, and captured output. The renderer displays the manifest text as supplied and provides Korean headings, controls, and status labels.

## Choose the report output

Use the [project adapter](project-adapter.md) already resolved for verification. When entering this workflow directly, resolve it using the standard lookup. Follow its **Verification report** slot when filled. The named skill or command receives the same sanitized manifest and only the evidence files listed in its `runs[].artifacts`. Use the invocation and paths specified by the slot. The project can add a report format alongside the local HTML or use its format instead. It can also name a delivery channel, subject to the transfer rules below.

A project might use a [Claude Code Artifact](https://support.claude.com/en/articles/17153992-what-are-artifacts-and-how-do-i-use-them) to present a local verification run, or have CI attach a ZIP as a workflow artifact. A hosted report can use the same manifest and embed selected captures. Apply the transfer rules before creating a hosted Artifact, including one at a private URL.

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
- `artifacts` and `commands` are optional. Use `image` for PNG, JPEG, GIF, or WebP, `video` for WebM or MP4, and `file` for downloadable evidence such as logs and traces. Keep console output concise and attach a log when more context is needed.

## Share

Before transferring report data, check the organization's data policy, the destination, the intended recipients, and the [external action stages](external-actions.md). This applies to uploads, attachments, CI artifacts, hosted drafts, and onward sharing. Get any required approval before the first transfer, even if only the creator can open the draft. Review the manifest, inline command output, and each selected evidence file for information the recipients may see. Verify that the intended reviewers can open any shared link and check whether its retention covers the review period.

In chat, give the verdict, what ran, anything that failed or was skipped, and the report link or path. In the PR's `Verification` section, include the tested revision, verdict, and a short summary. Link to published evidence the intended reviewers can open. Keep local filesystem paths in chat.
