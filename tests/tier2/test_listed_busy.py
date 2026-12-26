"""A session in the background that claude lists as busy although its turn is over, because a command of its own runs (its mail watch, keep-warm, a render): every
command takes it for idle, by the end of its transcript (bernstein's trial of 26 December 2026; gardener's fifth point). All is invented."""


import os

import pytest
from conftest import CLAUDE
from test_conduct import opened
from test_conduct_check import SOUPS
from test_conduct_moving import ONE_JOB
from test_conduct_restart import OLD, soups, staying
from test_on_its_account import acts, away
from test_second_look import AT_WORK, ENDED, talk
from test_stop_background import ENDED as IS_ENDED
from test_stop_background import ID, claw, gone, one, stopped
from test_stop_leaves_work import JOB, OPEN, WARM
from test_two_accounts import STEWS, A, factory, status, two

from bernstein import bell

assert factory          # a fixture


@pytest.mark.parametrize("second", [False, True])
def test_status_calls_it_idle_on_every_account(world, second):
    says(world, second, ENDED, "idle")


@pytest.mark.parametrize("lines", [AT_WORK, None])
@pytest.mark.parametrize("second", [False, True])
def test_one_in_a_turn_and_one_with_no_transcript_are_as_they_are_listed(world, second, lines):
    says(world, second, lines, "busy")


def says(world, second, lines, said):
    (stews, soups), account = two(world)
    name, folder, root = (STEWS, stews, account) if second else (SOUPS, soups, None)
    world.live([away(folder, A, "at work", "busy")], "second" if second else None)
    if lines:
        talk(world, lines, root=root)
    rows, _top, err = status(world)
    assert (rows[name]["live"]["status"], err) == (said, "")
    assert f'("at work", {said}, background' in world.conduct("status")[1]


def test_a_session_opened_in_the_app_is_as_it_is_listed(world):
    (_stews, soups), _account = two(world)
    world.live([dict(away(soups, A, "at work", "busy"), kind="interactive")])
    talk(world, ENDED)
    assert status(world)[0][SOUPS]["live"]["status"] == "busy"


# --- conduct check ---

def behind(factory, name, lines):
    """This project's one session in the background, listed busy, with no mail watch running; the end of its transcript."""
    factory.has(name, "busy", watch=False)
    factory.sessions[name][0].update(kind="background", id=ID)
    talk(factory.world, lines, sid=factory.ident(name), root=os.path.join(factory.world.home, ".claude-second") if name == STEWS else None)


@pytest.mark.parametrize("name", [STEWS, SOUPS])
def test_check_rings_one_that_has_fallen_asleep_with_a_command_running(factory, name):
    factory.look(0)
    behind(factory, name, ENDED)
    for minutes in range(5, 25, 5):
        factory.look(minutes)
    assert [what for what, _account in acts(factory.world)] == ["-p"]


def test_check_leaves_one_alone_whose_turn_is_over_with_a_render_running(factory):
    factory.look(0)
    behind(factory, SOUPS, ENDED)
    factory.jobs[SOUPS] = [(2, None, "/x/render")]
    for minutes in range(5, 25, 5):
        _code, out, _ = factory.look(minutes)
    assert acts(factory.world) == [] and f"{SOUPS}: awake (idle, with a command of its own running (with no description, for 2 minutes))" in out


def test_check_leaves_one_at_work_alone(factory):
    factory.look(0)
    behind(factory, SOUPS, AT_WORK)
    for minutes in range(5, 25, 5):
        _code, out, _ = factory.look(minutes)
    assert acts(factory.world) == [] and f"{SOUPS}: awake (busy)" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_check_says_where_it_cannot_tell_whether_one_is_at_work(factory):
    factory.look(0)
    behind(factory, SOUPS, [])
    _code, out, _ = factory.look(5)
    assert f"\n{SOUPS}: claude lists it as busy, and its transcript cannot tell whether its turn is over\n" in out and acts(factory.world) == []


# --- the end of a Stop ---

def handed_over(world, lines=ENDED):
    """soups-tools has handed over; its session in the background is listed busy."""
    folder = claw(world, None, handover=True)
    world.live([dict(one(folder, status="busy"), sessionId=A)])
    talk(world, lines)
    gone(world)


def test_one_that_handed_over_with_its_keep_warm_running_is_ended(world):
    handed_over(world)
    world.processes(WARM)
    code, out, err = world.conduct("stop", SOUPS)
    assert (code, err) == (0, "") and out.endswith(IS_ENDED) and stopped(world) == [["stop", ID]]


INTERRUPTED = [*AT_WORK, {"type": "user", "message": {"content": [{"type": "text", "text": "[Request interrupted by user]"}]}}]


def test_one_whose_turn_was_interrupted_by_hand_is_ended_though_its_keep_warm_runs(world):
    handed_over(world, INTERRUPTED)
    world.processes(WARM)
    code, out, err = world.conduct("stop", SOUPS)
    assert (code, err) == (0, "") and out.endswith(IS_ENDED) and stopped(world) == [["stop", ID]]


def test_where_its_transcript_cannot_tell_that_is_what_is_said(world):
    handed_over(world)
    world.processes(WARM)
    os.remove(os.path.join(world.home, ".claude", "projects", "-invented", f"{A}.jsonl"))
    code, _, err = world.conduct("stop", SOUPS)
    assert code == 5 and stopped(world) == []
    assert "is still open: claude lists it as busy, and its transcript cannot tell whether its turn is over. To end it:\n" in err


