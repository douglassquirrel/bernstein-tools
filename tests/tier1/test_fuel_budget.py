"""The Fuel block, said in less and in a bigger font (Requests 112 and 114, PLAN.md questions 164 and 165, Settled 235). The per cent left is the
largest thing; one state beside it, "under budget", "on budget" or "over budget", the same word for the colour and for the hover; the gauge; the
dollars as "$24/hr · $316/day" over the 24 columns; and in place of the road a burn-down chart: the even week as a thin line, what was really left
as a thick one through this week's readings to now, a dashed line on from now at the average usage since the reset to where it meets the bottom
axis, and the seven days' first letters under it. Now is Sunday 18 October 2026 09:40 UTC. With 84 hours to the reset (the default here) the week
began Wednesday 14 October 21:40 and 84 hours are gone: an even week has 50 left, and the average ends it after 100 * 84 / weekly hours from the start
(weekly 70: 120 hours in, Monday 19 October 21:40; weekly 50: at the reset; weekly 50.3: 166.998 hours in, Wednesday 21 October 20:39). Every figure is invented."""

import datetime
import re
from html import unescape

import pytest
from test_fuel import NOW, found, iso

from bernstein import fuel, podium

LETTERS = {"Sunday": "SMTWTFS", "Monday": "MTWTFSS", "Tuesday": "TWTFSSM", "Wednesday": "WTFSSMT", "Thursday": "TFSSMTW",
           "Friday": "FSSMTWT", "Saturday": "SSMTWTF"}


def readings(*pairs, resets_in=84.0):
    """This week's readings as conduct usage --json gives them: (hours after the week's start, weekly) for each."""
    start = NOW + datetime.timedelta(hours=resets_in - 168.0)
    return [{"time": iso(start + datetime.timedelta(hours=h)), "weekly": w} for h, w in pairs]


def flat(points):
    return [x for point in points for x in point]


def down(**kw):
    return fuel.model(found(**kw), NOW)["down"]


def text(html):
    """What a person reads of the block: the markup taken out, and with it the hover."""
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def title_of(html):
    return unescape(html.split(' title="')[1].split('"')[0])


def drawn(**kw):
    return fuel.html(found(**kw), NOW, "tok/en")


# --- the per cent, the one state and the words that are shorter ---

@pytest.mark.parametrize("weekly, percent", [(22, "78%"), (0, "100%"), (1, "99%"), (50, "50%"), (99, "1%"), (99.6, "under 1%"), (100, None)])
def test_the_per_cent_left_is_whole_with_no_about_and_there_is_none_when_it_is_used_up(weekly, percent):
    assert fuel.model(found(weekly=weekly), NOW)["gauge"]["percent"] == percent


def test_an_estimate_is_not_said_in_the_block_but_the_hover_still_says_it_is_one():
    thing = found(weekly=22, estimate={"low": 24.0, "high": 26.0, "age_hours": 3.0})
    got = fuel.model(thing, NOW)
    assert got["gauge"]["percent"] == "75%" and got["gauge"]["text"] == "about 75% left"
    assert "about 75% of the week's allowance is left" in got["title"]
    assert "about" not in text(fuel.html(thing, NOW, "t")).lower()


@pytest.mark.parametrize("age, short", [(9.0, "9 h old"), (26.0, "1 d 2 h old"), (0.4, "24 min old")])
def test_a_stale_reading_is_said_in_the_block_as_how_old_and_in_the_hover_in_full(age, short):
    got = fuel.model(found(age=age, stale=True), NOW)
    assert got["stale_short"] == short and got["stale"] == "reading " + short and "Reading " + short + "." in got["title"]
    assert fuel.model(found(age=3.0), NOW)["stale_short"] is None


