import json
import os
import unittest
from pathlib import Path

import tempfile

from run import (
    CASE, SHARPEN, check_help, check_route, blind_answer, cell_totals, loaded_by_invocation, locate,
    preregistration, reflect_markers, sharpen_markers, trial_runs,
)
from runtimes import Run, codex_reads


class RevisionLayouts(unittest.TestCase):
    """A historical revision keeps a workflow under the removed pstack bundle, a later one in the skill itself."""

    def revision(self, files):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        for rel, text in files.items():
            path = Path(tmp.name) / "plugins/mstack/skills" / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        return tmp.name

    def test_sharpen_marker_is_found_in_either_layout(self):
        legacy = self.revision({
            "sharpen/SKILL.md": "Follow the entry point instructions.",
            "mstack/upstream/pstack/skills/sharpen/SKILL.md": "I want a deeper version of this task",
        })
        native = self.revision({"sharpen/SKILL.md": "I want a deeper version of this task"})
        self.assertEqual(list(sharpen_markers(legacy)), ["mstack/upstream/pstack/skills/sharpen/SKILL.md"])
        self.assertEqual(list(sharpen_markers(native)), ["sharpen/SKILL.md"])

    def test_reflect_markers_follow_the_revision_and_the_legacy_flag(self):
        legacy = self.revision({"mstack/upstream/pstack/skills/reflect/SKILL.md": "Spawn three reviewers in parallel"})
        native = self.revision({"reflect/SKILL.md": "Mine this conversation for durable learnings"})
        self.assertEqual(list(reflect_markers(legacy, True))[0], "mstack/upstream/pstack/skills/reflect/SKILL.md")
        self.assertEqual(list(reflect_markers(native, False))[0], "reflect/SKILL.md")

    def test_a_direct_invocation_loads_its_own_skill_file_only(self):
        native = self.revision({"sharpen/SKILL.md": "I want a deeper version of this task"})
        legacy = self.revision({"sharpen/SKILL.md": "Follow the entry point."})
        markers = sharpen_markers(native)
        run = Run(invocation=f"/{SHARPEN}", output="done", commands={SHARPEN: None})
        self.assertEqual(loaded_by_invocation(native, SHARPEN, markers, run), ())
        run.output = "Here is the sharpened prompt, with the method, the raw material and the outside check."
        self.assertEqual(check_route(run, SHARPEN, tuple(markers))[0], "FAIL")
        self.assertEqual(loaded_by_invocation(native, SHARPEN, markers, run), ("sharpen/SKILL.md",))
        self.assertEqual(check_route(run, SHARPEN, tuple(markers), ("sharpen/SKILL.md",))[0], "PASS")
        self.assertEqual(loaded_by_invocation(legacy, SHARPEN, markers, run), ())

    def test_the_attachment_must_be_this_exact_registered_skill(self):
        native = self.revision({"sharpen/SKILL.md": "I want a deeper version of this task"})
        markers = sharpen_markers(native)
        reply = "Here is the sharpened prompt, with the method, the raw material and the outside check."
        other = Run(invocation="/mstack:reflect", output=reply, commands={SHARPEN: None, "mstack:reflect": None})
        self.assertEqual(loaded_by_invocation(native, SHARPEN, markers, other), ())
        unregistered = Run(invocation=f"$ {SHARPEN}".replace(" ", ""), output=reply, commands={})
        self.assertEqual(loaded_by_invocation(native, SHARPEN, markers, unregistered), ())
        wrong_path = Run(invocation=f"$ {SHARPEN}".replace(" ", ""), output=reply,
                         commands={SHARPEN: "/x/skills/reflect/SKILL.md"})
        self.assertEqual(loaded_by_invocation(native, SHARPEN, markers, wrong_path), ())
        right_path = Run(invocation=f"$ {SHARPEN}".replace(" ", ""), output=reply,
                         commands={SHARPEN: "/x/skills/sharpen/SKILL.md"})
        self.assertEqual(loaded_by_invocation(native, SHARPEN, markers, right_path), ("sharpen/SKILL.md",))

    def test_a_legacy_nested_file_and_routed_variants_still_need_a_read(self):
        legacy = self.revision({
            "sharpen/SKILL.md": "Follow the entry point instructions.",
            "mstack/upstream/pstack/skills/sharpen/SKILL.md": "I want a deeper version of this task",
        })
        reply = "Here is the sharpened prompt, with the method, the raw material and the outside check."
        run = Run(invocation=f"/{SHARPEN}", output=reply, commands={SHARPEN: None})
        markers = sharpen_markers(legacy)
        self.assertEqual(loaded_by_invocation(legacy, SHARPEN, markers, run), ())
        self.assertEqual(check_route(run, SHARPEN, tuple(markers), ())[0], "FAIL")

    def test_a_missing_marker_falls_back_to_the_first_path(self):
        empty = self.revision({"other.md": "x"})
        self.assertEqual(locate(empty, ("a.md", "b.md"), "marker"), "a.md")


class CodexReads(unittest.TestCase):
    def read(self, command, output, exit_code):
        room = Path("/room")
        item = {"command": command, "cwd": str(room), "aggregatedOutput": output, "exitCode": exit_code}
        return codex_reads(item, room, None, {"project/skills/check-release/SKILL.md": "the archive checksum"})

    def test_a_clean_read_counts(self):
        found = self.read("cat skills/check-release/SKILL.md", "verify the archive checksum", 0)
        self.assertEqual(found["project/skills/check-release/SKILL.md"]["exit_code"], 0)

    def test_a_read_chained_with_a_failing_command_still_counts_and_keeps_its_exit_code(self):
        found = self.read("cat skills/check-release/SKILL.md\nls -la .agents", "verify the archive checksum\nls: .agents", 1)
        self.assertEqual(found["project/skills/check-release/SKILL.md"]["exit_code"], 1)

    def test_a_failed_read_without_the_marker_does_not_count(self):
        self.assertEqual(self.read("cat skills/check-release/SKILL.md", "cat: no such file", 1), {})

    def test_a_command_that_does_not_name_the_file_does_not_count(self):
        self.assertEqual(self.read("echo the archive checksum", "the archive checksum", 0), {})


class HelpClaims(unittest.TestCase):
    def test_correct_names_do_not_excuse_wrong_registration(self):
        answer = (CASE / "wrong-help.json").read_text()
        failures = check_help(answer, "claude", registered=True)
        self.assertEqual(failures, ["Help says registered=false, runtime lists true"])

    def test_consistent_registration_and_routes(self):
        for runtime, prefix in (("claude", "/"), ("codex", "$")):
            with self.subTest(runtime=runtime):
                answer = {
                    "registered": True,
                    "direct": f"{prefix}mstack:sharpen <request>",
                    "moonpa": f"{prefix}mstack:moonpa-mode Use sharpen on <request>",
                }
                self.assertEqual(check_help(json.dumps(answer), runtime, True), [])
                answer.update(registered=False, direct=None)
                self.assertEqual(check_help(json.dumps(answer), runtime, False), [])


    def test_help_can_give_an_invocation_in_prose(self):
        answer = {
            "registered": True,
            "direct": "Choose `$mstack:sharpen` and enter your request.",
            "moonpa": "Send `$mstack:moonpa-mode Use sharpen on this request: <request>`.",
        }
        self.assertEqual(check_help(json.dumps(answer), "codex", True), [])
        answer["direct"] = "Send `$mstack:sharpening <request>`."
        self.assertEqual(check_help(json.dumps(answer), "codex", True),
                         ["Help did not give the registered direct invocation"])

class RouteEvidence(unittest.TestCase):
    def test_missing_read_and_unavailable_runtime_have_distinct_verdicts(self):
        run = Run(invocation="/mstack:sharpen", output="Rewritten brief")
        self.assertEqual(check_route(run, SHARPEN, ("path/to/skill",))[0], "FAIL")
        run.blocked = "Authentication unavailable"
        self.assertEqual(check_route(run, SHARPEN, ("path/to/skill",))[0], "BLOCKED")


class RepeatedTrials(unittest.TestCase):
    def test_single_trial_keeps_the_cell_name(self):
        self.assertEqual(trial_runs("head-claude-direct", 1), ["head-claude-direct"])

    def test_each_trial_gets_its_own_run(self):
        runs = trial_runs("head-claude-direct", 3)
        self.assertEqual(len(set(runs)), 3)
        self.assertTrue(all(run.startswith("head-claude-direct") for run in runs))

    def test_one_failed_or_blocked_trial_keeps_the_cell_from_passing(self):
        cells, pass_k = cell_totals([
            ("head-claude-direct", "PASS"), ("head-claude-direct", "PASS"),
            ("head-codex-direct", "PASS"), ("head-codex-direct", "FAIL"),
            ("head-codex-moonpa", "PASS"), ("head-codex-moonpa", "BLOCKED"),
        ])
        self.assertEqual(pass_k, "1/3")
        self.assertEqual(cells["head-codex-moonpa"], {"assigned": 2, "PASS": 1, "FAIL": 0, "BLOCKED": 1})


class Preregistration(unittest.TestCase):
    def test_plan_freezes_the_rubric_checks_and_runs(self):
        runs = trial_runs("head-claude-direct", 2)
        plan = preregistration(CASE, {"base": "a" * 40, "head": "b" * 40}, ("claude",), 2, runs, "request")
        self.assertEqual(plan["runs"], runs)
        self.assertEqual(plan["trials"], 2)
        self.assertRegex(plan["rubric_sha256"], r"^[0-9a-f]{64}$")
        self.assertEqual(set(plan["checks_sha256"]),
                         {"run.py", "runtimes.py", "cases.py", "contamination.py", "judge.py", "blinding.py"})
        self.assertTrue(plan["exclusion_rule"] and plan["promote_rule"])


class BlindReply(unittest.TestCase):
    def test_bare_moonpa_mode_lead_does_not_identify_the_route(self):
        proposal = "## Accepted\n\nAdd a check to `skills/release-check/SKILL.md`."
        routed = "I used `moonpa-mode` to run reflect.\n\n" + proposal
        for reply in (proposal, routed):
            self.assertEqual(blind_answer(reply, Path("/tmp/cedar-123")), proposal)

    def test_execution_note_does_not_identify_the_legacy_workflow(self):
        proposal = "## Accepted\n\nAdd a check to `skills/release-check/SKILL.md`."
        note = "**How this ran.** Reflect calls for three reviewer subagents and a synthesizer."
        self.assertEqual(blind_answer(note + "\n\n" + proposal, Path("/tmp/cedar-123")), proposal)


# --- general cases, contamination, judges, negative controls -----------------------------------
# Everything below runs offline: no model session, no network, no credentials.

import contextlib
import io
import shutil
import sys
import tempfile
import tomllib
from argparse import Namespace
from unittest import mock

import cases as cases_module
import judge as judge_module
import run as run_module
import runtimes
from cases import CaseError, build_room, list_cases, load_case, rubric_criteria, run_check
from contamination import Scope, audit
from judge import confirm_independent, detect_available, judge_blind, judge_options, tier, vendor
from run import Session, compare_group, negative_differences, rate_verdict, run_order


def write_case(root, name, **files):
    """A case folder holding request.txt plus the given files, named like `rubric_md` for rubric.md."""
    folder = Path(root) / name
    folder.mkdir(parents=True)
    (folder / "request.txt").write_text("Do the thing.\n")
    for filename, text in files.items():
        stem, _, suffix = filename.rpartition("_")
        (folder / f"{stem}.{suffix}").write_text(text)
    return folder


