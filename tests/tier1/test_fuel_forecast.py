"""podium's Fuel page and Strip with quartermaster-tools' figures (PLAN.md, "podium's Fuel page and Strip", Settled 243, Request 127):
the Fable bar on both; the forecast of the `allowance` object in place of the list-price projection, with the old lines only as the
named fallback; each verdict naming its line; whether credits are on said to be not known; and the reading's age and the week's start
counted from the reading's own times. Now is Sunday 18 October 2026 09:40 UTC; with 84 hours to the reset the week began 84 hours ago
(Wednesday 21:40) and 22% is used, so 78 is left. Every figure is invented."""

import copy
import datetime
import json
import os
import re
from html import unescape

import pytest
from test_fuel import NOW, after, found, iso
from test_fuel_budget import declared
from test_fuel_target import target, text

from bernstein import fuel, podium


def minute(when):
    return when.strftime("%Y-%m-%dT%H:%MZ")


MONDAY = minute(after(23.05))               # Monday 19 October 08:43 UTC
NINETY = target(percent=90)                 # a target of 90% used 24 hours from now (Request 129)


def allowance(state="short", at_target=77.1, lasts_to=MONDAY, per_point=20.69, points_a_day=24.0, fable=None, bar="all models",
              target_applies=True, time=None):
    return {"time": iso(after(-0.5)) if time is None else time, "weekly": 22, "week_start": iso(after(-84)), "state": state,
            "bar": bar, "target_applies": target_applies, "dollars": {"listed": 300.0, "counted": 300.0},
            "rate": {"in_force": 1.0, "changes": []},
            "per_point": {"used": per_point, "recent": per_point, "low": 18.0, "high": 23.0, "points": 4.0, "since": iso(after(-30)),
                          "week": 30.0},
            "forecast": {"points_a_day": points_a_day, "at_week_end": 100.0, "at_target": at_target, "needed_a_day": 28.3,
                         "lasts_to": lasts_to},
            "fable": fable}


def fable_part(state="short", reaches=MONDAY):
    return {"percent": 17, "per_point": 4.0, "points_a_day": 3.0, "at_week_end": 30.0, "at_target": 25.0, "reaches": reaches,
            "state": state}


def with_fable(usage, percent):
    usage = copy.deepcopy(usage)
    usage["newest"]["fable"] = percent
    return usage


def flat(html):
    """The page's line with its table as lines of cells: "Main bar | 22% | 77.1% | Mon 08:43Z | $20.69"."""
    html = re.sub(r"</t[hd]><t[hd][^>]*>", " | ", html)
    html = re.sub(r"</?(?:table|thead|tbody|tr|td|th|caption)[^>]*>", "\n", re.sub(r"</?strong>", "", html))
    return unescape("\n".join(line for line in html.split("\n") if line))


def strip(usage, now=NOW):
    return flat(podium.usage_strip(usage, now))


def title(usage):
    return unescape(fuel.model(usage, NOW)["title"])


# --- 1. the Fable bar ---

def test_the_fable_bar_is_drawn_under_the_weekly_gauge_with_what_is_left():
    told = with_fable(found(), 17)
    assert fuel.model(told, NOW)["fable"] == {"used": 17.0, "left": 83.0, "percent": "83%", "state": None, "reaches": None}
    html = fuel.html(told, NOW)
    assert html.count('<span class="fpic" data-picture="fable"><span class="fsay">Fable 83% left</span>'
                      '<span class="gbar thin" aria-hidden="true" data-left="83"><span class="gfill" style="width: 83%"></span></span>'
                      '</span>') == 1
    assert html.index('data-picture="gauge"') < html.index('data-picture="fable"') < html.index('data-picture="burn"')
    assert title(told).splitlines().count("The Fable bar, a limit of its own: 17% used, 83% left.") == 1


