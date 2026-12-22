"""podium's Fuel page and Strip with quartermaster-tools' figures (PLAN.md, "podium's Fuel page and Strip", Settled 243, Request 127):
the Fable bar on both; the forecast of the `allowance` object in place of the list-price projection, with the old lines only as the
named fallback; each verdict naming its line; whether credits are on said to be not known; and the reading's age and the week's start
counted from the reading's own times. Now is Sunday 18 October 2026 09:40 UTC; with 84 hours to the reset the week began 84 hours ago
(Wednesday 21:40) and 22% is used, so 78 is left. Every figure is invented."""

import copy
import datetime
from html import unescape

import pytest
from test_fuel import NOW, after, found, iso
from test_fuel_budget import declared
from test_fuel_target import target, text

from bernstein import fuel, podium


def minute(when):
    return when.strftime("%Y-%m-%dT%H:%MZ")


MONDAY = minute(after(23.05))               # Monday 19 October 08:43 UTC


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
    told = with_fable(found(allowance=allowance(fable=fable_part())), 17)
    assert fuel.model(told, NOW)["fable"]["state"] == "short"
    assert '<span class="fsay">Fable 83% left · short</span>' in fuel.html(told, NOW)
    assert ("The Fable bar, a limit of its own: 17% used, 83% left; quartermaster-tools' forecast for it: short, "
            "the bar is reached Monday 08:43 UTC.") in title(told).splitlines()


@pytest.mark.parametrize("reaches, long, short", [
    ("the reset", "the bar lasts to the reset", "the bar lasts to the reset"),
    ("never at this pace", "the bar is never reached at this pace", "the bar is never reached at this pace"),
    ("when it likes", "the bar reached: when it likes", "the bar reached: when it likes")])
def test_when_the_bar_is_reached_is_said_in_the_forecast_s_own_words_when_it_is_no_time(reaches, long, short):
    told = with_fable(found(allowance=allowance(fable=fable_part(reaches=reaches))), 17)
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
    shown = strip(with_fable(found(allowance=allowance(fable=fable_part())), 17))
    assert "Fable bar 17% used; its forecast: short, the bar is reached Mon 08:43Z." in shown


def test_the_fable_bar_has_a_thin_style():
    assert "height: 6px" in declared(".gbar.thin")


# --- 2. the forecast in place of the list-price projection ---

def test_with_the_forecast_the_fuel_page_says_it_in_place_of_the_budget_line_and_the_list_price_pace():
    said = strip(found(allowance=allowance(), out24=30.0))
    assert ("Forecast (quartermaster-tools, from the reading at Sun 09:10Z): short against the target; at this pace 77.1% used by "
            "the target; the bar is reached Mon 08:43Z; $20.69 a point.") in said
    assert not any(gone in said for gone in ("Budget line", "Pace", "credits needed", "allowance out"))


def test_the_forecast_says_only_what_it_is_given():
    plain = strip(found(allowance=allowance(state=None, at_target=None, target_applies=False, lasts_to="the reset")))
    assert "Forecast (quartermaster-tools, from the reading at Sun 09:10Z): the bar lasts to the reset; $20.69 a point." in plain
    no_target = strip(found(allowance=allowance(state=None, at_target=50.0, target_applies=False)))
    assert "used by the target" not in no_target and "against the target" not in no_target
    fable = strip(found(allowance=allowance(bar="Fable")))
    assert "the Fable bar is reached Mon 08:43Z" in fable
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
    said = title(found(allowance=allowance(), out24=30.0)).splitlines()
    assert ("The dotted line is the recent pace, 24 points a day, from quartermaster-tools' forecast; at it the bar is reached "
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
    got = fuel.model(found(allowance=allowance(bar="Fable")), NOW)
    assert got["down"]["recent"] is None and "dotted line" not in got["title"]
    assert "the Fable bar is reached Mon 08:43Z" in strip(found(allowance=allowance(bar="Fable")))