def test_the_credits_line_of_the_block_is_short_and_the_hover_keeps_the_whole_sentence():
    credits = {"currency": "GBP", "spent": 150.0, "credits": None, "cap": 200.0,
               "left": {"credits": None, "cap_room": 50.0, "binding": "cap", "amount": 42.5, "amount_usd": 56.0}}
    got = fuel.model(found(weekly=100, credits=credits), NOW)
    assert got["credits_short"] == "Credits: £43 left" and "Credits are being drawn: £43 left under the cap." in got["title"]
    other = dict(credits, currency="USD", left=dict(credits["left"], binding="credits", amount=7.0))
    assert fuel.model(found(weekly=100, credits=other), NOW)["credits_short"] == "Credits: $7 left"
    assert fuel.model(found(weekly=100), NOW)["credits_short"] == "Using credits"
    assert fuel.model(found(weekly=99, credits=credits), NOW)["credits_short"] is None


def test_the_lines_that_say_what_is_not_known_are_short_in_the_block_and_whole_in_the_hover():
    none = fuel.model(found(newest=None, projection=None, estimate=None, budget_line=None), NOW)
    assert none["why_short"] == "no usage reading yet" and none["title"] == fuel.NO_READING
    ended = fuel.model(found(resets_in=-3.0), NOW)
    assert ended["why_short"] == "week ended: needs a new reading" and "week has ended" in ended["title"]
    thing = found(rates=None)
    thing["hours"] = None
    assert fuel.model(thing, NOW)["burn_why_short"] == "no dollar figures"
    odd = found()
    odd["hours"] = [1, 2]
    assert fuel.model(odd, NOW)["burn_why_short"] == "no hourly figures"
    assert fuel.model("conduct usage failed (exit 4)", NOW)["why_short"] == "not known: conduct usage failed (exit 4)"


# --- the burn-down chart: the even week ---

def test_the_even_week_is_a_straight_line_from_everything_left_to_nothing_left_over_168_hours():
    assert flat(down()["even"]) == [0.0, 100.0, 168.0, 0.0]


@pytest.mark.parametrize("start_day, resets_in", [("Sunday", 168.0), ("Saturday", 144.0), ("Friday", 120.0), ("Thursday", 96.0),
                                                  ("Wednesday", 72.0), ("Tuesday", 48.0), ("Monday", 24.0)])
def test_the_axis_has_seven_letters_the_first_the_day_of_the_last_reset_and_the_names_in_full_for_the_hover(start_day, resets_in):
    got = down(resets_in=resets_in)
    assert "".join(got["letters"]) == LETTERS[start_day] and len(got["letters"]) == len(got["names"]) == 7
    assert got["names"][0] == start_day and got["names"][1] != start_day
    assert [n[0] for n in got["names"]] == got["letters"]


def test_the_chart_is_the_axis_of_utc_days_that_run_from_the_time_of_the_reset():
    assert "run from 21:40 UTC, the time of the reset" in fuel.model(found(resets_in=84.0), NOW)["title"]


# --- what was really left ---

def test_what_was_left_runs_from_everything_through_each_reading_of_this_week_to_now():
    got = down(weekly=70, week=readings((10.0, 15), (40.0, 40), (84.0 - 0.5, 69)))
    assert flat(got["real"]) == pytest.approx([0, 100, 10, 85, 40, 60, 83.5, 31, 84, 30])


def test_with_no_reading_this_week_or_none_given_it_is_a_line_from_the_start_to_now():
    for week in (None, [], "missing"):
        thing = found(weekly=70)
        if week != "missing":
            thing["week"] = week
        assert flat(fuel.model(thing, NOW)["down"]["real"]) == pytest.approx([0, 100, 84, 30])


def test_forty_readings_are_forty_points_and_a_reading_at_the_very_start_is_not_a_second_start():
    many = readings(*[(1.0 + 2 * k, 1 + k) for k in range(40)])
    assert len(down(weekly=70, week=many)["real"]) == 42
    assert flat(down(weekly=70, week=readings((0.0, 0)))["real"]) == pytest.approx([0, 100, 84, 30])


def test_a_reading_that_is_higher_than_the_one_before_is_drawn_as_it_was_read():
    got = down(weekly=70, week=readings((10.0, 40), (20.0, 35)))
    assert flat(got["real"])[2:6] == pytest.approx([10, 60, 20, 65])


