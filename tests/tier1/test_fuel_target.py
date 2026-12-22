"""The target reset on the Fuel block (PLAN.md, Settled 240, Request 122 parts 1 and 3): when the figures carry a target
({"reset": TIME, "percent": N}: the reset meant, and the per cent used meant by then), the burn-down chart draws the pace
to it and a mark at its time, the even week goes faint, and under, on and over budget are judged against that pace.
Now is Sunday 18 October 2026 09:40 UTC; with 84 hours to the reset the week began 84 hours ago. A target of 60% used 24
hours from now is 108 hours into the week: the pace has 100 - 60 * 84 / 108 = 53.3 left now, and this week's average
(22% used in 84 hours) is at 22 / 84 * 108 = 28.3% used then. Every figure is invented."""

import re
from html import unescape

import pytest
from test_fuel import NOW, after, found, iso
from test_fuel_budget import declared, readings

from bernstein import fuel, podium

MARK = pytest.mark.xfail(strict=True, reason="waiting for the code")


def target(hours=24.0, percent=60, **more):
    return dict({"reset": iso(after(hours)), "percent": percent}, **more)


def text(html):
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


@MARK
def test_a_target_is_where_the_pace_line_ends_and_this_weeks_average_is_said_against_it():
    got = fuel.model(found(target=target()), NOW)["down"]["target"]
    assert (got["x"], got["left"], got["percent"], got["when"]) == (108.0, 40.0, 60.0, after(24))
    assert got["line"] == [(0.0, 100.0), (108.0, 40.0)]
    assert got["at_average"] == pytest.approx(22 / 84 * 108)
    assert fuel.model(found(), NOW)["down"]["target"] is None


@MARK
@pytest.mark.parametrize("weekly, with_target, without", [
    (22, "under budget", "under budget"), (53, "over budget", "on budget"), (45, "on budget", "on budget"),
    (41, "under budget", "under budget"), (42, "on budget", "under budget"), (52, "over budget", "on budget")])
def test_under_on_and_over_budget_are_judged_against_the_pace_to_the_target(weekly, with_target, without):
    gauge = fuel.model(found(weekly=weekly, target=target()), NOW)["gauge"]
    assert gauge["even"] == pytest.approx(100 - 60 * 84 / 108) and gauge["words"] == with_target
    plain = fuel.model(found(weekly=weekly), NOW)["gauge"]
    assert (plain["even"], plain["words"]) == (50.0, without)


@MARK
def test_the_colour_follows_the_same_judgement():
    assert fuel.model(found(weekly=53), NOW)["state"] == "lasts"
    assert fuel.model(found(weekly=53, target=target()), NOW)["state"] == "out"


@MARK
@pytest.mark.parametrize("given", [
    target(hours=-1), target(hours=0), target(hours=84.5), {"reset": "soon", "percent": 60}, {"reset": None, "percent": 60},
    {"percent": 60}, {"reset": iso(after(24))}, target(percent=-1), target(percent=100.5), target(percent="60"),
    target(percent=True), [iso(after(24)), 60], "60% by Monday", None, 60])
def test_a_target_that_is_not_one_or_is_not_ahead_in_this_week_is_no_target_and_nothing_raises(given):
    got = fuel.model(found(target=given), NOW)
    assert got["down"]["target"] is None and got["gauge"]["even"] == 50.0
    assert "pace" not in fuel.html(found(target=given), NOW) and "target" not in got["title"]


@MARK
def test_a_target_at_the_week_s_own_reset_or_with_other_keys_counts_and_the_other_keys_are_not_read():
    at_end = fuel.model(found(target=target(hours=84.0, percent=100, deadline=iso(after(30)), note="x")), NOW)["down"]["target"]
    assert (at_end["x"], at_end["left"]) == (168.0, 0.0)
    assert fuel.model(found(target=target(percent=0)), NOW)["down"]["target"]["left"] == 100.0


@MARK
def test_once_a_reading_of_this_week_is_lower_than_the_one_before_the_reset_has_happened_and_the_mark_goes():
    rising = readings((10, 5), (40, 12), (60, 12), (80, 20))
    assert fuel.model(found(target=target(), week=rising), NOW)["down"]["target"] is not None
    for dropped in (readings((10, 5), (40, 30), (60, 8)), readings((10, 30), (40, 8), (60, 12), (80, 20))):
        got = fuel.model(found(target=target(), week=dropped), NOW)
        assert got["down"]["target"] is None and got["gauge"]["even"] == 50.0
    odd = [{"time": iso(after(-50)), "weekly": "12"}, "x", {"time": iso(after(-40))}, {"time": iso(after(-30)), "weekly": 9}]
    assert fuel.model(found(target=target(), week=odd), NOW)["down"]["target"] is not None


