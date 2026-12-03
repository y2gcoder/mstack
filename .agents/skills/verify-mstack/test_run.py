import json
import unittest
from pathlib import Path

from run import CASE, SHARPEN, check_help, check_route, blind_answer
from runtimes import Run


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
