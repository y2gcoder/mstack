import json
import unittest

from run import CASE, check_help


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
