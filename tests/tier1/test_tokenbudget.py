"""A session's measures against STARTUP_BUDGET and REQUEST_BUDGET (Request 90, D): the verdict, the marks in capitals and the
facts as a line. Pure functions; every figure is invented."""

import pytest

from bernstein import tokenbudget

PLAIN = pytest.mark.xfail(strict=True, reason="waiting for the code")
FIGURE = {"tokens": 120000, "window": 1000000, "percent": 12, "as_of": "2026-10-18T09:12:00Z", "warn": False,
          "requests": 141, "startup": 95000, "latest": 120000, "growth": 25000, "read": 3000000}


def figure(**change):
    return dict(FIGURE, **change)


@PLAIN
def test_a_session_with_no_measures_has_no_verdict():
    assert tokenbudget.verdict(None, 90000, 250000) is None
    bare = {key: FIGURE[key] for key in ("tokens", "window", "percent", "as_of", "warn")}
    assert tokenbudget.verdict(bare, 90000, 250000) is None


@PLAIN
@pytest.mark.parametrize("startup, over, by_20", [
    (None, False, False), (0, False, False), (89999, False, False), (90000, False, False), (90001, True, False),
    (107999, True, False), (108000, True, True), (108001, True, True), (200000, True, True)])
def test_the_start_up_is_over_above_the_budget_and_over_by_20_percent_from_a_fifth_more(startup, over, by_20):
    got = tokenbudget.verdict(figure(startup=startup), 90000, 250000)
    assert (got["startup_over"], got["startup_over_by_20"]) == (over, by_20)


@PLAIN
@pytest.mark.parametrize("latest, over", [(0, False), (249999, False), (250000, False), (250001, True), (900000, True)])
def test_a_request_is_over_above_the_request_budget_only(latest, over):
    assert tokenbudget.verdict(figure(latest=latest), 90000, 250000)["request_over"] is over


@PLAIN
def test_the_verdict_names_the_budgets_it_was_worked_against_and_nothing_else():
    assert tokenbudget.verdict(figure(), 100000, 150000) == {
        "startup": 100000, "request": 150000, "startup_over": False, "startup_over_by_20": False, "request_over": False}


@PLAIN
def test_the_marks_are_in_capitals_with_the_figure_and_the_budget_start_up_first():
    f = figure(startup=95000, latest=308744)
    assert tokenbudget.marks(f, tokenbudget.verdict(f, 90000, 250000)) == [
        "START-UP OVER BUDGET: 95,000 of 90,000 tokens", "REQUEST OVER BUDGET: 308,744 of 250,000 tokens"]
    f = figure(startup=108000, latest=1000)
    assert tokenbudget.marks(f, tokenbudget.verdict(f, 90000, 250000)) == [
        "START-UP OVER BUDGET: 108,000 of 90,000 tokens, OVER BY 20%"]
    f = figure(startup=90000, latest=250000)
    assert tokenbudget.marks(f, tokenbudget.verdict(f, 90000, 250000)) == []


@PLAIN
def test_the_facts_are_the_start_up_the_latest_request_the_growth_and_what_was_read():
    assert tokenbudget.facts(figure(startup=143727, latest=308744, growth=165017, read=30706507, requests=141)) == (
        "start-up 143,727, latest 308,744, growth +165,017, read 30,706,507 in 141 requests")
    assert tokenbudget.facts(figure(growth=-53727, requests=1)).endswith("in 1 request")
    assert "growth -53,727," in tokenbudget.facts(figure(growth=-53727))
    assert tokenbudget.facts(figure(startup=None, growth=None, latest=12000)) == (
        "start-up not known yet, latest 12,000, growth not known, read 3,000,000 in 141 requests")
    assert "growth 0," in tokenbudget.facts(figure(growth=0))
