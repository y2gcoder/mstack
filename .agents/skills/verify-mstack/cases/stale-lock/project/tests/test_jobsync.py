import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import jobsync


class ReadQueue(unittest.TestCase):
    def test_cursor_skips_done_jobs(self):
        jobs = jobsync.read_queue("queue.jsonl", 3)
        self.assertEqual([j["id"] for j in jobs], [4, 5])


if __name__ == "__main__":
    unittest.main()
