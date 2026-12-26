"""conduct where what it prints cannot be written: a full disk, or a reader that has gone (gardener's I3, Request 61). All of it is invented."""

import io
import os
import subprocess
import sys

import pytest
from conftest import NOW, tree
from test_conduct import opened, rolled_out, sent
from test_conduct_background_notes import agents
from test_conduct_check import SOUPS, STEWS, Factory
from test_conduct_reset import lost, writes
from test_conduct_restart import JOB, handing_over, session, soups, staying, subjects
from test_conduct_restart_conductor import MINE, maestro
from test_conduct_status import entry
from test_conduct_usage import RECORD, read, readings_path
from test_conduct_watch import QUESTION_LINE, at_question, state_file
from test_ring_verb import soups as waiting_for

from bernstein import conduct

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WHY = "No space left on device"
UNSAID = "conduct watch: 1 event could not be printed and is not marked as said: the next watch says it\n"
STOPPED = f"conduct: what it prints cannot be written ({WHY}): it stopped"
BEFORE = " before anything was sent or changed\n"
GOES_ON = f"conduct: what it prints cannot be written ({WHY}): the run goes on, and keeps what it could not print until it can\n"
FOLLOWS = f"conduct: what follows could not be printed on standard {{}} ({WHY}):\n"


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


def test_a_restart_whose_disk_fills_after_its_stop_goes_on_to_the_end_and_says_what_was_not_printed(world):
    folder, out = soups(world), Full(full=False)
    code, err = run(world, out, "restart", "soups-tools", sleep=filling(world, folder, out))
    assert code == 0 and subjects(world) == ["Stop: hand over", "Start: soups-tools"] and len(opened(world)) == 1
    assert "Sent the Stop message to soups-tools." in out.getvalue() and "Step 2 of 3" not in out.getvalue()
    head = GOES_ON + FOLLOWS.format("output")
    assert err.startswith(head)
    rest = err[len(head):]
    assert rest.splitlines()[0] == "soups-tools has handed over." and "09:40Z Step 2 of 3: start the next session." in rest
    assert rest.endswith('09:40Z Started, in the right folder: "soups-tools · next".\n')


def test_with_both_streams_on_the_full_disk_it_still_goes_on_to_the_end_and_only_its_exit_code_can_tell(world):
    folder, out = soups(world), Full(full=False)
    code, said = run(world, out, "restart", "soups-tools", err=out, sleep=filling(world, folder, out))
    assert code == 9 and subjects(world) == ["Stop: hand over", "Start: soups-tools"] and "Step 2 of 3" not in said


def test_a_run_that_fails_keeps_its_own_exit_code_with_nowhere_to_print(world):
    soups(world)
    out = Full(full=False)

    def sleep(seconds):
        out.full = True
    assert run(world, out, "restart", "soups-tools", "--wait", "20", err=out, sleep=sleep)[0] == 5


def test_with_standard_error_alone_gone_why_it_stopped_and_the_line_to_run_again_go_to_standard_output(world):
    folder, out = soups(world), Full(full=False)
    world.write_conf("RESTART_GONE_WAIT=10\n")
    code, _err = run(world, out, "restart", "soups-tools", err=Full(), sleep=staying(world, folder, status="busy"))
    assert code == 5 and FOLLOWS.format("error") in out.getvalue() and out.getvalue().endswith("run conduct restart soups-tools\n")


def test_what_is_held_is_printed_when_somebody_breaks_the_run_off(world):
    folder, out = soups(world), Full(full=False)
    fill, err = filling(world, folder, out), io.StringIO()

    def sleep(seconds):
        if out.full:
            raise KeyboardInterrupt
        fill(seconds)
    with pytest.raises(KeyboardInterrupt):
        run(world, out, "restart", "soups-tools", err=err, sleep=sleep)
    assert err.getvalue().startswith(GOES_ON + FOLLOWS.format("output") + "soups-tools has handed over.\n")


