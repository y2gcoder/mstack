import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path

import check_hook_sync as hs
import check_links as cl
import check_skill_invocation as si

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
        shutil.copytree(ROOT / "plugins/mstack/agents", self.tmp / "plugins/mstack/agents")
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
        self.edit(self.tmp / hs.SKILL, ", release or publish,", ", publish,")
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

    def test_release_moved_to_after_approval_fails(self):
        table = self.tmp / hs.TABLE
        self.edit(table, "deploy, release or publish,", "deploy, publish,")
        self.edit(table, "and request reviews.", "request reviews, and release.")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("**After approval.**", out)
        self.assertIn("and release.", out)

    def test_a_deleted_hook_limit_fails(self):
        hook = self.tmp / hs.HOOK
        lines = hook.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [line for line in lines if not line.startswith("- **Only on explicit request.**")]
        self.assertEqual(len(kept), len(lines) - 1)
        hook.write_text("".join(kept), encoding="utf-8")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("expected four external-write limit lines, found 3", out)
        self.assertIn("**Only on explicit request.**", out)

    def test_a_hook_without_the_limits_fails(self):
        self.edit(self.tmp / hs.HOOK, "mstack external writes (applies", "mstack notes (applies")
        code, out = run(hs, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("expected four", out)


class SkillInvocation(Copy):
    def test_the_real_tree_passes(self):
        code, out = run(si, "--repo", str(ROOT))
        self.assertEqual(code, 0, out)

    def test_new_skill_requires_both_settings(self):
        skill = self.tmp / "plugins/mstack/skills/new-skill"
        skill.mkdir()
        (skill / "SKILL.md").write_text(
            "---\nname: new-skill\n---\n\ndisable-model-invocation: true\n", encoding="utf-8")
        code, out = run(si, "--repo", str(self.tmp))
        self.assertEqual(code, 1, out)
        self.assertIn("new-skill/SKILL.md", out)
        self.assertIn("disable-model-invocation: true", out)
        self.assertIn("new-skill/agents/openai.yaml", out)
        self.assertIn("policy.allow_implicit_invocation: false", out)

    def test_claude_requires_a_boolean_in_frontmatter(self):
        skill = self.tmp / "plugins/mstack/skills/moonpa-mode/SKILL.md"
        original = skill.read_text(encoding="utf-8")
        for setting in ("false", '"true"'):
            with self.subTest(setting=setting):
                skill.write_text(original.replace("disable-model-invocation: true",
                                                  f"disable-model-invocation: {setting}"), encoding="utf-8")
                code, out = run(si, "--repo", str(self.tmp))
                self.assertEqual(code, 1, out)
                self.assertIn("moonpa-mode/SKILL.md", out)

    def test_codex_requires_a_boolean_directly_under_policy(self):
        config = self.tmp / "plugins/mstack/skills/in-your-own-words/agents/openai.yaml"
        for contents in ("policy:\n", "policy:\n  allow_implicit_invocation: true\n",
                         'policy:\n  allow_implicit_invocation: "false"\n',
                         "interface:\n  allow_implicit_invocation: false\n",
                         "malformed YAML\npolicy:\n  allow_implicit_invocation: false\n",
                         "policy:\n  nested:\n    allow_implicit_invocation: false\n",
                         "policy:\n  allow_implicit_invocation: true\n  allow_implicit_invocation: false\n"):
            with self.subTest(contents=contents):
                config.write_text(contents, encoding="utf-8")
                code, out = run(si, "--repo", str(self.tmp))
                self.assertEqual(code, 1, out)
                self.assertIn("in-your-own-words/agents/openai.yaml", out)

    def test_resource_directories_are_outside_the_skill_inventory(self):
        nested = self.refs / "example"
        nested.mkdir()
        (nested / "SKILL.md").write_text("# Example\n", encoding="utf-8")
        code, out = run(si, "--repo", str(self.tmp))
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
