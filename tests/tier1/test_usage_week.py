"""conduct usage --json and this week's readings (Requests 112 and 114, PLAN.md questions 164 and 165, slice a): `week`, the readings of the newest
reading's week, oldest first, as `time` and `weekly` only, for the burn-down chart of podium's Fuel block. The week of tests/tier1/test_usage.py:
now is 18 October 09:40, the newest reading resets on 20 October 02:00. Every figure is invented."""

import datetime
import json

import pytest
from test_usage import NOW, R1, R2, R3, RESETS, made, reading

LAST_WEEK = "2026-10-13T02:00:00Z"
XFAIL = pytest.mark.xfail(strict=True, reason="waiting for the code")


@XFAIL
def test_the_week_is_this_weeks_readings_oldest_first_as_time_and_weekly_only():
    assert made()["week"] == [{"time": "2026-10-17T09:00:00Z", "weekly": 90}, {"time": "2026-10-18T03:00:00Z", "weekly": 94},
                              {"time": "2026-10-18T08:40:00Z", "weekly": 96}]


@XFAIL
def test_readings_of_last_week_are_never_in_it():
    old = reading("2026-10-12T20:00:00Z", 80, resets=LAST_WEEK)
    assert [r["weekly"] for r in made(readings=[old, R1, R2, R3])["week"]] == [90, 94, 96]


@XFAIL
@pytest.mark.parametrize("minutes, kept", [(0, True), (60, True), (-60, True), (61, False), (-61, False)])
def test_a_reading_whose_reset_time_is_within_an_hour_of_the_newest_ones_is_of_the_same_week(minutes, kept):
    when = datetime.datetime.strptime(RESETS, "%Y-%m-%dT%H:%M:%SZ") + datetime.timedelta(minutes=minutes)
    near = reading("2026-10-17T10:00:00Z", 91, resets=when.strftime("%Y-%m-%dT%H:%M:%SZ"))
    got = [r["weekly"] for r in made(readings=[R1, near, R2, R3])["week"]]
    assert (91 in got) == kept and 96 in got


@XFAIL
def test_at_most_the_newest_sixty_are_given():
    many = [reading(f"2026-10-17T{h:02d}:{m:02d}:00Z", 10 + (h * 4 + m // 15) // 10) for h in range(0, 24) for m in (0, 15, 30, 45)]
    many += [reading(f"2026-10-18T0{h}:{m:02d}:00Z", 60 + h) for h in range(0, 9) for m in (0, 30)]
    week = made(readings=many)["week"]
    assert len(many) > 60 and len(week) == 60 and week[-1]["time"] == many[-1]["time"] and week[0]["time"] == many[-60]["time"]


@XFAIL
def test_there_is_no_week_with_no_reading_and_a_week_of_one_with_one():
    assert made(readings=[], timeline=[])["week"] is None
    assert made(readings=[R3])["week"] == [{"time": "2026-10-18T08:40:00Z", "weekly": 96}]


@XFAIL
def test_the_week_is_there_with_no_dollar_figures_too():
    assert [r["weekly"] for r in made(figures=False)["week"]] == [90, 94, 96]


@XFAIL
def test_the_week_is_plain_json_and_does_not_change_what_the_readings_said():
    rep = made()
    assert json.loads(json.dumps(rep))["week"] == rep["week"] and rep["readings"] == 3 and rep["newest"]["weekly"] == 96
