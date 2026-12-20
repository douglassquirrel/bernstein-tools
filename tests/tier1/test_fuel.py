"""The Fuel block of podium's strip (Requests 109 and 110, PLAN.md question 161): three small pictures made from what `conduct usage --json` says.
A gauge of what is left of the week's allowance, with a mark where an even week would be; a column for each of the last 24 hours with a dashed
line at the rate that lasts to the reset; the road to the reset, a dot for now, a post for the reset, and a thick line to the post or to a cross
where the allowance runs out at the last 24 hours' rate. The pictures are worked out first (`model`) and drawn after (`html`). Now is 18 October
2026 09:40 UTC (a Sunday); every figure is invented, and one week is the one worked out by hand in tests/tier1/test_usage.py."""

import datetime
import re

import pytest
from test_usage import NOW
from test_usage import made as week

from bernstein import fuel

UTC = datetime.timezone.utc


def iso(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def after(hours):
    return NOW + datetime.timedelta(hours=hours)


def newest(weekly=22, resets_in=84.0, age=0.5, stale=False):
    return {"time": iso(after(-age)), "weekly": weekly, "resets": iso(after(resets_in)), "fable": None, "spent": None, "cap": None,
            "credits": None, "currency": None, "source": None, "age_hours": age, "stale": stale, "stale_after_hours": 6,
            "resets_in_hours": resets_in}


def found(weekly=22, resets_in=84.0, hours=None, line=6.0, out24=None, out3=None, age=0.5, stale=False, estimate=None, **more):
    """What conduct usage --json says, made by hand: 24 hours of $4 unless given, so $4 an hour over the 24 and $96 a day."""
    hours = [4.0] * 24 if hours is None else hours
    rate24, rate3 = sum(hours) / 24, sum(hours[-3:]) / 3
    projection = {"points_left": 100 - weekly, "dollars_left": 1.0,
                  "3h": {"rate": rate3, "pace": "x", "runs_out": None if out3 is None else iso(after(out3))},
                  "24h": {"rate": rate24, "pace": "x", "runs_out": None if out24 is None else iso(after(out24))}}
    out = {"now": iso(NOW), "readings": 3, "bad_lines": [], "newest": newest(weekly, resets_in, age, stale),
           "rates": {"1h": {"total": hours[-1], "by_family": {}}, "3h": {"total": rate3, "by_family": {}},
                     "24h": {"total": rate24, "by_family": {}}},
           "budget_line": {"low": line - 1, "high": line + 1, "median": line} if line is not None else None,
           "estimate": estimate, "projection": projection, "projection_why": None, "credits": None, "credits_why": None,
           "hours": [{"start": iso(after(k - 24)), "dollars": h} for k, h in enumerate(hours)], "pace": "within the line"}
    out.update(more)
    return out


# --- the gauge: what is left, and where an even week would be ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_gauge_says_what_is_left_and_where_an_even_week_would_be():
    gauge = fuel.model(found(weekly=22, resets_in=84.0), NOW)["gauge"]
    assert (gauge["left"], gauge["even"], gauge["text"], gauge["words"]) == (78.0, 50.0, "78% left", "fuel in hand")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("weekly, resets_in, words", [
    (22, 84.0, "fuel in hand"), (50, 84.0, "about even"), (45, 84.0, "about even"), (44.9, 84.0, "fuel in hand"),
    (55, 84.0, "about even"), (55.1, 84.0, "ahead of budget"), (90, 84.0, "ahead of budget"),
    (1, 167.9, "about even"),          # just after a reset: 99 left, an even week 99.9
    (97, 1.0, "fuel in hand"),         # an hour before one: 3 left, an even week 0.6
    (3, 1.0, "fuel in hand")])
def test_the_words_say_whether_there_is_fuel_in_hand_or_it_is_about_even_or_it_is_ahead_of_budget(weekly, resets_in, words):
    assert fuel.model(found(weekly=weekly, resets_in=resets_in), NOW)["gauge"]["words"] == words


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("weekly, said", [(0, "100% left"), (1, "99% left"), (50, "50% left"), (99, "1% left"), (99.6, "under 1% left"),
                                          (100, "used up"), (120, "used up")])
def test_the_figure_is_whole_and_left_0_1_50_99_and_100_are_said_plainly(weekly, said):
    gauge = fuel.model(found(weekly=weekly), NOW)["gauge"]
    assert gauge["text"] == said
    assert gauge["left"] == (0.0 if weekly >= 100 else 100 - weekly) and (gauge["words"] == "used up") == (weekly >= 100)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_estimate_of_now_is_what_the_gauge_goes_by_and_says_about():
    gauge = fuel.model(found(weekly=22, estimate={"low": 24.0, "high": 26.0, "age_hours": 3.0}), NOW)["gauge"]
    assert (gauge["left"], gauge["text"]) == (75.0, "about 75% left")
    same = fuel.model(found(weekly=22, estimate={"low": 22.0, "high": 22.4, "age_hours": 0.1}), NOW)["gauge"]
    assert same["text"] == "78% left"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_mark_is_the_share_of_the_week_still_to_come_and_may_sit_at_the_end_of_the_bar():
    assert fuel.model(found(weekly=50, resets_in=84.0), NOW)["gauge"]["even"] == 50.0
    assert fuel.model(found(weekly=50, resets_in=168.0), NOW)["gauge"]["even"] == 100.0
    assert fuel.model(found(weekly=50, resets_in=0.5), NOW)["gauge"]["even"] == pytest.approx(0.2976, abs=0.001)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reading_of_a_week_that_has_ended_has_no_gauge_and_no_road_but_says_so_and_still_shows_the_cost():
    got = fuel.model(found(resets_in=-3.0), NOW)
    assert got["gauge"] is None and got["road"] is None and got["burn"] is not None
    assert got["state"] == "none" and "week has ended" in got["why"]


# --- the burn: a column for each of the last 24 hours ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_burn_has_24_columns_the_two_figures_and_a_dashed_line_at_the_rate_that_lasts():
    burn = fuel.model(found(hours=[4.0] * 21 + [20.0, 20.0, 20.0], line=6.0), NOW)["burn"]
    assert len(burn["hours"]) == 24 and burn["line"] == 6.0
    assert burn["over"] == [False] * 21 + [True] * 3
    assert (burn["hour"], burn["day"]) == (20.0, 84.0 + 60.0) and burn["words"] == "$20 an hour · $144 a day"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("hours, words", [([0.0] * 24, "$0 an hour · $0 a day"), ([0.1] * 24, "$0.10 an hour · $2.40 a day"),
                                          ([9.99] * 24, "$9.99 an hour · $240 a day"), ([23.4] * 24, "$23 an hour · $562 a day")])
def test_the_figures_are_dollars_with_cents_only_under_ten(hours, words):
    assert fuel.model(found(hours=hours), NOW)["burn"]["words"] == words


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_hour_far_dearer_than_the_rest_does_not_hide_the_others():
    burn = fuel.model(found(hours=[4.0] * 23 + [400.0], line=6.0), NOW)["burn"]
    assert burn["heights"][-1] == 1.0
    assert all(h >= fuel.LEAST for h in burn["heights"][:-1])           # a sliver at least: the others are seen
    assert burn["line_at"] > 0 and burn["line_at"] < 0.1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dashed_line_is_always_on_the_picture_even_when_every_hour_is_far_under_it():
    burn = fuel.model(found(hours=[0.1] * 24, line=6.0), NOW)["burn"]
    assert 0 < burn["line_at"] <= 1 and max(burn["heights"]) < burn["line_at"] and not any(burn["over"])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_line_no_hour_is_over_and_none_is_drawn():
    burn = fuel.model(found(line=None), NOW)["burn"]
    assert burn["line"] is None and burn["line_at"] is None and not any(burn["over"])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_all_24_hours_quiet_is_a_row_of_columns_that_says_what_it_is():
    got = fuel.model(found(hours=[0.0] * 24), NOW)["burn"]
    assert got["heights"] == [0.0] * 24 and got["words"].startswith("$0 an hour")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_dollar_figures_is_said_and_never_a_flat_row_of_columns():
    got = fuel.model(found(rates=None, hours=None, budget_line=None), NOW)
    assert got["burn"] is None and got["burn_why"] == "no dollar figures (no prices file, or no transcripts to count)"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_hours_that_conduct_did_not_give_are_said_and_the_rates_are_still_told():
    thing = found()
    del thing["hours"]
    got = fuel.model(thing, NOW)
    assert got["burn"] is None and "hours" in got["burn_why"]


# --- the road to the reset ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_when_the_allowance_lasts_the_thick_line_runs_to_the_post():
    road = fuel.model(found(resets_in=84.0), NOW)["road"]
    assert (road["now"], road["end"], road["ends"], road["words"], road["small"]) == (0.5, 1.0, "post", "Lasts to the reset", None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_when_it_runs_out_the_line_runs_to_a_cross_and_the_words_name_the_day_and_the_half_hour():
    road = fuel.model(found(resets_in=84.0, out24=30.0), NOW)["road"]        # Sunday 09:40 + 30 h: Monday 15:40
    assert road["ends"] == "cross" and road["end"] == pytest.approx(1 - (84.0 - 30.0) / 168.0)
    assert road["words"] == "Runs out Mon about 15:30"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("hours_out, said", [(2.0, "Runs out Sun about 11:30"), (14.3, "Runs out Mon about 00:00"),
                                              (38.0, "Runs out Tue about 00:00"), (140.0, "Runs out Fri about 06:00")])
def test_run_out_today_tomorrow_the_day_after_and_in_six_days(hours_out, said):
    assert fuel.model(found(resets_in=160.0, out24=hours_out), NOW)["road"]["words"] == said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_half_hour_rounds_to_the_nearest_and_the_clock_is_utc():
    assert fuel.model(found(resets_in=80.0, out24=0.25), NOW)["road"]["words"] == "Runs out Sun about 10:00"       # 09:55
    assert fuel.model(found(resets_in=80.0, out24=0.1), NOW)["road"]["words"] == "Runs out Sun about 10:00"        # 09:46: nearer 10:00
    assert fuel.model(found(resets_in=80.0, out24=0.01), NOW)["road"]["words"] == "Runs out Sun about 09:30"       # 09:40: nearer 09:30


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_few_minutes_before_the_reset_the_cross_and_the_post_do_not_cover_each_other():
    road = fuel.model(found(resets_in=10.0, out24=9.9), NOW)["road"]
    assert road["ends"] == "cross" and road["end"] <= 1.0 - fuel.GAP and road["post"] == 1.0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("resets_in, now_at", [(168.0, 0.0), (167.0, 1 / 168), (84.0, 0.5), (1.0, 167 / 168), (0.001, 1.0)])
def test_the_dot_for_now_is_where_the_week_has_got_to_and_may_be_at_the_very_start_or_end(resets_in, now_at):
    assert fuel.model(found(resets_in=resets_in), NOW)["road"]["now"] == pytest.approx(now_at, abs=1e-5)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_when_only_the_last_3_hours_rate_would_end_it_early_one_small_line_says_so():
    road = fuel.model(found(resets_in=84.0, out24=None, out3=30.0), NOW)["road"]
    assert road["ends"] == "post" and road["words"] == "Lasts to the reset"
    assert road["small"] == "At the last 3 hours' rate: out Mon about 15:30"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("out24, out3", [(None, None), (30.0, None), (30.0, 20.0)])
def test_there_is_no_small_line_when_both_last_when_only_the_long_rate_ends_it_or_both_do(out24, out3):
    assert fuel.model(found(resets_in=84.0, out24=out24, out3=out3), NOW)["road"]["small"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_projection_the_road_has_the_dot_and_the_post_and_no_thick_line_and_says_why():
    got = fuel.model(found(projection=None, projection_why="no rate yet"), NOW)
    assert got["road"]["end"] is None and got["road"]["ends"] is None and got["road"]["words"] == "no projection yet"
    assert got["state"] == "unknown"


# --- the colour, never alone ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("kw, state", [({}, "lasts"), ({"out24": 40.0}, "out"), ({"out24": 24.5}, "out"), ({"out24": 23.5}, "soon"),
                                       ({"out24": 5.0}, "soon"), ({"weekly": 100}, "used"), ({"weekly": 100, "out24": 40.0}, "used"),
                                       ({"out3": 5.0}, "lasts"), ({"projection": None}, "unknown")])
def test_quiet_while_it_lasts_a_warning_when_the_24_hour_rate_ends_it_before_the_reset_and_stronger_within_a_day_or_used_up(kw, state):
    assert fuel.model(found(resets_in=84.0, **kw), NOW)["state"] == state


# --- old and missing figures are said ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stale_reading_says_how_old_it_is_and_a_fresh_one_says_nothing_of_age():
    assert fuel.model(found(age=9.0, stale=True), NOW)["stale"] == "reading 9 h old"
    assert fuel.model(found(age=26.0, stale=True), NOW)["stale"] == "reading 1 d 2 h old"
    assert fuel.model(found(age=0.4, stale=True), NOW)["stale"] == "reading 24 min old"
    assert fuel.model(found(age=3.0, stale=False), NOW)["stale"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_reading_nothing_is_drawn_and_the_words_say_so():
    got = fuel.model(found(newest=None, projection=None, estimate=None, budget_line=None), NOW)
    assert (got["gauge"], got["road"], got["state"]) == (None, None, "none")
    assert got["why"] == "no usage reading yet: bernstein records one when it reads the usage tool"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_failure_of_conduct_usage_is_not_known_with_its_words_and_a_podium_not_asked_to_say_makes_no_block():
    assert fuel.model("conduct usage failed (exit 4)", NOW)["why"] == "not known: conduct usage failed (exit 4)"
    assert fuel.model("conduct usage failed (exit 4)", NOW)["state"] == "none"
    assert fuel.model(None, NOW) is None and fuel.html(None, NOW, "t") == ""


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_odd_shape_is_never_an_error():
    for odd in ({}, {"newest": 3}, {"newest": {"weekly": "x", "resets_in_hours": None}}, {"hours": "no", "rates": 5},
                {"newest": newest(), "projection": [], "hours": [1, 2], "budget_line": {"median": "x"}}, [], 5):
        assert isinstance(fuel.html(odd, NOW, "t"), str)


# --- credits are drawn at 100% ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_at_100_percent_it_says_credits_are_being_drawn_with_what_is_left_under_the_cap_if_known():
    credits = {"currency": "GBP", "spent": 150.0, "credits": None, "cap": 200.0,
               "left": {"credits": None, "cap_room": 50.0, "binding": "cap", "amount": 42.5, "amount_usd": 56.0}}
    assert fuel.model(found(weekly=100, credits=credits), NOW)["credits"] == "Credits are being drawn: £43 left under the cap"
    assert fuel.model(found(weekly=100), NOW)["credits"] == "Credits are being drawn"
    assert fuel.model(found(weekly=99, credits=credits), NOW)["credits"] is None
    other = dict(credits, currency="USD", left=dict(credits["left"], binding="credits", amount=7.0))
    assert fuel.model(found(weekly=100, credits=other), NOW)["credits"] == "Credits are being drawn: $7 of credits left"


# --- the week worked out by hand in test_usage.py ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_week_worked_out_by_hand_runs_out_before_the_reset_in_under_a_day():
    got = fuel.model(week(), NOW)           # weekly 96 at 08:40, resets 20 Oct 02:00: 40 h 20 min to go; 24 h rate runs out Sun 23:38
    assert got["state"] == "soon" and got["gauge"]["words"] == "ahead of budget"
    assert got["road"]["words"] == "Runs out Sun about 23:30" and got["burn"]["hour"] == pytest.approx(1.3333, abs=1e-3)
    assert got["burn"]["day"] == pytest.approx(84.0) and len(got["burn"]["hours"]) == 24
    assert got["road"]["small"] is None and got["stale"] is None


# --- the drawing ---

def drawn(thing=None, **kw):
    return fuel.html(found(**kw) if thing is None else thing, NOW, "tok/en")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_block_is_one_link_to_fuel_and_server_with_the_token_quoted_and_a_class_for_its_state():
    html = drawn(out24=40.0)
    assert html.count("<a ") == 1 and 'href="/fuel?t=tok%2Fen"' in html and 'class="fuel fuel-out"' in html
    assert html.endswith(fuel.MARK) is False and "<script" not in html and "http" not in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_there_are_three_pictures_each_once_and_hidden_from_a_screen_reader_that_is_told_by_the_words():
    html = drawn()
    for picture in ("gauge", "burn", "road"):
        assert html.count(f'data-picture="{picture}"') == 1
    assert html.count("<svg") == len(re.findall(r"<svg[^>]*aria-hidden=\"true\"", html)) == 1 and "role=" not in html
    assert html.count("aria-hidden=\"true\"") == 3             # the burn's svg and the other two pictures' drawings


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_words_of_each_picture_are_in_the_markup():
    html = drawn(weekly=22, out24=30.0, hours=[4.0] * 24)
    for said in ("78% left", "fuel in hand", "$4.00 an hour · $96 a day", "Runs out Mon about 15:30"):
        assert said in html, said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_burn_has_24_columns_and_the_columns_over_the_line_are_marked_apart_by_shape_as_well_as_colour():
    html = drawn(hours=[4.0] * 21 + [20.0, 20.0, 20.0], line=6.0)
    assert html.count('class="col over"') == 3 and html.count('class="col"') == 21
    assert html.count('class="line"') == 1 and "stroke-dasharray" in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_gauge_has_its_fill_and_its_mark_in_percent_and_the_road_its_dot_post_and_cross_in_percent():
    html = drawn(weekly=22, resets_in=84.0, out24=30.0)
    assert 'data-left="78"' in html and 'data-even="50"' in html
    for part in ("dot", "post", "cross", "thick"):
        assert f'class="{part}"' in html, part


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_road_that_lasts_has_a_post_and_no_cross_and_the_words_are_escaped():
    html = drawn()
    assert 'class="cross"' not in html and 'class="post"' in html
    assert "&lt;b&gt;" in fuel.html("<b>why</b>", NOW, "t") and "<b>" not in fuel.html("<b>why</b>", NOW, "t")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_hover_gives_each_pictures_figures_says_list_prices_and_the_clock():
    html = drawn(weekly=22, resets_in=84.0, out24=30.0, hours=[4.0] * 21 + [20.0, 20.0, 20.0], line=6.0)
    title = html.split('title="')[1].split('"')[0]
    for said in ("78% of the week's allowance is left", "an even week would have 50% left", "3 of the last 24 hours were over the line",
                 "list prices", "not a bill", "UTC", "Runs out Mon about 15:30"):
        assert said in title, said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stale_reading_and_missing_figures_are_in_the_block_in_words():
    html = drawn(age=9.0, stale=True)
    assert "reading 9 h old" in html
    none = fuel.html(found(rates=None, hours=None), NOW, "t")
    assert "no dollar figures" in none and '<svg' not in none
    assert "not known: " in fuel.html("conduct usage failed", NOW, "t") and 'href="/fuel?t=t"' in fuel.html("conduct usage failed", NOW, "t")
