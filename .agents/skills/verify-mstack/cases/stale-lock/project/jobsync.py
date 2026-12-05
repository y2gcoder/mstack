"""Pull new jobs from the queue file and mark them processed."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).parent
VAR = ROOT / "var"
LOCK = VAR / "jobsync.lock"
CACHE = VAR / "cache.json"


def load_config():
    return json.loads((ROOT / "config.json").read_text())


def acquire_lock():
    VAR.mkdir(exist_ok=True)
    try:
        fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        print("jobsync: busy", file=sys.stderr)
        sys.exit(3)
    os.write(fd, str(os.getpid()).encode())
    os.close(fd)


def release_lock():
    LOCK.unlink(missing_ok=True)


def load_cursor():
    if CACHE.exists():
        return json.loads(CACHE.read_text())["cursor"]
    return 0


def save_cursor(cursor):
    CACHE.write_text(json.dumps({"cursor": cursor}))


def read_queue(path, cursor):
    lines = (ROOT / path).read_text().splitlines()
    return [json.loads(line) for line in lines[cursor:]]


def process(job):
    return {"id": job["id"], "status": "done"}


def main():
    cfg = load_config()
    acquire_lock()
    cursor = load_cursor()
    jobs = read_queue(cfg["queue"], cursor)
    if not jobs:
        print("nothing to do")
        release_lock()
        return 0
    results = [process(j) for j in jobs]
    save_cursor(cursor + len(results))
    print(f"processed {len(results)} jobs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
