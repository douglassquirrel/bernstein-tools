"""conduct watch and the token budgets (Request 90, D): a session that goes over STARTUP_BUDGET or REQUEST_BUDGET is said
once, as a new line with the figure and the budget, again if it goes over by 20%, and in --problems mode too. The session
and its measures are stand-ins (`claude agents --json`, `session-check context`); every figure is invented."""

import json
import os

from test_conduct_context import MEASURES, checks, use
from test_conduct_tokens import named, store
from test_conduct_watch import NAME, SID, alive, soups, watch

from tests.talk import start_up

SINCE = "2026-10-18T09:12:00Z"


def reads(world, startup=95000, latest=120000, **more):
    """This session's measures: the start-up by its transcript's beginning, the rest by session-check (its window is at a low level, so the context
    warning stays quiet)."""
    begins(world, startup)
    world.figure(SID, tokens=latest, as_of=SINCE, measures=dict(MEASURES, startup=464_013, latest=latest, growth=7, **more))


def begins(world, startup):
    folder = os.path.join(world.code, "soups-tools")
    folder = folder if os.path.isfile(os.path.join(folder, "lobster.conf")) else folder + "-code"
    start_up(folder, "soups-tools", 50_000, startup).write(os.path.join(store(world), named(folder), SID + ".jsonl"))


def line(mark, name=NAME):
    return f'soups-tools: its session "{name}": {mark} (since {SINCE})\n'


def one_session(world, extra="STARTUP_BUDGET=90000\n"):
    folder = soups(world)
    alive(world, folder, "busy")
    use(world, extra)
    return folder


def test_a_session_over_its_start_up_budget_is_said_once_with_the_figure_and_the_budget(world):
    one_session(world)
    reads(world)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (
        0, line("START-UP OVER BUDGET: 95,000 of 90,000 tokens"))
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5           # said already


def test_a_session_that_goes_over_by_20_percent_after_being_over_is_said_again_once_with_the_words(world):
    one_session(world)
    reads(world, startup=95000)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 0
    reads(world, startup=108000)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (
        0, line("START-UP OVER BUDGET: 108,000 of 90,000 tokens, OVER BY 20%"))
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


def test_a_request_over_its_budget_is_said_once_and_again_if_it_falls_and_rises_after_a_compaction(world):
    one_session(world)
    reads(world, startup=60000, latest=300000)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (
        0, line("REQUEST OVER BUDGET: 300,000 of 250,000 tokens"))
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    reads(world, startup=60000, latest=100000)                              # compacted: back within
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    reads(world, startup=60000, latest=260000)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (
        0, line("REQUEST OVER BUDGET: 260,000 of 250,000 tokens"))


def test_exactly_at_the_budgets_or_before_the_end_of_the_start_up_nothing_is_said(world):
    one_session(world)
    reads(world, startup=90000, latest=250000)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    reads(world, startup=None, latest=100000)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    reads(world, startup=90001, latest=250001)                              # one token over each: both are said
    out = watch(world, "soups-tools", "--timeout", "10")[1]
    assert "START-UP OVER BUDGET: 90,001 of 90,000 tokens" in out and "REQUEST OVER BUDGET: 250,001 of 250,000" in out


def test_in_problems_mode_it_is_said_too(world):
    one_session(world)
    reads(world)
    assert watch(world, "soups-tools", "--problems", "--timeout", "10")[:2] == (
        0, line("START-UP OVER BUDGET: 95,000 of 90,000 tokens"))


def test_the_budgets_are_the_settings(world):
    one_session(world, "STARTUP_BUDGET=100000\nREQUEST_BUDGET=100000\n")
    reads(world, startup=95000, latest=120000)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (
        0, line("REQUEST OVER BUDGET: 120,000 of 100,000 tokens"))


def test_json_gives_the_event_as_a_budget_event(world):
    one_session(world)
    reads(world)
    code, out, _err = watch(world, "soups-tools", "--json")
    assert code == 0 and json.loads(out)["events"] == [{
        "project": "soups-tools", "kind": "budget", "since": SINCE,
        "what": f'its session "{NAME}": START-UP OVER BUDGET: 95,000 of 90,000 tokens'}]


def test_a_session_asked_about_once_a_look_even_with_a_context_event_and_a_budget_event(world):
    one_session(world)
    begins(world, 95000)
    world.figure(SID, percent=70, warn=True, as_of=SINCE, measures=dict(MEASURES, startup=95000, latest=700000,
                                                                       growth=605000))
    out = watch(world, "soups-tools", "--timeout", "10")[1]
    assert "70% of its context window" in out and "START-UP OVER BUDGET" in out and "REQUEST OVER BUDGET" in out
    assert len(checks(world)) == 1


def test_a_session_whose_figures_are_not_known_says_nothing_of_budgets(world):
    one_session(world)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5


def test_a_session_that_goes_over_between_two_looks_of_one_watch_is_said_at_the_second_look(world):
    """The figure of a session is asked for afresh at each look, never kept from the one before; its start-up until it is over."""
    one_session(world, "WATCH_EVERY=7\nSTARTUP_BUDGET=90000\n")
    reads(world, startup=None)
    slept = []

    def sleep(seconds):
        slept.append(seconds)
        if len(slept) == 1:
            reads(world, startup=95000)
    code, out, _ = watch(world, "soups-tools", "--timeout", "60", sleep=sleep)
    assert (code, out, slept) == (0, line("START-UP OVER BUDGET: 95,000 of 90,000 tokens"), [7])
    assert len(checks(world)) == 2