def test_a_gap_of_a_day_is_a_straight_line_and_readings_of_last_week_or_after_now_are_never_drawn():
    got = down(weekly=70, week=readings((-5.0, 90), (10.0, 20), (34.0, 40), (90.0, 80)))
    assert flat(got["real"]) == pytest.approx([0, 100, 10, 80, 34, 60, 84, 30])


def test_the_readings_are_put_in_order_of_time_whatever_order_they_came_in():
    got = down(weekly=70, week=readings((40.0, 40), (10.0, 15)))
    assert flat(got["real"]) == pytest.approx([0, 100, 10, 85, 40, 60, 84, 30])


def test_now_is_the_estimate_of_now_when_there_is_one_and_the_reading_with_none():
    thing = found(weekly=70, estimate={"low": 74.0, "high": 76.0, "age_hours": 3.0})
    assert fuel.model(thing, NOW)["down"]["real"][-1] == pytest.approx((84.0, 25.0))


def test_a_reading_of_100_is_a_left_of_nothing_and_never_below_it():
    assert down(weekly=100, week=readings((20.0, 130)))["real"][1] == pytest.approx((20.0, 0.0))


# --- the average carried on ---

def test_the_dashed_line_goes_on_from_now_at_the_average_since_the_reset_to_where_it_meets_the_bottom_axis():
    got = down(weekly=70)
    assert flat(got["projection"]) == pytest.approx([84, 30, 120, 0]) and got["lands"] == pytest.approx(120.0)
    assert got["land_day"] == 5 and got["letters"][5] == "M" and got["land_name"] == "Monday"


def test_a_line_that_lasts_goes_on_to_the_right_hand_edge_and_lands_nowhere():
    got = down(weekly=22)
    assert flat(got["projection"]) == pytest.approx([84, 78, 168, 78 - 22.0]) and got["lands"] is None and got["land_day"] is None
    assert flat(down(weekly=0)["projection"]) == pytest.approx([84, 100, 168, 100]) and down(weekly=0)["land_day"] is None


def test_an_average_that_ends_it_exactly_at_the_reset_lands_nowhere_and_one_an_hour_early_lands_on_the_last_day():
    at = down(weekly=50)
    assert at["lands"] is None and flat(at["projection"]) == pytest.approx([84, 50, 168, 0])
    early = down(weekly=50.3)
    assert early["lands"] == pytest.approx(166.99, abs=0.01) and early["land_day"] == 6 and early["names"][6] == "Tuesday" and early["land_name"] == "Wednesday"   # 22 h 59 min into Tuesday's segment, which began Tuesday 21:40


def test_a_landing_on_the_first_day_names_the_day_by_the_calendar_and_marks_the_first_letter():
    got = down(weekly=90, resets_in=156.0)          # the week began Saturday 17 October 21:40; it lands 13 h 20 min in: Sunday 11:00
    assert got["land_day"] == 0 and got["letters"][0] == "S" and got["land_name"] == "Sunday"
    assert "runs out on Sunday about 11:00" in fuel.model(found(weekly=90, resets_in=156.0), NOW)["title"]


@pytest.mark.parametrize("resets_in, drawn_from_here", [(156.0, True), (156.1, False), (160.0, False), (100.0, True)])
def test_in_the_first_12_hours_of_a_week_the_average_says_too_little_and_no_dashed_line_is_drawn(resets_in, drawn_from_here):
    got = fuel.model(found(weekly=20, resets_in=resets_in), NOW)
    assert (got["down"]["projection"] is not None) == drawn_from_here
    assert ("too early in the week to say" in got["title"]) == (not drawn_from_here)


def test_used_up_has_no_dashed_line_and_nothing_lands():
    got = down(weekly=100)
    assert got["projection"] is None and got["lands"] is None and got["land_day"] is None and got["real"][-1] == pytest.approx((84.0, 0.0))


def test_there_is_no_chart_when_there_is_no_gauge():
    assert fuel.model(found(resets_in=-3.0), NOW)["down"] is None
    assert fuel.model(found(newest=None, projection=None), NOW)["down"] is None


# --- the hover: in full, with no abbreviation ---

