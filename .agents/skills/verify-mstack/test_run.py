import json
import unittest

from run import CASE, SHARPEN, check_help, check_route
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
