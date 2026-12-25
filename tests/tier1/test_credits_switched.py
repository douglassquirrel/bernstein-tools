"""Whether usage credits are switched on (PLAN.md, Settled 254, quartermaster-tools' Request 01): kept with a reading as `credits_on`, true,
false or null for not known; and what podium says of it on the Fuel block, its hover and the Fuel page. With credits off a full
allowance pauses the sessions; with them on it spends money. Every figure is invented."""

import json

import pytest
from test_fuel import NOW, found
from test_fuel_budget import text
from test_fuel_forecast import strip, title
from test_usage import NOW as READ_AT
from test_usage import R1, R3, made

from bernstein import fuel, usage

ON = "Usage credits are switched on."
OFF = "Usage credits are switched off."
UNKNOWN = "Whether usage credits are switched on is not known to podium."
PAUSE = "The sessions pause until the reset"
SPEND = {"currency": "GBP", "spent": 150.0, "credits": None, "cap": 200.0, "estimate": None, "drawn_early": False,
         "left": {"credits": None, "cap_room": 50.0, "binding": "cap", "amount": 42.5, "amount_usd": 56.0}, "projection": None,
         "projection_why": "no rate yet"}


def switched(value, **kw):
    """What conduct usage --json says, its newest reading with this credits_on."""
    got = found(**kw)
    got["newest"]["credits_on"] = value
    return got


# --- the reading ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("word, kept", [("on", True), ("off", False), (None, None)])
def test_a_new_reading_keeps_whether_credits_are_on_off_or_not_known(word, kept):
    got = usage.new_reading(READ_AT, "99", "2026-10-20T02:00Z", credits_switched=word)
    assert got["credits_on"] is kept
    assert json.loads(usage.line_of(got))["credits_on"] is kept


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("word", ["", "ON", "yes", "true", "1", "on "])
def test_any_other_word_is_refused(word):
    with pytest.raises(usage.ReadingRefused) as refused:
        usage.new_reading(READ_AT, "99", "2026-10-20T02:00Z", credits_switched=word)
    assert str(refused.value) == "--credits-switched must be on or off"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_line_from_before_the_field_reads_as_not_known_and_is_not_a_bad_line():
    old = {field: value for field, value in R1.items() if field != "credits_on"}
    got, bad = usage.read_readings(json.dumps(old) + "\n" + json.dumps(dict(R3, credits_on=False)) + "\n")
    assert bad == [] and got == [dict(old, credits_on=None), dict(R3, credits_on=False)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("value", ["on", 1, 0, []])
def test_a_line_whose_credits_on_is_neither_true_false_nor_null_is_a_bad_line(value):
    assert usage.read_readings(json.dumps(dict(R1, credits_on=value))) == ([], [(1, "credits_on is not true, false or null")])


@pytest.mark.parametrize("value", [True, False, None])
def test_the_report_s_newest_reading_says_it(value):
    assert made(readings=[R1, dict(R3, credits_on=value)])["newest"]["credits_on"] is value


# --- podium: on, off or not known ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("value, said", [(True, ON), (False, OFF)])
def test_the_fuel_page_and_the_hover_say_whether_credits_are_switched_on(value, said):
    page = strip(switched(value, credits=SPEND))
    assert page.count(said) == 1 and UNKNOWN not in page
    assert title(switched(value, weekly=100)).splitlines()[-1] == said


@pytest.mark.parametrize("value", [None, "off", 0, 1])
def test_a_value_that_is_neither_true_nor_false_is_not_known(value):
    assert strip(switched(value, credits=SPEND)).count(UNKNOWN) == 1
    assert title(switched(value, weekly=100)).splitlines()[-2:] == ["Credits are being drawn.", UNKNOWN]


def test_where_credits_are_not_spoken_of_nothing_is_said_of_them():
    for value in (True, False, None):
        assert "redits" not in strip(switched(value)) and "redits" not in title(switched(value, weekly=99))


# --- podium at 100%: with credits off the sessions pause ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_at_100_percent_with_credits_off_the_block_and_its_hover_say_the_sessions_pause():
    got = fuel.model(switched(False, weekly=100, credits=SPEND), NOW)
    assert (got["credits"], got["credits_short"]) == (PAUSE, "Sessions pause")
    assert got["title"].splitlines()[-2:] == [PAUSE + ".", OFF] and "being drawn" not in got["title"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_block_s_own_words_say_it_in_place_of_the_credits_left():
    whole = switched(False, weekly=100, credits=SPEND)
    said = text(fuel.html(whole, NOW))
    assert "Used up" in said and "Sessions pause" in said and "Credits:" not in said and "Using credits" not in said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_at_100_percent_with_credits_off_the_fuel_page_says_the_pause_first_and_forecasts_no_credits():
    page = strip(switched(False, weekly=100, credits=SPEND))
    assert page.startswith(f'<p class="usage pace-out">{PAUSE}. Weekly 100%')
    assert page.count(OFF) == 1 and "Room under the cap" not in page
    bare = strip(switched(False, weekly=100))                     # with no figure for what was spent it is said too
    assert bare.startswith(f'<p class="usage pace-out">{PAUSE}. Weekly 100%') and bare.count(OFF) == 1


@pytest.mark.parametrize("value", [True, None])
def test_at_100_percent_with_credits_on_or_not_known_it_is_as_before(value):
    got = fuel.model(switched(value, weekly=100, credits=SPEND), NOW)
    assert (got["credits"], got["credits_short"]) == ("Credits are being drawn: £43 left under the cap", "Credits: £43 left")
    page = strip(switched(value, weekly=100, credits=SPEND))
    assert "Room under the cap £50.00 of £200.00" in page and PAUSE not in page


def test_under_100_percent_or_when_the_week_has_ended_nothing_pauses():
    under = switched(False, weekly=99, credits=SPEND)
    assert fuel.model(under, NOW)["credits"] is None and PAUSE not in strip(under) and "Room under the cap" in strip(under)
    ended = switched(False, weekly=100, resets_in=-1.0)
    assert PAUSE not in strip(ended) and PAUSE not in title(ended)
