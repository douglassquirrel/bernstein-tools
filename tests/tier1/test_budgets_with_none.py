"""A token budget may be 0, which is none, and the fixed load has one (Request 148, step 2): the settings, the marks and podium's words."""

import pytest
from test_podium_view import NOW, measured, row
from test_settings import HOME, SettingsRefused, read_settings
from test_stuck import measures, stuck

from bernstein import podium, tokenbudget

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")


@WAITING
@pytest.mark.parametrize("name", ["FIXED_LOAD_BUDGET", "STARTUP_BUDGET"])
def test_the_two_start_up_budgets_are_none_until_they_are_set(name):
    assert read_settings("", HOME)[name] == "0" and read_settings(f"{name}=0\n", HOME)[name] == "0"
    assert read_settings(f"{name}=1000\n", HOME)[name] == "1000"
    for bad in ("999", "100000001", "", "none", "-1", "90k"):
        with pytest.raises(SettingsRefused) as refused:
            read_settings(f"{name}={bad}\n", HOME)
        assert str(refused.value) == f"line 1: {name} must be 0 (none) or a whole number from 1000 to 100000000"


@WAITING
def test_a_session_over_its_fixed_load_is_an_event_of_its_own_before_the_others():
    figure = measures(fixed_load=95_000, startup=95_000)
    found = stuck().budget_events("soups-tools", [{"id": "s1", "name": "soups"}], figure, 90_000, 250_000, 94_000)
    assert [(one["key"], one["what"]) for one in found] == [
        ("budget|soups-tools|s1|fixed", 'its session "soups": FIXED LOAD OVER BUDGET: 95,000 of 94,000 tokens'),
        ("budget|soups-tools|s1|startup", 'its session "soups": START-UP OVER BUDGET: 95,000 of 90,000 tokens')]


@WAITING
def test_a_budget_of_0_is_none():
    figure = measures(fixed_load=95_000)("s1")
    found = tokenbudget.verdict(figure, 0, 0, 0)
    assert [found[key] for key in ("fixed_over", "startup_over", "startup_over_by_20", "request_over")] == [False] * 4
    assert tokenbudget.marks(figure, found) == []


@WAITING
def test_podium_marks_a_fixed_load_over_its_budget_in_words():
    r = measured(row("lone-tools", "running", duty="mac"), {"fixed": 70_000, "fixed_over": True}, fixed_load=80_000)
    html = podium.view([r], NOW)
    assert "60,000 start-up · 120,000 latest · FIXED LOAD OVER BUDGET</li>" in html
    assert "FIXED LOAD OVER BUDGET: 80,000 of 70,000 tokens" in html


def test_podium_takes_a_budget_of_0():
    assert 'class="tokens" ' in podium.view([measured(row("lone-tools", "running", duty="mac"), {"startup": 0})], NOW)