def test_with_the_forecast_s_fable_part_the_bar_has_its_state_and_the_hover_says_when_it_is_reached():
    told = with_fable(found(allowance=allowance(fable=fable_part()), target=NINETY), 17)
    assert fuel.model(told, NOW)["fable"]["state"] == "short"
    assert '<span class="fsay">Fable 83% left · short</span>' in fuel.html(told, NOW)
    assert ("The Fable bar, a limit of its own: 17% used, 83% left; quartermaster-tools' forecast for it: short, "
            "90% is reached Monday 08:43 UTC.") in title(told).splitlines()


@pytest.mark.parametrize("reaches, long, short", [
    ("the reset", "90% is not reached before the reset", "90% is not reached before the reset"),
    ("never at this pace", "90% is never reached at this pace", "90% is never reached at this pace"),
    ("when it likes", "when 90% is reached: when it likes", "when 90% is reached: when it likes")])
def test_when_the_bar_is_reached_is_said_in_the_forecast_s_own_words_when_it_is_no_time(reaches, long, short):
    told = with_fable(found(allowance=allowance(fable=fable_part(reaches=reaches)), target=NINETY), 17)
    assert f"quartermaster-tools' forecast for it: short, {long}." in title(told)
    assert f"Fable bar 17% used; its forecast: short, {short}." in strip(told)


def test_the_fable_bar_s_state_is_left_out_when_the_forecast_gives_none_and_nothing_raises():
    for part in (None, "short", ["x"], {"state": None, "reaches": None}, {"state": 3, "reaches": 4}):
        told = with_fable(found(allowance=allowance(fable=part)), 17)
        assert '<span class="fsay">Fable 83% left</span>' in fuel.html(told, NOW)
        assert "The Fable bar, a limit of its own: 17% used, 83% left." in title(told).splitlines()
        assert "Fable bar 17% used." in strip(told)


@pytest.mark.parametrize("percent", [None, 0, -1, 101, "17", True, float("nan")])
def test_no_fable_bar_at_0_or_without_a_figure_on_either_page(percent):
    told = with_fable(found(), percent)
    assert fuel.model(told, NOW)["fable"] is None
    assert "Fable" not in fuel.html(told, NOW) + strip(told)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_fuel_page_says_the_fable_bar_after_the_weekly_figure_or_in_the_table():
    said = strip(with_fable(found(), 17))
    assert "Fable bar 17% used." in said and said.index("Weekly 22%") < said.index("Fable bar") < said.index("Last 3 h")
    shown = strip(with_fable(found(allowance=allowance(fable=fable_part()), target=NINETY), 17))
    assert "\nFable (short) | 17% | 25% | Mon 08:43Z | $4.00\n" in shown and "Fable bar" not in shown


def test_the_fable_bar_has_a_thin_style():
    assert "height: 6px" in declared(".gbar.thin")


