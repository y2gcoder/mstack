import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "plugins/mstack/skills/mstack/scripts/codex-session-history.py"
)


class CodexSessionHistoryTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.workspace = self.root / "project's workspace"
        self.neighbor = self.root / "project's workspace-other"
        self.workspace.mkdir()
        self.neighbor.mkdir()
        with closing(sqlite3.connect(self.root / "state_5.sqlite")) as state, state:
            state.execute(
                """CREATE TABLE threads (
                   id, cwd, updated_at, archived, source, preview, name,
                   attached_thread_parent_id, history_mode)"""
            )
            state.executemany(
                "INSERT INTO threads VALUES (?, ?, ?, 0, ?, ?, NULL, NULL, 'paginated')",
                [
                    ("current", str(self.workspace), 100, "cli", "local"),
                    ("older", str(self.workspace), 10, "vscode", "old"),
                    ("neighbor", str(self.neighbor), 110, "cli", "outside"),
                    ("automation", str(self.workspace), 120, "exec", "automation"),
                ],
            )
        with closing(sqlite3.connect(self.root / "thread_history_1.sqlite")) as history, history:
            history.execute(
                "CREATE TABLE thread_items (thread_id, turn_id, item_type, item_json, rollout_ordinal)"
            )
            for thread, text in (("current", "local decision"), ("neighbor", "outside decision")):
                item = {"type": "agentMessage", "text": text}
                history.execute(
                    "INSERT INTO thread_items VALUES (?, 'turn', 'agentMessage', ?, 0)",
                    (thread, json.dumps(item)),
                )

    def lookup(self, *args):
        return subprocess.run(
            [
                sys.executable, str(SCRIPT), "--sqlite-home", str(self.root),
                "--cwd", str(self.workspace), *args,
            ],
            text=True, capture_output=True, check=False,
        )

    def test_lists_only_recent_interactive_workspace_threads(self):
        result = self.lookup("--since", "50")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([row["id"] for row in json.loads(result.stdout)], ["current"])

    def test_checks_thread_scope_again_before_reading_messages(self):
        allowed = self.lookup("--thread", "current", "--since", "50")
        self.assertEqual(allowed.returncode, 0, allowed.stderr)
        self.assertEqual(json.loads(allowed.stdout)[0]["text"], "local decision")
        for thread in ("neighbor", "older", "automation"):
            with self.subTest(thread=thread):
                denied = self.lookup("--thread", thread, "--since", "50")
                self.assertEqual(denied.returncode, 1)
                self.assertEqual(denied.stdout, "")

    def test_does_not_create_a_missing_index(self):
        index = self.root / "state_5.sqlite"
        index.unlink()
        result = self.lookup()
        self.assertEqual(result.returncode, 1)
        self.assertFalse(index.exists())
