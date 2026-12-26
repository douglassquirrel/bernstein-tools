"""podium's Fuel page and Strip with quartermaster-tools' figures (PLAN.md, "podium's Fuel page and Strip", Settled 243, Request 127):
the Fable bar on both; the forecast of the `allowance` object in place of the list-price projection, with the old lines only as the
named fallback; each verdict naming its line; whether credits are on said to be not known; and the reading's age and the week's start
counted from the reading's own times. Now is Sunday 18 October 2026 09:40 UTC; with 84 hours to the reset the week began 84 hours ago
(Wednesday 21:40) and 22% is used, so 78 is left. Every figure is invented."""

import copy
import datetime
import json
import os
from html import unescape

import pytest
from test_fuel import NOW, after, found, iso
from test_fuel_budget import declared
from test_fuel_target import target, text

from bernstein import fuel, podium


def minute(when):
    return when.strftime("%Y-%m-%dT%H:%MZ")


MONDAY = minute(after(23.05))               # Monday 19 October 08:43 UTC
waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")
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


def strip(usage, now=NOW):
    return unescape(podium.usage_strip(usage, now))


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


def test_the_fuel_page_says_the_fable_bar_after_the_weekly_figure():
    said = strip(with_fable(found(), 17))
    assert "Fable bar 17% used." in said and said.index("Weekly 22%") < said.index("Fable bar") < said.index("Last 3 h")
    shown = strip(with_fable(found(allowance=allowance(fable=fable_part()), target=NINETY), 17))
    assert "Fable bar 17% used; its forecast: short, 90% is reached Mon 08:43Z." in shown


def test_the_fable_bar_has_a_thin_style():
    assert "height: 6px" in declared(".gbar.thin")


# --- 2. the forecast in place of the list-price projection ---

def test_with_the_forecast_the_fuel_page_says_it_in_place_of_the_budget_line_and_the_list_price_pace():
    said = strip(found(allowance=allowance(), out24=30.0, target=NINETY))
    assert ("Forecast (quartermaster-tools, from the reading at Sun 09:10Z): short against the target; at this pace 77.1% used by "
            "the target; 90% is reached Mon 08:43Z; $20.69 a point.") in said
    assert not any(gone in said for gone in ("Budget line", "Pace", "credits needed", "allowance out"))


def test_the_forecast_says_only_what_it_is_given():
    plain = strip(found(allowance=allowance(state=None, at_target=None, target_applies=False, lasts_to="the reset")))
    assert "Forecast (quartermaster-tools, from the reading at Sun 09:10Z): the bar lasts to the reset; $20.69 a point." in plain
    no_target = strip(found(allowance=allowance(state=None, at_target=50.0, target_applies=False)))
    assert "used by the target" not in no_target and "against the target" not in no_target
    fable = strip(found(allowance=allowance(bar="Fable", fable=fable_part()), target=NINETY))
    assert "90% of the Fable bar is reached Mon 08:43Z" in fable
    bare = strip(found(allowance={"time": "soon", "forecast": "x", "per_point": None}))
    assert "Forecast (quartermaster-tools): no figures given." in bare and "Pace" not in bare


@pytest.mark.parametrize("state, kind", [("on course", "within"), ("short", "within"), ("early", "over"), ("CLICK NOW", "out"),
                                         ("DEADLINE PASSED", "out"), (None, "none"), ("odd", "none")])
def test_with_the_forecast_the_page_s_colour_follows_its_state(state, kind):
    html = podium.usage_strip(found(allowance=allowance(state=state)), NOW)
    assert html.startswith(f'<p class="usage pace-{kind}">') and "Forecast (quartermaster-tools" in html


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
    got = fuel.model(found(allowance=allowance(bar="Fable"), target=NINETY), NOW)
    assert got["down"]["recent"] is None and "dotted line" not in got["title"]
    assert "90% of the Fable bar is reached Mon 08:43Z" in strip(found(allowance=allowance(bar="Fable", fable=fable_part()), target=NINETY))


# --- 6. which per cent is reached (Request 129, Settled 244) ---


