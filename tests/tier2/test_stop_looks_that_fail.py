"""conduct stop --wait goes on where one look at the duties fails, and says at the end who is still on duty and what is open (PLAN.md, Request 131);
and no program that conduct runs is waited for without end. Everything is invented."""

import subprocess

import pytest
from test_conduct_live import listed
from test_conduct_status import entry
from test_stop_background import ID, claw, gone, handed, one, stopped

from bernstein import conduct

NAMES = ("pies-tools", "soups-tools", "stews-tools")
FAILED = "lobster-mail duty status --all failed (exit 1)\n  lobster-mail: stub failure"


def three(world):
    for name in NAMES:
        world.project(name, "code", sister="")
    world.listing([entry(name, "fresh") for name in NAMES])


def looks(world, *steps):
    """A sleep that does the next step at each wait, and nothing after the last; waits counts them."""
    left, waits = list(steps), []

    def sleep(seconds):
        waits.append(seconds)
        if left:
            left.pop(0)()
    sleep.waits = waits
    return sleep


def broken(world):
    return lambda: world.fail("lobster-mail:duty")


def mended(world, *still):
    def step():
        world.fail("")
        world.listing([entry(name, "fresh") if name in still else entry(name, None, handover=True) for name in NAMES])
    return step


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_look_that_fails_ends_no_wait(world):
    three(world)
    sleep = looks(world, broken(world), mended(world))
    code, out, err = world.conduct("stop", "--all", "--wait", "60", "--no-ring", sleep=sleep)
    assert (code, err) == (0, "") and sleep.waits == [10, 10]
    assert out.endswith("".join(f"{name} has handed over.\n" for name in NAMES))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_who_was_still_on_duty_is_said_where_the_last_look_failed_and_that_it_did(world):
    three(world)
    sleep = looks(world, mended(world, "soups-tools"), broken(world))
    code, out, err = world.conduct("stop", "--all", "--wait", "30", "--no-ring", sleep=sleep)
    assert code == 5 and "has handed over" not in out
    assert err == ("conduct: after 30 seconds, still on duty: soups-tools, when the duties were last read: they cannot be read now "
                   f"({FAILED})\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_no_look_could_be_made_everybody_asked_is_named(world):
    three(world)
    sent = []

    def spoilt(*argv, **more):
        sent.append(argv)
        world.fail("lobster-mail:duty")
    send, conduct.send = conduct.send, spoilt
    try:
        code, _out, err = world.conduct("stop", "--all", "--wait", "20", "--no-ring")
    finally:
        conduct.send = send
    assert code == 5 and len(sent) == 3
    assert "conduct: after 20 seconds, still on duty: pies-tools, soups-tools, stews-tools, when the duties were last read: they cannot" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_background_session_is_left_open_while_the_duties_cannot_be_read_and_ended_once_they_can(world):
    claw(world)
    gone(world)

    def hands_over():
        world.fail("")
        handed(world)()
    sleep = looks(world, broken(world), hands_over)
    code, out, err = world.conduct("stop", "soups-tools", "--wait", "60", sleep=sleep)
    assert (code, err) == (0, "") and stopped(world) == [["stop", ID]] and f"Ended soups-tools's background session {ID}" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_look_just_before_the_ending_may_fail_too_and_what_is_open_is_then_said_with_the_line_to_run_again(world, monkeypatch):
    folder = claw(world, duty=None, handover=True)
    world.live([one(folder)])
    asked, real = [], conduct.still_runs

    def then_broken(*argv):
        asked.append(1)
        world.fail("lobster-mail:duty")
        return real(*argv)
    monkeypatch.setattr(conduct, "still_runs", then_broken)
    code, _out, err = world.conduct("stop", "soups-tools")
    assert code == 5 and asked and stopped(world) == []
    assert (f"after 120 seconds, soups-tools's background session {ID} is still open: whether it has handed over is not known (the duty listing could not "
            "be read). To end it once it has: conduct stop soups-tools") in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv, what", [
    (("status",), "lobster-mail duty status --all"), (("start", "soups-tools"), "open")])
def test_a_program_that_hangs_is_given_up_after_a_minute(world, monkeypatch, argv, what):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", None)])
    world.live([] if argv[0] == "start" else [listed(folder)])
    real, limits = subprocess.run, []

    def hanging(command, **how):
        name = command[0].rsplit("/", 1)[-1]
        if name == what.split()[0]:
            limits.append(how.get("timeout"))
            if name == "open" or command[1] == "duty" and what != "open":
                raise subprocess.TimeoutExpired(command, how.get("timeout"))
        return real(command, **how)
    monkeypatch.setattr(subprocess, "run", hanging)
    code, _out, err = world.conduct(*argv)
    assert code == 4 and f"conduct: {what} gave no answer in 60 seconds" in err and set(limits) == {60}
