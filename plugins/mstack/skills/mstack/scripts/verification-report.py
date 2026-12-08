#!/usr/bin/env python3
"""Render a staged verification manifest as a portable, static HTML report."""

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import tempfile
from dataclasses import dataclass
from html import escape
from pathlib import Path, PureWindowsPath
from zipfile import ZIP_DEFLATED, ZipFile, is_zipfile

RUN_STATUSES = {"PASS", "FAIL", "BLOCKED"}
VERDICTS = RUN_STATUSES | {"PASS+NOTES"}
STATUS_LABELS = {
    "PASS": "통과",
    "PASS+NOTES": "통과 (참고 사항 있음)",
    "FAIL": "실패",
    "BLOCKED": "진행 불가",
}
TARGET_FIELDS = {"base": "기준 브랜치", "baseline": "비교 기준", "head": "검증 대상"}
MEDIA_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
}

STYLES = """
:root {
  color-scheme: light;
  --paper: #f4f6f8;
  --panel: #fff;
  --ink: #172531;
  --muted: #465969;
  --line: #d4dde4;
  --link: #095180;
  --target-size: 1.5rem;
  background: var(--paper);
  color: var(--ink);
  font: 100%/1.55 system-ui, sans-serif;
}
body {
  max-inline-size: 68rem;
  margin: 0 auto;
  padding: clamp(.75rem, 2.5vw, 2rem);
  overflow-wrap: anywhere;
}
header, .run {
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: .5rem;
  padding: clamp(.75rem, 2vw, 1.5rem);
}
header { border-block-start: .25rem solid var(--link); }
header .summary { max-inline-size: 75ch; }
h1, h2, h3, h4, p, dl, ol, figure { margin: 0; }
h1 { font-size: clamp(1.5rem, 3vw, 2rem); line-height: 1.15; }
h2 { font-size: 1.4rem; }
h3 { font-size: 1.2rem; line-height: 1.3; }
h4 { font-size: 1rem; }
.repository, .summary { margin-block-start: .5rem; }
.repository { color: var(--muted); font-weight: 600; }
.summary, .observations dd { white-space: pre-wrap; }
.heading {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  flex-wrap: wrap;
  gap: .5rem 1rem;
}
.status {
  display: inline-block;
  border: 1px solid currentColor;
  border-radius: .25rem;
  padding: .125rem .5rem;
  font: 700 .875rem/1.45 ui-monospace, monospace;
}
.pass { color: #13583f; background: #e7f4ec; }
.fail { color: #911d2e; background: #fcebee; }
.blocked { color: #744706; background: #fff3dc; }
.meta, .observations {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 16rem), 1fr));
  gap: .375rem 1rem;
  margin-block-start: .75rem;
}
.meta { grid-template-columns: repeat(auto-fit, minmax(min(100%, 26rem), 1fr)); }
.meta div { display: grid; grid-template-columns: min(6rem, 40%) minmax(0, 1fr); gap: .5rem; }
.meta dd { margin: 0; }
dt { color: var(--muted); font-size: .875rem; font-weight: 700; }
dd { margin: .125rem 0 0; }
code { font-family: ui-monospace, monospace; }
.meta code, .revision { font-size: .875rem; }
nav, main { margin-block-start: 1rem; }
nav ol {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 27rem), 1fr));
  gap: .25rem 1.75rem;
  padding-inline-start: 1.5rem;
}
nav a, [download] { display: inline-flex; align-items: center; min-block-size: var(--target-size); }
a { color: var(--link); text-underline-offset: .16em; }
:focus-visible { outline: 2px solid var(--link); outline-offset: 3px; }
.run { margin-block: .75rem; }
.revision { color: var(--muted); }
.run > .revision { margin-block-start: .375rem; }
.run section { margin-block-start: 1.25rem; }
.evidence {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 21rem), 1fr));
  gap: .75rem;
  margin-block-start: .5rem;
}
figure { border: 1px solid var(--line); border-radius: .25rem; padding: .75rem; }
img, video { display: block; max-inline-size: 100%; block-size: auto; margin-block-start: .5rem; }
video { inline-size: 100%; background: var(--paper); }
.capture-link { display: block; cursor: zoom-in; }
.capture-link span { display: inline-flex; align-items: center; min-block-size: var(--target-size); }
.capture-dialog {
  box-sizing: border-box;
  inline-size: min(94vi, 96rem);
  max-block-size: 92dvb;
  padding: clamp(.75rem, 2vw, 1.5rem);
  overflow: auto;
  color: var(--ink);
  background: var(--panel);
  border: 1px solid var(--line);
  border-radius: .5rem;
}
.capture-dialog:modal { overscroll-behavior: contain; }
.capture-dialog::backdrop {
  background: rgb(23 37 49 / .8);
  overflow: hidden;
  overscroll-behavior: contain;
}
.capture-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: .5rem 1rem;
  margin-block-start: .5rem;
}
.capture-controls button { min-block-size: var(--target-size); font: inherit; }
.capture-dialog img { margin-inline: auto; }
details { margin-block-start: .5rem; border-block-start: 1px solid var(--line); }
details summary { cursor: pointer; padding-block: .5rem; }
details summary code { margin-inline: .375rem; }
.exit { color: var(--muted); font-size: .875rem; }
pre {
  padding: .75rem;
  background: var(--paper);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
}
@media (pointer: coarse) {
  :root { --target-size: 2.75rem; }
  details summary { padding-block: .875rem; }
}
"""


