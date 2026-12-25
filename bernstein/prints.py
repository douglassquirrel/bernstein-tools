"""What conduct prints, where printing may fail: the disk its output goes to is full, or whoever read it has gone (gardener's I3, Request 61).

Such a line ends a run that only reads, and one that has sent or changed nothing yet (`last_look`), and no other: a restart broken off after its Stop
would leave its project with nobody and say nothing of it. In a run that goes on, the line is kept, and tried again before each later one and at the end.
"""

import os


class Unprinted(Exception):
    """A line could not be printed, and the run may stop here; its text says why."""


class Printed:
    """A stream that conduct prints to. acts: whether the run may send or change something, so that a line that cannot be printed is kept and does not
    end it; beside: for standard error, the Printed of standard output."""

    def __init__(self, to, acts, beside=None):
        self.to, self.acts, self.beside, self.looked = to, acts, beside, False
        self.held, self.why = b"", None                       # what is not printed yet, and why
        self.encoding = "utf-8"
        try:
            self.fd = to.fileno()
            self.encoding = to.encoding or self.encoding
        except (AttributeError, OSError, ValueError):         # a stream in memory, as the tests give
            self.fd = None

    def write(self, text):
        self.held += text.encode(self.encoding, "backslashreplace")
        self.try_again()
        if self.why and not self.acts:
            raise Unprinted(self.why)
        return len(text)

    def try_again(self):
        """Print what is held, as much of it as goes. A file is written to directly: Python's own buffer would try again as the program ends, and
        change its exit code."""
        try:
            while self.held:
                self.held = self.held[self._put(self.held):]
            self.why = None
        except OSError as why:
            self.why = why.strerror or str(why)

    def _put(self, data):
        if self.fd is None:
            self.to.write(data.decode(self.encoding))
            return len(data)
        return os.write(self.fd, data)


def last_look(err):
    """Called just before the first thing a run sends or changes, with its standard error: raises Unprinted where something could not be printed so
    far. From then on nothing that cannot be printed ends the run, so a second call does nothing."""
    if not isinstance(err, Printed) or err.looked:
        return
    for stream in (err.beside, err):
        stream.try_again()
        if stream.held:
            raise Unprinted(stream.why)
    err.looked = True


def at_the_end(out, err):
    """Print what is still held; what standard output does not take goes to standard error, with why."""
    out.try_again()
    if out.held:
        err.write(f"conduct: what follows could not be printed where it belongs ({out.why}):\n" + out.held.decode(out.encoding, "replace"))
