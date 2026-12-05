import unittest
from pathlib import Path

import tally

SAMPLE = Path(__file__).resolve().parent.parent / "sample" / "expenses.txt"


class TallyTest(unittest.TestCase):
    def test_text_total(self):
        self.assertIn("total: 55.20", tally.to_text(tally.parse(SAMPLE)))

    def test_csv_has_a_header(self):
        self.assertTrue(tally.to_csv(tally.parse(SAMPLE)).startswith("date,amount,memo\n"))


if __name__ == "__main__":
    unittest.main()
