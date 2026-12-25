"""What conduct prints, where printing may fail: the disk its output goes to is full, or whoever read it has gone (gardener's I3, Request 61).

Such a line ends a run that only reads, and one that has sent or changed nothing yet (`last_look`), and no other: a restart broken off after its Stop
would leave its project with nobody and say nothing of it. In a run that goes on, the line is kept and tried again before each later one and at the
end. What one stream does not take by then goes to the other; what neither takes is told by the exit code alone (NOT_ALL_PRINTED).
"""

import os

NOT_ALL_PRINTED = 9        # the exit code of a run that did all it was asked, and not all it said could be printed


class Unprinted(Exception):
    """A line could not be printed, and the run may stop here; its text says why."""


class Prints:
    """A run's standard output and standard error, each a Stream. acts: whether the run may send or change something; looks: whether a last_look is
    still to come, which may yet end it."""

    def __init__(self, out, err, acts, looks):
        self.acts, self.looks, self.told = acts, looks, False
        self.out, self.err = Stream(out, self), Stream(err, self)

    def failed(self, stream):
        """A line could not be printed: the end of a run that only reads; in one that goes on to its end, said at once, and once."""
        if stream is not self.out:
            return
        if not self.acts:
            raise Unprinted(stream.why)
        if not self.looks and not self.told:
            self.told = True
            self.err.write(f"conduct: what it prints cannot be written ({stream.why}): the run goes on, and keeps what it could not print until it can\n")

    def last_look(self):
        if self.looks:
            for stream in (self.out, self.err):
                stream.try_again()
                if stream.held:
                    raise Unprinted(stream.why)
            self.looks = False

    def at_the_end(self):
        """Print what is still held, on the other stream where its own does not take it; whether all of it is printed somewhere."""
        self.acts = self.told = True            # nothing is ended or announced from here on
        for stream in (self.out, self.err):
            stream.try_again()
        for stream, other, name in ((self.out, self.err, "output"), (self.err, self.out, "error")):
            if stream.held and not other.held:
                other.write(f"conduct: what follows could not be printed on standard {name} ({stream.why}):\n" + stream.held.decode(stream.encoding, "replace"))
                stream.held = b"" if not other.held else stream.held
        return not (self.out.held or self.err.held)


class Stream:
    """One of the two, written to as a file is; prints: the Prints it belongs to."""

    def __init__(self, to, prints):
        self.to, self.prints = to, prints
        self.held, self.why = b"", None                       # what is not printed yet, and why
        self.encoding = "utf-8"
        try:
            self.fd = to.fileno()
            self.encoding = to.encoding or self.encoding
        except (AttributeError, OSError, ValueError):         # no stream at all, or one in memory, as the tests give
            self.fd = None

    def write(self, text):
        for other in (self.prints.out, self.prints.err):       # with both on one disk, the lines keep their order
            if other is not self and other.held:
                other.try_again()
        self.held += text.encode(self.encoding, "backslashreplace")
        self.try_again()
        if self.held:
            self.prints.failed(self)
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
        except (AttributeError, ValueError):
            self.why = "it is closed"

    def _put(self, data):
        if self.fd is None:
            self.to.write(data.decode(self.encoding))
            return len(data)
        return os.write(self.fd, data)


def last_look(err):
    """Called just before the first thing a run sends or changes, with its standard error: raises Unprinted where something could not be printed so
    far. From then on nothing that cannot be printed ends the run, so a second call does nothing."""
    if isinstance(err, Stream):
        err.prints.last_look()