CAPTURE_DIALOG = """
<dialog class="capture-dialog" id="capture-dialog" aria-labelledby="capture-title" closedby="any">
  <h1 id="capture-title"></h1>
  <div class="capture-controls">
    <form method="dialog"><button autofocus>닫기</button></form>
    <a id="capture-original" target="_blank" rel="noopener">새 탭에서 원본 열기</a>
  </div>
  <img id="capture-image" alt="">
</dialog>
"""

CAPTURE_SCRIPT = """
const captureDialog = document.querySelector("#capture-dialog");
const captureTitle = document.querySelector("#capture-title");
const captureImage = document.querySelector("#capture-image");
const captureOriginal = document.querySelector("#capture-original");

if (typeof captureDialog.showModal === "function") {
  for (const link of document.querySelectorAll(".capture-link")) {
    link.addEventListener("click", (event) => {
      if (event.defaultPrevented || event.button !== 0 ||
          event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
        return;
      }

      const thumbnail = link.querySelector("img");
      captureTitle.textContent = thumbnail.alt;
      captureImage.alt = thumbnail.alt;
      captureImage.src = link.href;
      captureOriginal.href = link.href;
      captureDialog.showModal();
      captureDialog.scrollTop = 0;
      event.preventDefault();
    });
  }
}
"""

CAPTURE_SCRIPT_HASH = base64.b64encode(hashlib.sha256(CAPTURE_SCRIPT.encode("utf-8")).digest()).decode("ascii")


@dataclass(frozen=True)
class Artifact:
    source: Path
    destination: str
    label: str
    media_type: str | None


def object_value(value, location):
    if not isinstance(value, dict):
        raise ValueError(f"{location} must be an object")
    return value


def array_value(value, location):
    if not isinstance(value, list):
        raise ValueError(f"{location} must be an array")
    return value


def text_value(obj, key, location, allow_empty=False):
    value = obj.get(key)
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        requirement = "a string" if allow_empty else "a nonempty string"
        raise ValueError(f"{location}.{key} must be {requirement}")
    return value


def choice(obj, key, location, allowed):
    value = text_value(obj, key, location)
    if value not in allowed:
        raise ValueError(f"{location}.{key} must be one of {', '.join(sorted(allowed))}")
    return value


def revision(obj, key, location):
    value = text_value(obj, key, location)
    if not re.fullmatch(r"(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})", value):
        raise ValueError(f"{location}.{key} must be a full 40- or 64-character Git commit ID")
    return value.lower()


def media_header_matches(media_type, header):
    if media_type == "image/webp":
        return header.startswith(b"RIFF") and header[8:12] == b"WEBP"
    if media_type == "video/mp4":
        return header[4:8] == b"ftyp"
    prefixes = {
        "image/png": (b"\x89PNG\r\n\x1a\n",),
        "image/jpeg": (b"\xff\xd8\xff",),
        "image/gif": (b"GIF87a", b"GIF89a"),
        "video/webm": (b"\x1a\x45\xdf\xa3",),
    }
    return header.startswith(prefixes[media_type])