def test_the_hover_says_the_state_what_each_line_of_the_chart_is_and_when_the_average_runs_out_to_the_half_hour():
    title = fuel.model(found(weekly=70, out3=20.0, out24=30.0), NOW)["title"]
    for said in ("30% of the week's allowance is left", "an even week would have 50% left (over budget)",
                 "the thin line is an even week", "the thick line what was really left", "the dashed line this week's average carried on",
                 "At this week's average usage the allowance runs out on Monday about 21:30 UTC",
                 "Runs out Mon about 15:30 at the last 24 hours' rate", "over the last 3 hours", "list prices"):
        assert said in title, said
    for gone in ("ahead of budget", "fuel in hand", "about even"):
        assert gone not in title
    small = fuel.model(found(weekly=70, out3=20.0), NOW)["title"]
    assert "Lasts to the reset at the last 24 hours' rate; At the last 3 hours' rate: out Mon about 05:30. Times are UTC." in small


def test_the_hover_says_when_the_average_lasts_to_the_reset_and_when_it_is_used_up():
    assert "At this week's average usage the allowance lasts to the reset." in fuel.model(found(weekly=22), NOW)["title"]
    used = fuel.model(found(weekly=100), NOW)["title"]
    assert "The week's allowance is used up." in used and "average usage" not in used


@pytest.mark.parametrize("weekly, said", [(44.9, "under budget"), (45, "on budget"), (55, "on budget"), (55.1, "over budget")])
def test_the_hover_and_the_block_use_the_same_word_at_each_edge_of_the_5_points(weekly, said):
    html = drawn(weekly=weekly)
    assert f'<span class="fstate">{said}</span>' in html and "(" + said + ")" in title_of(html)
    assert sum(f'class="fstate">{w}<' in html for w in ("under budget", "on budget", "over budget")) == 1


# --- the block's markup ---

def test_the_per_cent_is_first_and_big_then_left_and_the_one_state_and_the_old_heading_is_gone():
    html = drawn(weekly=23)
    assert re.search(r'<b class="fnum">77%</b>\s*<span class="fleft">left</span>\s*<span class="fstate">under budget</span>', html)
    words = text(html)
    assert "fhead" not in html and not words.startswith("Fuel") and "Lasts to the reset" not in words and "Runs out" not in words
    assert "last 3 hours" not in words and "fuel in hand" not in html


def test_used_up_says_so_big_with_the_credits_line_and_no_state():
    credits = {"currency": "GBP", "spent": 150.0, "credits": None, "cap": 200.0,
               "left": {"credits": None, "cap_room": 50.0, "binding": "cap", "amount": 42.5, "amount_usd": 56.0}}
    html = drawn(weekly=100, credits=credits)
    assert '<b class="fnum">Used up</b>' in html and "fstate" not in html and "fleft" not in html
    assert "Credits: £43 left" in text(html) and "being drawn" not in text(html)


def test_nothing_in_the_block_says_about_or_approximately_whatever_the_figures():
    for kw in ({}, {"weekly": 70}, {"weekly": 22, "estimate": {"low": 24.0, "high": 26.0, "age_hours": 3.0}}, {"weekly": 100}, {"weekly": 90, "resets_in": 156.0},
               {"age": 9.0, "stale": True}, {"weekly": 70, "out24": 30.0, "out3": 20.0}):
        words = text(drawn(**kw))
        assert "about" not in words.lower() and "≈" not in words and "approx" not in words.lower() and "~" not in words, kw


def test_the_dollars_are_one_line_over_the_24_columns_and_the_burn_down_is_a_picture_of_its_own():
    html = drawn()
    assert '$4.00/hr · $96/day' in html and html.index("$4.00/hr") < html.index('data-picture="down"')
    assert html.index('data-picture="gauge"') < html.index('data-picture="burn"') < html.index('data-picture="down"')
    assert re.search(r'<svg class="cols"[^>]*height="30"', html) and re.search(r'<svg class="down"[^>]*height="72"', html)
    assert html.count("<svg") == 2 and all('aria-hidden="true"' in s for s in re.findall(r"<svg[^>]*>", html))


