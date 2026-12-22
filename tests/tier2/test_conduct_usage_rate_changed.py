"""conduct usage says when the pairs of readings behind its dollars per allowance point began before the usage rate
changed (PLAN.md, Settled 240, Request 122 part 5; the setting RATE_CHANGED). The week is test_conduct_usage.py's, the
one worked out by hand: three pairs of readings, the first reading on the 17th at 09:00. Everything is invented."""

import json

import pytest
from test_conduct_usage import week

MARK = pytest.mark.xfail(strict=True, reason="waiting for the code")
SAID = ("2 of the 3 pairs of readings behind the dollars per allowance point began before the usage rate changed "
        "(2026-10-17T12:00Z): the budget line and the projection are off until newer readings replace them.")


@MARK
def test_with_the_setting_the_json_and_the_text_say_how_many_pairs_are_from_before_the_change(world):
    week(world)
    world.write_conf("RATE_CHANGED=2026-10-17T12:00Z\n")
    code, out, err = world.conduct("usage", "--json")
    assert (code, err) == (0, "")
    got = json.loads(out)
    assert got["rate_changed"] == "2026-10-17T12:00:00Z"
    assert (got["per_point"]["pairs"], got["per_point"]["before_change"]) == (3, 2)
    code, out, err = world.conduct("usage")
    assert (code, err) == (0, "") and out.splitlines().count(SAID) == 1


@MARK
def test_without_the_setting_or_with_a_change_before_every_reading_nothing_is_said(world):
    week(world)
    for conf in ("", "RATE_CHANGED=2026-10-16\n"):
        world.write_conf(conf)
        got = json.loads(world.conduct("usage", "--json")[1])
        assert got["per_point"]["before_change"] == 0
        assert got["rate_changed"] == (None if not conf else "2026-10-16T00:00:00Z")
        assert "rate changed" not in world.conduct("usage")[1]


@MARK
def test_a_rate_changed_that_is_not_a_time_is_exit_2_and_names_the_line(world):
    week(world)
    world.write_conf("RATE_CHANGED=last week\n")
    code, out, err = world.conduct("usage")
    assert (code, out) == (2, "")
    assert err.rstrip().endswith("line 7: RATE_CHANGED must be a time in UTC, such as 2026-12-21T19:00Z, or a date")
