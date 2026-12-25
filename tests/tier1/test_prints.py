"""What conduct prints where printing fails (gardener's I3, Request 61): kept, tried again, or the end of a run that has done nothing."""

import io
import os

import pytest

FULL = "No space left on device"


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
            raise OSError(28, FULL)
        return super().write(text)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_line_that_cannot_be_printed_is_kept_and_comes_first_once_there_is_room(prints):
    to = Full()
    p = prints.Prints(to, io.StringIO(), acts=True, looks=True)
    p.out.write("one é\n")
    p.out.write("two\n")
    assert to.getvalue() == "" and p.out.why == FULL
    to.full = False
    p.out.write("three\n")
    assert to.getvalue() == "one é\ntwo\nthree\n" and p.out.why is None and p.out.held == b"" and p.at_the_end() is True


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_in_a_run_that_only_reads_it_ends_the_run(prints):
    with pytest.raises(prints.Unprinted, match=FULL):
        prints.Prints(Full(), io.StringIO(), acts=False, looks=False).out.write("one\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_last_look_ends_a_run_with_something_unprinted_on_either_stream(prints):
    for full, plain in ((0, 1), (1, 0)):
        streams = [None, None]
        streams[full], streams[plain] = Full(), io.StringIO()
        p = prints.Prints(*streams, acts=True, looks=True)
        (p.out, p.err)[full].write("one\n")
        with pytest.raises(prints.Unprinted, match=FULL):
            prints.last_look(p.err)
        assert streams[plain].getvalue() == ""


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_last_look_tries_what_is_kept_once_more_and_is_made_once(prints):
    to, err = Full(), io.StringIO()
    p = prints.Prints(to, err, acts=True, looks=True)
    p.out.write("one\n")
    to.full = False
    prints.last_look(p.err)
    assert to.getvalue() == "one\n"
    to.full = True
    p.out.write("two\n")
    prints.last_look(p.err)                       # from the first one on the run goes to its end


def test_the_last_look_at_a_plain_stream_does_nothing(prints):
    prints.last_look(io.StringIO())


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_once_no_look_is_to_come_the_first_failure_is_said_at_once_and_only_once(prints):
    err = io.StringIO()
    p = prints.Prints(Full(), err, acts=True, looks=False)
    p.out.write("one\n")
    p.out.write("two\n")
    assert err.getvalue() == f"conduct: what it prints cannot be written ({FULL}): the run goes on, and keeps what it could not print until it can\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_at_the_end_what_one_stream_does_not_take_goes_to_the_other(prints):
    out, err = Full(), io.StringIO()
    p = prints.Prints(out, err, acts=True, looks=True)
    p.out.write("one\n")
    assert p.at_the_end() is True and err.getvalue() == f"conduct: what follows could not be printed on standard output ({FULL}):\none\n"
    out, err = io.StringIO(), Full()
    p = prints.Prints(out, err, acts=True, looks=True)
    p.out.write("one\n")
    p.err.write("conduct: two\n")
    assert p.at_the_end() is True and out.getvalue() == f"one\nconduct: what follows could not be printed on standard error ({FULL}):\nconduct: two\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_at_the_end_standard_error_is_tried_again_too(prints):
    err = Full()
    p = prints.Prints(io.StringIO(), err, acts=True, looks=True)
    p.err.write("conduct: one\n")
    err.full = False
    assert p.at_the_end() is True and err.getvalue() == "conduct: one\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_at_the_end_what_neither_stream_takes_is_told_by_the_answer(prints):
    p = prints.Prints(Full(), Full(), acts=True, looks=True)
    p.out.write("one\n")
    assert p.at_the_end() is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_two_streams_on_one_disk_give_their_lines_in_the_order_they_were_written(prints):
    both = Full()
    p = prints.Prints(both, both, acts=True, looks=True)
    p.out.write("one\n")
    both.full = False
    p.err.write("conduct: two\n")
    assert both.getvalue() == "one\nconduct: two\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("closed", [True, False])
def test_a_stream_that_is_closed_or_not_there_is_one_that_cannot_be_printed_to(prints, closed):
    to = io.StringIO() if closed else None
    if closed:
        to.close()
    p = prints.Prints(to, io.StringIO(), acts=True, looks=True)
    p.out.write("one\n")
    assert p.out.why == "it is closed" and p.out.held == b"one\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_file_that_takes_only_part_of_a_line_gets_the_rest_later(prints, tmp_path, monkeypatch):
    path, room = tmp_path / "said.txt", [5]
    real = os.write

    def write(fd, data):
        if not room[0]:
            raise OSError(28, FULL)
        n = real(fd, data[:room[0]])
        room[0] -= n
        return n
    with open(path, "w", encoding="utf-8") as f:
        p = prints.Prints(f, io.StringIO(), acts=True, looks=True)
        monkeypatch.setattr(os, "write", write)
        p.out.write("one line\n")
        assert path.read_text() == "one l" and p.out.held == b"ine\n"
        room[0] = 100
        p.out.write("two\n")
        monkeypatch.undo()
    assert path.read_text() == "one line\ntwo\n"
