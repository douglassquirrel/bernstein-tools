"""The note for a changed usage rate (PLAN.md, Settled 240, Request 122 part 5): when the allowance is counted at
another rate from some time on (the setting RATE_CHANGED), the dollars per allowance point worked out from pairs of
readings that began before it are off, and conduct usage, the Fuel page and the Fuel block say so until newer readings
have replaced them. The week is the one worked out by hand in test_usage.py: readings on the 17th at 09:00 and on the
18th at 03:00 and 08:40, which make three pairs. Every figure is invented."""

import re
from html import unescape

import pytest
from test_fuel import NOW, found
from test_usage import READINGS, TIMELINE, made, t

from bernstein import fuel, podium, usage
from bernstein.settings import SettingsRefused, read_settings

MARK = pytest.mark.xfail(strict=True, reason="waiting for the code")
SAID = ("{} of the 3 pairs of readings behind the dollars per allowance point began before the usage rate changed "
        "({}): the budget line and the projection are off until newer readings replace them.")
SHORT = "budget line predates the rate change"


@MARK
@pytest.mark.parametrize("changed, old", [("2026-10-18T04:00Z", 3), ("2026-10-17T12:00Z", 2), ("2026-10-17T09:00Z", 0),
                                          ("2026-10-16T00:00Z", 0), (None, 0)])
def test_the_pairs_that_began_before_the_change_are_counted(changed, old):
    got = usage.per_point(READINGS, TIMELINE, changed=t(changed) if changed else None)
    assert (len(got.values), got.old) == (3, old)


@MARK
def test_the_report_says_when_the_rate_changed_and_how_many_pairs_are_from_before():
    rep = made(rate_changed=t("2026-10-17T12:00Z"))
    assert rep["rate_changed"] == "2026-10-17T12:00:00Z"
    assert (rep["per_point"]["pairs"], rep["per_point"]["before_change"]) == (3, 2)
    assert rep["per_point"]["median"] == pytest.approx(13.3333, abs=1e-3)          # the sums themselves are as they were
    plain = made()
    assert plain["rate_changed"] is None and plain["per_point"]["before_change"] == 0


@MARK
def test_conduct_usage_and_the_fuel_page_say_it_in_one_sentence_and_only_while_such_pairs_remain():
    rep = made(rate_changed=t("2026-10-17T12:00Z"))
    sentence = SAID.format(2, "2026-10-17T12:00Z")
    assert usage.rate_note(rep) == sentence
    assert sentence in usage.lines(rep) and sentence in unescape(podium.usage_strip(rep, t("2026-10-18T09:40Z")))
    for quiet in (made(), made(rate_changed=t("2026-10-16T00:00Z"))):
        assert usage.rate_note(quiet) is None
        assert "rate changed" not in " ".join(usage.lines(quiet)) + podium.usage_strip(quiet, t("2026-10-18T09:40Z"))


@MARK
@pytest.mark.parametrize("rep", [{}, {"per_point": None, "rate_changed": "2026-10-17T12:00:00Z"},
                                 {"per_point": {"pairs": 3, "before_change": 2}, "rate_changed": None},
                                 {"per_point": {"pairs": 3, "before_change": "2"}, "rate_changed": "2026-10-17T12:00:00Z"},
                                 {"per_point": {"pairs": 3, "before_change": 2}, "rate_changed": "soon"},
                                 {"per_point": {"pairs": "3", "before_change": 2}, "rate_changed": "2026-10-17T12:00:00Z"},
                                 {"per_point": [2], "rate_changed": "2026-10-17T12:00:00Z"}])
def test_a_report_without_the_figures_or_with_odd_ones_has_no_note_and_nothing_raises(rep):
    assert usage.rate_note(rep) is None


@MARK
def test_the_fuel_block_says_it_short_and_its_hover_in_full():
    usage_said = found(per_point={"low": 10.0, "high": 15.0, "median": 13.0, "pairs": 3, "skipped": 0, "before_change": 2},
                       rate_changed="2026-10-17T12:00:00Z")
    got = fuel.model(usage_said, NOW)
    assert got["rate_note_short"] == SHORT and got["rate_note"] == SAID.format(2, "2026-10-17T12:00Z")
    assert got["title"].splitlines().count(SAID.format(2, "2026-10-17T12:00Z")) == 1
    html = fuel.html(usage_said, NOW)
    assert html.count(f'<span class="fnote">{SHORT}</span>') == 1
    assert " ".join(re.sub(r"<[^>]+>", " ", html).split()).count(SHORT) == 1


@MARK
def test_the_fuel_block_has_no_such_line_when_no_pair_is_from_before():
    for usage_said in (found(), found(per_point={"pairs": 3, "before_change": 0}, rate_changed="2026-10-17T12:00:00Z")):
        got = fuel.model(usage_said, NOW)
        assert got["rate_note"] is None and got["rate_note_short"] is None
        assert "rate change" not in fuel.html(usage_said, NOW)
    assert fuel.model("conduct usage failed", NOW)["rate_note"] is None


@MARK
def test_rate_changed_is_empty_unless_a_line_gives_a_time_in_utc():
    assert read_settings("", "/home/sq")["RATE_CHANGED"] == ""
    for value in ("2026-12-21T19:00Z", "2026-12-21T19:00:30Z", "2026-12-21"):
        assert read_settings(f"RATE_CHANGED={value}\n", "/home/sq")["RATE_CHANGED"] == value


@MARK
@pytest.mark.parametrize("value", ["yesterday", "2026-12-21 19:00", "21/12/2026", "2026-13-01", "2026-12-21T19:00+01:00"])
def test_rate_changed_refuses_anything_that_is_not_a_time(value):
    with pytest.raises(SettingsRefused) as refused:
        read_settings(f"RATE_CHANGED={value}\n", "/home/sq")
    assert str(refused.value) == ("line 1: RATE_CHANGED must be a time in UTC, such as 2026-12-21T19:00Z, or a date")