def everything(meant_target, applies=True, lasts_to=MONDAY, reaches=MONDAY):
    """Both pages and the hover for one answer with a forecast, a Fable part and a target (or none), as one text."""
    told = with_fable(found(allowance=allowance(fable=fable_part(reaches=reaches), target_applies=applies, lasts_to=lasts_to),
                            **({} if meant_target is None else {"target": meant_target})), 17)
    return strip(told) + "\n" + title(told) + "\n" + unescape(fuel.html(told, NOW))


@pytest.mark.parametrize("percent", [90, 75, 97.5])
def test_with_a_target_both_pages_say_its_per_cent_is_reached_never_the_bar(percent):
    said = everything(target(percent=percent))
    shown = f"{percent:g}%"
    assert f"Fable bar 17% used; its forecast: short, {shown} is reached Mon 08:43Z." in said
    assert f"the target; {shown} is reached Mon 08:43Z; $20.69 a point." in said
    assert f"quartermaster-tools' forecast for it: short, {shown} is reached Monday 08:43 UTC." in said
    assert f"at it {shown} is reached Monday 08:43 UTC." in said
    assert "the bar is reached" not in said and "bar is reached" not in said


def test_without_a_target_that_applies_the_time_is_said_as_the_full_bar():
    for said in (everything(None, applies=False), everything(target(percent=90), applies=False)):
        assert "Fable bar 17% used; its forecast: short, 100% is reached Mon 08:43Z." in said
        assert "Forecast (quartermaster-tools, from the reading at Sun 09:10Z): short; 100% is reached Mon 08:43Z;" in said
        assert "at it 100% is reached Monday 08:43 UTC." in said and "90% is reached" not in said and "the bar is reached" not in said


@pytest.mark.parametrize("given", [None, {"reset": iso(after(24))}, {"percent": "90"}, {"percent": 120}, {"percent": True}, "90%"])
def test_a_target_that_applies_with_no_usable_per_cent_says_the_target_per_cent(given):
    said = everything(given)
    assert "Fable bar 17% used; its forecast: short, the target per cent is reached Mon 08:43Z." in said
    assert "at it the target per cent is reached Monday 08:43 UTC." in said and "the bar is reached" not in said


def test_the_reset_and_never_are_said_of_the_per_cent_with_a_target_and_of_the_bar_without():
    with_target = everything(target(percent=90), lasts_to="the reset", reaches="never at this pace")
    assert "the target; 90% is not reached before the reset; $20.69" in with_target
    assert "its forecast: short, 90% is never reached at this pace." in with_target
    without = everything(None, applies=False, lasts_to="the reset", reaches="never at this pace")
    assert "Forecast (quartermaster-tools, from the reading at Sun 09:10Z): short; the bar lasts to the reset;" in without
    assert "its forecast: short, 100% is never reached at this pace." in without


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


@pytest.mark.parametrize("fable", [None, "x", [], {}, {"reaches": None, "at_target": None, "per_point": None},
                                   {"reaches": " ", "at_target": "95", "per_point": {"used": 4.0}}, {"reaches": 5, "at_target": True}])
def test_what_the_fable_bar_does_not_give_is_not_known_and_never_the_main_bar_s(fable):
    got = forecast(bar="Fable", fable=fable)
    assert (got["lasts_to"], got["at_target"], got["per_point"]) == ("not known", None, None)
    said = strip(found(allowance=allowance(bar="Fable", fable=fable), target=NINETY))
    named = said.split("the main bar: ")[0]
    assert "when 90% of the Fable bar is reached: not known" in named and not any(main in named for main in ("Mon 08:43Z", "77.1%", "$20.69"))


def test_with_no_target_the_fable_bar_s_per_cent_at_the_target_is_left_out_as_the_main_bar_s_is():
    got = forecast(bar="Fable", target_applies=False, fable=fable_part("early", TUESDAY))
    assert (got["at_target"], got["lasts_to"], got["meant"]) == (None, TUESDAY, None)


# --- 8. whose figures they are is said, and the source's reason stands beside them (Request 152) ---

@waiting
def test_the_forecast_says_that_its_figures_are_the_fable_bar_s():
    said = strip(found(allowance=allowance(bar="Fable", at_target=25.0, per_point=4.0, fable=fable_part()), target=NINETY))
    assert ("Forecast (quartermaster-tools, from the reading at Sun 09:10Z): short against the target; at this pace 25% of the Fable bar used by the "
            "target; 90% of the Fable bar is reached Mon 08:43Z; $4.00 a point of the Fable bar; the main bar: 25% used by the target, 90% is reached "
            "Mon 08:43Z, $4.00 a point.") in said


