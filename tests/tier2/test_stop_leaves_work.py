"""conduct stop leaves a background session open while a command or a helper agent of its own still runs, or where that cannot be told, and says
which (PLAN.md, gardener's Request 61, A): `claude stop` may end them with it. Every name, id and command is invented."""

import datetime
import json
import os

import pytest
from conftest import NOW
from test_conduct_live import CLI
from test_conduct_moving import NO_JOB, ONE_JOB, WATCH
from test_stop_background import ENDED, ID, after, claw, gone, handed, sent, stopped

WARM = (" 4242     1 05:00:00 claude\n"
        " 4290  4242 02:00:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-4.sh && eval '/x/keep-warm'\n"
        " 4291  4290 02:00:00 /usr/bin/python3 /x/lobster-tools/keep-warm\n")
JOB = "it has a command of its own running (with no description, for 186 minutes)"
OPEN = (f"soups-tools's background session {ID} is still open: {{}}. To end it once that is over: conduct stop soups-tools; to end it now, with whatever it runs:\n"
        f"  claude stop {ID}\n")


@pytest.fixture
def over(world):
    """soups-tools has handed over, and its background session is idle."""
    claw(world, None, handover=True)
    gone(world)
    return world


ASKED = [{"type": "user", "message": {"content": "private words"}}]            # a helper agent's transcript, at work
REPORTED = [*ASKED, {"type": "assistant", "message": {"stop_reason": "tool_use", "content": [{"type": "tool_use", "id": "t1", "name": "SubagentHandback"}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "x"}]}}]


def helper(world, lines=ASKED, minutes_ago=1):
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder", CLI, "subagents")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "agent-a1.jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(line) + "\n" for line in lines))
    when = (NOW - datetime.timedelta(minutes=minutes_ago)).timestamp()
    os.utime(path, (when, when))


def stop(world, *more, sleep=None):
    return world.conduct("stop", "soups-tools", *more, sleep=sleep or after(world))


def test_a_session_with_a_command_running_is_not_ended_and_the_command_is_named(over):
    over.processes(ONE_JOB)
    code, out, err = stop(over)
    assert code == 5 and stopped(over) == [] and "Ended" not in out
    assert err == "conduct: after 120 seconds, " + OPEN.format(JOB)


def test_the_command_is_named_by_the_words_the_session_gave_it_and_its_line_is_never_said(over):
    over.processes(ONE_JOB)
    folder = os.path.join(over.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder)
    call = {"type": "tool_use", "name": "Bash", "input": {"command": "private words", "run_in_background": True, "description": "Render the film"}}
    with open(os.path.join(folder, CLI + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "assistant", "message": {"content": [call]}}) + "\n")
    err = stop(over)[2]
    assert 'it has a command of its own running ("Render the film", for 186 minutes)' in err and "private words" not in err


def test_a_session_with_a_helper_agent_at_work_is_not_ended(over):
    helper(over)
    code, _out, err = stop(over, "--wait", "20")
    assert code == 5 and stopped(over) == [] and OPEN.format("it has a helper agent at work") in err


def test_it_is_ended_when_its_command_ends_in_the_time(over):
    over.processes(ONE_JOB)
    code, out, err = stop(over, sleep=after(over, lambda: over.processes(NO_JOB)))
    assert (code, err) == (0, "") and out.endswith(ENDED)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_helper_agent_that_hands_its_report_over_is_seen_to_have_ended_as_the_wait_goes_on(over):
    helper(over, minutes_ago=20)
    sleep = after(over, lambda: None, lambda: helper(over, REPORTED))
    code, out, _err = stop(over, sleep=sleep)
    assert code == 0 and out.endswith(ENDED) and sleep.waits == [10, 10]


@pytest.mark.parametrize("processes", [WARM, WATCH, NO_JOB], ids=["keep-warm", "its mail watch", "nothing"])
def test_what_is_no_work_does_not_hold_it_open(over, processes):
    over.processes(processes)
    code, out, err = stop(over)
    assert (code, err) == (0, "") and stopped(over) == [["stop", ID]] and out.endswith(ENDED)


def test_where_the_processes_cannot_be_read_it_is_left_open_and_that_is_said(over):
    over.fail("ps")
    code, _out, err = stop(over)
    assert code == 5 and stopped(over) == [] and "is still open: whether it has commands of its own running is not known (" in err


def test_a_session_with_no_process_number_is_left_open(over):
    over.live([{key: value for key, value in one.items() if key != "pid"} for one in json.loads(open(os.path.join(over.bin, "live.json")).read())])      # noqa: SIM115
    code, _out, err = stop(over)
    assert code == 5 and stopped(over) == []
    assert "is still open: whether it has commands of its own running is not known (the listing gives no process number for it)" in err


def test_the_dry_run_says_that_it_would_be_left_open_and_why(over):
    over.processes(ONE_JOB)
    out = stop(over, "--dry-run")[1]
    assert f"Would end soups-tools's background session {ID} only once this is over: {JOB}.\n" in out


def test_the_dry_run_of_one_that_has_not_handed_over_says_it_too(world):
    claw(world)
    world.processes(ONE_JOB)
    out = world.conduct("stop", "soups-tools", "--dry-run", "--no-ring")[1]
    assert f"Would end soups-tools's background session {ID} once it has handed over, and only once this is over: {JOB}.\n" in out


def test_a_session_sent_a_stop_that_hands_over_with_its_command_running_is_left_open(world):
    claw(world)
    world.processes(ONE_JOB)
    code, _out, err = world.conduct("stop", "soups-tools", sleep=after(world, handed(world)))
    assert code == 5 and stopped(world) == [] and sent(world) == ["soups-tools"] and OPEN.format(JOB) in err


def test_all_leaves_it_open_too(over):
    over.processes(ONE_JOB)
    code, _out, err = over.conduct("stop", "--all", sleep=after(over))
    assert code == 5 and stopped(over) == [] and OPEN.format(JOB) in err


def test_a_restart_that_stops_there_says_that_the_session_is_still_open_and_not_that_no_handover_came(world):
    claw(world)
    world.processes(ONE_JOB)
    code, _out, err = world.conduct("restart", "soups-tools", "--wait", "20", sleep=after(world, handed(world)))
    assert code == 5 and stopped(world) == [] and OPEN.format(JOB) in err
    assert err.endswith("\nconduct: it has handed over and nothing was opened: its old session is still open. No Start was sent, and nobody is on duty for "
                        "soups-tools until the next one is opened: once the old one has ended, run conduct restart soups-tools --wait 20\n")
    assert "the handover has not come" not in err


