"""Tests for check_links.py and check_hook_sync.py. Each check must fail on a real violation in a copy of the plugin."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

import check_hook_sync as hs
import check_links as cl

ROOT = cl.ROOT


def run(module, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = module.main(list(args))
    return code, out.getvalue()


class Copy(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        shutil.copytree(ROOT / "plugins/mstack/skills", self.tmp / "plugins/mstack/skills")
        shutil.copytree(ROOT / "plugins/mstack/hooks", self.tmp / "plugins/mstack/hooks")
        shutil.copy(ROOT / "plugins/mstack/NOTICE.md", self.tmp / "plugins/mstack/NOTICE.md")
        self.refs = self.tmp / "plugins/mstack/skills/mstack/references"

    def edit(self, path, old, new):
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, old)
        path.write_text(text.replace(old, new), encoding="utf-8")


class Links(Copy):
    def test_the_real_tree_passes(self):
        code, out = run(cl, "--repo", str(ROOT))
        self.assertEqual(code, 0, out)

    def test_a_copy_passes(self):
        code, out = run(cl, "--repo", str(self.tmp))
        self.assertEqual(code, 0, out)

    def test_a_renamed_heading_fails_the_links_that_point_at_it(self):
        self.edit(self.refs / "model-profiles.md", "## Worker kickoff", "## Delegation brief")
        code, out = run(cl, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("#worker-kickoff", out)

    def test_a_workflow_pointer_at_a_mstack_anchor_is_checked(self):
        self.edit(self.refs / "project-adapter.md", "## Slots", "## Fields")
        code, out = run(cl, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("project-adapter.md#slots", out)
        self.assertIn("playbooks/", out)

    def test_a_moved_file_fails(self):
        (self.refs / "long-sessions.md").rename(self.refs / "sessions.md")
        code, out = run(cl, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("long-sessions.md: no such file", out)

    def test_links_in_code_fences_and_urls_are_skipped(self):
        page = self.refs / "extra.md"
        page.write_text("# Extra\n\n```md\n[x](missing.md#nope)\n```\n\n`[y](gone.md)` and [z](https://example.com/a#b)\n\n[ok](#extra)\n", encoding="utf-8")
        code, out = run(cl, "--repo", str(self.tmp))
        self.assertEqual(code, 0, out)

    def test_slug_follows_github(self):
        self.assertEqual(cl.slug("Resolve at delegation"), "resolve-at-delegation")
        self.assertEqual(cl.slug("`rules` and [link](x.md)"), "rules-and-link")
        self.assertEqual(cl.slug("Pre-PR review: a/b"), "pre-pr-review-ab")


class HookSync(Copy):
    def test_the_real_tree_passes(self):
        code, out = run(hs, "--repo", str(ROOT))
        self.assertEqual(code, 0, out)

    def test_a_deleted_moonpa_mode_line_fails(self):
        skill = self.tmp / hs.SKILL
        text = skill.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [line for line in text if not line.startswith('- "Be fully autonomous"')]
        self.assertEqual(len(kept), len(text) - 1)
        skill.write_text("".join(kept), encoding="utf-8")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("Be fully autonomous", out)

    def test_a_shortened_moonpa_mode_line_fails(self):
        self.edit(self.tmp / hs.SKILL, ", or when one of those sources names that operation as allowed.", ".")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)

    def test_a_line_outside_the_section_does_not_count(self):
        skill = self.tmp / hs.SKILL
        text = skill.read_text(encoding="utf-8")
        head, _, tail = text.partition("## External writes")
        skill.write_text(head + "## Other\n\n" + tail, encoding="utf-8")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("no '## External writes' section", out)

    def test_a_changed_hook_line_fails(self):
        self.edit(self.tmp / hs.HOOK, "They do not grant either permission.", "They do not grant permission.")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)

    def test_a_hook_without_the_limits_fails(self):
        self.edit(self.tmp / hs.HOOK, "mstack external writes (applies", "mstack notes (applies")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("expected four", out)


if __name__ == "__main__":
    unittest.main()