LONG = "the target file /invented/" + "allowance-target/" * 30 + "x.conf is named and is not there"


@pytest.mark.parametrize("why, shown", [("the target file /x/<t>.conf is named and is not there", "the target file /x/<t>.conf is named and is not there"),
                                        ("two\n  lines.", "two lines"), (LONG, LONG)])
def test_a_reason_beside_a_forecast_is_said_after_every_figure(why, shown):
    plain = strip(found(allowance=allowance(), target=NINETY))
    assert strip(found(allowance=allowance(), target=NINETY, allowance_why=why)) == plain.replace("</p>", f" quartermaster-tools adds: {shown}.</p>")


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


@pytest.mark.parametrize("late", [RESET, minute(after(84 + 83)), minute(after(84 + 17 * 24)), "2027-01-12T13:24Z"])
def test_a_time_at_or_after_the_reset_is_said_as_the_reset_on_both_pages_and_the_hover(late):
    said = everything(NINETY, lasts_to=late, reaches=late)
    assert said == everything(NINETY, lasts_to="the reset", reaches="the reset") and "is reached" not in said
    assert "its forecast: short, 90% is not reached before the reset." in said and "the target; 90% is not reached before the reset; $20.69" in said
    plain = everything(None, applies=False, lasts_to=late, reaches=late)
    assert "its forecast: short, the bar lasts to the reset." in plain and "is reached" not in plain


def test_so_is_the_fable_bar_s_when_it_is_the_bar_named():
    said = strip(found(allowance=allowance(bar="Fable", fable=fable_part("early", minute(after(84 + 83)))), target=NINETY))
    assert "90% of the Fable bar is not reached before the reset" in said and "is reached" not in said


def test_a_time_one_minute_before_the_reset_is_said_with_its_day():
    said = everything(NINETY, lasts_to="2026-10-21T21:39Z", reaches="2026-10-21T21:39Z")
    assert "short, 90% is reached Wed 21:39Z." in said and "the target; 90% is reached Wed 21:39Z;" in said


@pytest.mark.parametrize("resets", [None, "soon", 5])
def test_with_a_reading_that_does_not_say_its_reset_the_time_is_said_as_it_is_given(resets):
    told = with_fable(found(allowance=allowance(fable=fable_part()), target=NINETY), 17)
    told["newest"]["resets"] = resets
    assert fuel.forecast_of(told)["lasts_to"] == fuel.fable_of(told)["reaches"] == MONDAY


# --- 10. every state on figures the source really gives (gardener's M2, M3 and I1 to I5, 26 December 2026) ---
# source_cases.json: what `allowance-figures --json` of quartermaster-tools printed for invented readings and transcripts, a target of 90% at 07:30Z
# on Friday 25 December, its deadline at 07:59Z, and the reset on Saturday the 26th, 02:00Z.

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "source_cases.json"), encoding="utf-8") as f:
    CASES = json.load(f)
MAIN_BESIDE = "; the main bar: 34.9% used by the target, 90% is not reached before the reset, $20.00 a point."


def pages(name, **more):
    """(the Fuel page's line, the strip's hover) of one case, at the time of its newest reading."""
    case = copy.deepcopy(CASES[name])
    at, ends = (fuel.when_of(case["newest"][k]) for k in ("time", "resets"))
    told = found(target=case["target"], allowance={**case["allowance"], **more})
    told["newest"].update(case["newest"], resets_in_hours=(ends - at).total_seconds() / 3600)
    return unescape(podium.usage_strip(told, at)), unescape(fuel.model(told, at)["title"])


def forecast_line(name, **more):
    said = pages(name, **more)[0]
    return said[said.index("Forecast ("):].split("Z): ", 1)[1].split(" Reading ")[0]


