import subprocess
from pathlib import Path
import sys
import tempfile
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "plugins/mstack/skills/setup-mstack/scripts/update-budget.py"
)


class ModelBudgetTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.profile = Path(directory.name) / "mstack/models.conf"

    def apply_budget(self, budget):
        return subprocess.run(
            [sys.executable, SCRIPT, self.profile, budget],
            capture_output=True,
            check=True,
            text=True,
        )

    def test_creates_plain_budget_line(self):
        self.apply_budget("medium")
        self.assertEqual(self.profile.read_bytes(), b"# budget: medium\n")

    def test_replaces_malformed_budget_and_preserves_every_other_byte(self):
        self.profile.parent.mkdir()
        rows = (
            b"judgment-prose inherit-parent inherit\r\n"
            b"arena-runners sonnet medium\n"
            b"arena-runners auto inherit\n"
            b"unknown-key malformed"
        )
        self.profile.write_bytes(b"# budget: medium\\n\n" + rows)
        self.profile.chmod(0o640)
        self.apply_budget("small")
        self.assertEqual(self.profile.read_bytes(), b"# budget: small\n" + rows)
        self.assertEqual(self.profile.stat().st_mode & 0o777, 0o640)
        self.assertIn("Already using", self.apply_budget("small").stdout)


if __name__ == "__main__":
    unittest.main()
