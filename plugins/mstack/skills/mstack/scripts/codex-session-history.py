#!/usr/bin/env python3
"""Read workspace-scoped Codex session history without starting App Server."""

import argparse
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path


INTERACTIVE_THREADS = """
    cwd = ? AND archived = 0 AND preview <> ''
    AND source IN ('cli', 'vscode', '{"custom":"atlas"}', '{"custom":"chatgpt"}')
    AND attached_thread_parent_id IS NULL
    AND updated_at >= ?
"""


def open_readonly(path):
    connection = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    return closing(connection)


def chat_message(row):
    item = json.loads(row["item_json"])
    if item["type"] == "userMessage":
        text = "\n".join(part["text"] for part in item["content"] if part["type"] == "text")
    else:
        text = item["text"]
    return {"turn_id": row["turn_id"], "role": item["type"], "text": text}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cwd", type=Path, required=True)
    parser.add_argument("--since", type=int, default=0, help="Oldest session update, in Unix seconds")
    parser.add_argument("--thread", help="List messages for this thread after checking its scope")
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--sqlite-home", type=Path)
    args = parser.parse_args()
    if not args.cwd.is_absolute() or not args.cwd.is_dir():
        parser.error("--cwd must name an existing absolute directory")
    if args.since < 0 or not 1 <= args.limit <= 200 or args.offset < 0:
        parser.error("use a nonnegative cutoff and offset, and a limit between 1 and 200")

    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    sqlite_home = args.sqlite_home or Path(os.environ.get("CODEX_SQLITE_HOME") or home)
    scope = (str(args.cwd.resolve()), args.since)

    with open_readonly(sqlite_home / "state_5.sqlite") as state:
        if args.thread is None:
            rows = state.execute(
                f"""SELECT id, cwd, updated_at, NULLIF(name, '') AS name, preview
                    FROM threads WHERE {INTERACTIVE_THREADS}
                    ORDER BY updated_at DESC, id DESC LIMIT ? OFFSET ?""",
                (*scope, args.limit, args.offset),
            )
            print(json.dumps([dict(row) for row in rows]))
            return
        thread = state.execute(
            f"""SELECT history_mode FROM threads WHERE {INTERACTIVE_THREADS} AND id = ?""",
            (*scope, args.thread),
        ).fetchone()
        if thread is None:
            sys.exit("The thread is outside the requested scope or absent from the index.")
        if thread["history_mode"] != "paginated":
            sys.exit("Read-only lookup does not support this thread's history format.")

    with open_readonly(sqlite_home / "thread_history_1.sqlite") as history:
        rows = history.execute(
            """SELECT turn_id, item_json
               FROM thread_items
               WHERE thread_id = ? AND item_type IN ('userMessage', 'agentMessage')
               ORDER BY rollout_ordinal LIMIT ? OFFSET ?""",
            (args.thread, args.limit, args.offset),
        )
        print(json.dumps([chat_message(row) for row in rows]))


if __name__ == "__main__":
    try:
        main()
    except (sqlite3.Error, OSError, ValueError):
        sys.exit("Codex session history is unavailable. Check the SQLite directory and format.")
