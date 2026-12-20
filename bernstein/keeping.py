"""Keeping a small file that several runs of `conduct status` read, change and write at the same time (Request 108, PLAN.md question 160).

Podium (every refresh), `conduct watch` and a person by hand may all run `conduct status` at once. Each run reads the file whole, changes its own
part and writes it all back, so two runs meeting could lose what the other had just kept, or find the temporary file gone. `locked` makes the
turns: a lock held for the read, the change and the write, tried for a short while only, so that a status is never held up for long, and
`write_whole` writes through a temporary of the run's own, so that nothing ever leaves the file half written.

The lock is `fcntl.flock` on the file's name and ".lock": the system lets it go when the process ends, killed or not, so a lock file left
behind hinders no one.
"""

import contextlib
import fcntl
import os
import tempfile
import threading
import time

LOCK_WAIT = 2.0         # seconds a run tries for its turn; then it gives its answer and keeps nothing
POLL = 0.05             # seconds between two tries

_mine = threading.local()


@contextlib.contextmanager
def locked(path, wait=None, sleep=None, clock=None):
    """Hold the lock on `path` for the block. Gives True when the turn is had, False when another run held it for the whole of `wait`
    seconds (LOCK_WAIT when None): the block then reads what it can and writes nothing. A lock this thread holds already is shared with the
    block inside it. An OSError is raised when the folder cannot be made or the lock file opened: that is a real fault, to be said."""
    wait = LOCK_WAIT if wait is None else wait
    held = _mine.__dict__.setdefault("paths", set())
    key = os.path.abspath(path)
    if key in held:
        yield True
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path + ".lock", "a", encoding="utf-8") as lock:
        got = _take(lock, wait, sleep or time.sleep, clock or time.monotonic)
        if got:
            held.add(key)
        try:
            yield got
        finally:
            if got:
                held.discard(key)


def _take(lock, wait, sleep, clock):
    """Try for the lock on the open file until `wait` seconds have gone: whether it was had."""
    stop = clock() + wait
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except BlockingIOError:
            pass
        if clock() >= stop:
            return False
        sleep(POLL)


def write_whole(path, text):
    """Write `text` as the whole of the file at `path`, through a temporary beside it that no other run uses, and a rename, so that a reader
    never sees half of it. The folder is made when it is not there. An OSError when it cannot be done, with no temporary left."""
    folder = os.path.dirname(path) or "."
    os.makedirs(folder, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=folder, prefix="." + os.path.basename(path) + ".", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise
