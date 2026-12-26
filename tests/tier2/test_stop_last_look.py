"""What conduct stop looks at just before it ends a session in the background (gardener's reading of 26 December 2026, two points): a helper agent that is at
work and silent, a render beside keep-warm, what cannot be explained, and a turn that begins while it looks. `claude stop` would cut each of them off.
Every name, id and command is invented."""

import os

import pytest
from conftest import write_tree
from test_conduct_live import CLI
from test_conduct_moving import NO_JOB, ONE_JOB, WATCH
from test_conduct_status import entry
from test_second_look import AT_WORK, talk
from test_second_look import ENDED as TURN_OVER
from test_stop_background import ENDED, ID, after, claw, gone, one, stopped
from test_stop_leaves_work import ASKED, JOB, OPEN, REPORTED, WARM, helper

from bernstein import serverwaits

SOUPS = "soups-tools"
HELPER = "it has a helper agent at work"
BESIDE = " 4295  4290 08:00 /x/render --all\n"          # a child of the shell in which WARM's keep-warm runs
IN_WATCH = " 4285  4280 08:00 /x/render --all\n"         # and of the one in which WATCH's mail watch does
QUEUED = {"type": "queue-operation", "operation": "enqueue", "content": "private words"}
UNEXPLAINED = "what it still runs is not known (claude lists it as busy, and no command or helper agent of its own was found)"


@pytest.fixture
def busy(world):
    """soups-tools has handed over; its session in the background is listed busy, and its turn is over."""
    world.folder = claw(world, None, handover=True)
    world.live([dict(one(world.folder, status="busy"), sessionId=CLI)])
    talk(world, TURN_OVER, sid=CLI)
    gone(world)
    return world


def left_open(world, why, *more, sleep=None):
    code, _out, err = world.conduct("stop", SOUPS, *more, sleep=sleep or after(world))
    assert (code, stopped(world)) == (5, []) and OPEN.format(why) in err


def ended(world, *more, sleep=None):
    code, out, err = world.conduct("stop", SOUPS, *more, sleep=sleep or after(world))
    assert (code, err, stopped(world)) == (0, "", [["stop", ID]]) and out.endswith(ENDED)


# --- what it still runs ---

@pytest.mark.parametrize("minutes_ago", [4, 90])
@pytest.mark.parametrize("processes", [NO_JOB, WARM], ids=["nothing else", "with keep-warm"])
def test_a_helper_agent_at_work_holds_it_open_however_long_it_has_written_nothing(busy, processes, minutes_ago):
    busy.processes(processes)
    helper(busy, ASKED, minutes_ago=minutes_ago)
    left_open(busy, HELPER)


def test_one_that_has_handed_its_report_over_does_not_though_it_wrote_just_now(busy):
    busy.processes(WARM)
    helper(busy, REPORTED, minutes_ago=0)
    ended(busy)


@pytest.mark.parametrize("processes", [WARM + BESIDE, WATCH + IN_WATCH], ids=["keep-warm's", "the watch's"])
def test_a_render_in_the_same_shell_as_keep_warm_or_the_mail_watch_holds_it_open(busy, processes):
    busy.processes(processes)
    code, _out, err = busy.conduct("stop", SOUPS, sleep=after(busy))
    assert (code, stopped(busy)) == (5, []) and "it has a command of its own running" in err


def test_a_session_that_the_process_listing_does_not_show_is_left_open(busy):
    busy.processes("  300     1 05:00:00 something else\n")
    left_open(busy, "whether it has commands of its own running is not known (the process listing does not show its process)")


def test_one_that_claude_lists_as_busy_with_nothing_found_to_explain_it_is_left_open(busy):
    busy.processes(NO_JOB)
    left_open(busy, UNEXPLAINED)
    assert f"Would end {SOUPS}'s background session {ID} only once this is over: {UNEXPLAINED}.\n" in busy.conduct("stop", SOUPS, "--dry-run")[1]


@pytest.mark.parametrize("processes", [WARM, WATCH], ids=["keep-warm", "the watch"])
def test_its_keep_warm_or_its_mail_watch_explains_it(busy, processes):
    busy.processes(processes)
    ended(busy)


def test_one_that_claude_lists_as_idle_needs_no_explaining(busy):
    busy.live([dict(one(busy.folder), sessionId=CLI)])
    busy.processes(NO_JOB)
    ended(busy)


# --- what changes while it looks ---

def at_the_first(monkeypatch, happens):
    """This happens while the process listing is read for the first time, after everything else was looked at once."""
    real, looks = serverwaits.read, []

    def read(*args, **more):
        looks.append(1)
        if len(looks) == 1:
            happens()
        return real(*args, **more)
    monkeypatch.setattr(serverwaits, "read", read)