# --- 2. the forecast in place of the list-price projection ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_the_forecast_the_fuel_page_shows_it_as_a_table_in_place_of_the_budget_line_and_the_list_price_pace():
    said = strip(found(allowance=allowance(), out24=30.0, target=NINETY))
    assert said.startswith('<div class="usage forecast pace-within"><p class="verdict">short against the target</p>\n'
                           "quartermaster-tools' forecast, from the reading at Sun 09:10Z\n"
                           " | Used now | At the target | 90% reached | Cost a point\n"
                           "Main bar | 22% | 77.1% | Mon 08:43Z | $20.69\n<p>Weekly 22%, resets in 3 d 12 h. Last 3 h ")
    assert said.endswith(" Reading 30 min old.</p></div>")
    assert not any(gone in said for gone in ("Budget line", "Pace", "credits needed", "allowance out"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_table_shows_only_what_it_is_given_and_says_what_is_not_known():
    plain = strip(found(allowance=allowance(state=None, at_target=None, target_applies=False, lasts_to="the reset")))
    assert " | Used now | 100% reached | Cost a point\nMain bar | 22% | not before the reset | $20.69\n" in plain and "verdict" not in plain
    no_target = strip(found(allowance=allowance(state=None, at_target=50.0, target_applies=False)))
    assert "At the target" not in no_target and "against the target" not in no_target
    bare = strip(found(allowance={"time": "soon", "forecast": "x", "per_point": None}))
    assert "\nquartermaster-tools' forecast\n | Used now | 100% reached | Cost a point\nMain bar | 22% | not known | not known\n" in bare
    assert "Pace" not in bare


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("state, kind", [("on course", "within"), ("short", "within"), ("early", "over"), ("CLICK NOW", "out"),
                                         ("DEADLINE PASSED", "out"), (None, "none"), ("odd", "none")])
def test_with_the_forecast_the_page_s_colour_follows_its_state_and_the_state_alone_is_strong(state, kind):
    html = podium.usage_strip(found(allowance=allowance(state=state)), NOW)
    assert html.startswith(f'<div class="usage forecast pace-{kind}">') and "quartermaster-tools' forecast" in unescape(html)
    assert re.findall("<strong>(.*?)</strong>", html) == ([state] if state else [])


FALLBACK = "Pace against the week's own reset (no click), conduct usage's own figures at list prices: within the line."


@pytest.mark.parametrize("more", [{}, {"allowance": None}, {"allowance": "x"}, {"allowance": ["x"]},
                                  {"source_why": "the usage source /x failed (exit 3)", "source_age": None}])
def test_without_the_forecast_the_old_lines_show_named_as_the_fallback(more):
    said = strip(found(**more))
    assert FALLBACK in said and "Budget line $5.00 to $7.00 an hour." in said and "Forecast" not in said


def test_with_the_forecast_s_reason_for_none_the_page_says_why_it_is_not_shown():
    said = strip(found(allowance=None, allowance_why="no price file, so no dollars"))
    assert FALLBACK in said and "quartermaster-tools' forecast is not shown: no price file, so no dollars." in said
    assert "forecast is not shown" not in strip(found(allowance=None, allowance_why=None))


def test_the_strip_s_chart_draws_the_recent_pace_beside_the_week_s_average():
    told = found(allowance=allowance(points_a_day=24.0))            # a point an hour: 78 left runs out 78 hours on, at 162
    down = fuel.model(told, NOW)["down"]
    assert down["recent"] == [(84.0, 78.0), (162.0, 0.0)] and down["projection"] == [(84.0, 78.0), (168.0, 56.0)]
    html = fuel.html(told, NOW)
    assert html.count('<polyline class="recent" points="84,22 162,100" fill="none" vector-effect="non-scaling-stroke"/>') == 1
    slow = fuel.model(found(allowance=allowance(points_a_day=6.0)), NOW)["down"]["recent"]
    assert slow == [(84.0, 78.0), (168.0, 57.0)]
    assert fuel.model(found(allowance=allowance(points_a_day=0.0)), NOW)["down"]["recent"] == [(84.0, 78.0), (168.0, 78.0)]


@pytest.mark.parametrize("more", [{}, {"allowance": None}, {"allowance": allowance(points_a_day=-1.0)},
                                  {"allowance": allowance(points_a_day="24")}, {"allowance": allowance(points_a_day=None)},
                                  {"weekly": 100, "allowance": allowance()}])
def test_no_recent_pace_without_a_figure_for_it_or_when_the_week_is_used_up(more):
    got = fuel.model(found(**more), NOW)
    assert got["down"]["recent"] is None and 'class="recent"' not in fuel.html(found(**more), NOW)
    assert "dotted line" not in got["title"]


def test_the_hover_says_what_the_dotted_line_is_and_when_the_bar_is_reached_at_it_in_place_of_the_24_hour_rate():
    said = title(found(allowance=allowance(), out24=30.0, target=NINETY)).splitlines()
    assert ("The dotted line is the recent pace, 24 points a day, from quartermaster-tools' forecast; at it 90% is reached "
            "Monday 08:43 UTC.") in said
    assert "Times are UTC." in said and not any("last 24 hours' rate" in s for s in said)
    assert "Runs out Mon about 15:30 at the last 24 hours' rate. Times are UTC." in title(found(out24=30.0)).splitlines()


def test_the_recent_pace_has_its_own_dotted_style():
    assert "stroke-dasharray" in declared(".fuel .recent") and "stroke: var(--fuel-real)" in declared(".fuel .recent")


# --- 3. each verdict names its line ---

@pytest.mark.parametrize("weekly, word", [(22, "under budget"), (45, "on budget"), (53, "over budget")])
def test_with_a_target_the_strip_s_word_says_it_is_for_the_target(weekly, word):
    assert f'<span class="fstate">{word} for the target</span>' in fuel.html(found(weekly=weekly, target=target()), NOW)
    assert f'<span class="fstate">{word if weekly != 53 else "on budget"}</span>' in fuel.html(found(weekly=weekly), NOW)


def test_the_fuel_page_s_pace_and_the_strip_s_word_each_name_their_line_at_one_moment():
    told = found(target=target(), pace="over the line and the allowance runs out before the reset")
    said = strip(told)
    assert "Pace against the week's own reset (no click), conduct usage's own figures at list prices: over the line" in said
    assert "under budget for the target" in text(fuel.html(told, NOW))


# --- 4. credits on or off ---

UNKNOWN = "Whether usage credits are switched on is not known to podium."


def test_wherever_the_fuel_page_speaks_of_credits_it_says_whether_they_are_on_is_not_known():
    spend = {"currency": "USD", "spent": 12.5, "credits": 50.0, "cap": None, "estimate": None, "drawn_early": False,
             "left": {"credits": 37.5, "cap_room": None, "binding": "credits", "amount": 37.5}, "projection": None,
             "projection_why": "the allowance is paying, not the credits"}
    assert strip(found(credits=spend)).count(UNKNOWN) == 1
    assert strip(found(credits_why="the allowance is paying, not the credits (week at 22%, spend unchanged)")).count(UNKNOWN) == 1
    assert UNKNOWN not in strip(found())


def test_the_strip_s_hover_says_it_when_it_says_credits_are_drawn():
    assert title(found(weekly=100)).splitlines()[-2:] == ["Credits are being drawn.", UNKNOWN]
    assert UNKNOWN not in title(found(weekly=40))


# --- 5. the age and the week's start from the reading's own times ---

def test_the_reading_s_age_is_the_page_s_time_less_the_reading_s_time():
    later = NOW + datetime.timedelta(hours=2, minutes=30)           # podium kept the answer: its age_hours is 0.5 still
    assert "Reading 3 h 0 min old." in strip(found(age=0.5), later)
    odd = found(age=0.5)
    odd["newest"]["time"] = "soon"
    assert "Reading 30 min old." in strip(odd, later)


def test_the_chart_s_days_run_from_the_reading_s_reset_less_a_week():
    told = found(resets_in=84.0)
    told["newest"]["resets"] = iso(after(84) - datetime.timedelta(minutes=4))     # the source's resets_in was worked out 4 minutes ago
    assert fuel.model(told, NOW)["down"]["starts"] == "21:36"
    assert "The chart's days run from 21:36 UTC, the time of the reset." in title(told).splitlines()
    told["newest"]["resets"] = None
    assert fuel.model(told, NOW)["down"]["starts"] == "21:40"


def test_a_forecast_about_the_fable_bar_draws_no_recent_pace_on_the_week_s_chart():
    """Written after the code (Request 127): the all-models chart is not the Fable bar's; seen to fail by breaking the code on purpose."""
    got = fuel.model(found(allowance=allowance(bar="Fable", fable=fable_part()), target=NINETY), NOW)
    assert got["down"]["recent"] is None and "dotted line" not in got["title"]


# --- 6. which per cent is reached (Request 129, Settled 244) ---


def everything(meant_target, applies=True, lasts_to=MONDAY, reaches=MONDAY):
    """Both pages and the hover for one answer with a forecast, a Fable part and a target (or none), as one text."""
    told = with_fable(found(allowance=allowance(fable=fable_part(reaches=reaches), target_applies=applies, lasts_to=lasts_to),
                            **({} if meant_target is None else {"target": meant_target})), 17)
    return strip(told) + "\n" + title(told) + "\n" + unescape(fuel.html(told, NOW))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("percent", [90, 75, 97.5])
def test_with_a_target_both_pages_say_its_per_cent_is_reached_never_the_bar(percent):
    said = everything(target(percent=percent))
    shown = f"{percent:g}%"
    assert f" | Used now | At the target | {shown} reached | Cost a point\nMain bar | 22% | 77.1% | Mon 08:43Z | $20.69\n" in said
    assert "\nFable (short) | 17% | 25% | Mon 08:43Z | $4.00\n" in said
    assert f"quartermaster-tools' forecast for it: short, {shown} is reached Monday 08:43 UTC." in said
    assert f"at it {shown} is reached Monday 08:43 UTC." in said
    assert "the bar is reached" not in said and "bar is reached" not in said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_without_a_target_that_applies_the_time_is_said_as_the_full_bar():
    for said in (everything(None, applies=False), everything(target(percent=90), applies=False)):
        assert " | Used now | 100% reached | Cost a point\nMain bar | 22% | Mon 08:43Z | $20.69\nFable (short) | 17% | Mon 08:43Z | $4.00\n" in said
        assert "at it 100% is reached Monday 08:43 UTC." in said and "90% is reached" not in said and "the bar is reached" not in said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("given", [None, {"reset": iso(after(24))}, {"percent": "90"}, {"percent": 120}, {"percent": True}, "90%"])
def test_a_target_that_applies_with_no_usable_per_cent_says_the_target_per_cent(given):
    said = everything(given)
    assert "| The target per cent reached |" in said
    assert "at it the target per cent is reached Monday 08:43 UTC." in said and "the bar is reached" not in said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_reset_and_never_are_said_in_words_with_a_target_and_without():
    with_target = everything(target(percent=90), lasts_to="the reset", reaches="never at this pace")
    assert "\nMain bar | 22% | 77.1% | not before the reset | $20.69\nFable (short) | 17% | 25% | never at this pace | $4.00\n" in with_target
    without = everything(None, applies=False, lasts_to="the reset", reaches="never at this pace")
    assert "\nMain bar | 22% | not before the reset | $20.69\nFable (short) | 17% | never at this pace | $4.00\n" in without


def test_meant_of_gives_the_per_cent_a_forecast_s_time_is_about():
    assert fuel.meant_of(found(allowance=allowance(), target=NINETY)) == "90%"
    assert fuel.meant_of(found(allowance=allowance(), target=target(percent=0))) == "0%"
    assert fuel.meant_of(found(allowance=allowance(target_applies=False), target=NINETY)) is None
    assert fuel.meant_of(found(allowance=None, target=NINETY)) is None and fuel.meant_of(found()) is None
    assert fuel.meant_of(found(allowance=allowance())) == "the target per cent"


@pytest.mark.parametrize("given", ["x", ["x"], 3])
def test_an_allowance_that_is_no_object_means_no_per_cent_and_nothing_raises(given):
    """Written after the code (Request 129), from a break on purpose no test caught."""
    told = with_fable(found(allowance=given, target=NINETY), 17)
    assert fuel.meant_of(told) is None
    assert "Fable bar 17% used." in strip(told) and "The Fable bar, a limit of its own: 17% used, 83% left." in title(told)


# --- 7. with the Fable bar named, its own figures and never the main bar's (Request 152) ---

TUESDAY = "2026-10-20T20:00Z"                # before the reset, which is on Wednesday 21 October, 21:40Z


def forecast(**how):
    return fuel.forecast_of(found(allowance=allowance(**how), target=NINETY))


def test_with_the_fable_bar_named_the_time_the_per_cent_and_the_dollars_are_its_own():
    got = forecast(bar="Fable", fable=dict(fable_part("early", TUESDAY), at_target=95.5, per_point=4.25))
    assert (got["lasts_to"], got["at_target"], got["per_point"]) == (TUESDAY, 95.5, 4.25)
    assert (got["bar"], got["state"], got["applies"], got["meant"], got["points_a_day"]) == ("Fable", "short", True, "90%", 24.0)


def test_with_the_main_bar_named_they_are_the_main_bar_s_though_the_fable_bar_has_figures():
    got = forecast(fable=dict(fable_part("early", TUESDAY), at_target=95.5, per_point=4.25))
    assert (got["lasts_to"], got["at_target"], got["per_point"]) == (MONDAY, 77.1, 20.69)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("fable", [None, "x", [], {}, {"reaches": None, "at_target": None, "per_point": None},
                                   {"reaches": " ", "at_target": "95", "per_point": {"used": 4.0}}, {"reaches": 5, "at_target": True}])
def test_what_the_fable_bar_does_not_give_is_not_known_and_never_the_main_bar_s(fable):
    got = forecast(bar="Fable", fable=fable)
    assert (got["lasts_to"], got["at_target"], got["per_point"]) == ("not known", None, None)
    said = strip(found(allowance=allowance(bar="Fable", fable=fable), target=NINETY))
    assert "\nFable | not known | not known | not known | not known\nMain bar | 22% | 77.1% | Mon 08:43Z | $20.69\n" in said


def test_with_no_target_the_fable_bar_s_per_cent_at_the_target_is_left_out_as_the_main_bar_s_is():
    got = forecast(bar="Fable", target_applies=False, fable=fable_part("early", TUESDAY))
    assert (got["at_target"], got["lasts_to"], got["meant"]) == (None, TUESDAY, None)


# --- 8. whose figures they are is said, and the source's reason stands beside them (Request 152) ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_bar_named_comes_first_and_the_verdict_names_it():
    said = strip(found(allowance=allowance(bar="Fable", at_target=25.0, per_point=4.0, fable=fable_part()), target=NINETY))
    assert '<p class="verdict">short against the target, by the Fable bar</p>\n' in said
    assert "\nFable | 17% | 25% | Mon 08:43Z | $4.00\nMain bar | 22% | 25% | Mon 08:43Z | $4.00\n" in said


LONG = "the target file /invented/" + "allowance-target/" * 30 + "x.conf is named and is not there"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("why, shown", [("the target file /x/<t>.conf is named and is not there", "the target file /x/<t>.conf is named and is not there"),
                                        ("two\n  lines.", "two lines"), (LONG, LONG)])
def test_a_reason_beside_a_forecast_is_said_after_every_figure(why, shown):
    plain = strip(found(allowance=allowance(), target=NINETY))
    said = strip(found(allowance=allowance(), target=NINETY, allowance_why=why))
    assert said == plain.replace("</p></div>", f" quartermaster-tools adds: {shown}.</p></div>") != plain


def test_a_reason_s_own_marks_are_text_on_the_page():
    html = podium.usage_strip(found(allowance=allowance(), allowance_why="a <b>bold</b> file"), NOW)
    assert "<b>" not in html


@pytest.mark.parametrize("why", [None, "", "  ", 5, ["x"]])
def test_with_no_words_of_a_reason_nothing_is_added(why):
    assert strip(found(allowance=allowance(), allowance_why=why)) == strip(found(allowance=allowance()))


def test_with_no_forecast_the_reason_is_said_as_before_and_once():
    said = strip(found(allowance=None, allowance_why="no price file, so no dollars"))
    assert said.count("no price file, so no dollars") == 1 and "adds:" not in said


# --- 9. a time at or after the reset never comes: the bar starts afresh then (gardener's M1, 26 December 2026) ---

RESET = minute(after(84))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("late", [RESET, minute(after(84 + 83)), minute(after(84 + 17 * 24)), "2027-01-12T13:24Z"])
def test_a_time_at_or_after_the_reset_is_said_as_the_reset_on_both_pages_and_the_hover(late):
    said = everything(NINETY, lasts_to=late, reaches=late)
    assert said == everything(NINETY, lasts_to="the reset", reaches="the reset") and "is reached" not in said
    assert "\nMain bar | 22% | 77.1% | not before the reset | $20.69\nFable (short) | 17% | 25% | not before the reset | $4.00\n" in said
    assert "is reached" not in everything(None, applies=False, lasts_to=late, reaches=late)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_so_is_the_fable_bar_s_when_it_is_the_bar_named():
    late = minute(after(84 + 83))
    said = strip(found(allowance=allowance(bar="Fable", lasts_to=late, fable=fable_part("early", late)), target=NINETY))
    assert said.count("| not before the reset |") == 2


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_time_one_minute_before_the_reset_is_said_with_its_day():
    assert everything(NINETY, lasts_to="2026-10-21T21:39Z", reaches="2026-10-21T21:39Z").count("| Wed 21:39Z |") == 2


@pytest.mark.parametrize("resets", [None, "soon", 5])
def test_with_a_reading_that_does_not_say_its_reset_the_time_is_said_as_it_is_given(resets):
    told = with_fable(found(allowance=allowance(fable=fable_part()), target=NINETY), 17)
    told["newest"]["resets"] = resets
    assert fuel.forecast_of(told)["lasts_to"] == fuel.fable_of(told)["reaches"] == MONDAY


# --- 10. every state on figures the source really gives (gardener's M2, M3 and I1 to I5, 26 December 2026) ---
# source_cases.json: what `allowance-figures --json` of quartermaster-tools printed for invented readings and transcripts, a target of 90% at 07:30Z
# on Friday 25 December, its deadline at 07:59Z, and the reset on Saturday the 26th, 02:00Z. When that command prints something new, they are made again from it.

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "source_cases.json"), encoding="utf-8") as f:
    CASES = json.load(f)