def read_artifact(raw, root, run_number, artifact_number):
    location = f"runs[{run_number - 1}].artifacts[{artifact_number - 1}]"
    obj = object_value(raw, location)
    name = text_value(obj, "path", location)
    label = text_value(obj, "label", location)
    kind = choice(obj, "kind", location, {"image", "video", "file"})
    path = Path(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or PureWindowsPath(name).drive:
        raise ValueError(f"{location}.path must be relative to the manifest directory without '..'")
    try:
        source = (root / path).resolve(strict=True)
    except (OSError, RuntimeError, ValueError) as error:
        raise ValueError(f"{location}.path could not be resolved") from error
    if not source.is_relative_to(root):
        raise ValueError(f"{location}.path resolves outside the manifest directory")
    if not source.is_file():
        raise ValueError(f"{location}.path must name a regular file")

    extension = path.suffix.lower()
    media_type = None
    if kind == "file":
        if extension != ".zip" or not is_zipfile(source):
            extension = ".bin"
    else:
        media_type = MEDIA_TYPES.get(extension)
        if not media_type or not media_type.startswith(f"{kind}/"):
            raise ValueError(f"{location}.path has an unsupported {kind} extension")
        with source.open("rb") as handle:
            if not media_header_matches(media_type, handle.read(12)):
                raise ValueError(f"{location}.path does not match its declared media format")
    destination = f"evidence/run-{run_number}-{artifact_number}{extension}"
    return Artifact(source, destination, label, media_type)


def validate_manifest(manifest, root):
    report = object_value(manifest, "manifest")
    for key in ("repository", "verifier", "summary"):
        text_value(report, key, "manifest")
    verdict = choice(report, "verdict", "manifest", VERDICTS)
    allowed_revisions = None
    if "target" in report:
        target = object_value(report["target"], "target")
        target = {key: revision(target, key, "target") for key in TARGET_FIELDS}
        report["target"] = target
        allowed_revisions = {target["baseline"], target["head"]}

    runs = array_value(report.get("runs"), "runs")
    if not runs and verdict != "BLOCKED":
        raise ValueError("runs may be empty only with a BLOCKED verdict")
    for number, raw in enumerate(runs, 1):
        location = f"runs[{number - 1}]"
        run = object_value(raw, location)
        run["revision"] = revision(run, "revision", location)
        if allowed_revisions is not None and run["revision"] not in allowed_revisions:
            raise ValueError(f"{location}.revision must match the target baseline or head")
        for key in ("scenario", "expected", "actual"):
            text_value(run, key, location)
        choice(run, "status", location, RUN_STATUSES)

        artifacts = array_value(run.get("artifacts", []), f"{location}.artifacts")
        run["artifacts"] = [
            read_artifact(artifact, root, number, index)
            for index, artifact in enumerate(artifacts, 1)
        ]
        commands = array_value(run.get("commands", []), f"{location}.commands")
        for index, raw_command in enumerate(commands):
            command_location = f"{location}.commands[{index}]"
            command = object_value(raw_command, command_location)
            text_value(command, "command", command_location)
            text_value(command, "output", command_location, allow_empty=True)
            if type(command.get("exit_code")) is not int:
                raise ValueError(f"{command_location}.exit_code must be an integer")
    return report


def status_markup(status):
    style = "pass" if status == "PASS+NOTES" else status.lower()
    return f'<span class="status {style}">{STATUS_LABELS[status]}</span>'


def artifact_markup(artifact, caption_id):
    label = escape(artifact.label)
    url = artifact.destination
    if artifact.media_type is None:
        return f'<figure><a href="{url}" download>{label} 다운로드</a></figure>'
    if artifact.media_type.startswith("image/"):
        media = (
            f'<a class="capture-link" href="{url}" target="_blank" rel="noopener">'
            f'<img src="{url}" alt="{label}"><span>확대</span></a>'
        )
    else:
        media = (
            f'<video controls preload="metadata" aria-labelledby="{caption_id}">'
            f'<source src="{url}" type="{artifact.media_type}">'
            '이 브라우저에서는 동영상을 재생할 수 없습니다.</video>'
            f'<a href="{url}" download>{label} 다운로드</a>'
        )
    return f'<figure><figcaption id="{caption_id}">{label}</figcaption>{media}</figure>'


def command_markup(command):
    exit_code = command["exit_code"]
    output = escape(command["output"]) or "출력 없음"
    return (
        f'<details><summary><code>{escape(command["command"])}</code>'
        f' <span class="exit">종료 코드 {exit_code}</span></summary>'
        f'<pre><code>{output}</code></pre></details>'
    )


def run_markup(run, number):
    artifacts = "\n".join(
        artifact_markup(artifact, f"run-{number}-caption-{index}")
        for index, artifact in enumerate(run["artifacts"], 1)
    )
    evidence = (
        f'<section><h4>증거 자료</h4><div class="evidence">{artifacts}</div></section>'
        if artifacts else ""
    )
    commands = "\n".join(map(command_markup, run.get("commands", [])))
    logs = f"<section><h4>실행 명령</h4>{commands}</section>" if commands else ""
    return f"""
<article id="run-{number}" class="run" aria-labelledby="scenario-{number}">
  <div class="heading">
    <h3 id="scenario-{number}">{escape(run["scenario"])}</h3>
    {status_markup(run["status"])}
  </div>
  <p class="revision">실행 커밋 <code>{escape(run["revision"])}</code></p>
  <dl class="observations">
    <div><dt>기대 결과</dt><dd>{escape(run["expected"])}</dd></div>
    <div><dt>실제 결과</dt><dd>{escape(run["actual"])}</dd></div>
  </dl>
  {evidence}
  {logs}
</article>"""


def render_html(report):
    repository = escape(report["repository"])
    runs = report["runs"]
    target = report.get("target", {})
    target_markup = "\n".join(
        f'<div><dt>{TARGET_FIELDS[key]}</dt><dd><code>{escape(value)}</code></dd></div>'
        for key, value in target.items()
    )
    overview = "\n".join(
        f'<li><a href="#run-{index}">{escape(run["scenario"])}</a> {status_markup(run["status"])}'
        f'<br><code class="revision">{escape(run["revision"])}</code></li>'
        for index, run in enumerate(runs, 1)
    )
    navigation = (
        f'<nav aria-labelledby="overview"><h2 id="overview">실행 요약</h2><ol>{overview}</ol></nav>'
        if overview else ""
    )
    content = "\n".join(run_markup(run, index) for index, run in enumerate(runs, 1))
    has_images = any(
        artifact.media_type and artifact.media_type.startswith("image/")
        for run in runs for artifact in run["artifacts"]
    )
    capture = f"{CAPTURE_DIALOG}<script>{CAPTURE_SCRIPT}</script>" if has_images else ""
    script_policy = f" script-src 'sha256-{CAPTURE_SCRIPT_HASH}';" if has_images else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy"
        content="default-src 'none'; img-src 'self' file:; media-src 'self' file:; style-src 'unsafe-inline';{script_policy} base-uri 'none'; form-action 'none'">
  <title>검증 보고서 · {repository}</title>
  <style>{STYLES}</style>
</head>
<body>
  <header>
    <div class="heading">
      <h1>검증 보고서</h1>
      {status_markup(report["verdict"])}
    </div>
    <p class="repository">{repository}</p>
    <p class="summary">{escape(report["summary"])}</p>
    <dl class="meta">
      <div><dt>검증자</dt><dd>{escape(report["verifier"])}</dd></div>
      {target_markup}
    </dl>
  </header>
  {navigation}
  <main aria-labelledby="runs">
    <h2 id="runs">실행 상세</h2>
    {content or "<p>완료한 실행이 없습니다.</p>"}
  </main>
  {capture}
</body>
</html>
"""


def write_zip(zip_path, output_dir, members):
    with tempfile.TemporaryDirectory(dir=zip_path.parent) as temporary:
        staged_zip = Path(temporary) / "report.zip"
        with ZipFile(staged_zip, "w", compression=ZIP_DEFLATED) as archive:
            for member in members:
                archive.write(output_dir / member, arcname=member)
        staged_zip.chmod(0o600)
        # Expose the completed archive atomically and fail if the destination exists.
        os.link(staged_zip, zip_path)


def build_report(manifest_path, output_dir, zip_path=None):
    manifest_path = manifest_path.absolute()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    report = validate_manifest(manifest, manifest_path.parent.resolve())
    page = render_html(report).encode("utf-8")
    artifacts = [artifact for run in report["runs"] for artifact in run["artifacts"]]

    if zip_path is not None:
        zip_path.parent.stat()
    output_dir.mkdir(mode=0o700)
    try:
        if artifacts:
            (output_dir / "evidence").mkdir()
        for artifact in artifacts:
            shutil.copyfile(artifact.source, output_dir / artifact.destination)
        index = output_dir / "index.html"
        index.write_bytes(page)
        if zip_path is not None:
            members = ["index.html", *(artifact.destination for artifact in artifacts)]
            write_zip(zip_path, output_dir, members)
    except BaseException:
        shutil.rmtree(output_dir, ignore_errors=True)
        raise
    return index


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, metavar="MANIFEST")
    parser.add_argument("output_dir", type=Path, metavar="OUTPUT_DIR")
    parser.add_argument("--zip", type=Path, metavar="PATH", help="also export the report to a new local ZIP")
    args = parser.parse_args()
    try:
        index = build_report(args.manifest, args.output_dir, args.zip)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(index)


if __name__ == "__main__":
    main()