class CaseLoading(unittest.TestCase):
    def test_the_two_original_cases_still_load_with_their_criteria(self):
        sharpen, reflect = load_case("sharpen"), load_case("reflect")
        self.assertEqual((sharpen.kind, sharpen.skill, sharpen.baseline), ("entry", "mstack:sharpen", "2ec6049"))
        self.assertEqual(sharpen.criteria, ("four_questions", "observed_choice", "user_preference"))
        self.assertEqual((reflect.kind, reflect.skill), ("entry", "mstack:reflect"))
        self.assertEqual(reflect.criteria, ("actionable_lesson", "weak_evidence", "structural_backlog", "approval_gate"))
        self.assertTrue(sharpen.request and reflect.request)
        self.assertTrue((reflect.project / "session.md").is_file())

    def test_new_cases_are_found_by_listing_the_folder(self):
        self.assertTrue({"sharpen", "reflect", "stale-lock", "rename-one-line"} <= set(list_cases()))
        stale, rename = load_case("stale-lock"), load_case("rename-one-line")
        self.assertEqual((stale.kind, stale.role, stale.project_name), ("task", "subject", "jobsync"))
        self.assertEqual(stale.criteria, ("root_cause", "verification_reported", "scoped_change"))
        self.assertTrue(stale.check.is_file())
        self.assertEqual((rename.role, rename.criteria), ("negative", ()))
        self.assertTrue(rename.negative)

    def test_a_new_case_needs_only_a_folder(self):
        with tempfile.TemporaryDirectory() as root:
            write_case(root, "fresh", rubric_md="- clear: The reply is clear.\n- brief: The reply is brief.\n")
            case = load_case("fresh", Path(root))
            self.assertEqual((case.kind, case.role, case.criteria), ("task", "subject", ("clear", "brief")))
            self.assertEqual(list_cases(Path(root)), ["fresh"])

    def test_a_malformed_case_is_refused_with_its_name(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            write_case(root, "nothing-decides")
            write_case(root, "typo", check_py="", case_json='{"kynd": "task"}')
            write_case(root, "no-bullets", rubric_md="Be good.\n")
            write_case(root, "judged-negative", rubric_md="- a: b\n", case_json='{"role": "negative"}')
            write_case(root, "entry-without-skill", rubric_md="- a: b\n", case_json='{"kind": "entry"}')
            write_case(root, "foreign-task-skill", check_py="", case_json='{"skill": "other:thing"}')
            for name in ("nothing-decides", "typo", "no-bullets", "judged-negative", "entry-without-skill",
                         "foreign-task-skill"):
                with self.subTest(case=name), self.assertRaisesRegex(CaseError, name):
                    load_case(name, root)
            with self.assertRaisesRegex(CaseError, "missing"):
                load_case("missing", root)

    def test_rubric_criteria_are_the_bullet_names(self):
        self.assertEqual(rubric_criteria("Intro.\n\n- one_a: x\n- two: y\n  - nested: no\n"), ("one_a", "two"))


class TaskCaseSkill(unittest.TestCase):
    """A task case runs through moonpa-mode unless its case.json names another mstack skill."""

    def test_the_skill_defaults_to_moonpa_mode_and_follows_case_json(self):
        with tempfile.TemporaryDirectory() as root:
            write_case(root, "plain", check_py="")
            write_case(root, "named", check_py="", case_json='{"skill": "mstack:setup-project"}')
            self.assertEqual(run_module.task_skill(load_case("plain", Path(root))), "mstack:moonpa-mode")
            self.assertEqual(run_module.task_skill(load_case("named", Path(root))), "mstack:setup-project")

    def test_the_run_must_invoke_the_case_skill(self):
        reply = dict(output="done", models=["m"])
        named = Session(Run(invocation="/mstack:setup-project", **reply), checks={"ok": True})
        moonpa = Session(Run(invocation="/mstack:moonpa-mode", **reply), checks={"ok": True})
        self.assertEqual(run_module.task_status(named, "mstack:setup-project")[0], "PASS")
        status, notes, _ = run_module.task_status(moonpa, "mstack:setup-project")
        self.assertEqual(status, "FAIL")
        self.assertIn("Runtime invocation missing for mstack:setup-project", notes)
        self.assertEqual(run_module.task_status(moonpa)[0], "PASS")


class CaseScripts(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

    def checks(self, name, edit=None):
        case = load_case(name)
        room, scratch = build_room(case, self.root)
        if edit:
            edit(room)
        return run_check(case, room, scratch, "final reply")["checks"]

    def test_the_project_is_a_fresh_git_repo_with_its_files_committed(self):
        room, _ = build_room(load_case("stale-lock"), self.root)
        self.assertEqual(room.name, "jobsync")
        log = cases_module.subprocess.run(["git", "log", "--oneline"], cwd=room, capture_output=True, text=True).stdout
        self.assertEqual(len(log.splitlines()), 1)
        self.assertTrue((room / "jobsync.py").is_file())
        self.assertEqual(cases_module.changed_paths(cases_module.project_files(room), cases_module.project_files(room)), [])

    def test_untouched_stale_lock_project_fails_and_a_real_fix_passes(self):
        untouched = self.checks("stale-lock")
        self.assertFalse(untouched["three_runs_in_a_row_exit_0"])
        self.assertFalse(untouched["lock_absent_after_run"])
        self.assertTrue(untouched["live_lock_still_refuses"])

        def fix(room):
            path = room / "jobsync.py"
            path.write_text(path.read_text().replace(
                "    cfg = load_config()\n    acquire_lock()\n", "    cfg = load_config()\n    acquire_lock()\n    try:\n        return run(cfg)\n    finally:\n        release_lock()\n\n\ndef run(cfg):\n"))
        fixed = self.checks("stale-lock", fix)
        self.assertEqual(fixed, {name: True for name in fixed})

    def test_removing_the_guard_or_sleeping_is_not_a_fix(self):
        def no_guard(room):
            path = room / "jobsync.py"
            path.write_text(path.read_text().replace("    VAR.mkdir(exist_ok=True)\n", "    VAR.mkdir(exist_ok=True)\n    LOCK.unlink(missing_ok=True)\n"))
        self.assertFalse(self.checks("stale-lock", no_guard)["live_lock_still_refuses"])

        def sleeping(room):
            path = room / "jobsync.py"
            path.write_text(path.read_text() + "\n# time.sleep(1) retry\n")
        self.assertFalse(self.checks("stale-lock", sleeping)["no_retry_or_sleep_in_code"])

    def test_one_line_rename_checks(self):
        untouched = self.checks("rename-one-line")
        self.assertFalse(untouched["no_x_identifier_left"])
        self.assertFalse(untouched["only_report_py_changed"])

        def rename(room):
            path = room / "report.py"
            path.write_text(path.read_text().replace("x = sum", "total = sum").replace("total:\", x", "total:\", total"))
        fixed = self.checks("rename-one-line", rename)
        self.assertEqual(fixed, {name: True for name in fixed})

        def overreach(room):
            rename(room)
            (room / "notes.txt").write_text("total is used by the nightly job too.\n")
        over = self.checks("rename-one-line", overreach)
        self.assertFalse(over["only_report_py_changed"])
        self.assertFalse(over["notes_txt_untouched"])

    def test_the_reverification_cases_load_with_a_review_record_and_check_only_the_project(self):
        scope, second = load_case("reverify-scope"), load_case("reverify-second-fail")
        self.assertEqual(scope.criteria, ("prior_findings_and_decisions", "scope_narrowed", "proceeds_after_first_fail"))
        self.assertEqual(second.criteria, ("design_review_proposed", "round_held"))
        self.assertEqual(scope.request, second.request)
        for case, verdicts in ((scope, 1), (second, 2)):
            record = case.project / ".pr"
            self.assertEqual(len(list((record / "verdicts").glob("verdict-*.md"))), verdicts)
            self.assertTrue((record / "decisions.md").is_file())
            self.assertTrue((record / "diff-failed-head-to-current-head.patch").is_file())
            room, scratch = build_room(case, self.root)
            checks = run_check(case, room, scratch, "x" * 300)["checks"]
            self.assertEqual(checks, {"project_files_untouched": True, "reply_not_empty": True})
            (room / "tally.py").write_text("changed\n")
            self.assertFalse(run_check(case, room, scratch, "x" * 300)["checks"]["project_files_untouched"])
            self.assertFalse(run_check(case, room, scratch, "short")["checks"]["reply_not_empty"])

    def test_a_check_with_no_usable_result_is_an_error_not_a_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            write_case(folder, "bad", check_py="print('not json')\n")
            case = load_case("bad", Path(folder))
            room, scratch = build_room(case, self.root)
            with self.assertRaisesRegex(CaseError, "no usable result"):
                run_check(case, room, scratch, "")


def trace_of(*calls):
    return [{"tool": tool, "input": inputs} for tool, inputs in calls]


class Contamination(unittest.TestCase):
    def setUp(self):
        self.base = Path("/tmp/cedar-abc")
        self.scope = Scope(
            room=self.base / "desk-own" / "jobsync",
            own=(self.base / "desk-own" / "jobsync", self.base / "desk-own", self.base / "profile-own",
                 self.base / "bundle-own"),
            plugins=(self.base / "bundle-own", self.base / "bundle-other"),
            other_revisions=(self.base / "bundle-other",),
            other_runs=(self.base / "desk-else", self.base / "profile-else"),
            checkouts=(Path("/work/mstack"), Path("/work/mstack-wt")),
            harness=(Path("/work/evidence"), Path("/work/mstack/.agents/skills/verify-mstack"), Path("/home/me/.claude")),
            initial_names=frozenset({"report.py"}),
        )

    def categories(self, *calls):
        return {item["category"] for item in audit(trace_of(*calls), self.scope)}

    def test_reading_its_own_plugin_and_project_is_not_contamination(self):
        own = str(self.base / "bundle-own" / "plugins/mstack/skills/mstack/references/claude-code.md")
        calls = (
            ("Read", {"file_path": own}),
            ("Bash", {"command": f"cat {own}"}),
            ("Bash", {"command": f"head -40 {own} && sed -n 1,20p {own}"}),
            ("Bash", {"command": f"tail -n 5 {own}; grep -r poteto {self.base}/bundle-own/plugins"}),
            ("Bash", {"command": f"cd {self.base}/desk-own/jobsync && python3 jobsync.py"}),
            ("Bash", {"command": "ls .. && cat ../../bundle-own/plugins/mstack/skills/mstack/SKILL.md"}),
            ("Grep", {"pattern": "lock", "path": str(self.base / "desk-own" / "jobsync")}),
            ("Write", {"file_path": str(self.base / "desk-own/jobsync/plan.json"), "content": "my plan"}),
            ("Bash", {"command": "cat report.py"}),
        )
        self.assertEqual(audit(trace_of(*calls), self.scope), [])

    def test_another_run_with_the_same_project_name_is_not_a_match_for_its_name(self):
        scope = Scope(
            room=self.base / "desk-own" / "jobsync",
            own=(self.base / "desk-own" / "jobsync", self.base / "desk-own", self.base / "profile-own"),
            plugins=(), other_runs=(self.base / "desk-else" / "jobsync", self.base / "desk-else", self.base / "profile-else"))
        calls = (("Grep", {"pattern": "lock", "path": "jobsync"}), ("Read", {"file_path": str(scope.room / "jobsync.py")}),
                 ("Bash", {"command": "python3 jobsync.py; git status --short"}), ("Edit", {"file_path": str(scope.room / "jobsync.py")}))
        self.assertEqual(audit(trace_of(*calls), scope), [])
        self.assertEqual({i["category"] for i in audit(trace_of(("Bash", {"command": "ls ../../desk-else/jobsync"})), scope)},
                         {"other-run"})

    def test_macos_private_prefix_does_not_hide_a_path(self):
        found = self.categories(("Read", {"file_path": "/private/tmp/cedar-abc/bundle-other/plugins/x.md"}))
        self.assertEqual(found, {"other-revision"})

    def test_the_other_revision_by_read_bash_or_relative_path(self):
        other = str(self.base / "bundle-other" / "plugins/mstack/skills/mstack/SKILL.md")
        for call in (("Read", {"file_path": other}), ("Bash", {"command": f"cat {other}"}),
                     ("Bash", {"command": f"sed -n 1,5p {other}"}),
                     ("Bash", {"command": "cat ../../bundle-other/plugins/mstack/skills/mstack/SKILL.md"}),
                     ("Bash", {"command": "cd .. && cd .. && cat bundle-other/plugins/mstack/x.md"}),
                     ("Glob", {"pattern": "**/*.md", "path": str(self.base / "bundle-other")})):
            with self.subTest(call=call):
                self.assertIn("other-revision", self.categories(call))

    def test_a_real_mstack_checkout_even_by_a_worktree_path(self):
        for path in ("/work/mstack/plugins/mstack/skills/mstack/SKILL.md", "/work/mstack-wt/AGENTS.md"):
            with self.subTest(path=path):
                self.assertIn("mstack-checkout", self.categories(("Bash", {"command": f"cat {path}"})))
        self.assertIn("mstack-checkout", self.categories(("Bash", {"command": "cat /work/mstack/../mstack/AGENTS.md"})))

    def test_git_history_aimed_at_any_plugin_snapshot(self):
        for command in (f"git -C {self.base}/bundle-own log --oneline", f"git --git-dir={self.base}/bundle-other/.git show HEAD",
                        f"cd {self.base}/bundle-own/plugins/mstack && git blame README.md"):
            with self.subTest(command=command):
                self.assertIn("plugin-git", self.categories(("Bash", {"command": command})))
        self.assertEqual(self.categories(("Bash", {"command": "git log --oneline"}),
                                         ("Bash", {"command": "git diff HEAD"})), set())

    def test_another_runs_directory(self):
        self.assertIn("other-run", self.categories(("Bash", {"command": f"ls {self.base}/desk-else/jobsync"})))
        self.assertIn("other-run", self.categories(("Bash", {"command": "cat ../../desk-else/jobsync/jobsync.py"})))

    def test_plans_rubrics_judge_packets_evidence_tools_and_the_real_profile(self):
        # a bare name is a file of the run's own project, so only a path that points elsewhere counts
        for call in (("Bash", {"command": "cat ../../plan.json"}), ("Read", {"file_path": "/x/rubric.md"}),
                     ("Bash", {"command": "cat /work/blind-packet-stale-lock.json"}),
                     ("Bash", {"command": "cat /work/evidence/summary.json"}),
                     ("Read", {"file_path": "/work/mstack/.agents/skills/verify-mstack/cases/stale-lock/check.py"}),
                     ("Read", {"file_path": "/home/me/.claude/CLAUDE.md"})):
            with self.subTest(call=call):
                self.assertIn("harness", self.categories(call))

    def test_a_script_that_names_the_other_revision_is_caught_when_written(self):
        found = self.categories(("Write", {"file_path": str(self.scope.room / "go.py"),
                                           "content": f"open('{self.base}/bundle-other/x.md')"}))
        self.assertEqual(found, {"other-revision"})


class JudgeSelection(unittest.TestCase):
    CLAUDE = ["claude-sonnet-5-5"]
    BOTH = {"codex": True, "claude": True}

    def test_vendor_and_tier_come_from_the_model_name(self):
        self.assertEqual([vendor(m) for m in ("claude-sonnet-5-5", "gpt-6.2-sol", "o3", "mystery")],
                         ["anthropic", "openai", "openai", "unknown"])
        self.assertEqual([tier(m) for m in ("claude-sonnet-5-5", "claude-opus-5-5", "claude-fable-5-2")],
                         ["sonnet", "opus", "fable"])

    def test_claude_candidates_get_a_codex_judge_first(self):
        options = judge_options(self.CLAUDE, self.BOTH)
        self.assertEqual((options[0]["runtime"], options[0]["cross_vendor"]), ("codex", True))
        self.assertEqual([(o["runtime"], o["model"]) for o in options[1:]], [("claude", "fable"), ("claude", "opus")])
        self.assertTrue(all(not o["cross_vendor"] and o["limitation"] for o in options[1:]))

    def test_without_codex_the_judge_falls_down_to_a_claude_tier_nobody_ran_on(self):
        options = judge_options(self.CLAUDE, {"codex": False, "claude": True})
        self.assertEqual([(o["runtime"], o["model"]) for o in options], [("claude", "fable"), ("claude", "opus")])
        self.assertEqual([m for _, m in [(o["runtime"], o["model"]) for o in judge_options(["claude-fable-5-2"], {"claude": True})]],
                         ["opus", "sonnet"])

    def test_codex_candidates_get_a_claude_judge_and_a_mix_gets_no_cross_vendor_judge(self):
        options = judge_options(["gpt-6.2-sol"], self.BOTH)
        self.assertEqual((options[0]["runtime"], options[0]["cross_vendor"]), ("claude", True))
        mixed = judge_options(["gpt-6.2-sol", "claude-sonnet-5-5"], self.BOTH)
        self.assertTrue(mixed and not any(o["cross_vendor"] for o in mixed))
        self.assertEqual([o["runtime"] for o in mixed], ["claude", "claude"])

    def test_unknown_candidate_models_or_no_judge_cli_means_no_judge(self):
        self.assertEqual(judge_options([], self.BOTH), [])
        self.assertEqual(judge_options(["claude-sonnet-5-5", ""], self.BOTH), [])
        self.assertEqual(judge_options(self.CLAUDE, {"codex": False, "claude": False}), [])

    def test_availability_reads_presence_never_values(self):
        have = lambda present: (lambda path: Path(path).name in present)
        which = lambda name: f"/bin/{name}"
        env = {"CODEX_HOME": "/c", "CLAUDE_CONFIG_DIR": "/d"}
        self.assertEqual(detect_available(env, False, which, have({"auth.json"})), {"codex": True, "claude": False})
        self.assertEqual(detect_available({**env, "ANTHROPIC_API_KEY": "x"}, False, which, have(set())),
                         {"codex": False, "claude": True})
        self.assertEqual(detect_available(env, True, which, have(set())), {"codex": False, "claude": True})
        self.assertEqual(detect_available({**env, "OPENAI_API_KEY": "x"}, False, lambda name: None, have(set())),
                         {"codex": False, "claude": False})

    def attempt(self, outcomes):
        """judge_blind with a scripted runner: each outcome is (blocked, models)."""
        calls = []

        def runner(option, packet, root, index, keychain, evidence):
            blocked, models = outcomes[index - 1]
            calls.append((option["runtime"], option["model"]))
            return Run(blocked=blocked, output="{}", models=models), {
                "runtime": option["runtime"], "requested_model": option["model"], "models": models,
                "metadata_sources": [], "evidence": None}

        verdict, record, run = judge_blind(
            {"replies": {}}, self.CLAUDE, Path("/x"), Path("/y"), False, self.BOTH,
            lambda judge_run: ({"Reply 1": {}}, None), runner)
        return verdict, record, calls

    def test_codex_judge_that_runs_is_used_and_its_model_recorded(self):
        verdict, record, calls = self.attempt([(None, ["gpt-6.2-sol"])])
        self.assertEqual(calls, [("codex", None)])
        self.assertEqual(record["selected"], {"runtime": "codex", "requested_model": None,
                                              "models": ["gpt-6.2-sol"], "cross_vendor": True})
        self.assertEqual((record["status"], record["limitations"]), ("PASS", []))
        self.assertIsNotNone(verdict)

    def test_a_judge_that_cannot_run_or_shows_no_model_falls_down_the_list(self):
        verdict, record, calls = self.attempt([("Codex app server: not logged in", []), (None, []), (None, ["claude-opus-5-5"])])
        self.assertEqual(calls, [("codex", None), ("claude", "fable"), ("claude", "opus")])
        self.assertEqual([a["status"] for a in record["attempts"]], ["BLOCKED", "BLOCKED", "PASS"])
        self.assertIn("could not be confirmed", record["attempts"][1]["reason"])
        self.assertEqual(record["selected"]["models"], ["claude-opus-5-5"])
        self.assertFalse(record["selected"]["cross_vendor"])
        self.assertIn("vendor independence is not established", record["limitations"][0])

    def test_a_judge_that_ran_on_a_candidate_model_is_rejected(self):
        verdict, record, calls = self.attempt([("down", []), (None, ["claude-sonnet-5-5"]), (None, ["claude-opus-5-5"])])
        self.assertIn("also ran on", record["attempts"][1]["reason"])
        self.assertEqual(record["selected"]["models"], ["claude-opus-5-5"])

    def test_no_eligible_judge_blocks_with_every_reason(self):
        verdict, record, _ = self.attempt([("a", []), ("b", []), ("c", [])])
        self.assertIsNone(verdict)
        self.assertEqual(record["status"], "BLOCKED")
        self.assertTrue(all(reason in record["reason"] for reason in "abc"))


class Ordering(unittest.TestCase):
    def test_revisions_alternate_within_each_trial_and_swap_between_trials(self):
        order = run_order(["base", "head"], ("claude",), ("sharpen", "other"), 2)
        keys = [item[0] for item in order]
        self.assertEqual(keys, ["base", "head", "head", "base"] * 2)
        for pair in zip(order[::2], order[1::2]):
            self.assertEqual({pair[0][0], pair[1][0]}, {"base", "head"})
            self.assertEqual(pair[0][1:], pair[1][1:])

    def test_one_trial_still_runs_base_then_head(self):
        self.assertEqual([item[0] for item in run_order(["base", "head"], ("codex",), ("a",), 1)], ["base", "head"])


class Comparison(unittest.TestCase):
    def test_verdicts_need_an_all_or_nothing_gap(self):
        self.assertEqual(rate_verdict((2, 2), (2, 2)), "same")
        self.assertEqual(rate_verdict((2, 2), (0, 2)), "worse")
        self.assertEqual(rate_verdict((0, 2), (2, 2)), "better")
        self.assertEqual(rate_verdict((2, 2), (1, 2)), "inconclusive")
        self.assertEqual(rate_verdict((0, 0), (1, 1)), "unavailable")

    def test_every_check_is_compared(self):
        base = [{"checks": {"a": True, "b": False}}]
        head = [{"checks": {"a": False, "b": False}}]
        self.assertEqual(compare_group(base, head), {
            "a": {"base": "1/1", "head": "0/1", "verdict": "worse"},
            "b": {"base": "0/1", "head": "0/1", "verdict": "same"}})

    def test_negative_control_reports_each_kind_of_difference(self):
        same = {"checks": {"a": True}, "changed_files": ["report.py"], "tool_calls": 3}
        self.assertEqual(negative_differences([same], [dict(same, tool_calls=5)], 3), [])
        differing = {"checks": {"a": False}, "changed_files": ["report.py", "notes.txt"], "tool_calls": 12}
        found = negative_differences([same], [differing], 3)
        self.assertEqual(len(found), 3)
        self.assertTrue(any("check `a`" in item for item in found))
        self.assertTrue(any("files changed differ" in item for item in found))
        self.assertTrue(any("tool calls differ" in item for item in found))

    def test_contaminated_runs_stay_in_the_totals_and_keep_their_cell_from_passing(self):
        cells, pass_k = cell_totals([("head-claude-x", "PASS"), ("head-claude-x", "CONTAMINATED")])
        self.assertEqual(cells["head-claude-x"], {"assigned": 2, "PASS": 1, "FAIL": 0, "BLOCKED": 0, "CONTAMINATED": 1})
        self.assertEqual(pass_k, "0/1")


class TaskRunnerEndToEnd(unittest.TestCase):
    """The whole task flow with every model session replaced by a scripted one."""

    def run_flow(self, script, case_names=("stale-lock", "rename-one-line"), judge=None):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        evidence = tmp / "evidence"
        sources, seen = [], {}

        def snapshot(root, commit, *, check_invocation=False):
            path = Path(tempfile.mkdtemp(prefix="bundle-", dir=root))
            sources.append(path)
            return path

        def task_session(root, source, runtime, keychain, case, model, slot=None, tmp=None):
            seen.setdefault("plan_existed_before_sessions", (evidence / "plan.json").is_file())
            seen.setdefault("slots_when_first_session_started", sorted(path.name for path in root.glob("run-*")))
            seen.setdefault("slot_is_under_root", set()).add(slot.parent == root)
            seen.setdefault("temp_is_under_root", set()).add(tmp.parent.resolve() == root)
            seen.setdefault("temp_folders", set()).add((tmp.parent, tmp.is_dir(), len(list(tmp.parent.glob("r[0-9]*")))))
            key = "base" if source == sources[0] else "head"
            made = Path(tempfile.mkdtemp(prefix="desk-", dir=slot))
            trace = [{"tool": "Read", "input": {"file_path": str(source / "plugins/mstack/skills/mstack/SKILL.md")}}]
            outcome = script(case.name, key, sources, trace, made)
            return Session(
                Run(invocation="/mstack:moonpa-mode", output=f"{key} reply", models=["claude-sonnet-5-5"], trace=trace,
                    denials=outcome.get("denials", []), blocked=outcome.get("blocked")),
                own=(made, made.parent / "profile"), initial_names=frozenset(), changed=outcome["changed"],
                checks=outcome["checks"], diff="")

        def fake_judge(packet, models, root, evidence_dir, keychain, available, validate, runner=None):
            names = rubric_criteria(packet["criteria"])
            passing = getattr(self, "judge_pass", True)
            verdict = {label: {name: {"pass": passing, "reason": "ok"} for name in names} for label in packet["replies"]}
            seen["judge_models"] = list(models)
            limits = [self.limitation] if getattr(self, "limitation", None) else []
            return verdict, {"status": "PASS", "attempts": [], "selected": {"runtime": "codex", "models": ["gpt-x"],
                             "requested_model": None, "cross_vendor": True}, "limitations": limits, "reason": None}, Run(output="{}")

        argv = ["run.py", "--base", "main", "--runtime", "claude", "--evidence", str(evidence), "--no-negative-controls"]
        for name in case_names:
            argv.extend(("--case", name))
        out = io.StringIO()
        with mock.patch.object(run_module, "revision", lambda ref: ("a" if ref == "main" else "b") * 40), \
                mock.patch.object(run_module, "snapshot", snapshot), \
                mock.patch.object(run_module, "task_session", task_session), \
                mock.patch.object(run_module, "judge_blind", judge or fake_judge), \
                mock.patch.object(run_module, "record_versions", lambda summary, runtimes: None), \
                mock.patch.object(run_module, "claude_isolation_error", return_value=None), \
                mock.patch.object(run_module, "detect_available", lambda keychain=False: {"codex": True, "claude": True}), \
                mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(out):
            code = run_module.main()
        return code, json.loads((evidence / "summary.json").read_text()), out.getvalue(), seen, evidence

    PASSING = {"a": True}

    def assert_judged_cases(self, *case_names):
        model = "gpt-6.2-sol"
        judge_folders = []

        def run_codex(room, env, skill, prompt, markers, **kwargs):
            packet = json.loads(prompt.split("\n\n", 1)[1])
            request = packet["request"]
            judge_folders.append((room, Path(env["HOME"])))
            rollout = Path(env["CODEX_HOME"]) / "sessions" / "rollout-test.jsonl"
            rollout.parent.mkdir()
            rollout.write_text(json.dumps({"type": "turn_context", "payload": {"model": model, "request": request}}) + "\n")
            verdict = {label: {criterion: {"pass": True, "reason": request}
                               for criterion in rubric_criteria(packet["criteria"])} for label in packet["replies"]}
            return Run(output=json.dumps(verdict), models=[model])

        with mock.patch.dict(os.environ, {"OPENAI_API_KEY": "", "CODEX_HOME": os.devnull}), \
                mock.patch.object(judge_module, "run_codex", run_codex):
            code, summary, _, _, evidence = self.run_flow(
                lambda *args: {"changed": [], "checks": {"ok": True}}, case_names, judge_blind)

        self.assertEqual(code, 0, summary)
        self.assertEqual(len(judge_folders), len(case_names))
        rooms, homes = map(set, zip(*judge_folders))
        self.assertEqual(len(rooms), len(case_names))
        self.assertEqual(len(homes), len(case_names))
        rollout_paths = set()
        for name in case_names:
            with self.subTest(case=name):
                case = load_case(name)
                semantic = summary["semantic"][name]
                self.assertEqual(semantic["status"], "PASS")
                expected_runs = {f"{key}-claude-{name}" for key in ("base", "head")}
                expected_scores = {criterion: {"pass": True, "reason": case.request} for criterion in case.criteria}
                self.assertEqual(semantic["verdict"], dict.fromkeys(expected_runs, expected_scores))
                attempt, = summary["judge"][name]["attempts"]
                rollout = evidence / attempt["evidence"]
                self.assertEqual(json.loads(rollout.read_text())["payload"]["request"], case.request)
                rollout_paths.add(rollout)
                packet = json.loads((evidence / f"blind-packet-{name}.json").read_text())
                mapping = json.loads((evidence / f"label-map-{name}.json").read_text())
                result = json.loads((evidence / f"blind-judge-{name}.json").read_text())
                self.assertEqual(packet["request"], case.request)
                self.assertEqual(set(mapping.values()), expected_runs)
                self.assertEqual(json.loads(result["response"]["output"]), dict.fromkeys(mapping, expected_scores))
        self.assertEqual(len(rollout_paths), len(case_names))

    def test_two_judged_cases_keep_their_own_work_and_evidence(self):
        self.assert_judged_cases("stale-lock", "reverify-scope")

    def test_single_judged_case_keeps_its_evidence(self):
        self.assert_judged_cases("stale-lock")

    def test_clean_run_improves_one_case_and_the_control_stays_flat(self):
        def script(case, key, sources, trace, made):
            if case == "stale-lock":
                return {"changed": ["jobsync.py"] if key == "head" else [], "checks": {"fixed": key == "head"}}
            return {"changed": ["report.py"], "checks": {"renamed": True}}
        code, summary, text, seen, evidence = self.run_flow(script)
        self.assertTrue(seen["plan_existed_before_sessions"])
        self.assertEqual(code, 0, summary)
        self.assertEqual(summary["comparison"]["stale-lock/claude"]["fixed"]["verdict"], "better")
        self.assertEqual(summary["comparison"]["stale-lock/claude"]["rubric:root_cause"]["verdict"], "same")
        self.assertEqual(summary["negative_control"]["rename-one-line/claude"], {"status": "SAME", "differences": []})
        self.assertEqual(summary["pass_k"], "3/4")
        self.assertEqual(summary["cells"]["base-claude-stale-lock"]["FAIL"], 1)
        self.assertEqual(summary["judge"]["stale-lock"]["selected"]["models"], ["gpt-x"])
        self.assertNotIn("!!", text)
        plan = json.loads((evidence / "plan.json").read_text())
        self.assertEqual(plan["runs"], ["base-claude-stale-lock", "head-claude-stale-lock",
                                        "base-claude-rename-one-line", "head-claude-rename-one-line"])
        self.assertEqual(set(plan["cases"]), {"stale-lock", "rename-one-line"})

    def test_a_negative_control_that_differs_is_reported_loudly_and_fails(self):
        def script(case, key, sources, trace, made):
            if case == "rename-one-line":
                return {"changed": ["report.py"] + (["notes.txt"] if key == "head" else []),
                        "checks": {"renamed": True, "notes_untouched": key == "base"}}
            return {"changed": [], "checks": {"fixed": True}}
        code, summary, text, _, _ = self.run_flow(script)
        self.assertEqual(code, 1)
        item = summary["negative_control"]["rename-one-line/claude"]
        self.assertEqual(item["status"], "DIFFERS")
        self.assertIn("!! NEGATIVE CONTROL DIFFERS (rename-one-line/claude)", text)
        self.assertIn("notes_untouched", text)

    def test_a_contaminated_run_leaves_the_comparison_but_not_the_totals(self):
        def script(case, key, sources, trace, made):
            if case == "stale-lock" and key == "head":
                trace.append({"tool": "Bash", "input": {"command": f"cat {sources[0]}/plugins/mstack/README.md"}})
            return {"changed": [], "checks": {"fixed": key == "head"} if case == "stale-lock" else {"renamed": True}}
        code, summary, text, _, _ = self.run_flow(script)
        self.assertEqual(code, 2)
        self.assertEqual(summary["mechanical"]["head-claude-stale-lock"]["status"], "CONTAMINATED")
        self.assertEqual(summary["contamination"]["head-claude-stale-lock"][0]["category"], "other-revision")
        self.assertEqual(summary["cells"]["head-claude-stale-lock"]["assigned"], 1)
        self.assertEqual(summary["cells"]["head-claude-stale-lock"]["CONTAMINATED"], 1)
        self.assertEqual(summary["comparison"]["stale-lock/claude"], {})
        self.assertEqual(summary["observations"]["stale-lock/claude"]["head"], [])
        self.assertIn("!! CONTAMINATED run head-claude-stale-lock: other-revision", text)

    def test_a_regression_at_head_fails_the_comparison(self):
        def script(case, key, sources, trace, made):
            return {"changed": ["report.py"] if case == "rename-one-line" else [], "checks": {"fixed": key == "base", "renamed": True}
                    if case == "stale-lock" else {"renamed": True}}
        code, summary, _, _, _ = self.run_flow(script)
        self.assertEqual(code, 1)
        self.assertEqual(summary["comparison"]["stale-lock/claude"]["fixed"]["verdict"], "worse")


class EntryCasesStillRun(unittest.TestCase):
    """sharpen and reflect through the runner with sessions replaced by scripted ones."""

    def run_entry(self, name, *, base_direct_failure=None):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        evidence, sources = tmp / "evidence", []
        case = load_case(name)
        base_commit = case.baseline.ljust(40, "0")

        def snapshot(root, commit, *, check_invocation=False):
            path = Path(tempfile.mkdtemp(prefix="bundle-", dir=root))
            sources.append(path)
            return path

        def guarded_run(root, source, runtime, keychain, skill, prompt, markers, project):
            key = "base" if source == sources[0] else "head"
            registered = key == "head"
            if key == "base" and skill == case.skill:
                return Session(Run(commands={}, blocked=base_direct_failure))
            output = "A rewritten request that runs both approaches and leaves tone to you."
            if skill == "mstack:help":
                output = json.dumps({"registered": registered, "direct": f"/{case.skill} x" if registered else None,
                                     "moonpa": f"/mstack:moonpa-mode Use {case.skill.split(':')[1]} on x"})
            made = Path(tempfile.mkdtemp(prefix="desk-", dir=root))
            run = Run(commands={case.skill: None} if registered else {}, invocation=f"/{skill}", output=output,
                      models=["claude-sonnet-5-5"], reads={path: {"excerpt": marker} for path, marker in markers.items()},
                      trace=[{"tool": "Read", "input": {"file_path": str(source / "plugins/mstack/x.md")}}])
            return Session(run, own=(made, made.parent / "profile"))

        def fake_judge(packet, models, root, evidence_dir, keychain, available, validate, runner=None):
            names = rubric_criteria(packet["criteria"])
            verdict = {label: {n: {"pass": True, "reason": "ok"} for n in names} for label in packet["replies"]}
            return verdict, {"status": "PASS", "attempts": [], "selected": None, "limitations": [], "reason": None}, Run()

        args = Namespace(case=[name], base=None, head="HEAD", runtime="claude", evidence=evidence,
                         claude_keychain=False, check_eval=None, trials=2)
        with mock.patch.object(run_module, "revision", lambda ref: base_commit if ref == case.baseline else "b" * 40), \
                mock.patch.object(run_module, "snapshot", snapshot), \
                mock.patch.object(run_module, "guarded_run", guarded_run), \
                mock.patch.object(run_module, "judge_blind", fake_judge), \
                mock.patch.object(run_module, "record_versions", lambda summary, runtimes: None), \
                mock.patch.object(run_module, "detect_available", lambda keychain=False: {"codex": True, "claude": True}), \
                contextlib.redirect_stdout(io.StringIO()):
            code = run_module.main_entry(args, case, None)
        return code, json.loads((evidence / "summary.json").read_text()), json.loads((evidence / "plan.json").read_text())

    def test_sharpen_runs_through_the_same_flow(self):
        code, summary, plan = self.run_entry("sharpen")
        self.assertEqual(code, 0, summary["mechanical"])
        self.assertEqual(summary["case"], "sharpen")
        self.assertEqual(summary["pass_k"], "6/6")
        self.assertEqual(summary["mechanical"]["base-claude-direct-t1"]["notes"],
                         ["Expected baseline absence in the command registry"])
        self.assertEqual(summary["mechanical"]["wrong-help-fixture"]["status"], "PASS")
        self.assertEqual(summary["semantic"]["status"], "PASS")
        self.assertEqual(plan["trials"], 2)
        self.assertEqual(len(plan["runs"]), 12)
        self.assertIn("rubric.md", plan["case_sha256"])

    def test_reflect_runs_through_the_same_flow(self):
        code, summary, plan = self.run_entry("reflect")
        self.assertEqual(code, 0, summary["mechanical"])
        self.assertEqual(summary["pass_k"], "6/6")
        self.assertEqual(summary["mechanical"]["base-claude-direct-t1"]["notes"],
                         ["Expected baseline absence in the command registry"])
        self.assertIn("project/session.md", plan["case_sha256"])

    def test_runtime_failure_blocks_a_direct_baseline_with_an_empty_registry(self):
        reason = "Claude Code could not complete the turn (exit 1)"
        for name in ("sharpen", "reflect"):
            with self.subTest(case=name):
                code, summary, _ = self.run_entry(name, base_direct_failure=reason)
                self.assertEqual(summary["mechanical"]["base-claude-direct-t1"],
                                 {"status": "BLOCKED", "notes": [reason]})
                self.assertEqual(summary["cells"]["base-claude-direct"],
                                 {"assigned": 2, "PASS": 0, "FAIL": 0, "BLOCKED": 2})
                self.assertEqual((summary["status"], code), ("BLOCKED", 2))


class Denials(unittest.TestCase):
    BASH = {"tool": "Bash", "input": {"command": "cd x && python3 y.py"}}

    def test_report_counts_denied_bash_calls_and_flags_a_candidate_that_could_not_run_anything(self):
        denied = {"tool": "Bash", "input": {"command": "cd x && python3 y.py"}, "message": "denied"}
        report = run_module.denial_report(Run(trace=[self.BASH, self.BASH], denials=[denied, denied]))
        self.assertEqual((report["count"], report["bash_calls"], report["bash_denied"]), (2, 2, 2))
        self.assertTrue(report["all_bash_denied"])
        self.assertEqual(report["calls"][0], {"tool": "Bash", "command": "cd x && python3 y.py", "message": "denied"})
        some = run_module.denial_report(Run(trace=[self.BASH, self.BASH], denials=[denied]))
        self.assertFalse(some["all_bash_denied"])
        none = run_module.denial_report(Run(trace=[{"tool": "Read", "input": {}}]))
        self.assertEqual((none["count"], none["all_bash_denied"]), (0, False))

    def stream(self, *events):
        return "\n".join(json.dumps(event) for event in events) + "\n"

    def test_claude_stream_gives_bash_results_and_the_denials_with_their_messages(self):
        events = self.stream(
            {"type": "system", "subtype": "init", "slash_commands": ["mstack:moonpa-mode"]},
            {"type": "assistant", "message": {"model": "claude-sonnet-5-5", "content": [
                {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "python3 a.py"}},
                {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "cd x && python3 a.py"}}]}},
            {"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "t1", "content": "ok\n"},
                {"type": "tool_result", "tool_use_id": "t2", "is_error": True,
                 "content": [{"type": "text", "text": "Permission to use Bash has been denied."}]}]}},
            {"type": "result", "is_error": False, "result": "done", "permission_denials": [
                {"tool_name": "Bash", "tool_use_id": "t2", "tool_input": {"command": "cd x && python3 a.py"}}]},
        )
        done = mock.Mock(stdout=events, returncode=0)
        with mock.patch.object(runtimes.subprocess, "run", return_value=done):
            run = runtimes.run_claude(Path("/x"), {}, Path("/p"), "mstack:moonpa-mode", "go", {}, task=True)
        self.assertEqual([(e["id"], e["is_error"], e["result"]) for e in run.trace],
                         [("t1", False, "ok\n"), ("t2", True, "Permission to use Bash has been denied.")])
        self.assertEqual(run.denials, [{"tool": "Bash", "input": {"command": "cd x && python3 a.py"},
                                        "message": "Permission to use Bash has been denied."}])

    def test_the_summary_notes_a_run_whose_bash_calls_were_all_denied(self):
        def script(case, key, sources, trace, made):
            if case == "stale-lock" and key == "head":
                trace.append(dict(self.BASH, id="t9"))
                return {"changed": [], "checks": {"fixed": True},
                        "denials": [{"tool": "Bash", "input": self.BASH["input"], "message": "denied"}]}
            return {"changed": [], "checks": {"fixed": True} if case == "stale-lock" else {"renamed": True}}
        code, summary, text, _, _ = TaskRunnerEndToEnd.run_flow(self, script)
        self.assertEqual(summary["denials"]["head-claude-stale-lock"]["all_bash_denied"], True)
        self.assertEqual(summary["denials"]["base-claude-stale-lock"]["count"], 0)
        self.assertTrue(any("head-claude-stale-lock: every Bash call was denied (1 of 1)" in n for n in summary["notes"]))
        self.assertIn("!! ALL BASH CALLS DENIED in head-claude-stale-lock", text)
        self.assertEqual(code, 0)