def test_the_chart_has_the_three_lines_in_the_chart_s_own_numbers_hours_across_and_used_down():
    html = drawn(weekly=70, week=readings((10.0, 15), (40.0, 40)))
    assert '<polyline class="even" points="0,0 168,100"' in html
    assert '<polyline class="real" points="0,0 10,15 40,40 84,70"' in html
    assert '<polyline class="proj" points="84,70 120,100"' in html
    assert 'viewBox="0 0 168 100"' in html and 'preserveAspectRatio="none"' in html and html.count("non-scaling-stroke") >= 3


def test_a_line_that_lasts_is_drawn_to_the_right_hand_edge_and_has_no_tick_and_no_bold_letter():
    html = drawn(weekly=22)
    assert '<polyline class="proj" points="84,22 168,44"' in html and 'class="tick"' not in html and 'class="day land"' not in html
    assert len(re.findall(r'<span class="day">', html)) == 7


def test_the_seven_letters_are_in_order_and_the_day_it_runs_out_is_bold_and_has_a_tick_where_the_line_lands():
    html = drawn(weekly=70)
    letters = re.findall(r'<span class="day( land)?">(.)</span>', html)
    assert "".join(c for _, c in letters) == "WTFSSMT" and [bool(flag) for flag, _ in letters] == [False] * 5 + [True, False]
    assert '<span class="tick" style="left:71.4%"></span>' in html


def test_the_chart_is_not_drawn_without_a_gauge_and_used_up_has_the_even_week_and_what_was_left_only():
    assert 'data-picture="down"' not in fuel.html(found(resets_in=-3.0), NOW, "t")
    used = drawn(weekly=100)
    assert 'class="proj"' not in used and 'class="real"' in used and 'class="even"' in used and 'class="tick"' not in used


def test_the_block_stays_one_link_whose_name_for_a_screen_reader_is_the_hover_in_full():
    html = drawn(weekly=70)
    label = unescape(html.split(' aria-label="')[1].split('"')[0])
    assert html.count("<a ") == 1 and label.startswith("Fuel and server. ") and title_of(html) in label
    assert "over budget" in label and "the thin line is an even week" in label and "Monday" in label


# --- the colour and the word, never apart ---

@pytest.mark.parametrize("weekly, word, state", [(22, "under budget", "lasts"), (50, "on budget", "lasts"), (60, "over budget", "out"),
                                                 (85, "over budget", "soon")])
def test_one_rule_gives_the_word_and_the_colour_so_that_they_never_disagree(weekly, word, state):
    html = drawn(weekly=weekly)
    assert f'class="fuel fuel-{state}"' in html and f'data-state="{state}"' in html
    assert (f'class="fstate">{word}<' in html) if word else "fstate" not in html


def test_on_budget_is_quiet_even_when_the_average_would_end_it_within_a_day_near_the_reset():
    got = fuel.model(found(weekly=99, resets_in=10.0), NOW)         # 158 h gone: 1 left, an even week 6: on budget, and the average ends it 1.6 h on
    assert got["gauge"]["words"] == "on budget" and got["state"] == "lasts" and got["down"]["lands"] == pytest.approx(159.6, abs=0.1)


# --- the sizes and the styles ---

def css():
    return podium.page("x", current="now", token="s", strip=True).split("</style>")[0]


def fuel_rules():
    return [rule for _, rule in rules() if re.search(r"\.fuel|\.fnum|\.fleft|\.fstate|\.fsay|\.fsmall|\.fnote|\.gbar|\.gfill|\.gmark|\.day\b|\.tick|"
                                                      r"\.down\b|\.cols|\.col\b|\.dwrap|\.fpct|\.fpic", rule.split("{")[0])]


def rules():
    """The page's style as (selectors, the whole rule), comments taken out."""
    bare = re.sub(r"/\*.*?\*/", "", css(), flags=re.DOTALL)
    return [([s.strip() for s in m.group(1).split(",")], " ".join(m.group(0).split())) for m in re.finditer(r"([^{}]+)\{[^{}]*\}", bare)]


def declared(selector):
    """The first rule one of whose selectors is this one, as one line, or the empty string."""
    return next((rule for selectors, rule in rules() if selector in selectors), "")


