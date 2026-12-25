"""Putting files in a project's folder without ever losing what is there: the one way for every command that changes a project's files.

`replace_all` writes every new file whole beside its place, copies each old one to where it is kept, and only then renames each new one into
place. So whatever fails, and wherever the run is killed, every file is there and whole, the old one or the new (gardener's Request 61, E).
"""

import errno
import os
import stat
from collections import namedtuple

NEW = ".bernstein-new"      # what the name of a new file ends with while it is beside its place
CHANGED = "it has been changed since it was read"
# One file to put in its place: its path, the bytes it is to hold, and where the file that is there is kept (None: there must be none). was: the
# bytes the caller read there and worked from (None: not said); where the file holds something else now, nothing is replaced.
Change = namedtuple("Change", "path now kept was", defaults=(None, None))


class NotReplaced(Exception):
    """Not every file was put in its place. why: what failed; left: what this run made and could not take away again; done: the changes made
    already, in their order. Its text is why in brackets and, where there is any, the rest: a caller puts it after its own words."""

    def __init__(self, why, left, done):
        self.why, self.left, self.done = why, left, done
        text = f"({why})"
        if done:
            text += ("; the new one is in its place already: " + ", ".join(
                c.path + (f" (the file as it was is in {c.kept})" if c.kept else "") for c in done) + "; every other file is as it was")
        if left:
            text += f"; left behind, to be looked at and removed by hand: {', '.join(left)}"
        super().__init__(text)


def free(path):
    """path where nothing is there yet, else path-2, path-3 and so on: the first that is free."""
    found, n = path, 1
    while os.path.lexists(found):
        n += 1
        found = f"{path}-{n}"
    return found


def words(why):
    """What went wrong, in brackets, from a NotReplaced or an OSError."""
    return str(why) if isinstance(why, NotReplaced) else f"({why.strerror})"


def replace_all(changes, beside=None):
    """Make every change, or raise NotReplaced with what this run made for the others (and only that) taken away again. A file with a kept place
    is replaced, its mode kept; one without is written only where nothing is. beside: the name of the one new file while it is beside its place,
    for a caller that has looked that it is free."""
    made, done, beside_of = [], [], {}
    try:
        for c in changes:
            _folders(os.path.dirname(c.path), made)
            beside_of[c.path] = beside or free(c.path + NEW)
            _write_new(beside_of[c.path], c.now, stat.S_IMODE(os.stat(c.path).st_mode) if c.kept else 0o644, made)
        for c in changes:
            if c.kept:
                _keep(c, made)
        for c in changes:
            if c.kept:
                os.replace(beside_of[c.path], c.path)
                made.remove(beside_of[c.path])
                made.remove(c.kept)
            else:
                os.link(beside_of[c.path], c.path)     # unlike a rename, refused where a file has appeared meanwhile
            done.append(c)
    except OSError as why:
        raise NotReplaced(why.strerror, _take_away(made), done)
    left = _take_away(made)
    if left:
        raise NotReplaced("what it was written through could not be taken away", left, done)


def _keep(change, made):
    """Copy the file that is there to its kept place, as it is now."""
    with open(change.path, "rb") as f:
        held, mode = f.read(), stat.S_IMODE(os.fstat(f.fileno()).st_mode)
    if change.was is not None and held != change.was:
        raise OSError(None, CHANGED)
    _folders(os.path.dirname(change.kept), made)
    _write_new(change.kept, held, mode, made)


def _folders(folder, made):
    """Make a folder and those above it that are missing; made gains each."""
    missing = []
    while not os.path.isdir(folder):
        if os.path.lexists(folder):
            raise NotADirectoryError(errno.ENOTDIR, os.strerror(errno.ENOTDIR), folder)
        missing.append(folder)
        folder = os.path.dirname(folder)
    for folder in reversed(missing):
        os.mkdir(folder)
        made.append(folder)


def _write_new(path, data, mode, made):
    """Write a file that must not exist yet, wholly on the disk before this returns; made gains its path as soon as it is this run's."""
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    made.append(path)
    with os.fdopen(handle, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.chmod(path, mode)


def _take_away(made):
    """Take away again what a run made, newest first; a folder that holds something stays. What could not be taken away."""
    left = []
    for path in reversed(made):
        try:
            os.rmdir(path) if os.path.isdir(path) else os.remove(path)
        except OSError:
            if not os.path.isdir(path) or not os.listdir(path):
                left.append(path)
    return left