@pytest.mark.parametrize("name, said", [
    ("short", "short against the target; at this pace 59.8% used by the target; 90% is not reached before the reset; $20.00 a point."),
    ("early", "early against the target; at this pace 99.6% used by the target; 90% is reached Thu 20:00Z; $25.00 a point."),
])
def test_the_main_bar_s_ordinary_states(name, said):
    assert forecast_line(name) == said


@waiting
@pytest.mark.parametrize("name, said", [
    ("fable", "on course against the target; at this pace 89.6% of the Fable bar used by the target; 90% of the Fable bar is reached Fri 08:00Z; $5.00 a "
              "point of the Fable bar" + MAIN_BESIDE),
    ("fable-over", "CLICK NOW against the target; at this pace 113.5% of the Fable bar used by the target; 90% of the Fable bar is already used; $4.55 a "
                   "point of the Fable bar" + MAIN_BESIDE),
    ("fable-over-no-dollars", "CLICK NOW against the target; 90% of the Fable bar is already used" + MAIN_BESIDE.replace("$20", "$40")),
])
def test_with_the_fable_bar_named_its_figures_come_first_and_the_main_bar_s_follow(name, said):
    assert forecast_line(name) == said


@waiting
@pytest.mark.parametrize("name, said", [
    ("main-over", "CLICK NOW against the target; at this pace 103.8% used by the target; 90% is already used; $16.67 a point."),
    ("main-over-idle", "CLICK NOW against the target; at this pace 92% used by the target; 90% is already used; $6.25 a point."),
])
def test_a_bar_at_or_over_the_target_is_said_to_be_used_and_never_reached_at_a_time(name, said):
    assert forecast_line(name) == said
    hover = pages(name)[1]
    assert "90% is reached" not in hover and "never reached" not in hover and "at it 90%" not in hover


@waiting
def test_the_fable_bar_s_own_sentences_say_that_it_is_used():
    line, hover = pages("fable-over")
    assert "Fable bar 92% used; its forecast: CLICK NOW, 90% is already used." in line
    assert "quartermaster-tools' forecast for it: CLICK NOW, 90% is already used." in hover
    assert "Fable bar 92% used; its forecast: CLICK NOW, 90% is already used." in pages("fable-over-no-dollars")[0]


@waiting
def test_exactly_at_the_target_is_used_and_a_hair_under_is_not():
    assert "90% is already used" in forecast_line("early", weekly=90) and "90% is reached Thu 20:00Z" in forecast_line("early", weekly=89.9)


@waiting
def test_with_no_target_a_full_bar_is_used():
    assert "100% is already used" in forecast_line("no-target-fable", weekly=100)


@waiting
def test_once_the_target_s_time_has_passed_the_time_is_that_of_the_full_bar():
    assert forecast_line("passed") == "DEADLINE PASSED against the target; the bar lasts to the reset; $16.67 a point."
    assert forecast_line("passed", weekly=92) == forecast_line("passed")
    ahead = {**CASES["passed"]["allowance"]["forecast"], "lasts_to": "2026-12-25T13:00Z"}
    assert "; 100% is reached Fri 13:00Z;" in forecast_line("passed", weekly=96, forecast=ahead)
    line, hover = pages("passed-fable")
    assert "Fable bar 84% used; its forecast: the bar lasts to the reset." in line and "90%" not in line + hover


def test_with_no_target_the_fable_bar_lasts_to_the_reset():
    assert "Fable bar 9% used; its forecast: the bar lasts to the reset." in pages("no-target-fable")[0]


@waiting
@pytest.mark.parametrize("name", ["begun", "assumed"])
def test_dollars_a_point_that_no_reading_gave_are_said_to_be_assumed(name):
    assert forecast_line(name).endswith("; $28.00 a point assumed.")


def test_dollars_a_point_of_a_source_that_does_not_say_where_they_are_from_are_said_as_they_are():
    assert forecast_line("short", per_point={"used": 28.0}).endswith("; $28.00 a point.")


@waiting
@pytest.mark.parametrize("name", ["Sonnet", "fable", "All Models"])
def test_a_bar_of_another_name_gets_none_of_the_main_bar_s_figures_as_its_own(name):
    assert forecast_line("short", bar=name) == (
        f"short against the target; when 90% of the {name} bar is reached: not known; the main bar: 59.8% used by the target, 90% is not reached before "
        "the reset, $20.00 a point.")