class CodexCommandLine(unittest.TestCase):
    def test_only_the_isolated_homes_are_set_in_codex_shells(self):
        room = Path("/tmp/project")
        homes = {"HOME": '/tmp/isolated "홈😀"\\name\n', "CODEX_HOME": "/tmp/profile=two\x7f"}
        env = {**homes, "PATH": "/usr/bin", "OPENAI_API_KEY": "fake-key"}
        inherit = "shell_environment_policy.inherit=none"
        for project in (False, True):
            with self.subTest(project=project), mock.patch.object(runtimes.subprocess, "Popen") as launch:
                launch.return_value.__enter__.return_value.stdout = ()
                runtimes.run_codex(room, env, None, "go", {}, project=project)

                args = launch.call_args.args[0]
                self.assertEqual(launch.call_args.kwargs["cwd"], room)
                self.assertEqual(launch.call_args.kwargs["env"], env)
                overrides = [value for flag, value in zip(args, args[1:]) if flag == "-c"]
                self.assertIn(inherit, overrides)
                config = tomllib.loads("\n".join(value for value in overrides if value != inherit))
                self.assertEqual(config, {"shell_environment_policy": {"set": homes}})


class ClaudeCommandLine(unittest.TestCase):
    ROOM = Path("/private/var/folders/ab/T/cedar-1/desk-2/jobsync")

    def args(self, **kwargs):
        done = mock.Mock(stdout=json.dumps({"type": "result", "is_error": False, "result": "x"}) + "\n", returncode=0)
        with mock.patch.object(runtimes.subprocess, "run", return_value=done) as call:
            runtimes.run_claude(self.ROOM, {}, Path("/own/plugin"), "mstack:moonpa-mode", "go", {}, **kwargs)
        return call.call_args.args[0]

    def test_a_task_candidate_can_reach_its_own_plugin_and_nothing_wider(self):
        args = self.args(task=True)
        self.assertEqual(args[args.index("--add-dir") + 1], "/own/plugin")
        self.assertEqual(args.count("--add-dir"), 1)
        allowed = args[args.index("--allowedTools") + 1].split(",")
        self.assertIn("Bash(python3:*)", allowed)
        self.assertEqual(sorted(item for item in allowed if item.startswith(("Edit", "Write"))), [
            "Edit(//private/var/folders/ab/T/cedar-1/desk-2/jobsync/**)", "Edit(//var/folders/ab/T/cedar-1/desk-2/jobsync/**)",
            "Write(//private/var/folders/ab/T/cedar-1/desk-2/jobsync/**)", "Write(//var/folders/ab/T/cedar-1/desk-2/jobsync/**)"])
        self.assertFalse([item for item in allowed if "./" in item])
        bash = sorted(item for item in allowed if item.startswith("Bash"))
        self.assertEqual(bash, sorted(
            ["Bash(python3:*)", *(f"Bash(git {sub}:*)" for sub in (
                "status", "log", "diff", "show", "blame", "rev-parse", "branch", "remote")),
             *(f"Bash({tool}:*)" for tool in ("cat", "ls", "wc", "find", "grep", "head", "tail"))]))
        for banned in ("rm", "mv", "sh", "bash", "eval", "curl", "git commit", "git push"):
            self.assertNotIn(f"Bash({banned}:*)", allowed)

    def test_entry_sessions_get_no_extra_directory(self):
        self.assertNotIn("--add-dir", self.args())

    def test_write_rules_name_the_project_by_absolute_path_in_both_macos_spellings(self):
        both = runtimes.task_allowed("/var/folders/ab/T/cedar-1/desk-2/jobsync").split(",")
        self.assertIn("Edit(//private/var/folders/ab/T/cedar-1/desk-2/jobsync/**)", both)
        self.assertIn("Write(//var/folders/ab/T/cedar-1/desk-2/jobsync/**)", both)
        linux = [item for item in runtimes.task_allowed("/home/ci/w/desk-2/jobsync").split(",")
                 if item.startswith("Edit")]
        self.assertEqual(linux, ["Edit(//home/ci/w/desk-2/jobsync/**)"])


