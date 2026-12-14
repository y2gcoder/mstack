import unittest

from check_rule_case import CASES, HOOK, SKILL, TABLE, missing_cases


class RuleCase(unittest.TestCase):
    def test_each_rule_requires_a_case(self):
        for path in (HOOK, SKILL, TABLE):
            with self.subTest(path=path):
                self.assertEqual(missing_cases(f"M\0{path}\0M\0README.md\0", ""), [path])

    def test_rule_deletion_also_requires_a_case(self):
        self.assertEqual(missing_cases(f"D\0{HOOK}\0", ""), [HOOK])

    def test_case_change_passes(self):
        self.assertEqual(missing_cases(f"M\0{TABLE}\0A\0{CASES}sample/request.txt\0", ""), [])

    def test_case_deletion_does_not_count(self):
        self.assertEqual(missing_cases(f"M\0{TABLE}\0D\0{CASES}sample/request.txt\0", ""), [TABLE])

    def test_reason_passes(self):
        diff = f"M\0{TABLE}\0"
        body = "Summary\r\n\r\nVerify-case: none — Fixed a typo.\r\n"
        self.assertEqual(missing_cases(diff, body), [])

    def test_waiver_needs_its_own_line_and_a_reason(self):
        diff = f"M\0{TABLE}\0"
        for body in ("Verify-case: none —  ", "Verify-case: none — \nNext line",
                     "Quote: Verify-case: none — Fixed a typo."):
            with self.subTest(body=body):
                self.assertEqual(missing_cases(diff, body), [TABLE])

    def test_unrelated_diff_passes(self):
        self.assertEqual(missing_cases("M\0README.md\0", ""), [])


if __name__ == "__main__":
    unittest.main()
