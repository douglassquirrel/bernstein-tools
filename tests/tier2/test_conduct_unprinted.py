"""conduct where what it prints cannot be written: a full disk, or a reader that has gone (gardener's I3, Request 61). All of it is invented."""

import io
import os
import subprocess
import sys

import pytest
from conftest import NOW, tree
from test_conduct import feeler, opened, rolled_out, sent
from test_conduct_restart import JOB, handing_over, session, soups, subjects
from test_conduct_restart_conductor import MINE, maestro
from test_conduct_status import entry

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
@pytest.mark.parametrize("argv", [("restart", "soups-tools"), ("stop", "soups-tools"), ("stop", "--all"), ("dormant", "soups-tools"),
                                  ("finish", "agents")])
def test_where_what_is_said_first_cannot_be_printed_nothing_is_sent(world, argv):
    """The restart's first line; the others' word of the jobs that a session still runs."""
    folder = feeler(world) if argv[0] == "finish" else soups(world)
    world.listing([entry("agents" if argv[0] == "finish" else "soups-tools", "fresh")])
    world.live([session(folder)])
    world.processes(JOB)
    code, err = run(world, Full(), *argv)
    assert (code, err) == (4, STOPPED + BEFORE)
    assert sent(world) == [] and opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_that_would_bring_files_up_to_date_leaves_them_then(world):
    folder = rolled_out(world)
    before = tree(folder)
    world.fail("claude:agents")                                  # said first: that the listing could not be read
    assert run(world, Full(), "start", "recipes-tools") == (4, STOPPED + BEFORE)
    assert tree(folder) == before and sent(world) == [] and opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_conductor_s_restart_opens_no_form_then(world):
    maestro(world)
    err = io.StringIO()
    assert conduct.main(["restart", "maestro"], env=dict(world.env(), CLAUDE_CODE_SESSION_ID=MINE), today=NOW, out=Full(), err=err,
                        sleep=lambda seconds: None) == 4
    assert err.getvalue() == STOPPED + BEFORE and opened(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv, first", [(("stop", "soups-tools"), "Sent the Stop message to soups-tools."),
                                         (("wake", "soups-tools"), "Sent the Wake message to soups-tools; its pace was left at normal."),
                                         (("dream", "soups-tools", "--minutes", "30"), "Sent the Dream message to soups-tools: until 10:10 UTC, then dormant.")])
def test_a_verb_that_says_nothing_before_it_sends_goes_on_to_its_end_and_says_what_was_not_printed(world, argv, first):
    soups(world)
    code, err = run(world, Full(), *argv)
    assert code == 0 and len(sent(world)) == 1
    assert err.startswith(f"conduct: what follows could not be printed where it belongs ({WHY}):\n{first}\n")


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