def test_a_turn_that_its_finished_job_begins_while_it_looks_is_not_cut_off(busy, monkeypatch):
    busy.processes(ONE_JOB)

    def job_ends():
        busy.processes(WARM)
        talk(busy, AT_WORK, sid=CLI)
    at_the_first(monkeypatch, job_ends)
    left_open_while_busy(busy)


def test_nor_is_one_whose_message_waits_and_whose_turn_has_not_begun(busy, monkeypatch):
    busy.processes(WARM)
    at_the_first(monkeypatch, lambda: talk(busy, [*TURN_OVER, QUEUED], sid=CLI))
    left_open_while_busy(busy)


def left_open_while_busy(world):
    code, _out, err = world.conduct("stop", SOUPS, sleep=after(world))
    assert (code, stopped(world)) == (5, []) and f"{SOUPS}'s background session {ID} is still open: it is busy." in err


def after_the_first(monkeypatch, happens):
    """This happens once the process listing has been read for the first time, so that it shows nothing of it."""
    real, looks = serverwaits.read, []

    def read(*args, **more):
        found = real(*args, **more)
        looks.append(1)
        if len(looks) == 1:
            happens()
        return found
    monkeypatch.setattr(serverwaits, "read", read)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_that_a_whole_short_turn_started_while_it_looked_is_seen(busy, monkeypatch):
    busy.processes(WARM)

    def short_turn():
        talk(busy, [*TURN_OVER, *TURN_OVER], sid=CLI)
        busy.processes(ONE_JOB)
    after_the_first(monkeypatch, short_turn)
    left_open(busy, JOB)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_after_a_short_turn_that_started_nothing_it_is_ended_at_the_next_look(busy, monkeypatch):
    busy.processes(WARM)
    after_the_first(monkeypatch, lambda: talk(busy, [*TURN_OVER, *TURN_OVER], sid=CLI))
    sleep = after(busy)
    ended(busy, sleep=sleep)
    assert sleep.waits == [10]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_time_left_to_look_again_it_is_left_open_and_that_is_said(busy, monkeypatch):
    busy.processes(WARM)
    lines = list(TURN_OVER)
    real = serverwaits.read

    def read(*args, **more):
        lines.extend(TURN_OVER)
        talk(busy, lines, sid=CLI)
        return real(*args, **more)
    monkeypatch.setattr(serverwaits, "read", read)
    code, _out, err = busy.conduct("stop", SOUPS, "--wait", "20", sleep=after(busy))
    assert (code, stopped(busy)) == (5, [])
    assert f"{SOUPS}'s background session {ID} is still open: its transcript grew while it was looked at." in err


def test_it_is_ended_once_that_turn_is_over_too(busy, monkeypatch):
    busy.processes(WARM)
    at_the_first(monkeypatch, lambda: talk(busy, AT_WORK, sid=CLI))
    sleep = after(busy, lambda: talk(busy, TURN_OVER, sid=CLI))
    ended(busy, sleep=sleep)
    assert sleep.waits == [10]


def test_a_duty_taken_up_again_while_it_looks_leaves_it_open(busy, monkeypatch):
    busy.processes(WARM)
    at_the_first(monkeypatch, lambda: busy.listing([entry(SOUPS, "fresh")]))
    code, _out, err = busy.conduct("stop", SOUPS, sleep=after(busy))
    assert (code, stopped(busy)) == (5, []) and "is still open: it has not handed over" in err


def test_a_second_session_opened_while_it_looks_leaves_both_open(busy, monkeypatch):
    busy.processes(WARM)
    both = [dict(one(busy.folder, status="busy"), sessionId=CLI), dict(one(busy.folder, ident="99999999", name="next"), sessionId=CLI[:-1] + "9")]
    at_the_first(monkeypatch, lambda: busy.live(both))
    _code, out, _err = busy.conduct("stop", SOUPS, sleep=after(busy))
    assert stopped(busy) == [] and f"{SOUPS}'s background session was left open: 2 sessions are alive in its folder" in out


def test_one_that_goes_by_itself_while_it_looks_is_said_to_be_gone(busy, monkeypatch):
    busy.processes(WARM)
    at_the_first(monkeypatch, lambda: busy.live([]))
    code, out, err = busy.conduct("stop", SOUPS, sleep=after(busy))
    assert (code, err, stopped(busy)) == (0, "", []) and "is no longer alive: there was nothing to end.\n" in out


def test_a_listing_that_cannot_be_read_the_second_time_leaves_it_open(busy, monkeypatch):
    busy.processes(WARM)
    at_the_first(monkeypatch, lambda: write_tree(busy.bin, {"live.json": "not a listing"}))
    code, _out, err = busy.conduct("stop", SOUPS, sleep=after(busy))
    assert (code, stopped(busy)) == (5, []) and "is still open: the listing could not be read (" in err
    assert os.path.exists(os.path.join(busy.bin, "live-stopped.json"))
