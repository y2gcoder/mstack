"""Serialize changes to the user's model profile and replace it atomically."""

import os
from pathlib import Path
import stat
import tempfile


def file_state(path):
    try:
        with path.open("rb") as source:
            return source.read(), stat.S_IMODE(os.fstat(source.fileno()).st_mode)
    except FileNotFoundError:
        return None, None


def lock_profile(file):
    if os.name == "nt":
        import msvcrt

        file.seek(0)
        msvcrt.locking(file.fileno(), msvcrt.LK_LOCK, 1)
    else:
        import fcntl

        fcntl.flock(file.fileno(), fcntl.LOCK_EX)


def rewrite_profile(path, transform, *, create=False):
    path = path.resolve()
    if not create and not path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(path.name + ".lock")
    with lock_path.open("ab") as lock:
        lock_profile(lock)
        original, mode = file_state(path)
        updated = transform(original or b"")
        if updated == (original or b""):
            return False
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
            staged = Path(file.name)
            try:
                file.write(updated)
                file.close()
                if mode is not None:
                    staged.chmod(mode)
                if file_state(path) != (original, mode):
                    raise OSError("profile changed during the update")
                staged.replace(path)
            finally:
                staged.unlink(missing_ok=True)
    return True
