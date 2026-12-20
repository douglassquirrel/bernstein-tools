"""conduct usage --json and the cost of each of the last 24 hours (Request 109, PLAN.md question 161, slice a): `hours`, oldest first, each hour one
of the 24 before now counted back from now (the same windows `rates` is worked out over), the dollars of the replies in it. The week of
tests/tier1/test_usage.py, worked out by hand: now is 18 October 09:40, so the first hour is 17 October 09:40 to 10:40 and the last 08:40 to 09:40;
$40 at 12:00 on the 17th is in the third hour, $20 at 20:00 in the eleventh, $20 at 05:00 on the 18th in the twentieth, and $2 at 08:50 and $2 at
09:10 in the last: 84 dollars in all, which is 3.5 an hour over the 24. Every figure is invented."""

import datetime
import json

import pytest
from test_usage import NOW, R3, TIMELINE, made, t

HAND = [0.0, 0.0, 40.0] + [0.0] * 7 + [20.0] + [0.0] * 8 + [20.0, 0.0, 0.0, 0.0, 4.0]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_each_of_the_last_24_hours_has_its_dollars_oldest_first():
    hours = made()["hours"]
    assert [h["dollars"] for h in hours] == HAND
    assert len(hours) == 24 and hours[0]["start"] == "2026-10-17T09:40:00Z" and hours[-1]["start"] == "2026-10-18T08:40:00Z"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_hours_add_up_to_the_24_hour_rate_times_24():
    rep = made()
    assert sum(h["dollars"] for h in rep["hours"]) == pytest.approx(rep["rates"]["24h"]["total"] * 24) == pytest.approx(84.0)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_hour_in_which_nothing_was_said_is_zero_when_there_are_figures_and_the_hours_are_none_when_there_are_none():
    assert made()["hours"][0]["dollars"] == 0.0
    assert made(figures=False)["hours"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reply_at_the_start_of_an_hour_is_in_it_and_one_at_the_end_of_the_last_is_in_none():
    edge = [(t("2026-10-17T09:40Z"), "opus", 1.0), (t("2026-10-17T10:40Z"), "opus", 2.0), (NOW, "opus", 8.0),
            (t("2026-10-17T09:39Z"), "opus", 16.0)]
    got = [h["dollars"] for h in made(timeline=edge)["hours"]]
    assert got[:3] == [1.0, 2.0, 0.0] and got[-1] == 0.0 and sum(got) == 3.0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_hours_are_there_with_no_reading_at_all_as_the_rates_are():
    rep = made(readings=[], timeline=TIMELINE)
    assert rep["newest"] is None and [h["dollars"] for h in rep["hours"]] == HAND


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_hours_are_plain_json_and_the_times_are_utc_with_a_z():
    rep = made(readings=[R3])
    again = json.loads(json.dumps(rep))
    assert again["hours"] == rep["hours"]
    assert all(datetime.datetime.strptime(h["start"], "%Y-%m-%dT%H:%M:%SZ") for h in rep["hours"])
