import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import upstream_diff as ud

ROOT = ud.ROOT
PIN = ud.load_pin()
BUNDLE = PIN["bundle"]
IDENT = ["-c", "user.name=fixture", "-c", "user.email=fixture@example.com"]


def lines(*names):
    return "".join(f"{n}\n" for n in names).encode()


BASE = lines(*[f"line {i}" for i in range(10)])


def body(name):
    return lines(*[f"{name} line {i}" for i in range(10)])


class Pure(unittest.TestCase):
    def test_blob_oid_matches_git(self):
        self.assertEqual(ud.blob_oid(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")

    def test_additions_only(self):
        self.assertTrue(ud.is_additions_only(b"a\nb\nc\n", b"a\nnew\nb\nc\nnewer\n"))
        self.assertTrue(ud.is_additions_only(b"a\nb", b"a\nb\nappended"))
        self.assertFalse(ud.is_additions_only(b"a\nb\nc\n", b"a\nc\n"))
        self.assertFalse(ud.is_additions_only(b"a\nb\nc\n", b"a\nB\nc\n"))
        self.assertFalse(ud.is_additions_only(b"a\nb\nc\n", b"c\nb\na\n"))

    def test_areas(self):
        cases = {
            "skills/how/SKILL.md": "skills",
            "skills/poteto-mode/playbooks/bug-fix.md": "playbooks",
            "skills/statechart/scripts/run.ts": "scripts",
            "agents/poteto-agent.md": "agents",
            "automations/benny/a.md": "automations",
            "docs/guide/x.md": "docs",
            ".cursor-plugin/plugin.json": "manifest",
            "README.md": "root",
        }
        for path, area in cases.items():
            with self.subTest(path=path):
                self.assertEqual(ud.area_of(path), area)

    def test_path_filter(self):
        match = ud.make_matcher(["pstack/skills/how", "docs/*.md"], "pstack")
        self.assertTrue(match("skills/how/SKILL.md"))
        self.assertTrue(match("docs/a.md"))
        self.assertFalse(match("skills/howto/SKILL.md"))
        self.assertTrue(ud.make_matcher([], "pstack")("anything"))

    def test_line_stat(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            self.assertEqual(ud.line_stat(b"a\nb\n", b"a\nb\n", work), (0, 0))
            self.assertEqual(ud.line_stat(b"a\nb\n", b"a\nB\nc\n", work), (2, 1))
            self.assertIsNone(ud.line_stat(b"\0\1", b"\0\2", work))

    def test_tsv_and_class_table_agree(self):
        rows = [ud.Row("diverged", "skills", "skills/a/SKILL.md", "M", None, 3, 1, 2, 0, 5, 1, "x\ty")]
        tsv = ud.render_tsv(rows).splitlines()
        self.assertEqual(tsv[0].split("\t"), ud.TSV_COLUMNS)
        self.assertEqual(tsv[1].split("\t")[:3], ["diverged", "skills", "skills/a/SKILL.md"])
        self.assertEqual(len(tsv[1].split("\t")), len(ud.TSV_COLUMNS))
        self.assertEqual(len(set(ud.CLASS_IDS)), len(ud.CLASS_IDS))


class Pin(unittest.TestCase):
    def test_docs_state_the_pinned_base(self):
        commit, version = PIN["commit"], PIN["version"]
        for doc in ("README.md", "plugins/mstack/skills/moonpa-mode/SKILL.md"):
            with self.subTest(doc=doc):
                text = (ROOT / doc).read_text()
                self.assertIn(commit, text)
                self.assertIn(f"pstack {version}", text)

    def test_bundle_manifest_reports_the_pinned_version(self):
        manifest = json.loads((ROOT / BUNDLE / ud.PLUGIN_JSON).read_text())
        self.assertEqual(manifest["version"], PIN["version"])


class Fixture(unittest.TestCase):
    """A local upstream repository with two commits, a bundle that diverges from it, and the real script."""

    def git(self, *args, repo):
        return ud.run_git(*IDENT, *args, repo=repo)

    def commit(self, repo, files, removed=(), message="c"):
        for name in removed:
            (repo / "pstack" / name).unlink()
        for name, data in files.items():
            path = repo / "pstack" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.git("add", "-A", repo=repo)
        self.git("commit", "-q", "-m", message, repo=repo)
        return self.git("rev-parse", "HEAD", repo=repo).stdout.decode().strip()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        tmp = Path(self.tmp.name)
        self.up = tmp / "up"
        ud.run_git("init", "-q", "-b", "main", str(self.up))
        for key in ("uploadpack.allowFilter", "uploadpack.allowAnySHA1InWant"):
            self.git("config", key, "true", repo=self.up)
        files1 = {f"skills/{n}/SKILL.md": BASE for n in ("a", "b", "c", "d", "g", "i", "k")}
        files1["skills/e/SKILL.md"] = body("e")
        files1["skills/j/SKILL.md"] = body("j")
        files1["skills/h/old.md"] = BASE
        files1["skills/poteto-mode/playbooks/p.md"] = BASE
        files1[ud.PLUGIN_JSON] = b'{"version": "1.0.0"}\n'
        self.first = self.commit(self.up, files1)
        new = BASE + lines("added upstream")
        files2 = {f"skills/{n}/SKILL.md": new for n in ("a", "b", "c", "d", "i")}
        files2["skills/f/SKILL.md"] = body("f")
        files2["skills/h/new.md"] = new
        files2["skills/poteto-mode/playbooks/p.md"] = new
        files2[ud.PLUGIN_JSON] = b'{"version": "1.1.0"}\n'
        self.second = self.commit(self.up, files2, removed=["skills/e/SKILL.md", "skills/j/SKILL.md", "skills/h/old.md"])

        self.bundle_root = tmp / "repo"
        bundle = {f"skills/{n}/SKILL.md": BASE for n in ("a", "b", "c", "d", "g", "i", "k")}
        bundle["skills/e/SKILL.md"] = body("e")
        bundle["skills/b/SKILL.md"] = lines("In mstack, read this first.") + BASE
        bundle["skills/c/SKILL.md"] = BASE.replace(b"line 3", b"mstack line")
        bundle["skills/d/SKILL.md"] = new
        bundle["skills/g/SKILL.md"] = BASE + lines("mstack only")
        bundle["skills/h/old.md"] = BASE
        bundle["skills/mine/SKILL.md"] = b"mine\n"
        bundle["skills/poteto-mode/playbooks/p.md"] = BASE
        bundle.pop("skills/i/SKILL.md")
        bundle[ud.PLUGIN_JSON] = b'{"version": "1.0.0"}\n'
        for name, data in bundle.items():
            path = self.bundle_root / BUNDLE / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.cache = tmp / "cache"

    def run_report(self, name, *extra, ref_from=None, ref_to="HEAD"):
        out = Path(self.tmp.name) / name
        with contextlib.redirect_stdout(io.StringIO()):
            ud.main(["--from", ref_from or self.first[:7], "--to", ref_to, "--repository", self.up.as_uri(),
                     "--bundle-root", str(self.bundle_root), "--cache-dir", str(self.cache), "--out", str(out), *extra])
        return out

    def classes(self, out):
        data = json.loads((out / "upstream-diff.json").read_text())
        return data, {f["path"]: f for f in data["files"]}

    def test_classifies_every_kind_of_difference(self):
        data, files = self.classes(self.run_report("one"))
        expected = {
            "skills/a/SKILL.md": "same-as-from",
            "skills/b/SKILL.md": "diverged-annotation",
            "skills/c/SKILL.md": "diverged",
            "skills/d/SKILL.md": "same-as-to",
            "skills/e/SKILL.md": "deleted-present",
            "skills/f/SKILL.md": "added-missing",
            "skills/g/SKILL.md": "mstack-edit",
            "skills/h/new.md": "same-as-from",
            "skills/i/SKILL.md": "modified-removed",
            "skills/j/SKILL.md": "deleted-absent",
            "skills/mine/SKILL.md": "bundle-only",
            "skills/poteto-mode/playbooks/p.md": "same-as-from",
            ud.PLUGIN_JSON: "same-as-from",
        }
        self.assertEqual({p: f["class"] for p, f in files.items()}, expected)
        self.assertEqual(data["meta"]["from"]["commit"], self.first)
        self.assertEqual(data["meta"]["to"]["commit"], self.second)
        self.assertEqual((data["meta"]["from"]["version"], data["meta"]["to"]["version"]), ("1.0.0", "1.1.0"))
        self.assertEqual(data["counts"]["untouched_identical"], 1)

    def test_rename_keeps_the_bundle_at_the_old_path(self):
        _, files = self.classes(self.run_report("rename"))
        row = files["skills/h/new.md"]
        self.assertEqual((row["status"], row["old_path"]), ("R", "skills/h/old.md"))
        self.assertIn("번들은 이전 경로에 있음", row["note"])

    def test_sizes(self):
        _, files = self.classes(self.run_report("sizes"))
        self.assertEqual((files["skills/a/SKILL.md"]["upstream_added"], files["skills/a/SKILL.md"]["upstream_removed"]), (1, 0))
        b = files["skills/b/SKILL.md"]
        self.assertEqual((b["bundle_vs_from_added"], b["bundle_vs_from_removed"]), (1, 0))
        self.assertEqual((b["bundle_vs_to_added"], b["bundle_vs_to_removed"]), (1, 1))
        c = files["skills/c/SKILL.md"]
        self.assertEqual((c["bundle_vs_from_added"], c["bundle_vs_from_removed"]), (1, 1))
        self.assertEqual(files["skills/poteto-mode/playbooks/p.md"]["area"], "playbooks")

    def test_path_filter(self):
        data, files = self.classes(self.run_report("filtered", "--path", "skills/b", "--path", "pstack/skills/e"))
        self.assertEqual(sorted(files), ["skills/b/SKILL.md", "skills/e/SKILL.md"])
        self.assertEqual(data["meta"]["filter"], ["skills/b", "pstack/skills/e"])

    def test_second_run_reuses_the_cache_and_matches(self):
        outs = [self.run_report("run1", ref_from=self.first, ref_to=self.second),
                self.run_report("run2", ref_from=self.first, ref_to=self.second),
                self.run_report("run3", "--offline", ref_from=self.first, ref_to=self.second)]
        for name in ("md", "tsv", "json"):
            first = (outs[0] / f"upstream-diff.{name}").read_bytes()
            self.assertTrue(first)
            for other in outs[1:]:
                self.assertEqual(first, (other / f"upstream-diff.{name}").read_bytes())

    def test_markdown_groups_by_class_and_area(self):
        text = (self.run_report("md") / "upstream-diff.md").read_text()
        self.assertIn(f"`{self.first}`", text)
        self.assertIn("## `same-as-from` (", text)
        self.assertIn("### playbooks (1)", text)
        self.assertIn("pstack 1.1.0", text)


if __name__ == "__main__":
    unittest.main()
