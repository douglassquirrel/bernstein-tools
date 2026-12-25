"""The start-up that conduct status, waiting and watch give and hold against STARTUP_BUDGET is the size at the request that answered the Start, and the
fixed load has a budget of its own, FIXED_LOAD_BUDGET (Request 148, step 2). A budget of 0 is none. What session-check calls the start-up, the end of the
first turn, stays in --json as `first_turn`. Every session and figure is invented."""

import json
import os

import pytest
from test_conduct_context import MEASURES, use
from test_conduct_live import listed
from test_conduct_status import entry
from test_conduct_tokens import named, store
from test_conduct_watch import watch

from tests.talk import start_up

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
SID = "11111111-0000-4000-8000-000000000000"
WORKING = dict(MEASURES, startup=464_013, latest=470_000, growth=5_987, requests=210, read=9_000_000)


def at_work(world, talk_of=start_up, extra="", measures=WORKING, **how):
    """soups-tools has a session alive whose first turn ended at 464,013 tokens, and whose transcript is talk_of's."""
    folder = world.project("soups-tools", "code", sister="")
    if talk_of is not None:
        talk_of(folder, "soups-tools", **how).write(os.path.join(store(world), named(folder), SID + ".jsonl"))
    world.live([listed(folder, sid=SID)])
    world.listing([entry("soups-tools")])
    world.figure(SID, tokens=measures["latest"], measures=measures)
    use(world, extra)


def context(world):
    code, out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "")
    return json.loads(out)["mailboxes"][0]["context"]


@WAITING
def test_the_start_up_is_that_of_the_answer_to_the_start_and_the_old_figure_has_a_name_of_its_own(world):
    at_work(world, results=12)
    found = context(world)
    assert (found["fixed_load"], found["startup"], found["first_turn"]) == (80_000, 112_500, 464_013)
    assert (found["latest"], found["growth"], found["read"], found["requests"]) == (470_000, 357_500, 9_000_000, 210)
    start = found["start"]
    assert (start["request"], start["rule"], start["why"], start["compacted"]) == (2, "answered", None, False)
    assert (start["read_bytes"], start["read_count"], len(start["read"])) == (78_000, 12, 10)
    assert start["read"][0] == {"kind": "command", "what": "Look at thing 12", "bytes": 12_000, "lines": None}
    assert start["hook"]["bytes"] == start["hook"]["whole_bytes"] and "private-" not in json.dumps(found)


@WAITING
def test_the_text_gives_both_figures_and_the_three_largest_things_read(world):
    at_work(world, results=4)
    out = world.conduct("status")[1]
    assert ("  tokens: fixed load 80,000, start-up 112,500, latest 470,000, growth +357,500, read 9,000,000 in 210 requests"
            "  read at its start, in bytes: 4,000 command: Look at thing 4; 3,000 command: Look at thing 3; 2,000 command: Look at thing 2") in out


@WAITING
def test_with_no_budget_set_no_start_up_is_over_however_large(world):
    at_work(world, fixed=900_000, startup=999_000)
    assert context(world)["budget"] == {"fixed": 0, "startup": 0, "request": 250_000, "fixed_over": False, "startup_over": False,
                                        "startup_over_by_20": False, "request_over": True}
    out = world.conduct("status")[1]
    assert "START-UP OVER" not in out and "FIXED LOAD OVER" not in out


@WAITING
def test_each_budget_is_held_against_its_own_figure(world):
    at_work(world, extra="FIXED_LOAD_BUDGET=79999\nSTARTUP_BUDGET=100000\nREQUEST_BUDGET=500000\n")
    found = context(world)["budget"]
    assert (found["fixed_over"], found["startup_over"], found["startup_over_by_20"], found["request_over"]) == (True, True, False, False)
    assert "  FIXED LOAD OVER BUDGET: 80,000 of 79,999 tokens  START-UP OVER BUDGET: 112,500 of 100,000 tokens" in world.conduct("status")[1]


@WAITING
def test_a_start_up_not_over_is_never_the_old_figure_nor_marked(world):
    at_work(world, extra="STARTUP_BUDGET=100000\n", startup=None)
    found = context(world)
    assert (found["startup"], found["growth"], found["first_turn"], found["fixed_load"]) == (None, None, 464_013, 80_000)
    assert found["start"]["why"] == "it has not answered its Start yet" and found["start"]["read"] is None
    assert found["budget"]["startup_over"] is False
    out = world.conduct("status")[1]
    assert "start-up not known (it has not answered its Start yet), latest 470,000, growth not known" in out and "read at its start" not in out


@WAITING
def test_a_transcript_that_cannot_be_seen_gives_no_start_up(world):
    at_work(world, talk_of=None, extra="STARTUP_BUDGET=100000\n")
    found = context(world)
    assert (found["startup"], found["fixed_load"], found["start"]) == (None, None, {"why": "its transcript cannot be read"})
    assert found["budget"]["startup_over"] is False


@WAITING
def test_waiting_lists_a_session_by_the_new_figure(world):
    at_work(world, extra="FIXED_LOAD_BUDGET=70000\nSTARTUP_BUDGET=100000\nREQUEST_BUDGET=500000\n")
    (found,) = json.loads(world.conduct("waiting", "--json")[1])["over_budget"]
    assert (found["fixed_load"], found["startup"], found["latest"]) == (80_000, 112_500, 470_000)
    assert found["marks"] == ["FIXED LOAD OVER BUDGET: 80,000 of 70,000 tokens", "START-UP OVER BUDGET: 112,500 of 100,000 tokens"]


@WAITING
def test_watch_says_each_once_by_the_new_figure(world):
    at_work(world, extra="FIXED_LOAD_BUDGET=70000\nSTARTUP_BUDGET=100000\nREQUEST_BUDGET=500000\n")
    out = watch(world, "soups-tools", "--timeout", "10")[1]
    assert "FIXED LOAD OVER BUDGET: 80,000 of 70,000 tokens" in out and "START-UP OVER BUDGET: 112,500 of 100,000 tokens" in out
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


@WAITING
def test_watch_sees_a_start_up_end_between_two_looks(world):
    at_work(world, extra="STARTUP_BUDGET=100000\nREQUEST_BUDGET=500000\nWATCH_EVERY=7\n", startup=None)
    folder = os.path.join(world.code, "soups-tools-code")
    path = os.path.join(store(world), named(folder), SID + ".jsonl")
    assert os.path.exists(path)

    def sleep(_seconds):
        start_up(folder, "soups-tools").write(path)
    code, out, _err = watch(world, "soups-tools", "--timeout", "60", sleep=sleep)
    assert code == 0 and "START-UP OVER BUDGET: 112,500 of 100,000 tokens" in out
