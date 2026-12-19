"""conduct finish and restart, as stop and dormant do, name in capitals and before anything is sent what is being done under the session of a project
they act on (Request 100, PLAN.md "Idle or working in the background", slice 2, step 7): the jobs that are moving, helper agents that are writing,
and an end the session has declared that is still in time. They never refuse for it: stopping is Squirrel's choice. Everything is invented."""

import os

from conftest import NOW
from test_conduct import feeler, sent
from test_conduct_live import listed
from test_conduct_moving import ONE_JOB, kept, now
from test_conduct_status import entry
from test_status_now import alive
from test_status_working import calls, helper

FRAME = " 4242     1 05:00:00 claude\n"
RUNNING = {"status": "running: the nightly run", "set": "2026-10-18T09:10:00Z", "until": "2026-10-18T11:00:00Z"}


def agents(world):
    """A feeler with a session on duty and alive, its folder."""
    folder = feeler(world)
    with open(os.path.join(folder, "lobster.conf"), "a", encoding="utf-8") as f:
        f.write("SESSION=code\n")                  # a feeler runs on the Mac, as a Claude Code session, only where it says so
    world.duty({"agents": "fresh"})
    world.live([listed(folder, name="agents · 18 October")])
    return folder


# --- finish ---

def test_finish_names_a_moving_job_in_capitals_before_it_sends_and_still_sends(world):
    agents(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    code, out, err = world.conduct("finish", "agents")
    assert (code, err) == (0, "") and len(sent(world)) == 1
    assert out.startswith("AGENTS HAS 1 JOB MOVING UNDER ITS SESSION (JOB 4260, RUNNING 3 H 6 MIN, MOVING). ")
    assert "A FINISH ASKS ITS SESSION TO WRITE UP AND HAND OVER" in out and "NOTHING IS REFUSED: IT IS SQUIRREL'S CHOICE." in out
    assert out.endswith("Sent the Finish message to agents.\n")


def test_finish_says_it_in_the_dry_run_too_before_what_would_be_sent(world):
    agents(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    code, out, err = world.conduct("finish", "agents", "--dry-run")
    assert (code, err) == (0, "") and sent(world) == []
    assert out.index("AGENTS HAS 1 JOB MOVING") < out.index("Would send to agents")


def test_finish_with_nothing_running_says_what_it_always_said(world):
    agents(world)
    world.processes(FRAME)
    code, out, err = world.conduct("finish", "agents")
    assert (code, err, out) == (0, "", "Sent the Finish message to agents.\n")


# --- restart (which stops first) ---

def test_restart_names_a_moving_job_through_its_stop(world):
    alive(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    code, out, err = world.conduct("restart", "soups-tools", "--dry-run")
    assert (code, err) == (0, "") and "SOUPS-TOOLS HAS 1 JOB MOVING UNDER ITS SESSION" in out


# --- a declared end, and helper agents, in stop, dormant, finish and restart ---

def declared(world, status=None, name="soups-tools"):
    folder = world.project(name, "code", sister="")
    world.listing([entry(name, "fresh", reported=status)])
    world.live([listed(folder, status="idle")])
    world.processes(FRAME)


def test_stop_names_an_end_the_session_declared_that_is_still_in_time(world):
    declared(world, RUNNING)
    code, out, err = world.conduct("stop", "soups-tools", "--dry-run")
    assert (code, err) == (0, "")
    assert 'SOUPS-TOOLS HAS DECLARED IT IS RUNNING "THE NIGHTLY RUN" UNTIL 11:00 UTC. ' in out
    assert out.index("SOUPS-TOOLS HAS DECLARED") < out.index("Would send to soups-tools") and "NOTHING IS REFUSED" in out


def test_a_declared_end_on_another_day_says_the_day(world):
    declared(world, dict(RUNNING, until="2026-10-19T07:30:00Z"))
    assert 'UNTIL 07:30 UTC ON 19 OCT. ' in world.conduct("stop", "soups-tools", "--dry-run")[1]


def test_an_end_that_has_passed_or_was_never_given_is_not_named(world):
    for status in (dict(RUNNING, until="2026-10-18T09:30:00Z"), dict(RUNNING, until=None), {"status": "dormant", "set": "2026-10-18T09:10:00Z"}):
        declared(world, status)
        out = world.conduct("stop", "soups-tools", "--dry-run")[1]
        assert "DECLARED" not in out


def test_a_long_or_many_lined_declaration_is_said_on_one_line_and_cut(world):
    declared(world, dict(RUNNING, status="running: " + "line one\nline two " + "x" * 200))
    out = world.conduct("stop", "soups-tools", "--dry-run")[1]
    (line,) = [line for line in out.splitlines() if "HAS DECLARED" in line]
    assert 'LINE ONE LINE TWO XXXX' in line and "…" in line and len(line) < 400


def test_dormant_names_a_declared_end_too(world):
    declared(world, RUNNING)
    out = world.conduct("dormant", "soups-tools", "--dry-run")[1]
    assert 'SOUPS-TOOLS HAS DECLARED IT IS RUNNING "THE NIGHTLY RUN" UNTIL 11:00 UTC. ' in out
    assert "A DORMANT MESSAGE ASKS" in out


def test_finish_names_a_declared_end_too(world):
    folder = feeler(world)
    world.live([listed(folder, name="agents · 18 October")])
    world.processes(FRAME)
    world.listing([entry("agents", "fresh", reported=RUNNING)])
    out = world.conduct("finish", "agents", "--dry-run")[1]
    assert 'AGENTS HAS DECLARED IT IS RUNNING "THE NIGHTLY RUN" UNTIL 11:00 UTC. ' in out and "A FINISH ASKS" in out


def test_stop_names_helper_agents_that_are_writing_inside_the_session(world):
    alive(world)
    world.processes(FRAME)
    helper(world, 30)
    helper(world, 60, "agent-2.jsonl")
    helper(world, 9000, "agent-3.jsonl")
    code, out, err = world.conduct("stop", "soups-tools", "--dry-run")
    assert (code, err) == (0, "") and "SOUPS-TOOLS HAS 2 HELPER AGENTS WRITING INSIDE ITS SESSION. " in out
    assert out.index("HELPER AGENTS") < out.index("Would send to soups-tools")


def test_one_helper_agent_is_said_in_the_singular(world):
    alive(world)
    world.processes(FRAME)
    helper(world, 30)
    assert "SOUPS-TOOLS HAS 1 HELPER AGENT WRITING INSIDE ITS SESSION. " in world.conduct("stop", "soups-tools", "--dry-run")[1]


def test_helper_agents_that_have_gone_quiet_are_not_named(world):
    alive(world)
    world.processes(FRAME)
    helper(world, 5000)
    assert "HELPER" not in world.conduct("stop", "soups-tools", "--dry-run")[1]


def test_helper_agents_of_another_session_are_not_named_for_this_one(world):
    alive(world)
    world.processes(FRAME)
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder", "ffffffff-ffff-4fff-8fff-ffffffffffff", "subagents")
    os.makedirs(folder)
    with open(os.path.join(folder, "agent-1.jsonl"), "w") as f:
        f.write("{}\n")
    os.utime(os.path.join(folder, "agent-1.jsonl"), (NOW.timestamp() - 10,) * 2)
    assert "HELPER" not in world.conduct("stop", "soups-tools", "--dry-run")[1]


def test_a_job_a_declared_end_and_helpers_are_all_said_in_one_line_with_one_ending(world):
    declared(world, RUNNING)
    world.processes(ONE_JOB)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    helper(world, 30)
    calls(world, ("private words", "tonight's seven items", True))
    out = world.conduct("stop", "soups-tools", "--dry-run")[1]
    (line,) = [line for line in out.splitlines() if line.startswith("SOUPS-TOOLS HAS")]
    assert line.count("NOTHING IS REFUSED") == 1
    assert line.index("1 JOB MOVING") < line.index("1 HELPER AGENT") < line.index("DECLARED IT IS RUNNING")
    assert "tonight" not in out.lower()      # a job's own words are for the page alone
