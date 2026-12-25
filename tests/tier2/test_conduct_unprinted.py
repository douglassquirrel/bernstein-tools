"""conduct where what it prints cannot be written: a full disk, or a reader that has gone (gardener's I3, Request 61). All of it is invented."""

import io
import os
import subprocess
import sys

import pytest
from conftest import NOW, tree
from test_conduct import opened, rolled_out, sent
from test_conduct_restart import handing_over, session, soups, subjects

from bernstein import conduct

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WHY = "No space left on device"
STOPPED = f"conduct: what it prints cannot be written ({WHY}): it stopped"
BEFORE = " before anything was sent or changed\n"


class Full(io.StringIO):
    """A stream on a disk that is full while self.full holds."""

    def __init__(self, full=True):
        super().__init__()
        self.full = full

    def write(self, text):
        if self.full:
            raise OSError(28, WHY)
        return super().write(text)


def run(world, out, *argv, err=None, sleep=None):
    """conduct with these streams: (its exit code, what is on standard error)."""
    _ = world.template
    err = io.StringIO() if err is None else err
    code = conduct.main(list(argv), env=world.env(), today=NOW, out=out, err=err, sleep=sleep or (lambda seconds: None))
    return code, err.getvalue()


def filling(world, folder, out, at=1, until=None):
    """A restart's sleep, as handing_over gives it, at whose call number `at` the disk under out is full, until call number `until`."""
    handed, calls = handing_over(world, folder, after=2), []

    def sleep(seconds):
        handed(seconds)
        calls.append(seconds)
        out.full = len(calls) >= at and (until is None or len(calls) < until)
    return sleep


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_whose_disk_fills_after_its_stop_goes_on_to_the_end_and_says_what_was_not_printed(world):
    folder, out = soups(world), Full(full=False)
    code, err = run(world, out, "restart", "soups-tools", sleep=filling(world, folder, out))
    assert code == 0 and subjects(world) == ["Stop: hand over", "Start: soups-tools"] and len(opened(world)) == 1
    assert "Sent the Stop message to soups-tools." in out.getvalue() and "Step 2 of 3" not in out.getvalue()
    head, _, rest = err.partition("\n")
    assert head == f"conduct: what follows could not be printed where it belongs ({WHY}):"
    assert rest.splitlines()[0] == "soups-tools has handed over." and "09:40Z Step 2 of 3: start the next session." in rest
    assert rest.endswith('09:40Z Started, in the right folder: "soups-tools · next".\n')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_both_streams_on_the_full_disk_it_still_goes_on_to_the_end(world):
    folder, out = soups(world), Full(full=False)
    code, said = run(world, out, "restart", "soups-tools", err=out, sleep=filling(world, folder, out))
    assert code == 0 and subjects(world) == ["Stop: hand over", "Start: soups-tools"] and "Step 2 of 3" not in said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_once_there_is_room_again_every_line_is_there_in_its_order(world):
    folder = soups(world)
    plain = Full(full=False)
    assert run(world, plain, "restart", "soups-tools", sleep=filling(world, folder, plain, at=99)) == (0, "")
    soups(world)
    out = Full(full=False)
    assert run(world, out, "restart", "soups-tools", sleep=filling(world, folder, out, at=1, until=2)) == (0, "")
    assert out.getvalue() == plain.getvalue()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv", [("restart", "soups-tools"), ("stop", "soups-tools"), ("dormant", "soups-tools"), ("dream", "soups-tools", "--minutes", "30"),
                                  ("stop", "--all")])
def test_where_nothing_can_be_printed_from_the_start_nothing_is_sent(world, argv):
    soups(world)
    code, err = run(world, Full(), *argv)
    assert (code, err) == (4, STOPPED + BEFORE)
    assert sent(world) == [] and opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_that_would_bring_files_up_to_date_leaves_them_then(world):
    folder = rolled_out(world)
    before = tree(folder)
    assert run(world, Full(), "start", "recipes-tools") == (4, STOPPED + BEFORE)
    assert tree(folder) == before and sent(world) == [] and opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_wake_leaves_the_pace_as_it_is_then(world):
    folder = soups(world, pace="relaxed")
    world.live([session(folder)])
    assert run(world, Full(), "wake", "soups-tools") == (4, STOPPED + BEFORE)
    assert sent(world) == [] and not [c for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][:1] == ["pace"]]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv", [("status",), ("restart", "soups-tools", "--dry-run")])
def test_a_run_that_only_reads_stops_at_once(world, argv):
    soups(world)
    assert run(world, Full(), *argv) == (4, STOPPED + "\n") and sent(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reader_that_has_gone_gives_a_plain_message_and_no_traceback(world):
    soups(world)
    reader, writer = os.pipe()
    os.close(reader)
    done = subprocess.run([sys.executable, os.path.join(HERE, "conduct"), "status"], env=world.env(), stdout=writer, stderr=subprocess.PIPE, text=True,
                          check=False)
    os.close(writer)
    assert (done.returncode, done.stderr) == (4, "conduct: what it prints cannot be written (Broken pipe): it stopped\n")
