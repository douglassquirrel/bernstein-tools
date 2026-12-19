"""The credits section of conduct usage when the weekly allowance is paying (Request 98, PLAN.md "`conduct usage`: no credits forecast while the
allowance is paying"): a pair of readings that spans a reset is left out and counted, and while the week is under 100% and the spend has not
moved there is no credits forecast. Invented readings, in pounds, now 18 October 09:40; last week reset on the 18th 02:00, this week on the 20th 02:00."""

import pytest
from test_usage import NOW, reading, t

from bernstein import podium, usage

OLD, NEW = "2026-10-18T02:00:00Z", "2026-10-20T02:00:00Z"
PAYING = "the allowance is paying, not the credits (week at 14%, spend unchanged)"
NO_RATE_RESET = ("no rate yet (a pair of readings that spans a reset makes none; it takes two readings with spent at least "
                 "30 minutes apart in one week)")


def credit(when, weekly, spent, resets=NEW, **more):
    return reading(when, weekly, resets=resets, spent=spent, credits=None, cap=150.0, currency="GBP", **more)


LAST_WEEK = credit("2026-10-17T20:00:00Z", 100, 10.0, resets=OLD)
FIVE, NINE = "2026-10-18T05:00:00Z", "2026-10-18T08:40:00Z"
DOLLARS = [(t("2026-10-17T22:00Z"), "opus", 30.0), (t("2026-10-18T06:00Z"), "opus", 25.0), (t("2026-10-18T09:00Z"), "opus", 1.0)]


def made(readings, timeline=DOLLARS, **more):
    return usage.report(readings, [], timeline, NOW, **more)


# --- a pair that spans a reset ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_pair_that_spans_a_reset_alone_gives_no_rate_no_pound_per_dollar_no_estimate_and_no_run_out():
    c = made([LAST_WEEK, credit(NINE, 14, 40.0)])["credits"]
    assert c["rates"] == {"last_pair": None, "longer": None} and c["per_dollar"] is None and c["estimate"] is None
    assert c["projection"] is None and c["projection_why"] == NO_RATE_RESET and c["skipped_pairs"] == 1
    assert c["allowance_paying"] is False and c["drawn_early"] is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_among_good_pairs_the_ones_across_the_reset_are_left_out_and_counted():
    c = made([LAST_WEEK, credit(FIVE, 10, 25.0), credit(NINE, 14, 40.0)])["credits"]
    assert c["skipped_pairs"] == 2
    assert c["per_dollar"] == pytest.approx({"low": 0.6, "high": 0.6, "median": 0.6, "pairs": 1})
    assert c["rates"]["last_pair"]["per_hour"] == pytest.approx(15 / (11 / 3)) and c["rates"]["last_pair"]["hours"] == pytest.approx(11 / 3)
    assert c["rates"]["longer"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_text_says_how_many_pairs_spanned_a_reset_and_were_left_out():
    one = usage.lines(made([LAST_WEEK, credit(NINE, 14, 40.0)]))
    two = usage.lines(made([LAST_WEEK, credit(FIVE, 10, 25.0), credit(NINE, 14, 40.0)]))
    assert "1 pair of readings spanned a reset and was left out of the credits figures." in one
    assert "2 pairs of readings spanned a reset and were left out of the credits figures." in two
    assert f"Credits: {NO_RATE_RESET}." in one
    assert not [x for x in usage.lines(made([credit(FIVE, 90, 25.0), credit(NINE, 94, 40.0)])) if "spanned a reset" in x and "credits" in x]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_two_readings_in_one_week_make_a_rate_and_nothing_is_skipped():
    c = made([credit(FIVE, 10, 25.0), credit(NINE, 14, 40.0)])["credits"]
    assert c["skipped_pairs"] == 0 and c["rates"]["last_pair"]["per_hour"] == pytest.approx(15 / (11 / 3))


# --- the allowance is paying ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_under_100_with_the_same_spend_in_the_week_there_is_no_credits_forecast_and_it_says_why():
    c = made([credit(FIVE, 12, 40.0), credit(NINE, 14, 40.0)])["credits"]
    assert c["allowance_paying"] is True and c["drawn_early"] is False
    assert c["projection"] is None and c["estimate"] is None and c["projection_why"] == PAYING
    assert c["rates"]["last_pair"]["per_hour"] == 0.0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_text_and_the_strip_say_the_same_thing():
    rep = made([credit(FIVE, 12, 40.0), credit(NINE, 14, 40.0)])
    assert f"Credits: {PAYING}." in usage.lines(rep)
    assert not [x for x in usage.lines(rep) if x.startswith("Credits estimated now")]
    strip = podium.usage_strip(rep, NOW)
    assert f"Credits: {PAYING}." in strip and "estimated" not in strip.split("Credits")[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_cap_alone_or_credits_given_make_no_difference_to_whether_the_allowance_is_paying():
    both = [dict(r, credits=100.0) for r in (credit(FIVE, 12, 40.0), credit(NINE, 14, 40.0))]
    assert made(both)["credits"]["allowance_paying"] is True


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_spend_that_rose_in_the_week_under_100_is_forecast_as_now_and_said_to_be_drawn_early():
    rep = made([credit(FIVE, 12, 30.0), credit(NINE, 14, 40.0)])
    c = rep["credits"]
    assert c["drawn_early"] is True and c["allowance_paying"] is False and c["projection"] is not None and c["estimate"] is not None
    sentence = "The spend rose while the week was at 14%: credits are being drawn before the allowance is used up."
    assert sentence in usage.lines(rep) and sentence in podium.usage_strip(rep, NOW)


@pytest.mark.parametrize("spent_before", [30.0, 40.0])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_at_100_percent_nothing_changes_whether_the_spend_rose_or_not(spent_before):
    c = made([credit(FIVE, 100, spent_before), credit(NINE, 100, 40.0)])["credits"]
    assert c["allowance_paying"] is False and c["drawn_early"] is False and c["projection"] is not None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_reading_only_in_the_new_week_is_not_the_allowance_paying_and_the_pair_across_the_reset_is_left_out():
    c = made([LAST_WEEK, credit(NINE, 14, 10.0)])["credits"]
    assert c["allowance_paying"] is False and c["projection"] is None and c["projection_why"] == NO_RATE_RESET


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_spend_that_fell_in_the_week_is_a_new_run_and_is_neither_paying_nor_drawn_early():
    c = made([credit(FIVE, 12, 40.0), credit(NINE, 14, 5.0)])["credits"]
    assert c["went_down"] == [NINE] and c["allowance_paying"] is False and c["drawn_early"] is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_week_that_has_ended_says_so_and_not_that_the_allowance_is_paying():
    ended = [credit(FIVE, 12, 40.0, resets="2026-10-18T09:00:00Z"), credit(NINE, 14, 40.0, resets="2026-10-18T09:00:00Z")]
    c = made(ended)["credits"]
    assert c["projection_why"] == "the newest reading's week has ended" and c["allowance_paying"] is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_forecast_of_the_allowance_itself_still_gives_the_credits_needed_after_it_runs_out():
    heavy = DOLLARS + [(t("2026-10-18T07:00Z"), "opus", 60.0)]
    rep = made([credit(FIVE, 80, 40.0), credit(NINE, 90, 40.0)], heavy)
    assert rep["credits"]["allowance_paying"] is True and rep["credits"]["projection"] is None
    assert rep["projection"]["3h"]["credits_usd"] > 0 and rep["projection"]["3h"]["runs_out"] is not None