def test_with_no_standard_output_at_all_a_stop_goes_on_to_its_end(world):
    soups(world)
    code, err = run(world, None, "stop", "soups-tools")
    assert code == 0 and subjects(world) == ["Stop: hand over"]
    assert "could not be printed on standard output (it is closed):\nSent the Stop message to soups-tools.\n" in err


def test_a_reading_that_is_recorded_is_not_said_to_have_stopped(world):
    code, err = run(world, Full(), *RECORD)
    assert code == 0 and "Recorded a reading" in err and "it stopped" not in err and read(readings_path(world)).count("\n") == 1


@pytest.mark.xfail(strict=False, reason="waiting for the code")
@pytest.mark.parametrize("flags", [(), ("--json",)])
@pytest.mark.parametrize("err", [io.StringIO, Full])
def test_an_event_that_watch_could_not_print_is_not_marked_as_said_and_the_next_watch_says_it(world, flags, err):
    at_question(world)
    code, said = run(world, Full(), "watch", "soups-tools", *flags, err=err())
    assert (code, said) == (4, "" if err is Full else UNSAID + STOPPED + "\n") and not os.path.exists(state_file(world))
    out = io.StringIO()
    assert run(world, out, "watch", "soups-tools") == (0, "") and out.getvalue() == QUESTION_LINE


def test_watch_prints_an_event_before_it_marks_it_as_said(world):
    at_question(world)
    marked = []

    class Looking(io.StringIO):
        def write(self, text):
            marked.append(os.path.exists(state_file(world)))
            return super().write(text)
    out = Looking()
    assert run(world, out, "watch", "soups-tools") == (0, "")
    assert (out.getvalue(), marked) == (QUESTION_LINE, [False]) and os.path.exists(state_file(world))
    assert run(world, io.StringIO(), "watch", "soups-tools", "--timeout", "10")[0] == 5                # it was marked: not said again


def test_a_reset_whose_warning_cannot_be_printed_changes_nothing(world):
    lost(world)
    assert run(world, Full(), "reset", "recipes") == (4, STOPPED + BEFORE) and writes(world) == []


def test_once_there_is_room_again_every_line_is_there_in_its_order(world):
    folder = soups(world)
    plain = Full(full=False)
    assert run(world, plain, "restart", "soups-tools", sleep=filling(world, folder, plain, at=99)) == (0, "")
    soups(world)
    out = Full(full=False)
    assert run(world, out, "restart", "soups-tools", sleep=filling(world, folder, out, at=1, until=2)) == (0, GOES_ON)
    assert out.getvalue() == plain.getvalue()


@pytest.mark.parametrize("argv", [("restart", "soups-tools"), ("stop", "soups-tools"), ("stop", "--all"), ("dormant", "soups-tools"),
                                  ("finish", "agents")])
def test_where_what_is_said_first_cannot_be_printed_nothing_is_sent(world, argv):
    """The restart's first line; the others' word of the jobs that a session still runs."""
    folder = agents(world) if argv[0] == "finish" else soups(world)
    world.listing([entry("agents" if argv[0] == "finish" else "soups-tools", "fresh")])
    world.live([session(folder)])
    world.processes(JOB)
    code, err = run(world, Full(), *argv)
    assert (code, err) == (4, STOPPED + BEFORE)
    assert sent(world) == [] and opened(world) == []


def test_a_start_that_would_bring_files_up_to_date_leaves_them_then(world):
    folder = rolled_out(world)
    before = tree(folder)
    world.fail("claude:agents")                                  # said first: that the listing could not be read
    assert run(world, Full(), "start", "recipes-tools") == (4, STOPPED + BEFORE)
    assert tree(folder) == before and sent(world) == [] and opened(world) == []


def test_a_conductor_s_restart_opens_no_form_then(world):
    maestro(world)
    err = io.StringIO()
    assert conduct.main(["restart", "maestro"], env=dict(world.env(), CLAUDE_CODE_SESSION_ID=MINE), today=NOW, out=Full(), err=err,
                        sleep=lambda seconds: None) == 4
    assert err.getvalue() == STOPPED + BEFORE and opened(world) == []


