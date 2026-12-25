"""conduct status and the token budgets (Request 90, C and D): each session's measures in the text and the JSON, the marks in
capitals when STARTUP_BUDGET or REQUEST_BUDGET is exceeded, and nothing said of a session whose figures are not known. The
session-check stand-in gives the figures; every id and figure is invented."""

import json
import os

import pytest
from test_conduct_context import (
    CLI,
    FIGURE,
    LIVE,
    MEASURES,
    checks,
    listed,
    name_transcript,
    rows,
    use,
)
from test_conduct_status import SID, a_pair, app_store, entry
from test_conduct_tokens import named, store

from tests.talk import start_up

BUDGET = {"fixed": 0, "fixed_over": False, "startup": 90000, "request": 250000, "startup_over": False, "startup_over_by_20": False, "request_over": False}


def one_session(world, measures, extra="STARTUP_BUDGET=90000\n"):
    """recipes-tools has a session (a desktop one not alive) whose transcript says these measures: its start-up by its beginning, where the answer to
    its Start is, and the rest by session-check, which calls another size the start-up."""
    _nc, tools, _video = a_pair(world)
    start_up(tools, "recipes-tools", 50_000, measures["startup"], results=0).write(os.path.join(store(world), named(tools), CLI + ".jsonl"))
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, tokens=measures.get("latest", 135719), measures=dict(measures, startup=464_013, growth=7))
    world.listing([entry("recipes-tools")])
    use(world, extra)


def line_of(out, mailbox):
    return next(line for line in out.splitlines() if line.startswith(mailbox + " "))


@pytest.mark.parametrize("change, budget", [
    ({}, BUDGET),
    ({"startup": 95000}, dict(BUDGET, startup_over=True)),
    ({"startup": 108000}, dict(BUDGET, startup_over=True, startup_over_by_20=True)),
    ({"latest": 250001}, dict(BUDGET, request_over=True)),
    ({"startup": 90000, "latest": 250000}, BUDGET),
])
def test_status_json_says_where_each_session_stands_against_the_budgets(world, change, budget):
    said = {**MEASURES, "startup": 60000, "latest": 120000, **change}
    said["growth"] = said["latest"] - said["startup"]
    one_session(world, said)
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "")
    context = by_mailbox["recipes-tools"]["context"]
    assert context["budget"] == budget
    assert {k: context[k] for k in said} == said

def test_the_budgets_are_the_settings(world):
    one_session(world, dict(MEASURES, startup=95000, latest=200000), "STARTUP_BUDGET=100000\nREQUEST_BUDGET=150000\n")
    _code, by_mailbox, _err = rows(world)
    assert by_mailbox["recipes-tools"]["context"]["budget"] == {
        "fixed": 0, "startup": 100000, "request": 150000, "fixed_over": False, "startup_over": False, "startup_over_by_20": False,
        "request_over": True}


def test_a_figure_with_no_measures_has_no_budget_key(world):
    _nc, tools, _video = a_pair(world)
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, tokens=135719)
    world.listing([entry("recipes-tools")])
    use(world)
    assert rows(world)[1]["recipes-tools"]["context"] == FIGURE


def test_status_text_gives_each_session_s_measures_and_the_marks_in_capitals_on_its_line(world):
    one_session(world, dict(MEASURES, startup=108000, latest=300000, growth=192000, read=3000000, requests=141))
    code, out, err = world.conduct("status")
    assert (code, err) == (0, "")
    assert line_of(out, "recipes-tools").endswith(
        "  tokens: fixed load 50,000, start-up 108,000, latest 300,000, growth +192,000, read 3,000,000 in 141 requests"
        "  START-UP OVER BUDGET: 108,000 of 90,000 tokens, OVER BY 20%  REQUEST OVER BUDGET: 300,000 of 250,000 tokens")
    assert checks(world)            # the text form asks session-check too, now


def test_a_session_within_the_budgets_has_its_measures_and_no_mark(world):
    one_session(world, dict(MEASURES, startup=60000, latest=120000, growth=60000))
    line = line_of(world.conduct("status")[1], "recipes-tools")
    assert line.endswith("  tokens: fixed load 50,000, start-up 60,000, latest 120,000, growth +60,000, read 30,706,507 in 141 requests")
    assert "OVER" not in line


def test_a_session_before_the_end_of_its_start_up_says_so_and_is_never_marked(world):
    one_session(world, dict(MEASURES, startup=None, growth=None, latest=400000))
    line = line_of(world.conduct("status")[1], "recipes-tools")
    assert "start-up not known (it has not answered its Start yet), latest 400,000, growth not known" in line
    assert "START-UP OVER" not in line and "REQUEST OVER BUDGET: 400,000 of 250,000 tokens" in line


def test_a_session_whose_figures_are_not_known_has_nothing_added_to_its_line(world):
    _nc, tools, _video = a_pair(world)
    world.live([listed(tools, LIVE)])            # no answer set for LIVE: session-check exits 3
    world.listing([entry("recipes-tools", "fresh"), entry("video-tools", "fresh")])
    use(world)
    code, out, err = world.conduct("status")
    assert (code, err) == (0, "")
    assert "tokens:" not in out and "OVER" not in out
    assert checks(world)            # the text form asks session-check too, and is told nothing


def test_status_text_of_a_mailbox_with_no_session_asks_nothing(world):
    a_pair(world)
    world.listing([entry("recipes-tools")])
    use(world)
    code, out, err = world.conduct("status")
    assert (code, err) == (0, "") and "tokens:" not in out and checks(world) == []


def test_status_json_is_valid_json_with_the_budget_inside_the_context_object(world):
    one_session(world, dict(MEASURES, startup=95000))
    assert json.loads(world.conduct("status", "--json")[1])["mailboxes"][0]["context"]["budget"]["startup_over"] is True
