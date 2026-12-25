"""conduct waiting and the token budgets (Request 90, D): a session over STARTUP_BUDGET or REQUEST_BUDGET is listed before
anything else, in the text and in the JSON; a session within them, or one whose figures are not known, is not. Sessions are
those alive (`claude agents --json`), their measures `session-check context`'s: both stand-ins, every figure invented."""

import json
import os

from test_conduct_context import LIVE, MEASURES, listed
from test_conduct_tokens import named, store
from test_conduct_waiting import a_world as the_world

from tests.talk import start_up

OTHER = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"


def a_world(world):
    world.write_conf("STARTUP_BUDGET=90000\n")
    return the_world(world)


def over(world, w, startup=95000, latest=308744, ident=LIVE, folder=None, name="a session"):
    """A session alive in recipes-tools' outer folder (or another) whose measures are these: the start-up by its transcript's beginning."""
    folder = folder or w["outer"]
    project = {w["outer"]: "recipes-tools", w["bernstein"]: "bernstein", w["recipes"]: "recipes"}[folder]
    start_up(folder, project, 50_000, startup).write(os.path.join(store(world), named(folder), ident + ".jsonl"))
    world.figure(ident, tokens=latest, measures=dict(MEASURES, startup=464_013, latest=latest, growth=7))
    return listed(folder, ident, name=name)


def test_a_session_over_its_budgets_is_listed_first_with_the_marks(world):
    w = a_world(world)
    world.live([over(world, w)])
    code, out, err = world.conduct("waiting")
    assert (code, err) == (0, "")
    assert out.startswith("Sessions over their token budget:\n  recipes-tools: START-UP OVER BUDGET: 95,000 of 90,000 tokens; "
                          "REQUEST OVER BUDGET: 308,744 of 250,000 tokens\n\nbernstein\n")


def test_a_session_at_the_over_by_20_percent_line_says_so(world):
    w = a_world(world)
    world.live([over(world, w, startup=108000, latest=120000)])
    out = world.conduct("waiting")[1]
    assert out.startswith("Sessions over their token budget:\n  recipes-tools: START-UP OVER BUDGET: 108,000 of 90,000 tokens, "
                          "OVER BY 20%\n\n")


def test_json_lists_the_sessions_over_as_data_and_an_empty_list_when_none_is(world):
    w = a_world(world)
    world.live([over(world, w, name="soups")])
    said = json.loads(world.conduct("waiting", "--json")[1])
    assert said["over_budget"] == [{
        "project": "recipes-tools", "session": "soups", "fixed_load": 50000, "startup": 95000, "latest": 308744,
        "marks": ["START-UP OVER BUDGET: 95,000 of 90,000 tokens", "REQUEST OVER BUDGET: 308,744 of 250,000 tokens"]}]
    world.live([over(world, w, startup=60000, latest=120000)])
    assert json.loads(world.conduct("waiting", "--json")[1])["over_budget"] == []


def test_a_session_exactly_at_its_budgets_or_within_them_is_not_listed(world):
    w = a_world(world)
    world.live([over(world, w, startup=90000, latest=250000)])
    out = world.conduct("waiting")[1]
    assert "token budget" not in out and out.startswith("bernstein\n")
    assert [c["prog"] for c in world.calls() if c["prog"] == "session-check"] == ["session-check"]    # it was asked


def test_each_project_with_a_session_over_is_listed_by_name_and_one_within_is_not(world):
    w = a_world(world)
    world.live([over(world, w, ident=OTHER, folder=w["bernstein"], name="conductor"),
                over(world, w, ident=LIVE, startup=95000, latest=100000)])
    lines = world.conduct("waiting")[1].split("\n\n")[0].splitlines()
    assert lines == ["Sessions over their token budget:",
                     "  bernstein: START-UP OVER BUDGET: 95,000 of 90,000 tokens; REQUEST OVER BUDGET: 308,744 of 250,000 tokens",
                     "  recipes-tools: START-UP OVER BUDGET: 95,000 of 90,000 tokens"]


def test_the_budgets_are_the_settings(world):
    w = a_world(world)
    world.live([over(world, w, startup=95000, latest=120000)])
    world.write_conf("STARTUP_BUDGET=100000\nREQUEST_BUDGET=100000\n")
    assert world.conduct("waiting")[1].startswith("Sessions over their token budget:\n  recipes-tools: REQUEST OVER BUDGET: "
                                                 "120,000 of 100,000 tokens\n")


def test_a_session_whose_figures_are_not_known_is_not_listed_and_nothing_is_said(world):
    w = a_world(world)
    world.live([listed(w["outer"], LIVE)])           # session-check has no answer for it: exit 3
    code, out, err = world.conduct("waiting")
    assert (code, err) == (0, "") and "token budget" not in out
    assert [c["args"][0] for c in world.calls() if c["prog"] == "session-check"] == ["context"]


def test_a_listing_of_live_sessions_that_cannot_be_read_is_said_and_the_report_is_whole(world):
    w = a_world(world)
    world.fail("claude")
    code, out, err = world.conduct("waiting")
    assert code == 0 and "token budget" not in out and out.startswith("bernstein\n")
    assert err.startswith("conduct waiting: the listing of live sessions could not be read")
    assert json.loads(world.conduct("waiting", "--json")[1])["over_budget"] == []
    assert os.path.isdir(w["outer"])


def test_projects_are_listed_in_name_order_whether_their_folder_is_in_the_non_code_or_the_code_folder(world):
    w = a_world(world)
    world.live([over(world, w, ident=OTHER, folder=w["recipes"], name="a"), over(world, w, ident=LIVE, folder=w["bernstein"],
                                                                                name="b")])
    names = [found["project"] for found in json.loads(world.conduct("waiting", "--json")[1])["over_budget"]]
    assert names == ["bernstein", "recipes"]