def px(selector, prop="font-size"):
    found_in = re.search(prop + r": (\d+(?:\.\d+)?)px", declared(selector))
    return float(found_in.group(1)) if found_in else None


def test_the_per_cent_is_32_px_and_bold_the_other_words_14_px_and_nothing_in_the_block_under_12_px():
    assert px(".fnum") == 32 and "font-weight: 700" in declared(".fnum")
    for selector in (".fleft", ".fstate", ".fsay"):
        assert px(selector) == 14, selector
    sizes = [float(s) for line in fuel_rules() for s in re.findall(r"font-size: (\d+(?:\.\d+)?)px", line)]
    assert sizes and min(sizes) >= 12 and max(sizes) == 32 and sizes.count(32.0) == 1
    assert not any(re.search(r"font-size: [\d.]+(em|rem|%|vw|vh)", line) for line in fuel_rules())


def test_the_block_wraps_never_cuts_and_never_makes_a_word_smaller_to_fit():
    for line in fuel_rules():
        assert "overflow: hidden" not in line and "text-overflow" not in line and "nowrap" not in line and "clamp(" not in line, line
    assert "overflow-wrap: anywhere" in declared(".fuel") and "flex-wrap: wrap" in declared(".fpct")


def test_the_gauge_and_the_columns_are_taller_than_they_were():
    assert px(".gbar", "height") >= 12 and px(".cols", "height") >= 30 and px(".down", "height") == 72


def test_the_two_lines_differ_in_colour_and_in_thickness_and_neither_is_the_warning_or_needs_you_colour():
    even, real, proj = declared(".fuel .even"), declared(".fuel .real"), declared(".fuel .proj")
    colour = lambda rule: re.search(r"stroke: (var\(--[a-z-]+\))", rule).group(1)
    assert colour(even) != colour(real) and colour(real) == colour(proj)
    assert px(".fuel .even", "stroke-width") < px(".fuel .real", "stroke-width") and "stroke-dasharray" in proj
    for rule in (even, real, proj):
        assert "mistake" not in rule and "needs-" not in rule and "gold" not in rule
    root = css().split(":root {")
    assert len(root) >= 2 and all("--fuel-real:" in block.split("}")[0] for block in root[1:])


def test_the_strip_wide_or_narrow_the_per_cent_is_the_largest_thing_and_the_word_is_the_warning_colour_when_over_budget():
    for state in ("out", "soon", "used"):
        assert "var(--mistake-text)" in declared(f".fuel-{state} .fstate") + declared(f".fuel-{state} .fnum"), state
    assert "font-weight: 700" in declared(".fuel-soon .fstate") and "font-weight: 700" in declared(".day.land")


# --- found by breaking the code on purpose ---

@pytest.mark.parametrize("gone", [13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107])
def test_an_average_that_ends_it_at_the_reset_to_within_the_rounding_of_the_figures_lands_nowhere(gone):
    got = down(weekly=100.0 * gone / 168.0, resets_in=168.0 - gone)
    assert got["lands"] is None and got["land_day"] is None and got["projection"][-1][0] == 168.0


def test_a_line_that_lasts_ends_at_what_is_left_when_the_rest_of_the_week_has_gone_at_the_average_not_at_the_hours_gone():
    got = down(weekly=10, resets_in=120.0)            # 48 hours in: 10 used, so 0.2083 a hour; 120 hours more use 25
    assert flat(got["projection"]) == pytest.approx([48, 90, 168, 65])


# --- the two lines must not look the same colour (Squirrel, 20 December 2026, after looking at the block in his own podium) ---

