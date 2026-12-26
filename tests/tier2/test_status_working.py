"""conduct status --json says whether a session that uses no tokens is working in the background (Request 100, PLAN.md "Idle or working in the
background", slice 2): `live.working`, from the jobs' movement, the job's own description in the session's transcript, helper agents that are
writing, a declared end still in time, and waits on the server. Sessions, transcripts, processes and words are invented; no word of a transcript
is printed but a job's description. The clock is 18 October 2026 09:40:00 UTC."""

import json
import os

import pytest
from conftest import NOW
from test_conduct_live import CLI, claw, listed, row
from test_conduct_moving import NO_JOB, WATCH, kept, now
from test_conduct_status import entry
from test_status_now import alive
from test_stop_leaves_work import ASKED, REPORTED, WARM
from test_stop_leaves_work import helper as agent

OTHER = "words of the transcript that are never printed"
OFF = {"background": False, "kinds": [], "label": None, "seconds": None, "still_minutes": None, "stilled": False, "declared": None, "helpers": 0,
       "workflow_helpers": 0}


def calls(world, *calls_made):
    """An invented transcript of the live session with these Bash calls, each (command, description, run_in_background)."""
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    lines = [{"type": "assistant", "timestamp": f"2026-10-18T09:{n:02d}:00.000Z", "message": {"content": [
        {"type": "text", "text": OTHER},
        {"type": "tool_use", "id": f"t{n}", "name": "Bash", "input": dict(
            {"command": command, "run_in_background": background}, **({} if description is None else {"description": description}))}]}}
             for n, (command, description, background) in enumerate(calls_made)]
    with open(os.path.join(folder, CLI + ".jsonl"), "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(line) + "\n" for line in lines))
    return folder


def working(world):
    """live.working but for its `runs`, which has tests of its own."""
    return {key: value for key, value in row(world)["live"]["working"].items() if key != "runs"}


def runs(world):
    return row(world)["live"]["working"]["runs"]


def moving_job(world, described="tonight's seven items"):
    """A live session with a job whose programs moved since the look before, and its call in the transcript."""
    alive(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.9)
    calls(world, ("private words", described, True))


def test_a_session_with_nothing_under_it_is_not_working_in_the_background(world):
    alive(world)
    world.processes(NO_JOB)
    assert working(world) == OFF


def test_a_moving_job_makes_the_session_working_and_its_description_is_the_words_beside_the_call_that_started_it(world):
    moving_job(world)
    assert working(world) == dict(OFF, background=True, kinds=["job"], label="tonight's seven items", seconds=11204)


# --- live.working.runs: what ending the session would end with it ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_is_among_what_runs_with_its_description_while_it_moves(world):
    moving_job(world)
    assert runs(world) == {"jobs": [{"seconds": 11204, "what": "tonight's seven items"}], "helpers": 0}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_job_that_was_never_seen_to_move_is_among_what_runs_though_it_does_not_make_the_session_working(world):
    alive(world)
    kept(world, cpu=5.0)
    now(world, cpu=5.0)
    assert working(world) == OFF and runs(world) == {"jobs": [{"seconds": 11204, "what": None}], "helpers": 0}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("processes", [WARM, WATCH], ids=["keep-warm", "the mail watch"])
def test_a_keep_warm_and_a_mail_watch_are_not(world, processes):
    alive(world)
    world.processes(processes)
    assert runs(world) == {"jobs": [], "helpers": 0}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_helper_agent_is_until_its_transcript_ends_however_long_it_is_silent(world):
    alive(world)
    agent(world, ASKED, minutes_ago=90)
    assert working(world) == OFF and runs(world)["helpers"] == 1
    agent(world, REPORTED, minutes_ago=90)
    assert runs(world)["helpers"] == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_runs_is_not_known_where_the_process_listing_cannot_be_read_or_does_not_show_the_session(world):
    alive(world)
    world.processes("  300     1 05:00:00 something else\n")
    assert runs(world) is None
    world.fail("ps")
    assert runs(world) is None


def test_the_words_of_a_transcript_other_than_the_description_are_never_printed(world):
    moving_job(world)
    out = world.conduct("status", "--json")[1]
    assert "tonight's seven items" in out and OTHER not in out and "private words" not in out


def test_a_moving_job_whose_call_cannot_be_found_is_working_with_no_label(world):
    moving_job(world)
    calls(world, ("something else", "not this one", True), ("private words", "was not in the background", False))
    assert working(world) == dict(OFF, background=True, kinds=["job"], seconds=11204)


def test_a_job_not_yet_known_to_be_still_is_working_in_doubt(world):
    alive(world)
    now(world)
    assert working(world)["background"] is True


def test_a_job_never_seen_to_move_is_not_working(world):
    alive(world)
    kept(world)
    now(world)
    assert working(world) == OFF


def test_a_job_that_moved_and_stopped_still_counts_and_says_how_long_it_has_not_moved(world):
    alive(world)
    kept(world, moved={"4260": "2026-10-18T09:33:00Z"})
    now(world)
    calls(world, ("private words", "the long job", True))
    assert working(world) == dict(OFF, background=True, kinds=["job"], label="the long job", seconds=11204, still_minutes=7, stilled=True)


# --- helper agents ---

def helper(world, seconds_before_now, name="agent-1.jsonl"):
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder", CLI, "subagents")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("{}\n")
    os.utime(path, (NOW.timestamp() - seconds_before_now,) * 2)


def test_helper_agents_writing_lately_make_the_session_working(world):
    alive(world)
    world.processes(NO_JOB)
    helper(world, 30)
    helper(world, 60, "agent-2.jsonl")
    helper(world, 3600, "agent-3.jsonl")
    assert working(world) == dict(OFF, background=True, kinds=["helpers"], helpers=2)


def test_helper_agents_that_have_stopped_writing_do_not(world):
    alive(world)
    world.processes(NO_JOB)
    helper(world, 600)
    assert working(world) == OFF


def test_how_long_a_helper_may_be_quiet_is_the_setting_helper_minutes(world):
    world.write_conf("HELPER_MINUTES=20\n")
    alive(world)
    world.processes(NO_JOB)
    helper(world, 600)
    assert working(world)["helpers"] == 1


def test_helper_agents_count_even_where_the_process_list_cannot_be_read(world):
    alive(world)
    world.fail("ps")
    helper(world, 30)
    assert working(world) == dict(OFF, background=True, kinds=["helpers"], helpers=1)


# --- a declared end ---

def reported(world, status, until):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", "fresh", reported={"status": status, "set": "2026-10-18T09:10:00Z", "until": until})])
    world.live([listed(folder, status="idle")])
    world.processes(NO_JOB)


def test_a_declared_end_in_time_makes_the_session_working_and_its_words_are_the_label(world):
    reported(world, "running: the nightly run", "2026-10-18T11:00:00Z")
    declared = {"what": "the nightly run", "until": "2026-10-18T11:00:00Z", "passed": False}
    assert working(world) == dict(OFF, background=True, kinds=["declared"], label="the nightly run", declared=declared)


def test_a_declared_end_that_has_passed_is_said_and_does_not_count(world):
    reported(world, "running: the nightly run", "2026-10-18T09:30:00Z")
    declared = {"what": "the nightly run", "until": "2026-10-18T09:30:00Z", "passed": True}
    assert working(world) == dict(OFF, declared=declared)


def test_a_running_status_with_no_end_does_not_count(world):
    reported(world, "running: the nightly run", None)
    assert working(world) == OFF


# --- the server ---

def test_a_wait_on_the_card_makes_the_session_working(world):
    alive(world)
    world.processes(" 4242     1 03:00:00 claude\n 4300  4242 28:00 /bin/zsh -c /x/server-card wait 241\n 4301  4300 28:00 /usr/bin/python3 /x/server-card wait 241\n")
    assert working(world)["kinds"] == ["server"]


def test_a_place_in_the_card_s_queue_makes_it_working_too(world):
    from test_status_server import QUEUE, set_up, status
    folder = claw(world, "fresh")
    set_up(world)
    world.live([listed(folder, status="idle")])
    world.processes(NO_JOB)
    world.server(up={"server": "aws", "state": "up", "up_seconds": 600}, card=QUEUE)
    _said, rows = status(world, "--server")
    assert rows["soups-tools"]["live"]["working"]["kinds"] == ["card"]

