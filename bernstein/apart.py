"""conduct run apart from podium: an action sent from its pages goes on to its end when podium is stopped (gardener's Request 61, G, p4).

`begin` starts conduct in a session of its own, so that a Ctrl-C or a closed window meant for podium does not reach it, and with its output
going to a small file, which outlives podium where a pipe does not. `lines` reads that file as it grows. The file is taken away when the run
has ended (`drop`); one that a stopped podium left is found by `left` at the next start.

The file's first line is podium's own, a JSON object that says what the file is, the action, when it began and the number of its process. A file
is taken for podium's by that line and never by its name alone, and the run for ended only where that process is gone, or is another now. The
podium that reads a file holds a lock on it, which goes with that podium: so a file is never cleared while the run is still being recorded.
"""

import contextlib
import fcntl
import json
import os
import re
import subprocess
import tempfile
from collections import namedtuple

from bernstein import watches

EVERY = 0.5                 # seconds between two looks at the file while conduct runs; its end is seen at once
NAME, END = "podium-run-", ".txt"
WHAT = "what a conduct that podium started prints"
STDIN = "/dev/stdin"        # how conduct is told to read a file it is given as its standard input
FIRST_LIMIT = 65536         # bytes read of a first line
PROCESS_WIDTH = 10          # the process number is known only once conduct runs, so its place in the first line is kept for it

Run = namedtuple("Run", "proc path reader")                 # reader: the file, open for reading, after its first line
Left = namedtuple("Left", "path argv begun process")        # process: None where podium was killed before it could write it


class NotBegun(Exception):
    """conduct was not started; its text says why."""


def begin(popen, conduct, argv, env, folder, now, given=None):
    """The Run of conduct with these arguments, started by popen, what it prints in a new file in folder. given: the text it is to read from STDIN."""
    what = json.dumps({"podium": WHAT, "argv": argv, "begun": f"{now:%Y-%m-%dT%H:%M:%SZ}"})[:-1] + ', "process": '
    fd, path, reader = _new_file(folder, (what + "null".rjust(PROCESS_WIDTH) + "}\n").encode())
    try:
        with _input(given) as stdin:
            proc = popen([conduct, *argv], env=dict(env, PYTHONUNBUFFERED="1"), stdin=stdin, stdout=fd, stderr=subprocess.STDOUT,
                         start_new_session=True)
        with contextlib.suppress(OSError):          # conduct runs: without its number the run is known by its command alone (goes_on)
            os.pwrite(fd, str(proc.pid).rjust(PROCESS_WIDTH).encode(), len(what))
    except (OSError, ValueError) as why:           # ValueError: a text that no program can be given
        clear(path)
        reader.close()
        raise NotBegun(f"{conduct} could not be run ({getattr(why, 'strerror', None) or why})")
    finally:
        os.close(fd)
    return Run(proc, path, reader)


def _input(given):
    """What conduct's standard input is to be: a file with no name that holds the text given, so that no copy of it is ever left, or nothing."""
    if given is None:
        return contextlib.nullcontext(subprocess.DEVNULL)
    held = tempfile.TemporaryFile()  # noqa: SIM115 - begin closes it once conduct has its own hold on it
    held.write(given.encode())
    held.seek(0)
    return held


def _new_file(folder, first):
    """(its descriptor, its path, the file open for reading) of a new file in folder that holds the line first, all of it read. The reader is
    locked for as long as it is open, which says that a podium is reading it (taken)."""
    fd = path = reader = None
    try:
        os.makedirs(folder, exist_ok=True)
        fd, path = tempfile.mkstemp(prefix=NAME, suffix=END, dir=folder)
        reader = open(path, "rb")  # noqa: SIM115 - read for as long as conduct runs; drop closes it
        fcntl.flock(reader, fcntl.LOCK_EX | fcntl.LOCK_NB)
        os.write(fd, first)
        reader.readline()
    except OSError as why:
        if path:
            os.close(fd)
            clear(path)
        if reader:
            reader.close()
        raise NotBegun(f"nothing was run: what conduct prints is kept in a file in {folder}, and it could not be made ({why.strerror})")
    return fd, path, reader


def lines(run, every=EVERY):
    """Each line conduct prints, once it is whole, until conduct has ended; the last one even without its end."""
    part, ended = b"", False
    while not ended:
        try:
            run.proc.wait(timeout=every)
            ended = True
        except subprocess.TimeoutExpired:
            pass
        *whole, part = (part + run.reader.read()).split(b"\n")
        for line in whole:
            yield line.decode("utf-8", "replace") + "\n"
    if part:
        yield part.decode("utf-8", "replace")


def drop(run):
    """Take away the file of a run that has ended. One that cannot be is cleared at podium's next start."""
    clear(run.path)
    run.reader.close()


def clear(path):
    """Take a file away: whether it is gone."""
    try:
        os.unlink(path)
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


def left(folder):
    """[Left] for the files in folder that are podium's by their name and their first line."""
    try:
        names = sorted(n for n in os.listdir(folder) if n.startswith(NAME) and n.endswith(END))
    except OSError:
        return []
    return [found for found in (_left(os.path.join(folder, name)) for name in names) if found]


def _left(path):
    """The Left of one file, or None where it is not one of podium's."""
    if os.path.islink(path) or not os.path.isfile(path):
        return None
    try:
        with open(path, "rb") as f:
            first = json.loads(f.readline(FIRST_LIMIT))
    except (OSError, ValueError):
        return None
    if not isinstance(first, dict) or first.get("podium") != WHAT:
        return None
    argv, begun, process = first.get("argv"), first.get("begun"), first.get("process")
    if not (isinstance(argv, list) and len(argv) > 1 and all(isinstance(a, str) for a in argv) and isinstance(begun, str)
            and (process is None or type(process) is int)):
        return None
    return Left(path, argv, begun, process)


def whole(listing):
    """Whether what `ps -axo pid=,command=` printed holds this very process: one that does not was cut short, and says nothing of who has gone."""
    return any(int(m.group(1)) == os.getpid() for m in map(watches.LINE.match, listing.splitlines()) if m)


def goes_on(one, listing):
    """Whether the run of a Left is still running, by what `ps -axo pid=,command=` printed (watches.read): a process with its number (any, where
    that is not known) that is conduct with its verb and project. (The rest may be a name typed in podium, and `ps` prints letters that are not ASCII in
    a way that goes by the language it is run in.) Its number alone may be another process's by now; but where `ps` gives only a
    name in brackets, which it does for a command it could not read, the number has to do."""
    command = re.compile("/conduct " + re.escape(" ".join(one.argv[:2])) + r"(?: |$)")
    for m in filter(None, map(watches.LINE.match, listing.splitlines())):
        pid, running = int(m.group(1)), m.group(2)
        if command.search(running) and one.process in (None, pid) or running.startswith("(") and one.process == pid:
            return True
    return False


@contextlib.contextmanager
def taken(one):
    """What conduct printed in the file of a Left, which is held for the block; None where a podium that is alive reads it (the one that began
    the run, until it has recorded it, or another that is clearing it) or it is gone."""
    try:
        f = open(one.path, "rb")  # noqa: SIM115 - closed below
    except OSError:
        yield None
        return
    with f:
        yield _held(f)


def _held(f):
    """What follows the first line of an open file once it is locked, or None where another has it, has taken it away or it cannot be read."""
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if os.fstat(f.fileno()).st_nlink == 0:
            return None
        f.readline()
        return f.read().decode("utf-8", "replace")
    except OSError:
        return None