def lightness(hexcolour):
    parts = [int(hexcolour[k:k + 2], 16) / 255 for k in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    high, low = sorted((lightness(a), lightness(b)), reverse=True)
    return (high + 0.05) / (low + 0.05)


@pytest.mark.parametrize("mode", [0, 1], ids=["light", "dark"])
def test_the_even_week_and_what_was_left_are_two_colours_that_differ_in_lightness_too_in_light_and_dark(mode):
    block = css().split(":root {")[1 + mode].split("}")[0]
    value = lambda name: re.search(name + r": (#[0-9A-Fa-f]{6})", block).group(1)
    even, real, card = value("--fuel-even"), value("--fuel-real"), value("--card")
    assert contrast(even, real) >= 2.0, (even, real)
    assert contrast(even, card) >= 3.0 and contrast(real, card) >= 3.0
    assert "stroke: var(--fuel-even)" in declared(".fuel .even") and "stroke: var(--fuel-real)" in declared(".fuel .real")


# --- Request 115 (PLAN.md question 166, Settled 236): what was really left shaded, a dot at now, the chart 72 points high ---

def shade_points(html):
    return re.search(r'<polygon class="shade" points="([^"]+)"', html).group(1)


def test_what_was_really_left_is_shaded_from_the_reset_to_now_down_to_the_bottom_axis_and_nothing_under_the_projection():
    html = drawn(weekly=70, week=readings((10.0, 15), (40.0, 40)))
    assert shade_points(html) == "0,100 0,0 10,15 40,40 84,70 84,100"
    assert '<polyline class="proj" points="84,70 120,100"' in html and "120" not in shade_points(html)


def test_the_shading_is_drawn_first_so_that_the_grey_line_the_days_and_the_axis_are_seen_through_it():
    html = drawn(weekly=70)
    shade = html.index('<polygon class="shade"')
    assert all(shade < html.index(f'class="{part}"') for part in ("div", "axis", "even", "real", "proj"))


@pytest.mark.parametrize("kw, points", [
    ({"weekly": 0, "resets_in": 167.0}, "0,100 0,0 1,0 1,100"),                                    # an hour after a reset: a sliver
    ({"weekly": 30, "resets_in": 160.0}, "0,100 0,0 8,30 8,100"),                                  # in the first 12 hours: shaded, but no dashed line
    ({"weekly": 99, "resets_in": 1.0}, "0,100 0,0 167,99 167,100"),                                # an hour before the next reset
    ({"weekly": 100}, "0,100 0,0 84,100 84,100"),                                                 # used up: down to the axis
    ({"weekly": 70, "week": None}, "0,100 0,0 84,70 84,100"),                                     # no reading yet this week
    ({"weekly": 70, "week": readings((10.0, 40), (20.0, 35))}, "0,100 0,0 10,40 20,35 84,70 84,100"),    # a reading higher than the one before
])
def test_the_shading_follows_the_thick_line_in_every_case_the_request_names(kw, points):
    assert shade_points(drawn(**kw)) == points


@pytest.mark.parametrize("kw, place", [
    ({"weekly": 70}, "left: 50%; top: 70%"),
    ({"weekly": 40}, "left: 50%; top: 40%"),                    # the blue below the grey, on it (50) and above it (60)
    ({"weekly": 50}, "left: 50%; top: 50%"),
    ({"weekly": 60}, "left: 50%; top: 60%"),
    ({"weekly": 0, "resets_in": 167.0}, "left: 0.6%; top: 0%"),                     # an hour after a reset: near the corner
    ({"weekly": 30, "resets_in": 160.0}, "left: 4.8%; top: 30%"),                   # the first 12 hours
    ({"weekly": 99, "resets_in": 1.0}, "left: 99.4%; top: 99%"),                    # an hour before the next reset
    ({"weekly": 100}, "left: 50%; top: 100%"),                                      # used up: on the axis
    ({"weekly": 22, "estimate": {"low": 74.0, "high": 76.0, "age_hours": 3.0}}, "left: 50%; top: 75%"),     # the estimate of now
])
def test_the_dot_is_at_now_where_the_thick_line_ends_in_percent_of_the_chart(kw, place):
    assert f'<span class="fnow" style="{place}"></span>' in drawn(**kw)


def test_the_dot_is_a_span_over_the_drawing_and_never_a_circle_in_it_and_is_there_with_no_reading_this_week_and_not_without_a_gauge():
    html = drawn(weekly=70)
    assert "<circle" not in html and html.index("</svg>") < html.index('class="fnow"') < html.index('class="days"')
    assert html.count('class="fnow"') == 1 and 'class="fnow"' in drawn(weekly=70, week=None)
    assert 'class="fnow"' not in fuel.html(found(resets_in=-3.0), NOW, "t")
    assert 'class="fnow"' in drawn(weekly=30, resets_in=160.0) and 'class="proj"' not in drawn(weekly=30, resets_in=160.0)


def test_the_chart_is_72_points_high_in_the_drawing_and_in_the_style():
    assert re.search(r'<svg class="down"[^>]*height="72"', drawn()) and px(".down", "height") == 72


def test_the_dot_is_round_the_same_blue_as_the_line_with_an_edge_in_the_cards_colour_and_the_shade_a_quarter_of_it():
    dot, shade = declared(".fnow"), declared(".fuel .shade")
    assert px(".fnow", "width") == px(".fnow", "height") == 9 and "border-radius: 50%" in dot and "position: absolute" in dot
    assert "background: var(--fuel-real)" in dot and re.search(r"border: [\d.]+px solid var\(--card\)", dot) and "translate(-50%, -50%)" in dot
    assert "fill: var(--fuel-real)" in shade and "fill-opacity: 0.25" in shade and "stroke: none" in shade
    assert "overflow: hidden" not in declared(".dwrap") + declared(".fuel") and "position: relative" in declared(".dwrap")


@pytest.mark.parametrize("kw", [{"weekly": 70}, {"weekly": 22}, {"weekly": 100}, {"weekly": 30, "resets_in": 160.0}])
def test_the_hover_says_what_the_shading_and_the_dot_are(kw):
    assert "The shading is what was really left so far, and the dot is now." in fuel.model(found(**kw), NOW)["title"]


# --- the money and "used up" say what they rest on (gardener's Request 134, point 5) ---

SPENT = {"currency": "GBP", "spent": 7.0, "credits": None, "cap": 50.0,
         "left": {"credits": None, "cap_room": 43.0, "binding": "cap", "amount": 43.0, "amount_usd": 57.0},
         "estimate": {"spent": 47.0, "left": 3.0, "age_hours": 5.0}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_credits_left_are_those_estimated_for_now_and_the_hover_names_the_reading_too():
    got = fuel.model(found(weekly=100, age=5.0, credits=SPENT), NOW)
    assert got["credits_short"] == "Credits: £3 left"
    assert "Credits are being drawn: £3 left under the cap by the estimate of now; £43 at the reading 5 h ago." in got["title"]
    bought = dict(SPENT, currency="USD", left=dict(SPENT["left"], binding="credits"))
    assert ("Credits are being drawn: $3 of credits left by the estimate of now; $43 at the reading 5 h ago."
            in fuel.model(found(weekly=100, age=5.0, credits=bought), NOW)["title"])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("estimate", [None, {}, {"left": None}, {"left": "3"}, "3"])
def test_with_no_estimate_the_credits_left_say_of_when_they_are(estimate):
    got = fuel.model(found(weekly=100, age=5.0, credits=dict(SPENT, estimate=estimate)), NOW)
    assert got["credits_short"] == "Credits: £43 left 5 h ago" and "Credits are being drawn: £43 left under the cap at the reading 5 h ago." in got["title"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_used_up_by_the_estimate_alone_is_said_as_about_used_up():
    thing = found(weekly=92, age=5.0, estimate={"low": 100, "high": 100, "age_hours": 5.0})
    got = fuel.model(thing, NOW)
    assert '<b class="fnum">About used up</b>' in fuel.html(thing, NOW, "t") and got["state"] == "used"
    assert got["title"].startswith("By the estimate of now the week's allowance is about used up; the reading 5 h ago said 92%.")
    assert "About used up before the reset. Times are UTC." in got["title"] and "is used up." not in got["title"]


def test_used_up_by_a_reading_is_said_as_before():
    thing = found(weekly=100, age=5.0, estimate={"low": 100.0, "high": 100.0, "age_hours": 5.0})
    assert '<b class="fnum">Used up</b>' in fuel.html(thing, NOW, "t")
    title = fuel.model(thing, NOW)["title"]
    assert title.startswith("The week's allowance is used up.") and "Used up before the reset. Times are UTC." in title
