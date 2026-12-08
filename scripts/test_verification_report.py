"""Exercise the verification report through its installed CLI entry point."""

import base64
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

RENDERER = (
    Path(__file__).resolve().parents[1]
    / "plugins/mstack/skills/mstack/scripts/verification-report.py"
)
PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jY5kAAAAASUVORK5CYII="
)


class VerificationReport(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.staging = self.root / "staging"
        self.staging.mkdir()
        self.destination = self.root / "report"
        self.manifest = {
            "repository": "example/repo",
            "verifier": "Independent verifier",
            "verdict": "PASS+NOTES",
            "summary": "Baseline reproduces the issue. The fixed path opens. One nonblocking note.",
            "target": {"base": "a" * 40, "baseline": "b" * 40, "head": "c" * 40},
            "runs": [
                {
                    "revision": "b" * 40,
                    "scenario": "Baseline reproduction",
                    "expected": "The action fails",
                    "actual": "The action failed",
                    "status": "PASS",
                },
                {
                    "revision": "c" * 40,
                    "scenario": "Head user path",
                    "expected": "The action succeeds",
                    "actual": "The action succeeded",
                    "status": "PASS",
                },
            ],
        }

    def render(self, *args):
        manifest_path = self.staging / "manifest.json"
        manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        return subprocess.run(
            [sys.executable, str(RENDERER), str(manifest_path), str(self.destination), *args],
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    def html(self):
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(self.destination / "index.html"))
        return (self.destination / "index.html").read_text(encoding="utf-8")

    def assert_rejected(self, diagnostic):
        result = self.render()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(diagnostic, result.stderr)
        self.assertFalse(self.destination.exists())

    def test_renders_target_runs_and_only_the_listed_evidence(self):
        capture = self.staging / "capture & 결과.PNG"
        capture.write_bytes(PNG)
        raw_log = b"<script>alert('raw evidence')</script>"
        (self.staging / "trace.html").write_bytes(raw_log)
        (self.staging / "unrelated.txt").write_text("unlisted", encoding="utf-8")
        self.manifest["runs"][0]["artifacts"] = [
            {"path": capture.name, "label": "Before • 오류", "kind": "image"}
        ]
        self.manifest["runs"][1]["artifacts"] = [
            {"path": "trace.html", "label": "Raw trace", "kind": "file"}
        ]
        self.manifest["runs"][0]["commands"] = [
            {"command": "app run", "output": "App failed\nCheck environment", "exit_code": 1},
            {"command": "app status", "output": "", "exit_code": 0},
        ]

        page = self.html()
        self.assertIn('<html lang="ko">', page)
        self.assertIn("<title>검증 보고서 · example/repo</title>", page)
        self.assertIn('<span class="status pass">통과 (참고 사항 있음)</span>', page)
        self.assertIn("<dt>검증자</dt><dd>Independent verifier</dd>", page)
        self.assertIn("<dt>기준 브랜치</dt>", page)
        self.assertIn("<dt>비교 기준</dt>", page)
        self.assertIn("<dt>검증 대상</dt>", page)
        self.assertIn("<dt>기대 결과</dt><dd>The action fails</dd>", page)
        self.assertIn("<dt>실제 결과</dt><dd>The action failed</dd>", page)
        self.assertIn("a" * 40, page)
        self.assertEqual(page.count("b" * 40), 3)
        self.assertEqual(page.count("c" * 40), 3)
        self.assertLess(page.index('href="#run-1"'), page.index('href="#run-2"'))
        self.assertIn('href="evidence/run-1-1.png" target="_blank" rel="noopener"', page)
        self.assertIn('src="evidence/run-1-1.png" alt="Before • 오류"><span>확대</span>', page)
        self.assertIn('<dialog class="capture-dialog" id="capture-dialog"', page)
        self.assertIn("<button autofocus>닫기</button>", page)
        self.assertIn(">새 탭에서 원본 열기</a>", page)
        self.assertIn('href="evidence/run-2-1.bin" download>Raw trace 다운로드', page)
        self.assertIn("<details><summary><code>app run</code>", page)
        self.assertIn("종료 코드 1", page)
        self.assertIn("App failed\nCheck environment", page)
        self.assertIn("<pre><code>출력 없음</code></pre>", page)
        scripts = re.findall(r"<script\b[^>]*>(.*?)</script>", page, flags=re.DOTALL | re.IGNORECASE)
        self.assertEqual(len(scripts), 1)
        self.assertIn("captureDialog.showModal();", scripts[0])
        digest = base64.b64encode(hashlib.sha256(scripts[0].encode("utf-8")).digest()).decode("ascii")
        self.assertEqual(re.findall(r"\bscript-src ([^;]+)", page), [f"'sha256-{digest}'"])
        self.assertNotIn(str(self.staging), page)
        self.assertNotIn("trace.html", page)
        self.assertNotIn("unrelated.txt", page)
        files = {
            path.relative_to(self.destination).as_posix()
            for path in self.destination.rglob("*")
            if path.is_file()
        }
        self.assertEqual(files, {"index.html", "evidence/run-1-1.png", "evidence/run-2-1.bin"})
        self.assertEqual((self.destination / "evidence/run-1-1.png").read_bytes(), PNG)
        self.assertEqual((self.destination / "evidence/run-2-1.bin").read_bytes(), raw_log)
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(self.destination.stat().st_mode) & 0o077, 0)

    def test_escapes_text_and_attribute_content(self):
        value = '"><script>alert(1)</script>&'
        self.manifest.update(repository=value, verifier=value, summary=value)
        run = self.manifest["runs"][0]
        run.update(scenario=value, expected=value, actual=value)
        (self.staging / "screenshot.png").write_bytes(PNG)
        run["artifacts"] = [{"path": "screenshot.png", "label": value, "kind": "image"}]
        run["commands"] = [{"command": value, "output": value, "exit_code": -1}]

        page = self.html()
        escaped = "&quot;&gt;&lt;script&gt;alert(1)&lt;/script&gt;&amp;"
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertGreaterEqual(page.count(escaped), 10)
        self.assertIn(f'alt="{escaped}"', page)

    def test_mp4_and_webm_use_native_video_controls(self):
        fixtures = {"replay.mp4": b"\0\0\0\x18ftypisom", "replay.webm": b"\x1aE\xdf\xa3"}
        for name, content in fixtures.items():
            (self.staging / name).write_bytes(content)
        self.manifest["runs"][1]["artifacts"] = [
            {"path": name, "label": "Head recording", "kind": "video"}
            for name in fixtures
        ]

        page = self.html()
        self.assertEqual(page.count("<video controls"), 2)
        self.assertIn('src="evidence/run-2-1.mp4" type="video/mp4"', page)
        self.assertIn('src="evidence/run-2-2.webm" type="video/webm"', page)
        self.assertIn('href="evidence/run-2-1.mp4" download>Head recording 다운로드', page)
        self.assertIn("이 브라우저에서는 동영상을 재생할 수 없습니다.", page)
        self.assertNotIn("<dialog", page)
        self.assertNotIn("<script", page)
        self.assertNotIn("script-src", page)

    def test_blocked_report_keeps_target_without_runs(self):
        self.manifest.update(verdict="BLOCKED", summary="Chromium was unavailable", runs=[])
        page = self.html()
        self.assertIn("Chromium was unavailable", page)
        self.assertIn('<span class="status blocked">진행 불가</span>', page)
        self.assertIn("완료한 실행이 없습니다.", page)
        self.assertIn("c" * 40, page)
        self.assertFalse((self.destination / "evidence").exists())
        self.assertEqual(set(self.root.iterdir()), {self.staging, self.destination})

    def test_exports_only_the_rendered_index_and_selected_evidence(self):
        (self.staging / "capture.png").write_bytes(PNG)
        (self.staging / "trace.txt").write_bytes(b"selected trace")
        (self.staging / "unrelated.txt").write_bytes(b"unlisted")
        self.manifest["runs"][0]["artifacts"] = [
            {"path": "capture.png", "label": "Screenshot", "kind": "image"},
            {"path": "trace.txt", "label": "Trace", "kind": "file"},
        ]
        archive_path = self.root / "report.zip"

        result = self.render("--zip", str(archive_path))

        index = self.destination / "index.html"
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(index))
        with ZipFile(archive_path) as archive:
            self.assertCountEqual(
                archive.namelist(), ["index.html", "evidence/run-1-1.png", "evidence/run-1-2.bin"]
            )
            self.assertEqual(archive.read("index.html"), index.read_bytes())
            self.assertIn(b'src="evidence/run-1-1.png"', archive.read("index.html"))
            self.assertIn(b'href="evidence/run-1-2.bin"', archive.read("index.html"))
            self.assertEqual(archive.read("evidence/run-1-1.png"), PNG)
            self.assertEqual(archive.read("evidence/run-1-2.bin"), b"selected trace")
        if os.name == "posix":
            self.assertEqual(stat.S_IMODE(archive_path.stat().st_mode) & 0o077, 0)

    def test_downloads_only_verified_zip_evidence_with_a_zip_suffix(self):
        trace = self.staging / "trace.ZIP"
        with ZipFile(trace, "w") as archive:
            archive.writestr("trace-entry", "synthetic trace")
        zip_bytes = trace.read_bytes()
        (self.staging / "other.dat").write_bytes(zip_bytes)
        (self.staging / "fake.zip").write_bytes(b"plain data")
        self.manifest["runs"][0]["artifacts"] = [
            {"path": trace.name, "label": "Trace archive", "kind": "file"},
            {"path": "other.dat", "label": "Generic archive", "kind": "file"},
            {"path": "fake.zip", "label": "Generic data", "kind": "file"},
        ]
        archive_path = self.root / "report.zip"

        result = self.render("--zip", str(archive_path))

        self.assertEqual(result.returncode, 0, result.stderr)
        page = (self.destination / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="evidence/run-1-1.zip" download>Trace archive', page)
        self.assertIn('href="evidence/run-1-2.bin" download>Generic archive', page)
        self.assertIn('href="evidence/run-1-3.bin" download>Generic data', page)
        self.assertNotIn("trace-entry", page)
        evidence = {
            "evidence/run-1-1.zip": zip_bytes,
            "evidence/run-1-2.bin": zip_bytes,
            "evidence/run-1-3.bin": b"plain data",
        }
        with ZipFile(archive_path) as archive:
            self.assertCountEqual(archive.namelist(), ["index.html", *evidence])
            for name, content in evidence.items():
                self.assertEqual(archive.read(name), content)
                self.assertEqual((self.destination / name).read_bytes(), content)

    def test_zip_failure_leaves_existing_paths_and_no_partial_outputs(self):
        existing = self.root / "existing.zip"
        existing.write_bytes(b"previous report")
        missing = self.root / "missing.zip"
        symlink = self.root / "symlink.zip"
        symlink.symlink_to(missing)
        contents = set(self.root.iterdir())

        for archive_path in (existing, symlink, self.destination, self.destination / "report.zip"):
            with self.subTest(path=archive_path):
                result = self.render("--zip", str(archive_path))
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(set(self.root.iterdir()), contents)
                self.assertEqual(existing.read_bytes(), b"previous report")
                self.assertTrue(symlink.is_symlink())
                self.assertFalse(missing.exists())

    def test_local_report_can_omit_target_and_use_sha256(self):
        self.manifest.pop("target")
        self.manifest["runs"][0]["revision"] = "F" * 64
        self.assertIn("f" * 64, self.html())

    def test_rejects_missing_required_evidence(self):
        self.manifest["runs"][0]["artifacts"] = [
            {"path": "missing.png", "label": "Missing evidence", "kind": "image"}
        ]
        self.assert_rejected("path could not be resolved")

    def test_rejects_unsafe_paths(self):
        outside = self.root / "outside.txt"
        outside.write_text("outside", encoding="utf-8")
        (self.staging / "symlink").symlink_to(outside)
        (self.staging / "outside-dir").symlink_to(self.root, target_is_directory=True)
        cases = {
            str(outside): "must be relative",
            "../outside.txt": "must be relative",
            "nested/../../outside.txt": "must be relative",
            "C:outside.txt": "must be relative",
            "outside-dir\\outside.txt": "must be relative",
            "symlink": "resolves outside",
            "outside-dir/outside.txt": "resolves outside",
            ".": "must name a regular file",
        }
        for path, error in cases.items():
            with self.subTest(path=path):
                self.manifest["runs"][0]["artifacts"] = [
                    {"path": path, "label": "Unsafe evidence", "kind": "file"}
                ]
                self.assert_rejected(error)

    def test_rejects_active_media_and_mislabeled_files(self):
        for filename, error in (
            ("image.svg", "unsupported image extension"),
            ("image.png", "does not match its declared media format"),
        ):
            with self.subTest(filename=filename):
                (self.staging / filename).write_text("<svg onload='alert(1)'/>", encoding="utf-8")
                self.manifest["runs"][0]["artifacts"] = [
                    {"path": filename, "label": "Inline image", "kind": "image"}
                ]
                self.assert_rejected(error)

    def test_rejects_existing_destination(self):
        self.destination.mkdir()
        existing = self.destination / "index.html"
        existing.write_text("existing evidence", encoding="utf-8")
        result = self.render()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(existing.read_text(encoding="utf-8"), "existing evidence")

    def test_rejects_destination_symlink(self):
        missing = self.root / "absent"
        self.destination.symlink_to(missing, target_is_directory=True)
        result = self.render()
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(self.destination.is_symlink())
        self.assertFalse(missing.exists())

    def test_rejects_short_or_unrelated_revisions(self):
        run = self.manifest["runs"][0]
        run["revision"] = "b" * 7
        self.assert_rejected("must be a full")
        run["revision"] = "d" * 40
        self.assert_rejected("must match the target baseline or head")

    def test_rejects_missing_runs_for_pass(self):
        self.manifest["runs"] = []
        self.assert_rejected("runs may be empty only with a BLOCKED verdict")

    def test_rejects_malformed_command_data(self):
        self.manifest["runs"][0]["commands"] = [
            {"command": "app run", "output": "", "exit_code": False}
        ]
        self.assert_rejected("exit_code must be an integer")


if __name__ == "__main__":
    unittest.main()