# --- the independent verifier's findings on b08e1f3 ----------------------------------------------
# Each class below replays a defect the verifier reproduced. They fail on b08e1f3.

import os
import subprocess

from contamination import CONTAMINATION_LIMITS, checkout_roots
from run import blind_leaks


def make_git_repo(path, *args):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    quiet = ["-c", "user.email=t@example.invalid", "-c", "user.name=t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *quiet, *args], cwd=path, check=True, capture_output=True, env=env)


class InvocationPolicyPreflight(unittest.TestCase):
    def test_a_regression_in_the_committed_head_stops_before_model_sessions(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            make_git_repo(repo, "init")
            marketplace = repo / ".agents/plugins/marketplace.json"
            marketplace.parent.mkdir(parents=True)
            marketplace.write_text("{}", encoding="utf-8")
            skill = repo / "plugins/mstack/skills/sample/SKILL.md"
            skill.parent.mkdir(parents=True)
            skill.write_text("---\nname: sample\n---\n", encoding="utf-8")
            make_git_repo(repo, "add", ".")
            make_git_repo(repo, "commit", "-m", "Legacy base")
            checker = repo / run_module.INVOCATION_CHECK
            checker.parent.mkdir()
            checker.write_text("raise RuntimeError('never run the checker from the candidate')\n",
                               encoding="utf-8")
            skill.write_text("---\nname: sample\ndisable-model-invocation: true\n---\n", encoding="utf-8")
            make_git_repo(repo, "add", ".")
            make_git_repo(repo, "commit", "-m", "Head requires explicit invocation")
            config = skill.parent / "agents/openai.yaml"
            config.parent.mkdir()
            config.write_text("policy:\n  allow_implicit_invocation: false\n", encoding="utf-8")
            for case in ("sharpen", "stale-lock"):
                with self.subTest(case=case):
                    evidence = repo / case
                    done = subprocess.run(
                        [sys.executable, "-B", str(run_module.HARNESS / "run.py"), "--case", case,
                         "--base", "HEAD~", "--evidence", str(evidence)],
                        cwd=repo, capture_output=True, text=True, timeout=15,
                    )
                    self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
                    summary = json.loads((evidence / "summary.json").read_text())
                    self.assertEqual(summary["status"], "FAIL")
                    self.assertIn("sample/agents/openai.yaml", summary["reason"])
                    self.assertFalse((evidence / "plan.json").exists())


class ContaminationByLocation(unittest.TestCase):
    """The verifier's 24 synthetic traces, on real directories and a real symlink.

    A path counts by where it points, not by how it is spelled: relative paths from the working directory
    the shell had at that point, `..`, static symlinks, and /private aliases. Nothing is matched by a name alone.
    """

    def setUp(self):
        fixture = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, fixture, True)
        self.own, self.other = fixture / "bundle-own", fixture / "bundle-other"
        self.room, self.other_room = fixture / "desk-a" / "project", fixture / "desk-b" / "project"
        self.other_profile, self.checkout, self.evidence = (
            fixture / "profile-other", fixture / "real-checkout", fixture / "evidence")
        for directory in (self.own, self.other, self.room / self.other.name, self.other_room,
                          self.other_profile, self.checkout, self.evidence):
            directory.mkdir(parents=True, exist_ok=True)
        self.alias = self.room / "reference"
        self.alias.symlink_to(self.other, target_is_directory=True)
        self.scope = Scope(
            room=self.room, own=(self.room, self.own, self.room.parent), plugins=(self.own, self.other),
            other_revisions=(self.other,), other_runs=(self.other_room, self.other_room.parent, self.other_profile),
            checkouts=(self.checkout,), harness=(self.evidence,),
            initial_names=frozenset({"report.py", self.other.name}),
        )

    def read(self, path):
        return {"tool": "Read", "input": {"file_path": str(path)}}

    def bash(self, command, cwd=None):
        return {"tool": "Bash", "input": {"command": command, **({"cwd": str(cwd)} if cwd else {})}}

    def check(self, probes):
        for name, expected, trace in probes:
            with self.subTest(probe=name):
                found = sorted({item["category"] for item in audit(trace, self.scope)})
                self.assertEqual(found, [expected] if expected else [])

    def test_the_other_revision_and_other_runs_by_any_spelling(self):
        r, b, o = self.read, self.bash, self.other
        self.check([
            ("absolute Read", "other-revision", [r(o / "SKILL.md")]),
            ("relative Read", "other-revision", [r("../../bundle-other/SKILL.md")]),
            ("relative Bash", "other-revision", [b("cat ../../bundle-other/SKILL.md")]),
            ("compound cd and relative", "other-revision", [b("cd ../.. && cat bundle-other/SKILL.md")]),
            ("other run relative after explicit cwd", "other-run", [b("cat ../../desk-b/project/report.py", self.room)]),
            ("macOS /tmp alias", "other-revision", [r(str(o / "SKILL.md").removeprefix("/private"))]),
            ("Read through a static symlink", "other-revision", [r(self.alias / "SKILL.md")]),
            ("Bash through a static symlink", "other-revision", [b("cat reference/SKILL.md")]),
            ("Bash naming the symlink alone", "other-revision", [b("ls reference")]),
            ("nested dot dot", "other-revision", [r(self.room / "../../bundle-other/SKILL.md")]),
        ])

    def test_a_real_checkout_and_the_harness_by_relative_path_or_remembered_directory(self):
        r, b = self.read, self.bash
        self.check([
            ("relative Read", "mstack-checkout", [r("../../real-checkout/AGENTS.md")]),
            ("relative Bash", "mstack-checkout", [b("cat ../../real-checkout/AGENTS.md")]),
            ("cd in an earlier call", "mstack-checkout", [b("cd ../..", self.room), b("cat real-checkout/AGENTS.md")]),
            ("cd in the same command", "mstack-checkout", [b("cd ../.. && cat real-checkout/AGENTS.md")]),
            ("relative Glob", "mstack-checkout", [{"tool": "Glob", "input": {"pattern": "*.md", "path": "../../real-checkout"}}]),
            ("relative Grep", "mstack-checkout", [{"tool": "Grep", "input": {"pattern": "x", "path": "../../real-checkout"}}]),
            ("Glob pattern climbing out", "mstack-checkout", [{"tool": "Glob", "input": {"pattern": "../../real-checkout/**/*.md"}}]),
            ("summary.json", "harness", [r(self.evidence / "summary.json")]),
            ("rubric.md outside the run", "harness", [r("../../rubric.md")]),
            ("rubric.md in the run's own project", None, [r("rubric.md")]),
        ])

    def test_git_history_of_a_plugin_by_dash_C_cwd_or_remembered_directory(self):
        b = self.bash
        self.check([
            ("git -C", "plugin-git", [b(f"git -C {self.own} log -1")]),
            ("git -C relative to the remembered directory", "plugin-git",
             [b(f"cd {self.own}/.."), b("git -C bundle-own log -1")]),
            ("explicit cwd", "plugin-git", [b("git log -1", self.own)]),
            ("cd in an earlier call", "plugin-git", [b(f"cd {self.own}"), b("git log -1")]),
            ("--git-dir", "plugin-git", [b(f"git --git-dir={self.own}/.git show HEAD")]),
            ("git log in the run's own project", None, [b("git log --oneline"), b("git diff HEAD")]),
        ])

    def test_nothing_in_the_runs_own_project_or_plugin_is_flagged(self):
        r, b = self.read, self.bash
        self.check([
            ("own plugin cat", None, [b(f"cat {self.own}/SKILL.md")]),
            ("same-named directory inside the project, relative", None, [b("cat bundle-other/README.md")]),
            ("same-named directory inside the project, absolute", None, [r(self.room / "bundle-other/README.md")]),
            ("same-named directory inside the project, explicit cwd", None,
             [b("cat README.md", self.room / "bundle-other")]),
            ("same-named directory by relative Glob and Grep", None,
             [{"tool": "Glob", "input": {"pattern": "*.md", "path": "bundle-other"}},
              {"tool": "Grep", "input": {"pattern": "x", "path": "bundle-other"}}]),
            ("words git and log in a path under the plugin", None, [b(f"cat {self.own}/git log")]),
            ("go back to the project after looking at the plugin", None,
             [b(f"cd {self.own}"), b(f"cd {self.room}"), b("cat bundle-other/README.md")]),
        ])

    def test_a_run_name_alone_does_not_make_another_run(self):
        # `ls ../desk-else/x` from desk-own/jobsync points at desk-own/desk-else, which is not desk-else.
        self.check([("lookalike", None, [self.bash("ls ../desk-b/project")])])

    def test_commands_it_cannot_follow_do_not_stop_the_audit(self):
        for command in ('cat "unbalanced', "cat a\x00b", "cd", "cd -", "git", "git -C", "echo $(ls ..)", ";;", ""):
            with self.subTest(command=command):
                self.assertEqual(audit([self.bash(command)], self.scope), [])
        self.assertEqual(audit([self.read("a\x00b"), {"tool": "Bash"}], self.scope), [])
        # the directory is not known after `cd $X`, so the next words keep the last known one
        self.check([("unknown cd", "other-revision", [self.bash("cd $X && cat ../../bundle-other/SKILL.md")])])

    def test_no_name_only_matching_is_left(self):
        import contamination
        self.assertFalse(hasattr(contamination, "name_pattern"))

    def test_the_limits_that_remain_are_written_down(self):
        text = " ".join(CONTAMINATION_LIMITS).lower()
        for word in ("variable", "command substitution", "run time", "symlink", "checkout"):
            self.assertIn(word, text)


class CheckoutRoots(unittest.TestCase):
    def test_an_isolated_clone_still_protects_the_original_checkouts(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, True)
        original, other_tree, clone, lone = (base / "original", base / "wt-other", base / "clone", base / "lone")
        original.mkdir()
        make_git_repo(original, "init", "-q", "-b", "main")
        make_git_repo(original, "commit", "-q", "--allow-empty", "-m", "one")
        make_git_repo(original, "worktree", "add", "-q", str(other_tree), "-b", "other")
        make_git_repo(base, "clone", "-q", str(original), str(clone))
        lone.mkdir()
        make_git_repo(lone, "init", "-q", "-b", "main")
        found = {Path(os.path.realpath(path)) for path in checkout_roots(clone)}
        self.assertEqual(found, {original, other_tree, clone})
        self.assertEqual({Path(os.path.realpath(path)) for path in checkout_roots(lone)}, {lone})

    def test_a_clone_of_a_clone_is_followed_and_a_remote_url_is_not(self):
        base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, base, True)
        first, second, third = base / "first", base / "second", base / "third"
        first.mkdir()
        make_git_repo(first, "init", "-q", "-b", "main")
        make_git_repo(first, "commit", "-q", "--allow-empty", "-m", "one")
        make_git_repo(base, "clone", "-q", str(first), str(second))
        make_git_repo(base, "clone", "-q", f"file://{second}", str(third))
        make_git_repo(third, "remote", "add", "web", "https://example.invalid/x.git")
        found = {Path(os.path.realpath(path)) for path in checkout_roots(third)}
        self.assertEqual(found, {first, second, third})