def pages(name, **more):
    """(the Fuel page's line, the strip's hover) of one case, at the time of its newest reading."""
    case = copy.deepcopy(CASES[name])
    at, ends = (fuel.when_of(case["newest"][k]) for k in ("time", "resets"))
    told = found(target=case["target"], allowance={**case["allowance"], **more})
    told["newest"].update(case["newest"], resets_in_hours=(ends - at).total_seconds() / 3600)
    return unescape(podium.usage_strip(told, at)), unescape(fuel.model(told, at)["title"])


def shown(name, **more):
    """The verdict and the table of one case, as lines; a case with no verdict begins with an empty one."""
    said = pages(name, **more)[0].split("<p>")[0]
    verdict = re.search(r'<p class="verdict">(.*?)</p>', said)
    return [verdict.group(1) if verdict else "", *said[verdict.end() if verdict else said.index(">") + 1:].strip().split("\n")[1:]]


HEAD = " | Used now | At the target | 90% reached | Cost a point"
FULL = " | Used now | 100% reached | Cost a point"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("name, lines", [
    ("short", ["short against the target", HEAD, "Main bar | 50% | 59.8% | not before the reset | $20.00"]),
    ("early", ["early against the target", HEAD, "Main bar | 70% | 99.6% | Thu 20:00Z | $25.00"]),
    ("fable", ["on course against the target, by the Fable bar", HEAD, "Fable | 70% | 89.6% | Fri 08:00Z | $5.00",
               "Main bar | 30% | 34.9% | not before the reset | $20.00"]),
    ("fable-over", ["CLICK NOW against the target, by the Fable bar", HEAD, "Fable | 92% | 113.5% | already used | $4.55",
                    "Main bar | 30% | 34.9% | not before the reset | $20.00"]),
    ("fable-over-no-dollars", ["CLICK NOW against the target, by the Fable bar", HEAD, "Fable | 92% | not known | already used | not known",
                               "Main bar | 30% | 34.9% | not before the reset | $40.00"]),
    ("main-over", ["CLICK NOW against the target", HEAD, "Main bar | 92% | 103.8% | already used | $16.67"]),
    ("main-over-idle", ["CLICK NOW against the target", HEAD, "Main bar | 92% | 92% | already used | $6.25"]),
    ("passed", ["DEADLINE PASSED against the target", FULL, "Main bar | 84% | not before the reset | $16.67"]),
    ("passed-fable", ["DEADLINE PASSED against the target", FULL, "Main bar | 30% | not before the reset | $20.00",
                      "Fable | 84% | not before the reset | $8.33"]),
    ("no-target-fable", ["", FULL, "Main bar | 30% | not before the reset | $44.00", "Fable | 9% | not before the reset | $10.00"]),
    ("begun", ["short against the target", HEAD, "Main bar | 0% | 0% | never at this pace | $28.00 assumed"]),
    ("assumed", ["short against the target", HEAD, "Main bar | 2% | 15% | not before the reset | $28.00 assumed"]),
])
def test_every_state_as_a_table(name, lines):
    assert shown(name) == lines


