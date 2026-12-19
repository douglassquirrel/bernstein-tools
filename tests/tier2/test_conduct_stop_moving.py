"""conduct stop, finish, dormant and restart name, in capitals and before anything is sent, every job that is moving under the session of a
project they act on (Request 100, PLAN.md "Idle or working in the background", step 7). They never refuse for it: stopping is Squirrel's choice. A
job that is not known to be still counts as moving (in doubt it is working). Stand-ins for ps and nettop; every name and figure is invented."""

import json
import os

import pytest
from test_conduct_moving import ONE_JOB, kept, now
from test_status_now import alive

FRAME = " 4242     1 05:00:00 claude\n"


def stopping(world, *args):
    alive(world)
    return world.conduct("stop", "soups-tools", *args)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_dry_run_names_a_moving_job_in_capitals_before_what_would_be_sent(world):
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    code, out, err = stopping(world, "--dry-run")
    assert (code, err) == (0, "")
    assert "SOUPS-TOOLS HAS 1 JOB MOVING UNDER ITS SESSION" in out and "JOB 4260, RUNNING 3 H 6 MIN" in out
    assert out.index("SOUPS-TOOLS HAS") < out.index("Would send to soups-tools")
    assert "NOTHING IS REFUSED" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_real_run_says_the_same_before_it_sends_and_still_sends(world):
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    code, out, err = stopping(world)
    assert (code, err) == (0, "") and "Sent the Stop message to soups-tools." in out
    assert out.index("SOUPS-TOOLS HAS 1 JOB MOVING") < out.index("Sent the Stop message")
    assert any("lobster-mail" in str(call) and "send" in str(call) for call in world.calls())


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_with_no_look_before_is_named_as_not_yet_known_to_be_still_since_in_doubt_it_is_working(world):
    now(world)
    code, out, err = stopping(world, "--dry-run")
    assert (code, err) == (0, "") and "SOUPS-TOOLS HAS 1 JOB NOT YET KNOWN TO BE STILL" in out and "JOB 4260" in out


def test_a_job_seen_to_be_still_is_not_named_and_nothing_is_said(world):
    kept(world)
    now(world)
    code, out, err = stopping(world, "--dry-run")
    assert (code, err) == (0, "") and "UNDER ITS SESSION" not in out and "NOT YET KNOWN" not in out


def test_a_session_with_no_job_has_nothing_said_and_nothing_looked_at(world):
    world.processes(FRAME)
    code, out, err = stopping(world, "--dry-run")
    assert (code, err) == (0, "") and "UNDER ITS SESSION" not in out and "nettop" not in repr(world.calls())


def test_the_line_never_holds_a_command_line(world):
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    out = stopping(world, "--dry-run")[1]
    assert "private words" not in out and "6a.curl" not in out


def test_a_moving_job_does_not_stop_the_run_with_an_error_and_changes_no_file_but_the_look(world):
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    stopping(world, "--dry-run")
    with open(world.looks, encoding="utf-8") as f:
        assert json.load(f)["at"] in ("2026-10-18T09:39:45Z", "2026-10-18T09:40:00Z")



@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_dormant_names_a_moving_job_too_before_what_would_be_sent(world):
    alive(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    code, out, err = world.conduct("dormant", "soups-tools", "--dry-run")
    assert (code, err) == (0, "")
    assert "SOUPS-TOOLS HAS 1 JOB MOVING UNDER ITS SESSION" in out and out.index("SOUPS-TOOLS HAS") < out.index("Would send")


def test_a_project_with_nobody_on_duty_has_nothing_to_stop_and_nothing_is_said_of_jobs(world):
    world.project("soups-tools", "code", sister="")
    os.makedirs(world.code, exist_ok=True)
    world.processes(ONE_JOB)
    _, out, _ = world.conduct("stop", "soups-tools", "--dry-run")
    assert "UNDER ITS SESSION" not in out