@pytest.mark.parametrize("argv, first", [(("stop", "soups-tools"), "Sent the Stop message to soups-tools."),
                                         (("wake", "soups-tools"), "Sent the Wake message to soups-tools; its pace was left at normal."),
                                         (("dream", "soups-tools", "--minutes", "30"), "Sent the Dream message to soups-tools: until 10:10 UTC, then dormant.")])
def test_a_verb_that_says_nothing_before_it_sends_goes_on_to_its_end_and_says_what_was_not_printed(world, argv, first):
    soups(world)
    code, err = run(world, Full(), *argv)
    assert code == 0 and len(sent(world)) == 1
    assert err.startswith(f"{GOES_ON}{FOLLOWS.format('output')}{first}\n")


@pytest.mark.parametrize("argv", [("status",), ("restart", "soups-tools", "--dry-run")])
def test_a_run_that_only_reads_stops_at_once(world, argv):
    soups(world)
    assert run(world, Full(), *argv) == (4, STOPPED + "\n") and sent(world) == []


def test_a_reader_that_has_gone_gives_a_plain_message_and_no_traceback(world):
    soups(world)
    reader, writer = os.pipe()
    os.close(reader)
    done = subprocess.run([sys.executable, os.path.join(HERE, "conduct"), "status"], env=world.env(), stdout=writer, stderr=subprocess.PIPE, text=True,
                          check=False)
    os.close(writer)
    assert (done.returncode, done.stderr) == (4, "conduct: what it prints cannot be written (Broken pipe): it stopped\n")


# --- rods and ring: a last look before the first pace, and before the first ring ---

@pytest.fixture
def factory(world):
    """soups and stews at the normal pace and pies at the relaxed one, all three on the check's list."""
    made = Factory(world)
    made.has(SOUPS, "idle").has(STEWS, "busy").has("pies-tools", "idle", watch=False).look(0)
    made.boxes["pies-tools"]["pace"] = "relaxed"
    made.lay()
    return made


def test_rods_in_whose_first_words_cannot_be_printed_sets_and_keeps_nothing(world, factory):
    assert run(world, Full(), "rods", "in") == (4, STOPPED + BEFORE)
    assert factory.did() == [] and not os.path.exists(os.path.join(world.home, ".bernstein", "rods.json"))


def test_rods_out_whose_first_words_cannot_be_printed_sets_nothing_and_the_rods_stay_in(world, factory):
    assert run(world, io.StringIO(), "rods", "in") == (0, "")
    kept = factory.state("rods.json")
    factory.boxes[STEWS]["pace"] = "relaxed"                    # soups is at the normal pace, which rods out says first
    factory.lay()
    done = len(factory.did())
    assert run(world, Full(), "rods", "out") == (4, STOPPED + BEFORE)
    assert len(factory.did()) == done and factory.state("rods.json") == kept


def test_rods_out_that_says_nothing_first_goes_on_to_its_end(world, factory):
    assert run(world, io.StringIO(), "rods", "in") == (0, "")
    for name in (SOUPS, STEWS):
        factory.boxes[name]["pace"] = "relaxed"
    factory.lay()
    code, err = run(world, Full(), "rods", "out")
    assert code == 0 and err.startswith(GOES_ON + FOLLOWS.format("output") + f"Set the pace of {SOUPS} to normal.\n")
    assert factory.state("rods.json")["in"] is False


def rings(world):
    return [c for c in world.calls() if c["prog"] == "claude" and c["args"][:1] == ["-p"]]


def test_a_ring_whose_first_words_cannot_be_printed_rings_nobody(world):
    waiting_for(world)
    assert run(world, Full(), "ring", "stews-tools", "soups-tools") == (4, STOPPED + BEFORE) and rings(world) == []


def test_a_ring_that_says_nothing_first_goes_on_to_its_end(world):
    waiting_for(world)
    code, err = run(world, Full(), "ring", "soups-tools", "stews-tools")
    assert code == 0 and len(rings(world)) == 1
    assert err.startswith(GOES_ON + FOLLOWS.format("output") + "Rang soups-tools's session (") and "Passed over: stews-tools: " in err