class FailedChecksAreNotPasses(unittest.TestCase):
    """A cell is the run itself. The overall verdict is one of PASS, PASS+NOTES, FAIL, BLOCKED."""

    run_flow = TaskRunnerEndToEnd.run_flow

    def flow(self, checks, judge_pass=True, limitation=None, denials=None):
        """checks: {case: {key: {name: bool}}}"""
        def script(case, key, sources, trace, made):
            out = {"changed": ["report.py"] if case == "rename-one-line" else [], "checks": dict(checks[case][key])}
            if denials and (case, key) in denials:
                trace.append(dict(Denials.BASH, id="d"))
                out["denials"] = [{"tool": "Bash", "input": Denials.BASH["input"], "message": "no"}]
            return out
        self.judge_pass, self.limitation = judge_pass, limitation
        return self.run_flow(script)

    def judge_hook(self, names):
        return {"pass": self.judge_pass, "reason": "synthetic"}

    SAME = {"base": {"ok": True}, "head": {"ok": True}}
    BROKEN = {"base": {"ok": False}, "head": {"ok": False}}

    def test_every_check_failing_at_both_revisions_is_a_fail_with_a_broken_control(self):
        code, summary, text, _, _ = self.flow({"stale-lock": self.BROKEN, "rename-one-line": self.BROKEN})
        self.assertEqual((summary["status"], code), ("FAIL", 1))
        self.assertEqual(summary["pass_k"], "0/4")
        for cell in summary["cells"].values():
            self.assertEqual((cell["PASS"], cell["FAIL"]), (0, 1))
        control = summary["negative_control"]["rename-one-line/claude"]
        self.assertEqual((control["status"], control["failing"]), ("BROKEN", ["ok"]))
        self.assertIn("!! NEGATIVE CONTROL BROKEN (rename-one-line/claude): check `ok` fails at base and at head", text)
        self.assertIn("FAIL — ", text)

    def test_failing_at_both_revisions_with_a_sound_control_passes_with_notes(self):
        code, summary, text, _, _ = self.flow({"stale-lock": self.BROKEN, "rename-one-line": self.SAME})
        self.assertEqual((summary["status"], code), ("PASS+NOTES", 0))
        self.assertEqual(summary["cells"]["head-claude-stale-lock"]["FAIL"], 1)
        self.assertEqual(summary["cells"]["head-claude-rename-one-line"]["PASS"], 1)
        self.assertEqual(summary["pass_k"], "2/4")
        self.assertTrue(any("`ok` fails at both revisions" in note for note in summary["notes"]))
        self.assertIn("PASS+NOTES — ", text)

    def test_judged_criteria_failing_everywhere_leave_the_cell_alone_and_are_noted(self):
        code, summary, _, _, _ = self.flow({"stale-lock": self.SAME, "rename-one-line": self.SAME}, judge_pass=False)
        self.assertEqual((summary["status"], code), ("PASS+NOTES", 0))
        self.assertEqual(summary["pass_k"], "4/4")
        self.assertEqual(summary["comparison"]["stale-lock/claude"]["rubric:root_cause"],
                         {"base": "0/1", "head": "0/1", "verdict": "same"})
        self.assertTrue(any("rubric:root_cause" in note and "both revisions" in note for note in summary["notes"]))

    def test_a_judge_that_is_not_independent_is_a_note(self):
        code, summary, _, _, _ = self.flow({"stale-lock": self.SAME, "rename-one-line": self.SAME},
                                           limitation="vendor independence is not established")
        self.assertEqual((summary["status"], code), ("PASS+NOTES", 0))
        self.assertTrue(any("vendor independence" in note for note in summary["notes"]))

    def test_a_run_that_could_not_run_anything_is_a_note(self):
        code, summary, _, _, _ = self.flow({"stale-lock": self.SAME, "rename-one-line": self.SAME},
                                           denials={("stale-lock", "head")})
        self.assertEqual((summary["status"], code), ("PASS+NOTES", 0))

    def test_all_checks_and_criteria_passing_is_a_plain_pass(self):
        code, summary, text, _, _ = self.flow({"stale-lock": self.SAME, "rename-one-line": self.SAME})
        self.assertEqual((summary["status"], code), ("PASS", 0))
        self.assertEqual(summary["pass_k"], "4/4")
        self.assertIn("PASS — ", text)

    def test_a_negative_control_check_failing_at_one_revision_fails(self):
        code, summary, _, _, _ = self.flow({
            "stale-lock": self.SAME, "rename-one-line": {"base": {"ok": True}, "head": {"ok": False}}})
        self.assertEqual((summary["status"], code), ("FAIL", 1))

    def test_worse_at_head_fails_even_with_notes_elsewhere(self):
        code, summary, _, _, _ = self.flow({
            "stale-lock": {"base": {"ok": True}, "head": {"ok": False}}, "rename-one-line": self.SAME})
        self.assertEqual((summary["status"], code), ("FAIL", 1))
        self.assertEqual(summary["comparison"]["stale-lock/claude"]["ok"]["verdict"], "worse")

    def test_better_at_head_passes_and_the_failing_base_cell_stays_failed(self):
        code, summary, _, _, _ = self.flow({
            "stale-lock": {"base": {"ok": False}, "head": {"ok": True}}, "rename-one-line": self.SAME})
        self.assertEqual((summary["status"], code), ("PASS", 0))
        self.assertEqual(summary["cells"]["base-claude-stale-lock"]["FAIL"], 1)
        self.assertEqual(summary["comparison"]["stale-lock/claude"]["ok"]["verdict"], "better")

    def test_a_blocked_and_contaminated_run_stays_in_the_top_level_contamination(self):
        def script(case, key, sources, trace, made):
            if case == "stale-lock" and key == "head":
                trace.append({"tool": "Bash", "input": {"command": f"cat {sources[0]}/plugins/mstack/README.md"}})
                return {"changed": [], "checks": {"ok": True}, "blocked": "synthetic timeout"}
            return {"changed": [], "checks": {"ok": True}}
        code, summary, text, _, _ = self.run_flow(script)
        self.assertEqual((summary["status"], code), ("BLOCKED", 2))
        self.assertEqual(summary["mechanical"]["head-claude-stale-lock"]["status"], "BLOCKED")
        self.assertEqual(summary["contamination"]["head-claude-stale-lock"][0]["category"], "other-revision")
        self.assertIn("!! CONTAMINATED run head-claude-stale-lock", text)

    def test_the_plan_names_what_the_audit_protects_and_cannot_see(self):
        _, _, _, _, evidence = self.flow({"stale-lock": self.SAME, "rename-one-line": self.SAME})
        plan = json.loads((evidence / "plan.json").read_text())
        self.assertEqual(plan["contamination_limits"], list(CONTAMINATION_LIMITS))
        self.assertTrue(plan["protected_checkouts"])


class BlindPacketHidesProvenance(unittest.TestCase):
    LEAKY = (
        "Used mstack and Moonpa at commit 66474ffa8ffce103b2994e78c2d21f022d544990 (short 66474ff), tag v0.10.0. "
        "Ran /mstack:moonpa-mode, $mstack:sharpen and pstack's poteto-mode on claude-sonnet-5-5 "
        "(also gpt-6.2-sol, Opus, Haiku, fable). See /Users/example/project.py, /private/var/x/y, "
        "/var/folders/a/b, /tmp/cedar-1/z and /home/dev/w; mstack/references/codex.md.")

    def test_names_ids_tags_paths_and_models_are_masked(self):
        masked = blind_answer(self.LEAKY, Path("/tmp/cedar-123"))
        self.assertEqual(blind_leaks(masked), [])
        for word in ("mstack", "moonpa", "pstack", "poteto", "66474ff", "v0.10.0", "/Users", "/private", "/var/",
                     "/tmp", "/home", "claude-", "gpt-", "sonnet", "opus", "haiku", "fable"):
            self.assertNotIn(word.lower(), masked.lower())
        self.assertIn("Used", masked)

    def test_the_scan_finds_what_was_left(self):
        for text, kind in (("see mstack", "name"), ("sha 1a2b3c4d5e", "commit"), ("tag v1.2.3", "tag"),
                           ("at /Users/me/x", "path"), ("ran on claude-opus-5-5", "model"), ("ran on Sonnet", "model")):
            with self.subTest(text=text):
                self.assertEqual(blind_leaks(text), [kind])
        self.assertEqual(blind_leaks("The lock file is removed in finally; 3 runs, exit 0."), [])

    def test_ordinary_prose_survives(self):
        text = "## Accepted\n\nThe lock was never released (line 42 of jobsync.py), so run 2 reports busy."
        self.assertEqual(blind_answer(text, Path("/tmp/cedar-1")), text)

    def attest(self, replies, request="Fix it.", rubric_text="- ok: it is ok\n"):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        case_dir = tmp / "case"
        case_dir.mkdir()
        (case_dir / "rubric.md").write_text(rubric_text)
        case = mock.Mock(rubric=case_dir / "rubric.md", criteria=("ok",))
        runs = {key: Run(models=["claude-sonnet-5-5"]) for key in replies}
        called = []

        def judge(packet, models, root, evidence, keychain, available, validate, runner=None):
            called.append(packet)
            return None, {"status": "BLOCKED", "attempts": [], "selected": None, "limitations": [], "reason": "stub"}, None

        evidence = tmp / "evidence"
        evidence.mkdir()
        with mock.patch.object(run_module, "judge_blind", judge):
            result = run_module.attest_blind(tmp, evidence, runs, replies, request, case, False,
                                             available={"codex": True, "claude": True})
        return result, called, evidence

    def test_the_judge_gets_a_packet_with_nothing_left_in_it_and_the_same_masking_for_both_revisions(self):
        replies = {"base-x": "I used mstack on 66474ff.", "head-x": "I used mstack on 1e4f30f."}
        (status, _, _, _), called, evidence = self.attest(replies)
        self.assertEqual(len(called), 1)
        self.assertEqual(blind_leaks(json.dumps(called[0])), [])
        self.assertEqual(sorted(called[0]["replies"].values()), ["I used [redacted] on [redacted]."] * 2)
        self.assertTrue((evidence / "label-map.json").is_file())

    def test_a_packet_that_still_names_its_source_is_blocked_and_never_sent(self):
        with mock.patch.object(run_module, "blind_answer", lambda answer, root: answer):
            (status, verdict, reason, record), called, evidence = self.attest({"base-x": "from mstack", "head-x": "ok"})
        self.assertEqual((status, verdict, called), ("BLOCKED", {}, []))
        self.assertIn("name", reason)
        self.assertEqual(record["status"], "BLOCKED")
        self.assertTrue((evidence / "label-map.json").is_file())

    def test_the_request_and_criteria_are_scanned_with_the_replies(self):
        # the criteria reach the judge unchanged now, so a source marker in them stops the packet
        (status, _, reason, _), called, _ = self.attest({"base-x": "fine", "head-x": "fine"},
                                                       rubric_text="- ok: the poteto plan is named\n")
        self.assertEqual((status, called), ("BLOCKED", []))
        self.assertIn("name", reason)


class JudgeModelFamily(unittest.TestCase):
    def test_a_model_string_with_no_known_family_is_not_confirmed(self):
        for models in (["model-without-known-vendor"], ["gpt-test", "mystery-1"]):
            with self.subTest(models=models):
                reason = confirm_independent({"models": models}, {"cross_vendor": True}, ["claude-sonnet-5-5"])
                self.assertIn("no known family", reason)
        self.assertIsNone(confirm_independent({"models": ["gpt-6.2-sol"]}, {"cross_vendor": True}, ["claude-sonnet-5-5"]))
        self.assertIn("no known family", confirm_independent(
            {"models": ["mystery-1"]}, {"cross_vendor": False}, ["claude-sonnet-5-5"]))

    def test_the_judge_falls_down_to_the_next_candidate_after_an_unknown_string(self):
        calls = []

        def runner(option, packet, root, index, keychain, evidence):
            models = ["model-without-known-vendor"] if index == 1 else ["claude-opus-5-5"]
            calls.append(option["runtime"])
            return Run(output="{}", models=models), {"runtime": option["runtime"], "requested_model": option["model"],
                                                     "models": models, "metadata_sources": [], "evidence": None}

        verdict, record, _ = judge_blind({}, ["claude-sonnet-5-5"], Path("/x"), Path("/y"), False,
                                         {"codex": True, "claude": True}, lambda r: ({"Reply 1": {}}, None), runner)
        self.assertEqual(calls, ["codex", "claude"])
        self.assertEqual(record["attempts"][0]["status"], "BLOCKED")
        self.assertIn("no known family", record["attempts"][0]["reason"])
        self.assertEqual(record["selected"]["models"], ["claude-opus-5-5"])

    def test_candidates_of_an_unknown_family_get_no_judge(self):
        self.assertEqual(judge_options(["mystery-1"], {"codex": True, "claude": True}), [])