@MARK
def test_in_a_week_s_first_twelve_hours_there_is_a_target_and_no_word_on_the_average():
    got = fuel.model(found(weekly=3, resets_in=160.0, target=target()), NOW)
    assert got["down"]["target"]["x"] == 32.0 and got["down"]["target"]["at_average"] is None
    assert "it will be at about" not in got["title"]


@MARK
def test_the_chart_draws_the_pace_the_mark_and_the_even_week_faint():
    html = fuel.html(found(target=target()), NOW)
    assert html.count('<polyline class="pace" points="0,0 108,60" fill="none" vector-effect="non-scaling-stroke"/>') == 1
    assert html.count('<polyline class="even faint" points="0,0 168,100" fill="none" vector-effect="non-scaling-stroke"/>') == 1
    assert html.count('<line class="target" x1="108" x2="108" y1="0" y2="100" vector-effect="non-scaling-stroke"/>') == 1
    assert html.count('<span class="ftarget" style="left: 64.3%"></span>') == 1
    assert 'class="even"' not in html
    plain = fuel.html(found(), NOW)
    assert 'class="even"' in plain and not any(word in plain for word in ("pace", "faint", "ftarget", 'class="target"'))
    assert 'data-even="53.3"' in html and 'data-even="50"' in plain            # the gauge's own mark moves with it


@MARK
def test_the_hover_says_the_target_in_place_of_the_even_week_and_what_each_line_is():
    said = unescape(fuel.model(found(target=target()), NOW)["title"]).splitlines()
    assert said[0] == ("78% of the week's allowance is left; the pace to the target (60% used by Mon about 09:30) would have 53% "
                       "left (under budget).")
    assert ("In the chart, the thin line is the pace to the target, the faint line an even week, the thick line what was really "
            "left, and the dashed line this week's average carried on.") in said
    assert said.count("The upright mark is the target: 60% used by Monday about 09:30 UTC.") == 1
    assert said.count("At this week's average usage it will be at about 28% then.") == 1
    plain = unescape(fuel.model(found(), NOW)["title"])
    assert "an even week would have 50% left (under budget)." in plain and "target" not in plain


@MARK
def test_the_styles_have_the_pace_the_mark_and_the_faint_even_week():
    assert "stroke: var(--fuel-even)" in declared(".fuel .pace") and "stroke-width: 1px" in declared(".fuel .pace")
    assert "stroke-opacity" in declared(".fuel .even.faint")
    assert "stroke: var(--ink)" in declared(".fuel .target") and "stroke-dasharray" in declared(".fuel .target")
    assert "position: absolute" in declared(".ftarget")


@MARK
def test_the_fuel_page_s_sentence_says_the_target_when_it_counts():
    assert "Target: 60% used by Mon 09:40Z." in podium.usage_strip(found(target=target()), NOW)
    for none in (found(), found(target=target(hours=-1)), found(target=target(), week=readings((10, 30), (40, 8)))):
        assert "Target" not in podium.usage_strip(none, NOW)


@MARK
@pytest.mark.parametrize("why, age, short", [
    ("the usage source /x/figures failed (exit 3)", None, "usage source not known"),
    ("the usage source's figures are 7 h 12 min old", 7.2, "usage source 7 h old"),
    ("the usage source's figures are 2 d 1 h old", 49.0, "usage source 2 d 1 h old")])
def test_figures_that_are_conduct_usage_s_because_the_source_could_not_say_are_said_so(why, age, short):
    told = found(source_why=why, source_age=age)
    got = fuel.model(told, NOW)
    sentence = f"Not known from the usage source: {why}. These are conduct usage's own figures."
    assert (got["source_note"], got["source_note_short"]) == (sentence, short)
    assert unescape(got["title"]).splitlines().count(sentence) == 1
    html = fuel.html(told, NOW)
    assert html.count(f'<span class="fnote strong">{short}</span>') == 1 and text(html).count(short) == 1
    assert sentence in unescape(podium.usage_strip(told, NOW))


@MARK
def test_with_nothing_said_of_the_source_there_is_no_such_line():
    for told in (found(), found(source_why=None, source_age=None), found(source_why=["x"]), found(source_why="")):
        got = fuel.model(told, NOW)
        assert got["source_note"] is None and got["source_note_short"] is None
        assert "usage source" not in fuel.html(told, NOW) + podium.usage_strip(told, NOW)
