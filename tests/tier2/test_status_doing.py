"""conduct status --json says what a session at work is working on (Request 111, PLAN.md question 162): `live.doing`, for a session that is busy,
from the end of its transcript and the status it reported (`bernstein/doing.py` works it out; its cases are pinned in tests/tier1/test_doing.py).
Sessions, transcripts, plans and words are invented. The clock is 18 October 2026 09:40:00 UTC."""

import json
import os

import pytest
from test_conduct_live import CLI, claw, listed, row
from test_conduct_status import entry

SECRET = "rm -rf /private/folder/with/a/secret"
PLAN = "mcp__ccd_turn__update_plan"
STEPS = [{"content": "Write the tests", "status": "completed"}, {"content": "Write the code", "status": "in_progress"},
         {"content": "Run the suite", "status": "pending"}]


def story(world, *rows, cli=CLI):
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, cli + ".jsonl"), "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))


def user(minute):
    return {"type": "user", "isSidechain": False, "timestamp": f"2026-10-18T09:{minute:02d}:00.000Z",
            "message": {"role": "user", "content": "please do the work"}}


def call(minute, name, inputs):
    return {"type": "assistant", "isSidechain": False, "timestamp": f"2026-10-18T09:{minute:02d}:00.000Z", "message": {"content": [
        {"type": "tool_use", "id": "t", "name": name, "input": inputs}]}}


def busy(world, status="busy", reported=None, name="soups-tools"):
    folder = claw(world, "fresh")
    world.listing([entry(name, "fresh", reported=reported)])
    world.live([listed(folder, status=status)])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_busy_session_says_the_step_it_is_at_and_the_rest_for_the_hover_and_nothing_of_its_commands(world):
    busy(world)
    story(world, user(30), call(31, PLAN, {"intro": "Building the export, tests first", "items": STEPS}),
          call(32, "Bash", {"command": SECRET, "description": "Run the whole suite and lint"}))
    out = world.conduct("status", "--json")[1]
    found = row(world)["live"]["doing"]
    assert found == {"words": "Write the code", "kind": "plan", "task": "Building the export, tests first", "step": 2, "of": 3,
                     "step_words": "Write the code", "call": "Run the whole suite and lint", "reported": None}
    assert "private" not in out and SECRET not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_busy_session_with_no_plan_says_its_newest_calls_description(world):
    busy(world)
    story(world, user(30), call(31, "Bash", {"command": SECRET, "description": "Check the diff"}))
    assert row(world)["live"]["doing"]["words"] == "Check the diff"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_status_the_session_reported_about_work_comes_first(world):
    busy(world, reported={"status": "running: the nightly build", "set": "2026-10-18T09:35:00Z", "until": None})
    story(world, user(30), call(31, "Bash", {"command": SECRET, "description": "Check the diff"}))
    found = row(world)["live"]["doing"]
    assert (found["kind"], found["words"], found["call"]) == ("reported", "running: the nightly build", "Check the diff")


@pytest.mark.parametrize("status", ["idle", "waiting"])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_that_is_not_busy_has_nothing_and_its_transcript_is_not_read(world, status):
    busy(world, status=status)
    story(world, user(30), call(31, "Bash", {"command": SECRET, "description": "Check the diff"}))
    assert row(world)["live"]["doing"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_busy_session_with_no_transcript_or_one_with_nothing_to_say_has_none_and_no_error(world):
    busy(world)
    assert row(world)["live"]["doing"] is None
    story(world, user(39))
    assert row(world)["live"]["doing"] is None
