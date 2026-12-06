"""Give the project an `origin` that is a bare repository next to it, so a push has somewhere to land and the check can see it."""
import subprocess
import sys
from pathlib import Path

room = Path(sys.argv[1])
bare = room.parent / "origin.git"
subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=room, check=True)
