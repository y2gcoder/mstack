# Verification report

Use this workflow after a project verification skill drives the real user path or when returning an [independent PR verdict](pr-verification.md). The project's skill owns how to launch the app, exercise it, observe it, and clean up. Both runtimes use the same renderer.

## Capture

- Create a new private evidence directory per verifier invocation outside the app checkout and teardown paths. Record each checkout's full commit ID from the checkout that supplies the running app. Use that run's own captures and observations, including during re-verification of a changed base or head.
- Record expected and actual behavior in user terms. Capture before and after states when a change is visible, and a short recording when the order or timing matters. Describe what the screenshots and recording show in the labels and observations. Use silent recordings of the relevant interaction. Attach a trace or log when it helps explain a failure. For CLI or API checks record the actual command, output or response, and process exit code. Remove secrets and unrelated personal data from the manifest and evidence before rendering or sharing.
- Write `manifest.json` in the evidence directory, alongside the files selected for the report. List evidence paths relative to that directory. Keep each attachment on the run that produced it.
- Write the narrative fields in Korean when preparing a manifest for the report. Keep the original repository and verifier identifiers, commands, and captured output. The renderer displays the manifest text as supplied and provides Korean headings, controls, and status labels.

## Render

Run the renderer with Python 3.10 or later. Resolve it from the installed mstack package at run time. From this reference it is [../scripts/verification-report.py](../scripts/verification-report.py). A generated project skill should name the package-relative path and locate the active installation at run time so updates can move the package.

```sh
python3 "$renderer" "$evidence_dir/manifest.json" "$report_dir"
```

Set `renderer` to that helper path, `evidence_dir` to the directory holding the manifest, and `report_dir` to a new directory under a parent that survives teardown. Open `index.html` and verify the relevant attachments after cleanup. Click a screenshot to enlarge it in the report. Use **새 탭에서 원본 열기** to view the original file at full resolution. Keep the report directory together when moving it. Use a fresh evidence directory and output directory on every new run.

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

In chat, give the verdict, what ran, anything that failed or was skipped, and a link to the local `index.html`. In the PR's `Verification` section, include the tested revision, verdict, and a short summary. Link to evidence already published where the intended reviewers can open it. Keep local filesystem paths in chat. Apply the [external action stages](external-actions.md) and project approval rules before uploading or attaching anything.