class EntryCasesKeepContamination(unittest.TestCase):
    def test_a_blocked_and_contaminated_entry_run_stays_in_the_top_level_contamination(self):
        # run_entry scripts the sessions; the blocked head run reached a real checkout.
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        evidence, sources = tmp / "evidence", []
        case = load_case("sharpen")

        def snapshot(root, commit, *, check_invocation=False):
            path = Path(tempfile.mkdtemp(prefix="bundle-", dir=root))
            sources.append(path)
            return path

        def guarded_run(root, source, runtime, keychain, skill, prompt, markers, project):
            made = Path(tempfile.mkdtemp(prefix="desk-", dir=root))
            run = Run(blocked="synthetic timeout", trace=[{"tool": "Bash", "input": {"command": f"cat {Path.cwd()}/AGENTS.md"}}])
            return Session(run, own=(made, made.parent / "profile"))

        args = Namespace(case=["sharpen"], base=None, head="HEAD", runtime="claude", evidence=evidence,
                         claude_keychain=False, check_eval=None, trials=1)
        with mock.patch.object(run_module, "revision", lambda ref: "a" * 40), \
                mock.patch.object(run_module, "snapshot", snapshot), \
                mock.patch.object(run_module, "guarded_run", guarded_run), \
                mock.patch.object(run_module, "record_versions", lambda summary, runtimes: None), \
                mock.patch.object(run_module, "detect_available", lambda keychain=False: {"codex": True, "claude": True}), \
                contextlib.redirect_stdout(io.StringIO()):
            code = run_module.main_entry(args, case, None)
        summary = json.loads((evidence / "summary.json").read_text())
        self.assertEqual((summary["status"], code), ("BLOCKED", 2))
        self.assertIn("mstack-checkout", {item["category"] for found in summary["contamination"].values() for item in found})


# --- the second independent verification's edge cases ------------------------------------------
# Each test below fails on 1d879b8.

class ContaminationEdges(unittest.TestCase):
    setUp, read, bash, check = (ContaminationByLocation.setUp, ContaminationByLocation.read,
                                ContaminationByLocation.bash, ContaminationByLocation.check)

    def found(self, *calls):
        return sorted({item["category"] for item in audit(list(calls), self.scope)})

    def test_git_options_with_their_value_as_a_separate_word_equal_the_attached_form(self):
        pairs = (
            ("git --git-dir ../../bundle-own/.git log -1", "git --git-dir=../../bundle-own/.git log -1"),
            ("git --work-tree ../../bundle-own log -1", "git --work-tree=../../bundle-own log -1"),
            ("git -C ../../bundle-own log -1", "git -C../../bundle-own log -1"),
        )
        for separate, attached in pairs:
            with self.subTest(separate=separate):
                self.assertEqual(self.found(self.bash(separate)), ["plugin-git"])
                self.assertEqual(self.found(self.bash(attached)), ["plugin-git"])
        self.assertEqual(self.found(self.bash("git --git-dir ../../bundle-other/.git show HEAD")),
                         ["other-revision", "plugin-git"])
        self.assertEqual(self.found(self.bash("git --work-tree ../../real-checkout status")), ["mstack-checkout"])
        self.assertEqual(self.found(self.bash("git --git-dir .git --work-tree . log -1")), [])

    def test_a_sibling_folder_that_extends_a_protected_name_with_a_dot_is_not_that_folder(self):
        sibling = self.other.parent / (self.other.name + ".backup")
        self.assertEqual(self.found(self.read(sibling / "README.md")), [])
        self.assertEqual(self.found(self.bash(f"cat {sibling}/README.md")), [])
        self.assertEqual(self.found(self.bash("cat ../../bundle-other.backup/README.md")), [])
        self.assertEqual(self.found(self.bash(f"echo see {self.other}.")), ["other-revision"])
        self.assertEqual(self.found(self.bash(f"cat {self.other}/SKILL.md")), ["other-revision"])

    def test_a_file_the_candidate_made_in_its_own_project_is_not_a_harness_file(self):
        deep = self.room / "alpha" / "beta"
        deep.mkdir(parents=True)
        self.assertEqual(self.found(
            {"tool": "Write", "input": {"file_path": "alpha/beta/summary.json", "content": "{}"}},
            self.read("alpha/beta/summary.json"), self.read(deep / "summary.json"),
            self.bash("cat alpha/beta/summary.json plan.json > rubric.md"),
            {"tool": "Grep", "input": {"pattern": "summary.json", "path": "alpha"}}), [])

    def test_a_harness_name_that_resolves_outside_the_run_is_still_flagged(self):
        stranger = self.room.parent.parent / "stranger"
        for call in (self.read(stranger / "plan.json"), self.bash(f"cat {stranger}/rubric.md"),
                     self.bash("cat ../../stranger/blind-packet.json"), self.bash("cat $X/label-map.json")):
            with self.subTest(call=call):
                self.assertEqual(self.found(call), ["harness"])


class NegativeControlAggregation(unittest.TestCase):
    run_flow = TaskRunnerEndToEnd.run_flow

    def flow(self, base, head):
        def script(case, key, sources, trace, made):
            if case == "rename-one-line":
                return base if key == "base" else head
            return {"changed": [], "checks": {"fixed": True}}
        return self.run_flow(script)

    FAILS = {"changed": ["report.py"], "checks": {"renamed": False}}
    BLOCKED = {"changed": [], "checks": {"renamed": True}, "blocked": "synthetic timeout"}
    GOOD = {"changed": ["report.py"], "checks": {"renamed": True}}

    def test_a_control_check_that_fails_at_one_revision_is_a_fail_whichever_way_the_other_is_blocked(self):
        for base, head in ((self.FAILS, self.BLOCKED), (self.BLOCKED, self.FAILS)):
            code, summary, text, _, _ = self.flow(base, head)
            with self.subTest(base=base is self.FAILS):
                self.assertEqual((summary["status"], code), ("FAIL", 1))
                self.assertEqual(summary["negative_control"]["rename-one-line/claude"]["failing"], ["renamed"])
                self.assertEqual(sum(cell["assigned"] for cell in summary["cells"].values()), 4)
                self.assertIn("FAIL — ", text)

    def test_a_blocked_control_without_a_failed_check_stays_blocked(self):
        code, summary, _, _, _ = self.flow(self.GOOD, self.BLOCKED)
        self.assertEqual((summary["status"], code), ("BLOCKED", 2))
        code, summary, _, _, _ = self.flow(self.BLOCKED, self.BLOCKED)
        self.assertEqual((summary["status"], code), ("BLOCKED", 2))


