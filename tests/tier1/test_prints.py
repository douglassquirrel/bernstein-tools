"""What conduct prints where printing fails (gardener's I3, Request 61): kept, tried again, or the end of a run that has done nothing."""

import io
import os

import pytest


@pytest.fixture
def prints():
    from bernstein import prints
    return prints


class Full(io.StringIO):
    """A stream on a disk that is full while self.full holds."""

    def __init__(self, full=True):
        super().__init__()
        self.full = full

    def write(self, text):
        if self.full:
            raise OSError(28, "No space left on device")
        return super().write(text)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_line_that_cannot_be_printed_is_kept_and_comes_first_once_there_is_room(prints):
    to = Full()
    out = prints.Printed(to, acts=True)
    out.write("one é\n")
    out.write("two\n")
    assert to.getvalue() == "" and out.why == "No space left on device"
    to.full = False
    out.write("three\n")
    assert to.getvalue() == "one é\ntwo\nthree\n" and out.why is None and out.held == b""


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_in_a_run_that_only_reads_it_ends_the_run(prints):
    with pytest.raises(prints.Unprinted, match="No space left on device"):
        prints.Printed(Full(), acts=False).write("one\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_last_look_ends_a_run_with_something_unprinted_and_is_made_once(prints):
    to = Full(full=False)
    out = prints.Printed(to, acts=True)
    err = prints.Printed(io.StringIO(), acts=True, beside=out)
    out.write("one\n")
    prints.last_look(err)                       # all is printed: the run goes on, and from here to its end
    to.full = True
    out.write("two\n")
    prints.last_look(err)
    other = prints.Printed(io.StringIO(), acts=True, beside=out)
    with pytest.raises(prints.Unprinted, match="No space left on device"):
        prints.last_look(other)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_last_look_tries_what_is_kept_once_more(prints):
    to = Full()
    out = prints.Printed(to, acts=True)
    out.write("one\n")
    to.full = False
    prints.last_look(prints.Printed(io.StringIO(), acts=True, beside=out))
    assert to.getvalue() == "one\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_last_look_at_a_plain_stream_does_nothing(prints):
    prints.last_look(io.StringIO())


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_file_that_takes_only_part_of_a_line_gets_the_rest_later(prints, tmp_path, monkeypatch):
    path, room = tmp_path / "said.txt", [5]
    real = os.write

    def write(fd, data):
        if not room[0]:
            raise OSError(28, "No space left on device")
        n = real(fd, data[:room[0]])
        room[0] -= n
        return n
    with open(path, "w", encoding="utf-8") as f:
        out = prints.Printed(f, acts=True)
        monkeypatch.setattr(os, "write", write)
        out.write("one line\n")
        assert path.read_text() == "one l" and out.held == b"ine\n"
        room[0] = 100
        out.write("two\n")
        monkeypatch.undo()
    assert path.read_text() == "one line\ntwo\n"
