"""conduct status --json and the capitals of stop, dormant, finish and restart count a workflow's helper agents as work (Request 125, PLAN.md
"A workflow's helpers count as work"): a session whose only activity is a workflow helper written to lately is working in the background,
`live.working.workflow_helpers` says how many are a workflow's, and `conduct stop --dry-run` names them. The records are invented and hold no
words. The clock is 18 October 2026 09:40:00 UTC."""

import os

import pytest
from conftest import NOW
from test_conduct_background_notes import FRAME
from test_conduct_live import CLI
from test_conduct_moving import NO_JOB
from test_status_now import alive
from test_status_working import OFF, helper, working

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
FULL = dict(OFF, workflow_helpers=0)


def flow(world, seconds_before_now, name="agent-1.jsonl", run="wf_abc123"):
    """A record in the live session's workflow `run`, last written that many seconds before NOW."""
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder", CLI, "subagents", "workflows", run)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("{}\n")
    os.utime(path, (NOW.timestamp() - seconds_before_now,) * 2)


@WAITING
def test_a_workflow_helper_written_seconds_ago_makes_an_idle_session_working(world):
    alive(world)
    world.processes(NO_JOB)
    flow(world, 20)
    assert working(world) == dict(FULL, background=True, kinds=["helpers"], helpers=1, workflow_helpers=1)


@WAITING
def test_the_same_record_an_hour_old_leaves_it_idle(world):
    alive(world)
    world.processes(NO_JOB)
    flow(world, 3600)
    assert working(world) == FULL


@WAITING
def test_a_workflow_s_journal_alone_is_no_helper(world):
    alive(world)
    world.processes(NO_JOB)
    flow(world, 5, name="journal.jsonl")
    assert working(world) == FULL


@WAITING
def test_ordinary_helpers_only_say_what_they_said_with_none_in_a_workflow(world):
    alive(world)
    world.processes(NO_JOB)
    helper(world, 30)
    assert working(world) == dict(FULL, background=True, kinds=["helpers"], helpers=1)


@WAITING
def test_both_kinds_are_counted_together_and_the_workflow_s_apart(world):
    alive(world)
    world.processes(NO_JOB)
    helper(world, 30)
    flow(world, 30)
    flow(world, 40, name="agent-2.jsonl", run="wf_def456")
    assert working(world) == dict(FULL, background=True, kinds=["helpers"], helpers=3, workflow_helpers=2)


# --- the capitals ---

@WAITING
def test_stop_dry_run_names_a_session_busy_only_with_a_workflow(world):
    alive(world)
    world.processes(FRAME)
    flow(world, 20)
    code, out, err = world.conduct("stop", "soups-tools", "--dry-run")
    assert (code, err) == (0, "")
    assert "SOUPS-TOOLS HAS 1 HELPER AGENT WRITING INSIDE ITS SESSION, IN A WORKFLOW. " in out
    assert out.index("HELPER AGENT") < out.index("Would send to soups-tools")


@WAITING
def test_stop_says_how_many_of_several_are_a_workflow_s(world):
    alive(world)
    world.processes(FRAME)
    helper(world, 30)
    flow(world, 30)
    out = world.conduct("stop", "soups-tools", "--dry-run")[1]
    assert "SOUPS-TOOLS HAS 2 HELPER AGENTS WRITING INSIDE ITS SESSION, 1 OF THEM IN A WORKFLOW. " in out


@WAITING
def test_dormant_names_a_workflow_too(world):
    alive(world)
    world.processes(FRAME)
    flow(world, 20)
    out = world.conduct("dormant", "soups-tools", "--dry-run")[1]
    assert "SOUPS-TOOLS HAS 1 HELPER AGENT WRITING INSIDE ITS SESSION, IN A WORKFLOW. " in out


def test_a_workflow_gone_quiet_is_not_named(world):
    alive(world)
    world.processes(FRAME)
    flow(world, 5000)
    assert "HELPER" not in world.conduct("stop", "soups-tools", "--dry-run")[1]


def test_ordinary_helpers_in_capitals_say_what_they_said(world):
    alive(world)
    world.processes(FRAME)
    helper(world, 30)
    out = world.conduct("stop", "soups-tools", "--dry-run")[1]
    assert "SOUPS-TOOLS HAS 1 HELPER AGENT WRITING INSIDE ITS SESSION. " in out and "WORKFLOW" not in out