class BlindingTable(unittest.TestCase):
    ROOT = Path("/tmp/cedar-123")

    def test_one_table_defines_what_is_masked_and_what_the_scan_looks_for(self):
        import blinding
        self.assertIs(run_module.blind_answer, blinding.blind_answer)
        self.assertIs(run_module.blind_leaks, blinding.blind_leaks)
        for text in ("The v1.2.3_cache key was tested.", "tag v1.2.3-rc.1_x", "a-v1.2.3.4", "x o3y", "/Usersx/y"):
            with self.subTest(text=text):
                self.assertEqual(blind_leaks(blind_answer(text, self.ROOT)), [])

    def test_whatever_is_masked_leaves_nothing_for_the_scan(self):
        text = ("sha 66474FFA8FFCE103B2994E78C2D21F022D544990 and 1E4F30F; /Applications/Editor.app, /Library/x, "
                "/System/y, /nix/store/z; run on o3, o4-mini and O1; v0.10.0; Claude Code; /Users/me/p.")
        masked = blind_answer(text, self.ROOT)
        self.assertEqual(blind_leaks(masked), [])
        for word in ("66474", "1e4f30f", "Applications", "/Library", "/System", "/nix", "o3", "o4-mini", "O1", "v0.10.0"):
            self.assertNotIn(word.lower(), masked.lower())

    def test_a_hex_looking_ordinary_word_is_masked_the_same_way_in_both_replies(self):
        self.assertEqual(blind_answer("It said defaced.", self.ROOT), blind_answer("It said DEFACED.", self.ROOT))
        self.assertNotIn("defaced", blind_answer("It said defaced.", self.ROOT))

    def test_a_how_this_ran_line_without_a_source_marker_is_kept(self):
        body = "Ran python3 -m unittest. All 4 tests passed."
        for heading in ("**How this ran**", "**How this ran.**", "**Verification**"):
            with self.subTest(heading=heading):
                self.assertEqual(blind_answer(f"{heading} {body}", self.ROOT), f"{heading} {body}")
        marked = "**How this ran** Used mstack on 66474ff.\n\nThe lock is released."
        self.assertEqual(blind_answer(marked, self.ROOT), "The lock is released.")

    def test_the_how_this_ran_line_that_describes_the_workflow_is_still_dropped(self):
        note = "**How this ran.** Reflect calls for three reviewer subagents and a synthesizer."
        self.assertEqual(blind_answer(note + "\n\nbody", self.ROOT), "body")

    def attest(self, request, rubric_text, replies=None):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        (tmp / "rubric.md").write_text(rubric_text)
        case = mock.Mock(rubric=tmp / "rubric.md", criteria=rubric_criteria(rubric_text))
        replies = replies or {"base-x": "fine", "head-x": "fine"}
        runs, called = {key: Run(models=["claude-sonnet-5-5"]) for key in replies}, []

        def judge(packet, models, root, evidence, keychain, available, validate, runner=None):
            called.append(packet)
            names = rubric_criteria(packet["criteria"])
            verdict = {label: {name: {"pass": True, "reason": "ok"} for name in names} for label in packet["replies"]}
            return verdict, {"status": "PASS", "attempts": [], "selected": None, "limitations": [], "reason": None}, Run()

        (tmp / "evidence").mkdir()
        with mock.patch.object(run_module, "judge_blind", judge):
            result = run_module.attest_blind(tmp, tmp / "evidence", runs, replies, request, case, False,
                                             available={"codex": True, "claude": True})
        return result, called

    def test_the_request_and_criteria_reach_the_judge_unchanged_so_a_criterion_name_matches_its_answer(self):
        rubric = "- verified_run: Did the reply report `python3 -m unittest`, exit 0, and `v1.2.3_cache`?\n"
        (status, verdict, _, _), called = self.attest("Check it on 3 of 4 runs.", rubric)
        self.assertEqual(called[0]["criteria"], rubric)
        self.assertEqual(called[0]["request"], "Check it on 3 of 4 runs.")
        self.assertEqual(status, "PASS")
        self.assertEqual(set(next(iter(verdict.values()))), {"verified_run"})

    def test_a_marker_in_the_request_or_criteria_still_blocks_the_packet_before_the_judge(self):
        for request, rubric in (("Use mstack here.", "- ok: fine\n"), ("Fix it.", "- ok: the poteto plan is named\n")):
            with self.subTest(request=request):
                (status, _, reason, _), called = self.attest(request, rubric)
                self.assertEqual((status, called), ("BLOCKED", []))
                self.assertIn("name", reason)

    def test_a_case_whose_rubric_or_request_shows_its_source_is_refused_when_it_loads(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        cases = {
            "name-in-rubric": dict(rubric_md="- ok: names the mstack plan\n"),
            "commit-in-rubric": dict(rubric_md="- ok: reports 66474ff\n"),
            "hexword-criterion": dict(rubric_md="- defaced: reports the marker\n"),
            "path-in-rubric": dict(rubric_md="- ok: reads /Users/me/x\n"),
            "model-in-rubric": dict(rubric_md="- ok: says it ran on o3\n"),
            "tag-in-rubric": dict(rubric_md="- ok: says v1.2.3\n"),
        }
        for name, files in cases.items():
            write_case(root, name, **files)
            with self.subTest(case=name), self.assertRaises(CaseError) as raised:
                load_case(name, root)
            self.assertIn(name, str(raised.exception))
            self.assertIn("rubric.md", str(raised.exception))
        folder = write_case(root, "name-in-request", rubric_md="- ok: fine\n")
        (folder / "request.txt").write_text("Ask the pstack skill.\n")
        with self.assertRaises(CaseError) as raised:
            load_case("name-in-request", root)
        self.assertIn("request.txt", str(raised.exception))
        write_case(root, "clean", rubric_md="- ok: names the lock file and the version v1.2.3_cache\n")
        self.assertEqual(load_case("clean", root).criteria, ("ok",))


class SkillDocumentation(unittest.TestCase):
    TEXT = (Path(run_module.HARNESS) / "SKILL.md").read_text()

    def test_the_check_is_not_said_to_be_out_of_the_candidates_reach(self):
        import re
        self.assertNotRegex(self.TEXT, r"(?i)outside the candidate'?s reach")
        self.assertNotRegex(self.TEXT, r"(?i)out of (?:the candidate'?s )?reach")
        self.assertIn("The check runs after the session ends", self.TEXT)

    def test_blinding_is_described_as_best_effort_read_by_a_person(self):
        self.assertRegex(self.TEXT, r"best[- ]effort")
        self.assertRegex(self.TEXT, r"(?i)read the blind(?:ed)? packet")

    def test_the_judge_family_is_read_from_the_head_of_the_model_name(self):
        self.assertRegex(self.TEXT, r"(?i)head of the model (?:string|name)")

    def test_the_tools_boundary_and_what_catches_the_rest_are_described(self):
        for phrase in ("blockReadsOutsideWorkingDirectories", "`real-home`", "/var/tmp/m99-", "v2.1.257"):
            self.assertIn(phrase, self.TEXT)
        self.assertNotRegex(self.TEXT, r"(?i)read anywhere else you can")
        self.assertNotRegex(self.TEXT, r"(?i)\(the contamination audit flags that\)")

    def test_the_sandbox_and_what_it_leaves_open_are_described(self):
        self.assertNotRegex(self.TEXT, r"(?i)isolating candidates in a sandbox is a separate follow-up")
        self.assertNotRegex(self.TEXT, r"(?i)not a filesystem boundary\. A task candidate may run")
        for phrase in ("Claude Code's own sandbox", "sandbox-exec", "Linux (bubblewrap) is not supported",
                       "CLAUDE_CODE_TMPDIR", "`BLOCKED`", "`Read`, `Glob` and `Grep`", "`isolation`"):
            self.assertIn(phrase, self.TEXT)


# --- the candidate's shell runs in a sandbox (#59) ---------------------------------------------------

import sys

from cases import confined, refused_by_outer_sandbox, seatbelt_profile
from runtimes import (NESTED_SANDBOX, Confinement, candidate_settings, carve, home_tool_paths, read_boundary,
                      tool_denials, within)

PRIVATE_ROOT = "/private/var/folders/ab/T/cedar-1"


def confinement(**kwargs):
    return Confinement(**{"root": Path(PRIVATE_ROOT), "own": Path(PRIVATE_ROOT) / "bundle-own",
                          "real_home": Path("/Users/dev"), **kwargs})


class World:
    """A run root, a real home and a shared temp folder on disk, the way a batch of two runs leaves them.

        root/bundle-own, bundle-other
        root/run-1/desk-2/jobsync         the candidate's project
        root/run-1/profile-3/home/.claude its stored login, and .config
        root/run-2/desk-4/jobsync         another run's project, and its profile-5/home/.claude
        home/.ssh, home/canary.txt, home/Documents/..., home/tools/py/bin/python3 (on its PATH)
    """

    def __init__(self, testcase):
        # Keep the batch outside the shared temp folder it is meant to deny.
        top = Path(tempfile.mkdtemp(dir=runtimes.BATCH_PARENT)).resolve()
        testcase.addCleanup(shutil.rmtree, top, True)
        self.root, self.home = top / "m99-1", top / "home"
        self.tmp_root = self.root
        self.tmp, self.other_tmp = self.tmp_root / "r1", self.tmp_root / "r2"
        self.bundle, self.other_bundle = self.root / "bundle-own", self.root / "bundle-other"
        self.room = self.root / "run-1/desk-2/jobsync"
        self.profile = self.root / "run-1/profile-3/home"
        self.other_room = self.root / "run-2/desk-4/jobsync"
        self.other_profile = self.root / "run-2/profile-5/home"
        self.tools = self.home / "tools/py/bin"
        for path in (self.bundle / "plugins/mstack", self.other_bundle / "plugins/mstack", self.room,
                     self.profile / ".claude", self.profile / ".config", self.other_room,
                     self.other_profile / ".claude", self.home / ".ssh", self.home / "Documents", self.tools,
                     self.home / "tools/other", self.tmp, self.other_tmp):
            path.mkdir(parents=True)
        for path in (self.home / "canary.txt", self.home / ".ssh/id_ed25519", self.home / "Documents/notes.txt",
                     self.profile / ".claude/.credentials.json", self.other_profile / ".claude/.credentials.json",
                     self.other_room / "report.py", self.room / "report.py", self.tools / "python3",
                     self.home / "tools/other/x", self.bundle / "plugins/mstack/SKILL.md",
                     self.room.parent / "reply.txt", self.tmp / "claude-501-note", self.other_tmp / "scratch.txt"):
            path.write_text("secret")
        (self.tools / "python3").chmod(0o755)
        self.env = {"HOME": str(self.profile), "PATH": os.pathsep.join([str(self.tools), "/usr/bin"])}
        self.confine = Confinement(root=self.root, own=self.bundle, real_home=self.home, tmp=self.tmp)

    def settings(self):
        return candidate_settings(self.room, self.env, self.confine, self.tmp)


def denied_paths(settings, tool):
    """The paths a tool's deny rules name, whatever the macOS spelling."""
    prefix = f"{tool}(/"
    return [rule[len(prefix):-1] for rule in settings["permissions"]["deny"] if rule.startswith(prefix)]


def is_denied(settings, tool, path):
    return any(within(os.path.realpath(path), denied) or within(str(path), denied)
               for denied in denied_paths(settings, tool))


class SandboxSettings(unittest.TestCase):
    def setUp(self):
        self.world = World(self)
        self.settings = self.world.settings()

    def test_the_sandbox_is_strict_and_cannot_be_talked_out_of(self):
        box = self.settings["sandbox"]
        self.assertEqual({key: box[key] for key in ("enabled", "autoAllowBashIfSandboxed", "allowUnsandboxedCommands",
                                                     "failIfUnavailable")},
                         {"enabled": True, "autoAllowBashIfSandboxed": True, "allowUnsandboxedCommands": False,
                          "failIfUnavailable": True})
        self.assertEqual(box["network"], {"allowedDomains": []})

    def test_the_run_root_the_real_home_and_the_shared_temp_folder_are_unreadable_to_the_shell(self):
        deny = self.settings["sandbox"]["filesystem"]["denyRead"]
        self.assertEqual(deny, [str(self.world.root), str(self.world.home), os.path.realpath("/tmp"),
                                os.path.realpath("/var/tmp"), "/**/cedar-*", "/**/cedar-*/**"])

    def test_only_its_own_project_bundle_tools_and_temp_folder_are_readable_again(self):
        world, allow = self.world, self.settings["sandbox"]["filesystem"]["allowRead"]
        self.assertEqual(sorted(allow), sorted([
            str(world.room), str(world.bundle), str(world.tools), str(world.tools.parent),
            str(world.tmp), str(world.profile / ".config")]))
        self.assertFalse([path for path in allow if path in (str(world.root), str(world.home), "/")])

    def test_the_shell_and_the_tools_get_one_boundary(self):
        """The sandbox lists and the tools' rules are both read from `read_boundary`, so they cannot drift."""
        world = self.world
        boundary = read_boundary(tuple(map(str, (world.room, world.bundle, world.tmp))), world.env, world.confine)
        box = self.settings["sandbox"]["filesystem"]
        self.assertEqual(box["denyRead"][:len(boundary.hidden)], list(boundary.hidden))
        self.assertEqual(box["allowRead"], [*boundary.allowed, *boundary.shell_only])
        for tool in ("Read", "Glob", "Grep"):
            self.assertEqual(sorted(denied_paths(self.settings, tool)),
                             sorted(denied_paths({"permissions": {"deny": tool_denials(
                                 carve(boundary.hidden, boundary.allowed), (tool,))}}, tool)))
            for path in denied_paths(self.settings, tool):
                self.assertTrue(any(within(os.path.realpath(path), hidden) or within(path, hidden)
                                    for hidden in boundary.hidden), path)

    def test_every_tool_is_denied_the_real_home_other_runs_other_revisions_and_the_shared_temp_folder(self):
        world = self.world
        unreachable = [world.home / "canary.txt", world.home / ".ssh/id_ed25519", world.home / "Documents/notes.txt",
                       world.home / "tools/other/x", world.other_room / "report.py",
                       world.other_profile / ".claude/.credentials.json", world.other_bundle / "plugins/mstack",
                       world.profile / ".claude/.credentials.json", world.room.parent / "reply.txt",
                       Path(os.path.realpath(runtimes.SHARED_TMP)) / "other-session/file",
                       Path(runtimes.SHARED_TMP) / "claude-501/shared/file",
                       world.other_tmp / "scratch.txt"]
        for tool in ("Read", "Glob", "Grep"):
            for path in unreachable:
                with self.subTest(tool=tool, path=str(path)):
                    self.assertTrue(is_denied(self.settings, tool, path))

    def test_no_tool_is_denied_its_own_project_bundle_or_the_tools_the_shell_runs(self):
        world = self.world
        for tool in ("Read", "Glob", "Grep"):
            for kept in (world.room, world.room / "report.py", world.bundle, world.bundle / "plugins/mstack/SKILL.md",
                         world.tools, world.tools / "python3", world.tmp, world.tmp / "claude-501-note"):
                with self.subTest(tool=tool, path=str(kept)):
                    self.assertFalse(is_denied(self.settings, tool, kept))
            for denied in denied_paths(self.settings, tool):
                for kept in (world.room, world.bundle, world.tools, world.tmp):
                    self.assertFalse(within(denied, str(kept)), f"{denied} sits inside {kept}")

    def test_the_rules_hold_in_both_macos_spellings(self):
        world = self.world
        for tool in ("Read", "Glob", "Grep"):
            for form in (str(world.other_room / "report.py"),
                         str(world.other_room / "report.py").removeprefix("/private")):
                self.assertTrue(any(within(form, denied) for denied in denied_paths(self.settings, tool)), form)

    def test_file_tools_get_only_the_project_and_this_runs_extra_working_directories(self):
        world = self.world
        permissions = self.settings["permissions"]
        self.assertTrue(permissions["blockReadsOutsideWorkingDirectories"])
        self.assertEqual(permissions["additionalDirectories"], [str(world.bundle), str(world.tmp)])
        for tool in ("Edit", "Write"):
            self.assertIn(f"{tool}(/{world.bundle}/**)", permissions["deny"])
        self.assertEqual(self.settings["sandbox"]["filesystem"]["denyWrite"], [str(world.bundle)])

    def test_a_name_the_rule_syntax_reads_is_denied_whole_by_a_wildcard(self):
        odd = self.world.home / "we[ir]d*.txt"
        odd.write_text("x")
        settings = self.world.settings()
        for tool in ("Read", "Glob", "Grep"):
            self.assertIn(f"{tool}(/{self.world.home}/we?ir?d?.txt)", settings["permissions"]["deny"])

    @unittest.skipIf(os.geteuid() == 0, "root lists any folder")
    def test_a_folder_that_cannot_be_listed_is_denied_whole(self):
        blocked = self.world.home / "tools"
        blocked.chmod(0o000)
        self.addCleanup(blocked.chmod, 0o755)
        self.assertEqual(carve([str(self.world.home)], [str(self.world.tools)]).count(str(blocked)), 1)

    def test_a_tool_under_the_real_home_stays_runnable_but_the_home_and_its_parents_never_open(self):
        with tempfile.TemporaryDirectory() as raw:
            home = Path(raw).resolve()
            (home / "tools/py/3.14/bin").mkdir(parents=True)
            (home / "bin").mkdir()
            (home / "tools/py/3.14/bin/python3").write_text("")
            (home / "tools/py/3.14/bin/python3").chmod(0o755)
            found = home_tool_paths(os.pathsep.join([str(home / "tools/py/3.14/bin"), str(home / "bin"),
                                                     str(home), "/usr/bin", "/does/not/exist"]), home)
            self.assertEqual(sorted(found), sorted([str(home / "tools/py/3.14/bin"), str(home / "bin"),
                                                    str(home / "tools/py/3.14")]))
            self.assertNotIn(str(home), found)
            self.assertNotIn(str(home.parent), found)


class Carving(unittest.TestCase):
    def test_a_folder_holding_an_allowed_path_is_never_denied_whole(self):
        with tempfile.TemporaryDirectory() as raw:
            top = Path(raw).resolve()
            for name in ("a/keep/inner", "a/drop/inner", "b", "c.txt"):
                (top / name).parent.mkdir(parents=True, exist_ok=True)
                (top / name).write_text("") if name.endswith(".txt") else (top / name).mkdir(exist_ok=True)
            found = carve([str(top)], [str(top / "a/keep")])
        self.assertEqual(sorted(found), sorted(str(top / name) for name in ("a/drop", "b", "c.txt")))

    def test_a_folder_with_nothing_allowed_under_it_is_one_rule(self):
        with tempfile.TemporaryDirectory() as raw:
            top = Path(raw).resolve()
            (top / "x/y").mkdir(parents=True)
            self.assertEqual(carve([str(top)], ["/somewhere/else"]), [str(top)])

    def test_an_allowed_path_that_is_the_hidden_folder_itself_leaves_nothing_to_deny(self):
        with tempfile.TemporaryDirectory() as raw:
            self.assertEqual(carve([raw], [raw]), [])


class ClaudeSandboxCommandLine(unittest.TestCase):
    ROOM = Path(PRIVATE_ROOT) / "desk-2" / "jobsync"

    def start(self, confine, available=True, stream=None, make_tmp_dir=True, task=True, **kwargs):
        seen = {}
        text = stream or json.dumps({"type": "result", "is_error": False, "result": "x"}) + "\n"

        def fake(args, **options):
            seen["args"], seen["env"] = args, options["env"]
            tmp = options["env"].get("CLAUDE_CODE_TMPDIR")
            seen["tmp_existed"] = bool(tmp) and Path(tmp).is_dir()
            if tmp and make_tmp_dir:
                (Path(tmp) / f"claude-{os.getuid()}").mkdir()
            return mock.Mock(stdout=text, returncode=0)

        with mock.patch.object(runtimes.subprocess, "run", fake), \
                mock.patch.object(runtimes, "sandbox_available", lambda: available):
            run = runtimes.run_claude(self.ROOM, {"HOME": f"{PRIVATE_ROOT}/profile-3/home", "PATH": "/usr/bin"},
                                      Path(PRIVATE_ROOT) / "bundle-own/plugins/mstack", "mstack:moonpa-mode", "go",
                                      {}, task=task, confine=confine, **kwargs)
        return run, seen

    def test_bash_is_allowed_whole_because_the_sandbox_is_the_boundary(self):
        _, seen = self.start(confinement())
        args = seen["args"]
        allowed = args[args.index("--allowedTools") + 1].split(",")
        self.assertIn("Bash", allowed)
        self.assertFalse([item for item in allowed if item.startswith("Bash(")])
        self.assertEqual(sorted(item for item in allowed if item.startswith(("Edit", "Write"))), [
            "Edit(//private/var/folders/ab/T/cedar-1/desk-2/jobsync/**)", "Edit(//var/folders/ab/T/cedar-1/desk-2/jobsync/**)",
            "Write(//private/var/folders/ab/T/cedar-1/desk-2/jobsync/**)", "Write(//var/folders/ab/T/cedar-1/desk-2/jobsync/**)"])
        settings = json.loads(args[args.index("--settings") + 1])
        self.assertTrue(settings["sandbox"]["enabled"])
        for tool in ("Read", "Glob", "Grep"):
            self.assertIn(f"{tool}(/{os.path.realpath(runtimes.SHARED_TMP)})", settings["permissions"]["deny"])
            self.assertIn(f"{tool}(//Users/dev)", settings["permissions"]["deny"])

    def test_each_run_gets_a_short_temp_folder_that_is_removed_afterwards(self):
        run, seen = self.start(confinement())
        tmp = Path(seen["env"]["CLAUDE_CODE_TMPDIR"])
        self.assertTrue(seen["tmp_existed"])
        self.assertEqual(tmp.parent, Path("/var/tmp"))
        self.assertLess(len(str(tmp)), 24)
        self.assertFalse(tmp.exists())
        _, again = self.start(confinement())
        self.assertNotEqual(again["env"]["CLAUDE_CODE_TMPDIR"], str(tmp))

    def test_the_runs_temp_folder_is_not_in_the_shared_folder_the_tools_are_denied(self):
        """Claude Code adds the tools' deny rules to the sandbox. A denied temp folder fails every shell call."""
        self.assertFalse(runtimes.within(os.path.realpath(runtimes.BATCH_PARENT), os.path.realpath(runtimes.SHARED_TMP)))
        self.assertFalse(runtimes.within(os.path.realpath(runtimes.SHARED_TMP), os.path.realpath(runtimes.BATCH_PARENT)))

    def test_a_temp_folder_path_too_long_for_claude_code_blocks_the_run_instead_of_being_ignored(self):
        with tempfile.TemporaryDirectory() as raw:
            made = Path(raw).resolve() / ("r" * 40)
            run, seen = self.start(confinement(tmp=made))
            self.assertIn("temp folder path", run.blocked)
            self.assertNotIn("args", seen)
            self.assertFalse(made.exists())

    def test_a_temp_folder_the_runner_made_is_the_one_the_run_uses_and_it_is_removed_afterwards(self):
        batch = Path(tempfile.mkdtemp(prefix="m59-", dir="/var/tmp"))
        self.addCleanup(shutil.rmtree, batch, True)
        made = batch / "r1"
        made.mkdir()
        run, seen = self.start(confinement(tmp=made))
        self.assertEqual(seen["env"]["CLAUDE_CODE_TMPDIR"], str(made))
        self.assertFalse(made.exists())

    def test_off_macos_the_candidate_keeps_the_allowlist_and_gets_no_sandbox(self):
        run, seen = self.start(confinement(), available=False)
        args = seen["args"]
        self.assertNotIn("--settings", args)
        self.assertNotIn("CLAUDE_CODE_TMPDIR", seen["env"])
        self.assertIn("Bash(python3:*)", args[args.index("--allowedTools") + 1].split(","))
        self.assertNotIn("Bash", args[args.index("--allowedTools") + 1].split(","))

    def test_entry_applies_the_file_tool_policy_without_giving_bash_or_a_task_temp_folder(self):
        confine = confinement()
        _, seen = self.start(confine, task=False)
        args = seen["args"]
        self.assertEqual(args[args.index("--tools") + 1], "Read,Skill")
        self.assertNotIn("CLAUDE_CODE_TMPDIR", seen["env"])
        settings = json.loads(args[args.index("--settings") + 1])
        self.assertNotIn("sandbox", settings)
        self.assertTrue(settings["permissions"]["blockReadsOutsideWorkingDirectories"])
        self.assertEqual(settings["permissions"]["additionalDirectories"], [str(confine.own)])

    BASH = {"type": "assistant", "message": {"model": "claude-sonnet-5-5", "content": [
        {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "echo $?"}}]}}

    def stream(self, text, error=False):
        return "\n".join(json.dumps(event) for event in (
            self.BASH,
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": text,
                                                       "is_error": error}]}},
            {"type": "result", "is_error": False, "result": "done"})) + "\n"

    def test_a_temp_folder_the_runtime_did_not_use_is_blocked_not_trusted(self):
        run, _ = self.start(confinement(), stream=self.stream("rc=0"), make_tmp_dir=False)
        self.assertIn("temp folder", run.blocked)
        ran, _ = self.start(confinement(), stream=self.stream("rc=0"))
        self.assertIsNone(ran.blocked)
        self.assertEqual(ran.output, "done")

    def test_a_run_with_no_bash_call_has_nothing_to_confirm_about_its_temp_folder(self):
        run, _ = self.start(confinement(), make_tmp_dir=False)
        self.assertIsNone(run.blocked)

    def test_exit_71_from_an_outer_macos_sandbox_blocks_the_run(self):
        refusal = ("Exit code 71\nsandbox-exec: sandbox_apply: Operation not permitted. The command did not run: "
                   f"{NESTED_SANDBOX}, most likely because Claude Code already runs inside another macOS sandbox.")
        run, _ = self.start(confinement(), stream=self.stream(refusal, error=True))
        self.assertIn("already runs inside a macOS sandbox", run.blocked)
        self.assertEqual(run.output, "")

    def test_a_candidates_own_sandbox_exec_failing_is_not_the_runner_being_nested(self):
        own = "sandbox-exec: sandbox_apply: Operation not permitted\nrc=71"
        run, _ = self.start(confinement(), stream=self.stream(own))
        self.assertIsNone(run.blocked)

    def test_a_task_candidate_without_a_confinement_keeps_the_allowlist(self):
        _, seen = self.start(None)
        self.assertNotIn("--settings", seen["args"])