def test_one_with_a_job_running_is_left_open_and_the_job_is_named(world):
    """Else the line under it, claude stop, would end a render unsaid."""
    handed_over(world)
    world.processes(ONE_JOB)
    code, _, err = world.conduct("stop", SOUPS)
    assert code == 5 and stopped(world) == [] and err == "conduct: after 120 seconds, " + OPEN.format(JOB)


CANNOT_TELL = "claude lists it as busy, and its transcript cannot tell whether its turn is over"


def in_doubt(world):
    """soups-tools has handed over; its session in the background is listed busy, and has no transcript that could tell more."""
    handed_over(world)
    os.remove(os.path.join(world.home, ".claude", "projects", "-invented", f"{A}.jsonl"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_is_named_above_the_line_that_would_end_it_also_where_the_turn_is_not_over_or_that_cannot_be_told(world):
    in_doubt(world)
    world.processes(ONE_JOB)
    assert world.conduct("stop", SOUPS)[2] == "conduct: after 120 seconds, " + OPEN.format(f"{CANNOT_TELL}; {JOB}")
    talk(world, AT_WORK)
    assert world.conduct("stop", SOUPS)[2] == "conduct: after 120 seconds, " + OPEN.format(f"it is busy; {JOB}")
    assert stopped(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_that_its_commands_cannot_be_read_is_said_there_too(world):
    handed_over(world, AT_WORK)
    world.processes("  300     1 05:00:00 something else\n")
    assert "is still open: it is busy; whether it has commands of its own running is not known (the process listing does not show its process)" in (
        world.conduct("stop", SOUPS)[2])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_says_what_it_would_wait_for(world):
    would = f"Would end {SOUPS}'s background session {ID} once "
    in_doubt(world)
    world.processes(WARM)
    assert f"{would}its turn is seen to be over ({CANNOT_TELL}).\n" in world.conduct("stop", SOUPS, "--dry-run")[1]
    world.processes(ONE_JOB)
    assert f"{would}its turn is seen to be over ({CANNOT_TELL}), and only once this is over: {JOB}.\n" in world.conduct("stop", SOUPS, "--dry-run")[1]
    talk(world, AT_WORK)
    assert f"{would}it is idle, and only once this is over: {JOB}.\n" in world.conduct("stop", SOUPS, "--dry-run")[1]


def test_one_still_in_its_turn_is_not_ended(world):
    handed_over(world, AT_WORK)
    world.processes(WARM)
    code, _, err = world.conduct("stop", SOUPS)
    assert code == 5 and stopped(world) == [] and "it is busy" in err


# --- a restart whose old session is still there ---

def restart_beside(world, status):
    """conduct restart where stop left the old session out, since it is in the background with no id that claude stop could take. Its turn is over, and
    nothing of its own is found."""
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=20\nRESTART_OPEN_WAIT=20\n")
    talk(world, ENDED, sid=OLD)
    world.processes(CLAUDE)
    return world.conduct("restart", SOUPS, sleep=staying(world, folder, kind="background", status=status))


def test_nothing_is_opened_beside_one_with_nothing_found_that_explains_why_it_is_listed_busy(world):
    code, _out, err = restart_beside(world, "busy")
    assert code == 5 and opened(world) == []
    assert "is still at work after 20 seconds (whether it has commands of its own running is not known). No Start was sent" in err


def test_beside_one_listed_as_idle_the_next_is_opened(world):
    code, out, _err = restart_beside(world, "idle")
    assert code == 8 and len(opened(world)) == 1 and "and does nothing any more: opening the link beside it." in out


# --- the first round of rings, for everybody ---

@pytest.mark.parametrize("verb, meanwhile", [
    *((verb, "begins a turn") for verb in ("stop", "dormant", "wake", "dream")), *((verb, "hands over") for verb in ("dormant", "wake", "dream"))])
def test_what_changes_while_the_first_is_rung_is_seen_before_the_second_is(world, monkeypatch, verb, meanwhile):
    from test_conduct_live import listed
    from test_conduct_status import entry
    from test_second_look import Steps, is_read, nothing, unread
    jams, pies = (world.project(name, "code", sister="") for name in ("jams-tools", "pies-tools"))
    relaxed = [entry(name, "fresh", pace="relaxed") for name in ("jams-tools", "pies-tools")]
    world.listing(relaxed)
    world.live([listed(jams, name="j"), listed(pies, name="p")])
    unread(world, verb, "pies-tools")
    rung = []

    def ring(_claude, session, _every, _env):
        rung.append(session["name"])
        if meanwhile == "hands over":
            world.listing([relaxed[0], entry("pies-tools", None, handover=True)])
        else:
            world.live([listed(jams, name="j"), listed(pies, name="p", status="busy")])
        return "rung", None
    monkeypatch.setattr(bell, "ring", ring)
    keep = ("--keep",) if verb == "stop" else ()
    code, out, err = world.conduct(verb, "--all", *keep, sleep=Steps(nothing, lambda: is_read(world, "pies-tools")))
    assert (code, err, rung) == (0, "", ["j"])
    assert ("pies-tools has handed over by now: it was not rung.\n" in out) == (meanwhile == "hands over")