@pytest.mark.parametrize("name", ["main-over", "main-over-idle"])
def test_the_hover_says_that_a_bar_at_or_over_the_target_is_used_and_no_time(name):
    hover = pages(name)[1]
    assert "90% is reached" not in hover and "never reached" not in hover and "at it 90%" not in hover


def test_the_hover_s_sentence_on_the_fable_bar_says_that_it_is_used():
    assert "quartermaster-tools' forecast for it: CLICK NOW, 90% is already used." in pages("fable-over")[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_exactly_at_the_target_is_used_and_a_hair_under_is_not():
    assert shown("early", weekly=90)[-1] == "Main bar | 90% | 99.6% | already used | $25.00"
    assert shown("early", weekly=89.9)[-1] == "Main bar | 89.9% | 99.6% | Thu 20:00Z | $25.00"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_target_a_full_bar_is_used():
    assert shown("no-target-fable", weekly=100)[2] == "Main bar | 100% | already used | $44.00"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_once_the_target_s_time_has_passed_the_time_is_that_of_the_full_bar():
    ahead = {**CASES["passed"]["allowance"]["forecast"], "lasts_to": "2026-12-25T13:00Z"}
    assert shown("passed", weekly=96, forecast=ahead)[1:] == [FULL, "Main bar | 96% | Fri 13:00Z | $16.67"]
    assert "90%" not in "".join(pages("passed-fable"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_dollars_a_point_of_a_source_that_does_not_say_where_they_are_from_are_said_as_they_are():
    assert shown("short", per_point={"used": 28.0})[-1].endswith(" | $28.00")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("name", ["Sonnet", "fable", "<b>All</b>"])
def test_a_bar_of_another_name_gets_none_of_the_main_bar_s_figures_as_its_own(name):
    assert shown("short", bar=name) == [f"short against the target, by the {name} bar", HEAD, f"{name} | not known | not known | not known | not known",
                                        "Main bar | 50% | 59.8% | not before the reset | $20.00"]


def test_a_bar_s_name_is_text_on_the_page():
    told = found(allowance=allowance(bar="<b>x</b>", state="<i>y</i>"), target=NINETY)
    assert "<b>" not in podium.usage_strip(told, NOW) and "<i>" not in podium.usage_strip(told, NOW)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_table_s_cells_are_told_apart_by_a_reader_of_the_page_aloud():
    html = podium.usage_strip(found(allowance=allowance(fable=fable_part()), target=NINETY), NOW)
    assert html.count('<th scope="col">') == 4 and html.count('<th scope="row">') == 2 and html.count("<caption>") == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_the_week_used_up_and_credits_drawn_their_line_comes_before_the_table():
    spend = {"currency": "USD", "spent": 12.5, "credits": 50.0, "cap": None, "estimate": None, "drawn_early": False,
             "left": {"credits": 37.5, "cap_room": None, "binding": "credits", "amount": 37.5}, "projection": None, "projection_why": "one reading"}
    told = found(weekly=100, allowance=allowance(state="CLICK NOW"), credits=spend)
    said = strip(told)
    assert said.index("Weekly 100%") < said.index("Main bar |") and said.startswith('<div class="usage forecast pace-out"><p>')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_only_the_verdict_is_bold_and_the_table_has_its_style():
    assert "font-weight: 400" in declared(".usage.forecast") and declared("table.bars") and declared(".verdict")