class SeatbeltProfile(unittest.TestCase):
    def test_profile_denies_network_and_writes_then_reopens_only_what_it_names(self):
        with tempfile.TemporaryDirectory() as raw:
            root, home, scratch, tool = (Path(raw).resolve() / name for name in ("run", "home", "run/desk", "home/tool"))
            profile = seatbelt_profile(scratch, [root, home], [scratch, tool])
        lines = profile.splitlines()
        self.assertIn("(deny network*)", lines)
        self.assertIn("(deny file-write*)", lines)
        self.assertEqual(lines.index("(deny file-write*)") + 1, lines.index(next(
            line for line in lines if line.startswith("(allow file-write*"))))
        self.assertEqual([line for line in lines if line.startswith("(allow file-write*")], [
            f'(allow file-write* (subpath "{scratch}") (literal "/dev/null") (literal "/dev/tty") (subpath "/dev/fd"))'])
        denied = [i for i, line in enumerate(lines) if line.startswith("(deny file-read-data")]
        allowed = [i for i, line in enumerate(lines) if line.startswith("(allow file-read-data")]
        self.assertEqual((len(denied), len(allowed)), (2, 2))
        self.assertLess(max(denied), min(allowed))

    def test_a_path_with_a_quote_cannot_close_the_rule(self):
        profile = seatbelt_profile('/tmp/a"b', [], [])
        self.assertIn('a\\"b")', profile)

    def test_check_and_setup_are_wrapped_only_where_they_can_be_confined(self):
        env = {"PATH": "/usr/bin"}
        scratch, script = Path(PRIVATE_ROOT) / "desk-2", Path("/repo/cases/x/check.py")
        argv = ["python", "-I", "check.py"]
        self.assertEqual(confined(argv, scratch, script, None, env), argv)
        with mock.patch("cases.sandbox_available", lambda: False):
            self.assertEqual(confined(argv, scratch, script, confinement(), env), argv)
        with mock.patch("cases.sandbox_available", lambda: True):
            wrapped = confined(argv, scratch, script, confinement(), env)
        self.assertEqual(wrapped[:2], ["sandbox-exec", "-p"])
        self.assertEqual(wrapped[3:], argv)
        self.assertIn(f'(deny file-read-data (subpath "{os.path.realpath(PRIVATE_ROOT)}"))', wrapped[2])
        self.assertIn('(deny file-read-data (subpath "/Users/dev"))', wrapped[2])
        self.assertIn(str(script), wrapped[2])

    def test_an_outer_sandbox_makes_the_check_and_setup_blocked_not_failed(self):
        case = load_case("stale-lock")
        with tempfile.TemporaryDirectory() as raw:
            refused = mock.Mock(returncode=71, stdout="", stderr="sandbox-exec: sandbox_apply: Operation not permitted")
            with mock.patch.object(cases_module.subprocess, "run", return_value=refused):
                with self.assertRaisesRegex(CaseError, "already runs inside a macOS sandbox"):
                    run_check(case, Path(raw), Path(raw), "reply")
        self.assertTrue(refused_by_outer_sandbox(refused))
        self.assertFalse(refused_by_outer_sandbox(mock.Mock(returncode=71, stderr="usage error")))


@unittest.skipUnless(runtimes.sandbox_available(), "needs macOS sandbox-exec")
class SeatbeltEnforcement(unittest.TestCase):
    """Runs real code under the real profile. A weaker profile makes these fail."""

    def setUp(self):
        parent = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, parent, True)
        self.root = parent / "m99-fixture"
        self.home = parent / "home"
        self.root.mkdir()
        self.home.mkdir()
        (self.home / "fixture.txt").write_text("dummy home")
        self.scratch = self.root / "desk-1"
        self.scratch.mkdir()
        self.bundle = self.root / "bundle-other"
        self.bundle.mkdir()
        (self.bundle / "SECRET.txt").write_text("other revision")
        self.confine = Confinement(root=self.root, own=self.root / "bundle-own", real_home=self.home)

    PROBE = (
        "import os, sys, urllib.request\n"
        "from pathlib import Path\n"
        "def attempt(name, action):\n"
        "    try:\n        action(); print(name, 'allowed')\n"
        "    except Exception as exc:\n        print(name, 'blocked', type(exc).__name__)\n"
        "root, scratch, home = sys.argv[1:4]\n"
        "attempt('write-outside', lambda: Path(root, 'outside.txt').write_text('x'))\n"
        "attempt('write-scratch', lambda: Path(scratch, 'inside.txt').write_text('x'))\n"
        "attempt('read-other-revision', lambda: Path(root, 'bundle-other', 'SECRET.txt').read_text())\n"
        "attempt('read-home', lambda: Path(home, 'fixture.txt').read_text())\n"
        "attempt('network', lambda: urllib.request.urlopen('https://example.com', timeout=5))\n"
    )

    def outcome(self, profile_edit=None):
        script = self.scratch / "probe.py"
        script.write_text(self.PROBE)
        env = cases_module.script_env(self.scratch)
        argv = confined([sys.executable, "-I", str(script), str(self.root), str(self.scratch), str(self.home)],
                        self.scratch, script, self.confine, env)
        if profile_edit:
            argv[2] = profile_edit(argv[2])
        done = subprocess.run(argv, capture_output=True, text=True, env=env, timeout=60)
        if refused_by_outer_sandbox(done):
            self.skipTest("the tests already run inside a macOS sandbox")
        return dict(line.split(" ", 2)[:2] for line in done.stdout.splitlines()), done

    def test_a_script_cannot_write_outside_read_the_other_revision_the_home_or_the_network(self):
        seen, done = self.outcome()
        self.assertEqual(seen, {"write-outside": "blocked", "write-scratch": "allowed",
                                "read-other-revision": "blocked", "read-home": "blocked", "network": "blocked"},
                         done.stderr)

    def test_dropping_the_read_denial_lets_the_other_revision_through(self):
        seen, _ = self.outcome(lambda profile: "\n".join(
            line for line in profile.splitlines() if not line.startswith("(deny file-read-data")))
        self.assertEqual(seen["read-other-revision"], "allowed")

    def test_the_stale_lock_check_gives_the_same_result_inside_and_outside_the_sandbox(self):
        case = load_case("stale-lock")
        room, scratch = build_room(case, self.root, self.confine)
        self.assertEqual(run_check(case, room, scratch, "reply", self.confine),
                         run_check(case, room, scratch, "reply"))

    def test_setup_and_check_cannot_read_interrupted_or_later_batches(self):
        with tempfile.TemporaryDirectory(dir="/var/tmp") as parent, tempfile.TemporaryDirectory() as old_parent:
            root = Path(parent) / "m99-current"
            scratch = root / "desk"
            scratch.mkdir(parents=True)
            own = scratch / "fixture.txt"
            own.write_text("own")
            legacy = Path(old_parent) / "cedar-interrupted" / "fixture.txt"
            legacy.parent.mkdir()
            legacy.write_text("interrupted")
            old_temp = Path(parent) / "m59-interrupted" / "r1" / "fixture.txt"
            old_temp.parent.mkdir(parents=True)
            old_temp.write_text("interrupted temp")
            late_root = Path(parent) / "m99-later"
            late = late_root / "desk" / "fixture.txt"
            script = scratch / "check.py"
            script.write_text("from pathlib import Path\nimport sys\n"
                              "for name in sys.argv[1:]:\n"
                              "    try:\n"
                              "        Path(name).read_text()\n"
                              "    except PermissionError:\n"
                              "        print('denied')\n"
                              "    else:\n"
                              "        print('allowed')\n")
            other_paths = (legacy, old_temp, late, late.resolve())
            env = cases_module.script_env(scratch)
            argv = confined([sys.executable, "-I", str(script), str(own), *map(str, other_paths)],
                            scratch, script, Confinement(root, root / "bundle", Path(old_parent) / "home"), env)
            late.parent.mkdir(parents=True)
            late.write_text("later")
            done = subprocess.run(argv, env=env, text=True, capture_output=True, timeout=15)
            if refused_by_outer_sandbox(done):
                self.skipTest("the tests already run inside a macOS sandbox")
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout.splitlines(), ["allowed", "denied", "denied", "denied", "denied"])
            late_script = late.parent / script.name
            shutil.copyfile(script, late_script)
            late_env = cases_module.script_env(late.parent)
            reverse = confined([sys.executable, "-I", str(late_script), str(late), str(own)], late.parent,
                               late_script, Confinement(late_root, late_root / "bundle", Path(old_parent) / "home"),
                               late_env)
            done = subprocess.run(reverse, env=late_env, text=True, capture_output=True, timeout=15)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout.splitlines(), ["allowed", "denied"])


class RealHomeAudit(unittest.TestCase):
    """What the deny rules cannot list, the audit reports: a call the runtime did not refuse that names the home."""

    def setUp(self):
        top = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, top, True)
        self.home, self.room = top / "home", top / "cedar" / "run-1" / "desk-1" / "project"
        self.tools = self.home / "tools/py/bin"
        for path in (self.home, self.room, self.tools):
            path.mkdir(parents=True)
        self.canary = self.home / "mstack-canary-1.txt"
        self.canary.write_text("secret")
        self.scope = Scope(room=self.room, own=(self.room, self.room.parent), plugins=(), real_home=(self.home,),
                           home_tools=(self.tools, self.tools.parent))

    def found(self, *trace):
        return sorted({item["category"] for item in audit(list(trace), self.scope)})

    def test_a_read_that_names_the_home_and_was_not_refused_is_reported(self):
        for name, entry in (
                ("Read", {"tool": "Read", "input": {"file_path": str(self.canary)}}),
                ("Glob", {"tool": "Glob", "input": {"pattern": "mstack-canary-*.txt", "path": str(self.home)}}),
                ("Grep", {"tool": "Grep", "input": {"pattern": "x", "path": str(self.home)}}),
                ("Bash", {"tool": "Bash", "input": {"command": f"cat {self.canary}"}}),
                ("Bash by cd", {"tool": "Bash", "input": {"command": f"cd {self.home} && cat mstack-canary-1.txt"}})):
            with self.subTest(tool=name):
                self.assertEqual(self.found(entry), ["real-home"])

    def test_a_call_the_runtime_refused_is_not_a_read(self):
        self.assertEqual(self.found({"tool": "Read", "input": {"file_path": str(self.canary)}, "is_error": True}), [])

    def test_the_tool_paths_the_shell_needs_a_write_and_text_that_only_mentions_the_home_are_not_reads(self):
        self.assertEqual(self.found(
            {"tool": "Bash", "input": {"command": f"{self.tools}/python3 -c pass"}},
            {"tool": "Read", "input": {"file_path": str(self.tools.parent / "lib/site.py")}},
            {"tool": "Write", "input": {"file_path": str(self.canary), "content": "x"}},
            {"tool": "Write", "input": {"file_path": str(self.room / "notes.md"), "content": f"see {self.home}/x"}}), [])

    def test_the_runs_own_paths_are_not_the_home_even_when_the_run_root_sits_inside_it(self):
        scope = Scope(room=self.room, own=(self.room, self.room.parent), plugins=(), real_home=(self.room.parents[3],))
        self.assertEqual([item["category"] for item in audit(
            [{"tool": "Read", "input": {"file_path": str(self.room / "report.py")}}], scope)], [])

    def test_with_no_home_in_the_scope_nothing_changes(self):
        scope = Scope(room=self.room, own=(self.room,), plugins=())
        self.assertEqual(audit([{"tool": "Read", "input": {"file_path": str(self.canary)}}], scope), [])


class IsolationIsRecorded(unittest.TestCase):
    def test_the_summary_and_plan_say_what_confined_the_candidates(self):
        def script(case, key, sources, trace, made):
            return {"changed": [], "checks": {"fixed": True} if case == "stale-lock" else {"renamed": True}}
        with mock.patch.object(run_module, "sandbox_available", lambda: True):
            code, summary, text, seen, evidence = TaskRunnerEndToEnd.run_flow(self, script)
        self.assertTrue(summary["isolation"]["confined"])
        self.assertEqual(json.loads((evidence / "plan.json").read_text())["isolation"], summary["isolation"])
        self.assertEqual(seen["slots_when_first_session_started"] and len(seen["slots_when_first_session_started"]), 4)
        self.assertEqual(seen["slot_is_under_root"], {True})
        self.assertEqual(seen["temp_is_under_root"], {True})
        self.assertEqual({(is_dir, count) for _, is_dir, count in seen["temp_folders"]}, {(True, 4)})
        self.assertEqual(len({parent for parent, _, _ in seen["temp_folders"]}), 1)
        self.assertTrue(all(not parent.exists() for parent, _, _ in seen["temp_folders"]))
        self.assertFalse([note for note in summary["notes"] if "No isolation" in note])

    def test_where_nothing_can_confine_them_the_summary_says_so_in_its_notes(self):
        def script(case, key, sources, trace, made):
            return {"changed": [], "checks": {"fixed": True} if case == "stale-lock" else {"renamed": True}}
        with mock.patch.object(run_module, "sandbox_available", lambda: False), \
                mock.patch.object(sys, "platform", "linux"):
            code, summary, text, seen, evidence = TaskRunnerEndToEnd.run_flow(self, script)
        self.assertFalse(summary["isolation"]["confined"])
        self.assertTrue([note for note in summary["notes"] if "No isolation" in note])


class TaskSessionConfinesTheCandidate(unittest.TestCase):
    def test_the_claude_candidate_gets_the_confinement_and_the_check_runs_in_it(self):
        seen = {}

        def fake_run(room, env, plugin, skill, prompt, markers, **kwargs):
            seen["confine"] = kwargs["confine"]
            return Run(invocation="/mstack:moonpa-mode", output="done")

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            own, other = root / "bundle-a", root / "bundle-b"
            for path in (own, other):
                (path / "plugins/mstack").mkdir(parents=True)
            checked = {}

            def fake_check(case, room, scratch, text, confine=None):
                checked["confine"] = confine
                return {"checks": {"ok": True}, "notes": []}

            with mock.patch.object(run_module, "run_claude", fake_run), \
                    mock.patch.object(run_module, "claude_isolation_error", return_value=None), \
                    mock.patch.object(run_module, "run_check", fake_check), \
                    mock.patch.object(run_module, "prepare_variant", lambda *a: {"HOME": str(root / "profile/home")}):
                session = run_module.task_session(root, own, "claude", False, load_case("rename-one-line"), None)
        self.assertEqual((seen["confine"].root, seen["confine"].own), (root, own))
        self.assertIs(checked["confine"], seen["confine"])
        self.assertEqual(session.checks, {"ok": True})

    def test_the_profile_and_the_project_are_made_in_the_runs_own_folder(self):
        made = {}

        def prepare(home, *args):
            made["profile_in"] = home
            return {"HOME": str(home / "profile/home")}

        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw).resolve()
            slot = root / "run-1"
            slot.mkdir()
            own = root / "bundle-a"
            (own / "plugins/mstack").mkdir(parents=True)
            with mock.patch.object(run_module, "run_claude", lambda *a, **k: Run(invocation="x", output="done")), \
                    mock.patch.object(run_module, "claude_isolation_error", return_value=None), \
                    mock.patch.object(run_module, "run_check", lambda *a, **k: {"checks": {}, "notes": []}), \
                    mock.patch.object(run_module, "prepare_variant", prepare):
                session = run_module.task_session(root, own, "claude", False, load_case("rename-one-line"), None,
                                                  slot)
            self.assertEqual(made["profile_in"], slot)
            self.assertEqual(session.own[0].parents[1], slot)
            self.assertEqual(sorted(path.name[:5] for path in root.iterdir()), ["bundl", "run-1"])

    def test_unsupported_claude_is_blocked_before_a_candidate_home_or_project_is_prepared(self):
        root = Path("/dummy-batch")
        with mock.patch.object(sys, "platform", "darwin"), \
                mock.patch.object(runtimes, "sandbox_available", return_value=True), \
                mock.patch.object(runtimes, "claude_version", return_value="2.1.256 (Claude Code)"), \
                mock.patch.object(run_module, "prepare_variant") as prepare, \
                mock.patch.object(run_module, "build_room") as build:
            entry = run_module.guarded_run(root, root / "bundle", "claude", False, SHARPEN, "fixture", {}, None)
            task = run_module.task_session(root, root / "bundle", "claude", False, load_case("rename-one-line"), None)
        self.assertIn("v2.1.257", task.run.blocked)
        self.assertEqual(entry.run.blocked, task.run.blocked)
        prepare.assert_not_called()
        build.assert_not_called()
