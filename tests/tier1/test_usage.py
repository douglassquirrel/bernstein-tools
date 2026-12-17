"""conduct usage (PLAN.md, "`conduct usage`", Settled 214): the sums, with invented readings and invented dollars.

One week worked out by hand, which several tests share. The prices are not here: a timeline is (time, family, dollars).
  readings:  17th 09:00 weekly 90;  18th 03:00 weekly 94;  18th 08:40 weekly 96 (the newest); now is 18th 09:40.
  dollars:   $40 opus and $20 haiku between the first two; $20 opus between the second and the third; after the third,
             $2 opus at 08:50 and $2 haiku at 09:10.
  per point: 60/4 = 15 (first, second); 20/2 = 10 (second, third); 80/6 = 13.33 (first, third).
"""

import datetime
import json

import pytest

from bernstein import usage

UTC = datetime.timezone.utc


def t(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)


NOW = t("2026-10-18T09:40Z")
RESETS = "2026-10-20T02:00:00Z"
TIMELINE = [(t("2026-10-17T12:00Z"), "opus", 40.0), (t("2026-10-17T20:00Z"), "haiku", 20.0),
            (t("2026-10-18T05:00Z"), "opus", 20.0), (t("2026-10-18T08:50Z"), "opus", 2.0),
            (t("2026-10-18T09:10Z"), "haiku", 2.0)]


def reading(when, weekly, resets=RESETS, **more):
    found = {"time": when, "weekly": weekly, "resets": resets, "fable": None, "spent": None, "cap": None, "credits": None,
             "currency": None, "source": None}
    found.update(more)
    return found


R1, R2 = reading("2026-10-17T09:00:00Z", 90), reading("2026-10-18T03:00:00Z", 94)
R3 = reading("2026-10-18T08:40:00Z", 96, spent=12.5, cap=100.0, credits=50.0, currency="GBP", source="bernstein by hand")
READINGS = [R1, R2, R3]


def made(readings=READINGS, timeline=TIMELINE, now=NOW, **more):
    return usage.report(readings, [], timeline, now, **more)


@pytest.mark.parametrize("model, word", [("claude-opus-5-5", "opus"), ("claude-haiku-5-5", "haiku"),
                                         ("claude-sonnet-5-5", "sonnet"), ("claude-fable-5-2", "fable"),
                                         ("Claude-OPUS-4", "opus"), ("gpt-9", "other"), ("", "other")])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_model_belongs_to_the_family_whose_word_is_in_its_id(model, word):
    assert usage.family(model) == word


@pytest.mark.parametrize("hours, said", [(0.25, "15 min"), (0, "0 min"), (1, "1 h 0 min"), (2.5, "2 h 30 min"),
                                         (23.99, "23 h 59 min"), (40.3333, "1 d 16 h"), (48, "2 d 0 h")])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_span_is_said_in_minutes_hours_or_days(hours, said):
    assert usage.span(hours) == said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_new_reading_has_the_time_from_the_clock_and_every_field():
    got = usage.new_reading(NOW, "99", "2026-10-20T02:00Z", fable="40", spent="12.5", cap="100", credits="50",
                            currency="gbp", source="bernstein by hand")
    assert got == {"time": "2026-10-18T09:40:00Z", "weekly": 99, "resets": "2026-10-20T02:00:00Z", "fable": 40,
                   "spent": 12.5, "cap": 100.0, "credits": 50.0, "currency": "GBP", "source": "bernstein by hand"}
    assert usage.line_of(got) == (
        '{"time": "2026-10-18T09:40:00Z", "weekly": 99, "resets": "2026-10-20T02:00:00Z", "fable": 40, "spent": 12.5, '
        '"cap": 100.0, "credits": 50.0, "currency": "GBP", "source": "bernstein by hand"}')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reading_with_only_what_is_needed_has_the_rest_null():
    got = usage.new_reading(NOW, "0", "2026-10-18T09:41Z")
    assert usage.line_of(got) == (
        '{"time": "2026-10-18T09:40:00Z", "weekly": 0, "resets": "2026-10-18T09:41:00Z", "fable": null, "spent": null, '
        '"cap": null, "credits": null, "currency": null, "source": null}')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_source_with_quotes_backslashes_and_non_ascii_letters_is_kept_whole():
    word = 'bernstein "by hand" \\ $HOME </script> modèle'
    assert json.loads(usage.line_of(usage.new_reading(NOW, "5", "2026-10-20T02:00Z", source=word)))["source"] == word


@pytest.mark.parametrize("kwargs, why", [
    ({"weekly": "abc"}, "--weekly must be a whole number from 0 to 100"),
    ({"weekly": "99.5"}, "--weekly must be a whole number from 0 to 100"),
    ({"weekly": "-1"}, "--weekly must be a whole number from 0 to 100"),
    ({"weekly": "101"}, "--weekly must be a whole number from 0 to 100"),
    ({"weekly": ""}, "--weekly must be a whole number from 0 to 100"),
    ({"fable": "x"}, "--fable must be a whole number from 0 to 100"),
    ({"fable": "101"}, "--fable must be a whole number from 0 to 100"),
    ({"resets": "tomorrow"}, "--resets tomorrow is not a time: give YYYY-MM-DDTHH:MMZ or YYYY-MM-DD (UTC)"),
    ({"resets": "2026-10-18T09:40Z"}, "--resets 2026-10-18T09:40Z is not after now (2026-10-18T09:40Z)"),
    ({"resets": "2026-10-17T02:00Z"}, "--resets 2026-10-17T02:00Z is not after now (2026-10-18T09:40Z)"),
    ({"spent": "lots"}, "--spent must be a number of 0 or more"),
    ({"spent": "-5"}, "--spent must be a number of 0 or more"),
    ({"spent": "nan"}, "--spent must be a number of 0 or more"),
    ({"cap": "inf"}, "--cap must be a number of 0 or more"),
    ({"credits": "1,5"}, "--credits must be a number of 0 or more"),
    ({"currency": "pounds"}, "--currency must be three letters, such as GBP"),
    ({"currency": "G1P"}, "--currency must be three letters, such as GBP"),
    ({"source": "x" * 81}, "--source must be one line of at most 80 characters"),
    ({"source": "two\nlines"}, "--source must be one line of at most 80 characters"),
])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reading_that_is_not_right_is_refused_saying_which_flag(kwargs, why):
    given = {"weekly": "99", "resets": "2026-10-20T02:00Z"}
    given.update(kwargs)
    with pytest.raises(usage.ReadingRefused) as refused:
        usage.new_reading(NOW, **given)
    assert str(refused.value) == why


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_readings_are_read_in_time_order_and_a_line_that_cannot_be_read_is_named_and_left_out():
    text = "\n".join([
        usage.line_of(R3), "this is not json", "", usage.line_of(R1), "[1, 2]",
        json.dumps(dict(R2, weekly=101)), json.dumps(dict(R2, time="yesterday")), json.dumps(dict(R2, resets=5)),
        json.dumps(dict(R2, spent="lots")), usage.line_of(R2)]) + "\n"
    got, bad = usage.read_readings(text)
    assert [r["weekly"] for r in got] == [90, 94, 96]
    assert bad == [(2, "not JSON"), (5, "not an object"), (6, "weekly is not a whole number from 0 to 100"),
                   (7, "time is not a time"), (8, "resets is not a time"), (9, "spent is not a number")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_dollars_between_two_times_are_summed_from_the_first_up_to_not_including_the_second_by_family_if_asked():
    assert usage.dollars_between(TIMELINE, t("2026-10-17T09:00Z"), t("2026-10-18T03:00Z")) == pytest.approx(60.0)
    assert usage.dollars_between(TIMELINE, t("2026-10-17T12:00Z"), t("2026-10-17T20:00Z")) == pytest.approx(40.0)
    assert usage.dollars_between(TIMELINE, t("2026-10-17T09:00Z"), t("2026-10-18T03:00Z"), "haiku") == pytest.approx(20.0)
    assert usage.dollars_between([], t("2026-10-17T09:00Z"), t("2026-10-18T03:00Z")) == 0.0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_dollars_per_point_come_from_each_pair_of_readings_at_least_two_points_apart_in_one_week():
    got = usage.per_point(READINGS, TIMELINE)
    assert sorted(got.values) == pytest.approx([10.0, 40 / 3, 15.0]) and got.skipped == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_pair_less_than_two_points_apart_going_down_or_with_no_dollars_between_is_no_pair():
    flat = [reading("2026-10-17T09:00:00Z", 10), reading("2026-10-17T12:30:00Z", 11), reading("2026-10-18T03:00:00Z", 10)]
    got = usage.per_point(flat, TIMELINE)
    assert got.values == [] and got.skipped == 0
    empty = usage.per_point([reading("2026-10-01T09:00:00Z", 10), reading("2026-10-02T09:00:00Z", 20)], TIMELINE)
    assert empty.values == [] and empty.skipped == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_pair_across_a_reset_is_skipped_and_counted():
    old = reading("2026-10-10T09:00:00Z", 80, resets="2026-10-13T02:00:00Z")
    got = usage.per_point([old, R2, R3], TIMELINE)
    assert got.values == pytest.approx([10.0]) and got.skipped == 2


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reset_time_that_differs_by_less_than_an_hour_is_the_same_week():
    got = usage.per_point([R1, dict(R3, resets="2026-10-20T02:00:40Z")], TIMELINE)
    assert got.values == pytest.approx([80 / 6]) and got.skipped == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_only_the_newest_twenty_readings_make_pairs():
    daily = [(t(f"2026-10-{day:02d}T12:00Z"), "opus", 10.0) for day in range(1, 22)]
    many = [reading(f"2026-10-{day:02d}T09:00:00Z", 3 * day) for day in range(1, 22)]
    got = usage.per_point(many, daily)
    assert len(got.values) == 190 and got.values == pytest.approx([10 / 3] * 190)      # 20 * 19 / 2; the first is dropped


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_whole_week_worked_out_by_hand():
    rep = made()
    assert (rep["now"], rep["readings"], rep["bad_lines"]) == ("2026-10-18T09:40:00Z", 3, [])
    newest = rep["newest"]
    assert (newest["time"], newest["weekly"], newest["resets"], newest["source"]) == (
        "2026-10-18T08:40:00Z", 96, RESETS, "bernstein by hand")
    assert (newest["spent"], newest["cap"], newest["credits"], newest["currency"]) == (12.5, 100.0, 50.0, "GBP")
    assert newest["age_hours"] == pytest.approx(1.0) and newest["stale"] is False
    assert newest["resets_in_hours"] == pytest.approx(40 + 1 / 3)
    assert rep["rates"]["1h"]["total"] == pytest.approx(4.0)
    assert rep["rates"]["1h"]["by_family"] == pytest.approx({"haiku": 2.0, "opus": 2.0})
    assert rep["rates"]["3h"]["total"] == pytest.approx(4 / 3)
    assert rep["rates"]["24h"]["total"] == pytest.approx(3.5)
    assert rep["rates"]["24h"]["by_family"] == pytest.approx({"haiku": 22 / 24, "opus": 62 / 24})
    assert rep["per_point"] == pytest.approx({"low": 10.0, "high": 15.0, "median": 40 / 3, "pairs": 3, "skipped": 0})
    assert rep["budget_line"] == pytest.approx({"low": 1000 / 168, "high": 1500 / 168, "median": 4000 / 3 / 168})
    assert rep["estimate"] == pytest.approx({"low": 96 + 4 / 15, "high": 96.4, "age_hours": 1.0})
    assert rep["estimate_error"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_projection_is_worked_out_at_the_last_three_hours_rate_and_the_last_twenty_four():
    p = made()["projection"]
    left = 11 / 3 * 40 / 3            # the points left at the middle of the estimate (96.33), at the median dollars a point
    assert p["points_left"] == pytest.approx(11 / 3) and p["dollars_left"] == pytest.approx(left)
    for key, rate, runs_out, usd in (("3h", 4 / 3, "2026-10-19T22:20:00Z", 4 / 3 * (40 + 1 / 3) - left),
                                     ("24h", 3.5, "2026-10-18T23:38:00Z", 3.5 * (40 + 1 / 3) - left)):
        got = p[key]
        assert got["rate"] == pytest.approx(rate) and got["runs_out"] == runs_out
        assert got["credits_usd"] == pytest.approx(usd) and got["credits_currency"] == pytest.approx(usd / 1.33)
        assert got["currency"] == "GBP"
        assert got["pace"] == "within the line, but the allowance runs out before the reset"
    assert made()["pace"] == "within the line, but the allowance runs out before the reset"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_pounds_follow_the_setting_and_a_reading_in_another_currency_is_shown_in_dollars_only():
    got = made(usd_per_gbp=2.0)["projection"]["24h"]
    assert got["credits_currency"] == pytest.approx(got["credits_usd"] / 2.0)
    other = made([R1, R2, dict(R3, currency="EUR")])["projection"]["24h"]
    assert other["credits_currency"] is None and other["currency"] == "EUR"
    none = made([R1, R2, dict(R3, currency=None)])["projection"]["24h"]
    assert none["credits_currency"] is None and none["currency"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_rate_over_the_line_that_runs_out_before_the_reset_is_said_so():
    busy = TIMELINE + [(t("2026-10-18T09:30Z"), "opus", 40.0)]          # 44 dollars in the last 3 hours
    got = made(timeline=busy)["projection"]["3h"]
    assert got["pace"] == "over the line and the allowance runs out before the reset" and got["runs_out"] is not None


# A second week, one pair of readings: 10 to 40 percent in 23 h 40 min for $300, so $10 a point and a line of $5.95 an hour;
# then $9 in the last 3 hours (3 an hour: within the line) and $309 in 24 (12.88 an hour: over it); 59.1 points, $591, are left.
A, B = reading("2026-10-17T09:00:00Z", 10), reading("2026-10-18T08:40:00Z", 40)
BUSY_DAY = [(t("2026-10-17T12:00Z"), "opus", 300.0), (t("2026-10-18T09:00Z"), "opus", 9.0)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_rate_that_lasts_to_the_reset_has_no_run_out_and_no_credits_and_is_within_or_over_the_line():
    p = usage.report([A, B], [], BUSY_DAY, NOW)["projection"]
    assert p["3h"]["rate"] == pytest.approx(3.0) and p["3h"]["pace"] == "within the line"
    assert p["3h"]["runs_out"] is None and p["3h"]["credits_usd"] is None and p["3h"]["credits_currency"] is None
    assert p["24h"]["rate"] == pytest.approx(309 / 24) and p["24h"]["pace"] == "over the line"
    assert p["24h"]["runs_out"] is None and p["24h"]["credits_usd"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_pace_of_the_whole_is_the_worse_of_the_two():
    assert usage.report([A, B], [], BUSY_DAY, NOW)["pace"] == "over the line"      # the 3 hour rate is within it


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_reading_says_so_and_the_dollar_rates_are_still_given():
    rep = usage.report([], [], TIMELINE, NOW)
    assert rep["readings"] == 0 and rep["newest"] is None and rep["per_point"] is None and rep["budget_line"] is None
    assert rep["estimate"] is None and rep["projection"] is None and rep["pace"] is None
    assert rep["rates"]["24h"]["total"] == pytest.approx(3.5)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_reading_gives_the_rates_but_no_dollars_per_point_no_estimate_and_no_projection():
    rep = made([R3])
    assert rep["newest"]["weekly"] == 96 and rep["rates"]["3h"]["total"] == pytest.approx(4 / 3)
    assert rep["per_point"] is None and rep["budget_line"] is None and rep["estimate"] is None
    assert rep["projection"] is None and rep["pace"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_two_readings_less_than_two_points_apart_are_not_enough_either():
    rep = made([dict(R2, weekly=95), R3])
    assert rep["per_point"] is None and rep["projection"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reading_older_than_the_setting_is_marked_old():
    old = reading("2026-10-18T02:00:00Z", 96)
    assert made([R1, R2, old])["newest"]["stale"] is True
    assert made([R1, R2, old], stale_hours=8)["newest"]["stale"] is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_estimate_is_never_over_a_hundred_and_never_below_the_reading():
    big = TIMELINE + [(t("2026-10-18T09:00Z"), "opus", 500.0)]
    got = made(timeline=big)["estimate"]
    assert got["high"] == 100 and 96 <= got["low"] <= 100
    assert made(timeline=TIMELINE[:3])["estimate"] == pytest.approx({"low": 96, "high": 96, "age_hours": 1.0})


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reading_far_from_what_the_ones_before_it_estimated_says_by_how_much_the_estimate_was_out():
    far = reading("2026-10-18T08:40:00Z", 99)
    assert made([R1, R2, far])["estimate_error"] == pytest.approx(99 - (94 + 20 / 15))
    near = reading("2026-10-18T08:40:00Z", 96)
    assert made([R1, R2, near])["estimate_error"] is None            # 96 - 95.33 is under 2 points


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reading_whose_week_has_ended_gets_no_projection_and_says_why():
    ended = reading("2026-10-18T08:40:00Z", 96, resets="2026-10-18T09:00:00Z")
    rep = made([dict(R1, resets="2026-10-18T09:00:00Z"), dict(R2, resets="2026-10-18T09:00:00Z"), ended])
    assert rep["projection"] is None and rep["projection_why"] == "the newest reading's week has ended"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_without_figures_the_rates_are_none_and_never_zero():
    rep = made(figures=False)
    assert rep["rates"] is None and rep["per_point"] is None and rep["estimate"] is None and rep["projection"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_damaged_line_is_in_the_report():
    rep = usage.report(READINGS, [(4, "not JSON")], TIMELINE, NOW)
    assert rep["bad_lines"] == [{"line": 4, "why": "not JSON"}]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_text_of_the_whole_week():
    assert usage.lines(made()) == [
        ("Newest reading: weekly 96%, resets 2026-10-20T02:00Z (in 1 d 16 h); taken 2026-10-18T08:40Z, 1 h 0 min ago; "
         "recorded by bernstein by hand."),
        "Extra usage (GBP): spent 12.50, monthly cap 100.00, credits bought 50.00.",
        "Last 1 h: $4.00 an hour (haiku $2.00, opus $2.00).",
        "Last 3 h: $1.33 an hour (haiku $0.67, opus $0.67).",
        "Last 24 h: $3.50 an hour (haiku $0.92, opus $2.58).",
        "Dollars per allowance point: $10.00 to $15.00 (median $13.33), from 3 pairs of readings.",
        "Weekly budget line: $5.95 to $8.93 an hour (median $7.94).",
        "Estimated now (not a reading): 96.3 to 96.4% weekly, from the reading 1 h 0 min old.",
        ("At the last 3 h rate ($1.33 an hour): within the line, but the allowance runs out before the reset: out about "
         "2026-10-19T22:20Z; about $4.89 of credits needed to the reset (3.68 GBP)."),
        ("At the last 24 h rate ($3.50 an hour): within the line, but the allowance runs out before the reset: out about "
         "2026-10-18T23:38Z; about $92.28 of credits needed to the reset (69.38 GBP)."),
        "Pace: within the line, but the allowance runs out before the reset."]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_text_without_a_reading_or_without_enough_of_them_or_without_figures():
    assert usage.lines(usage.report([], [], TIMELINE, NOW))[0] == (
        "No usage reading yet: bernstein records one when it reads the usage tool (conduct usage record --weekly N "
        "--resets TIME).")
    one = usage.lines(made([R3]))
    assert ("Dollars per allowance point: not enough readings yet (it takes two readings at least 2 points apart in one "
            "week).") in "\n".join(one)
    assert one[-1] == "Budget line, estimate and projection: not yet (they need dollars per allowance point)."
    none = usage.lines(made(figures=False))
    assert "Last 1 h: no figures (no prices file, or no transcripts to count)." in none


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_text_marks_an_old_reading_a_damaged_line_a_skipped_pair_and_an_estimate_that_was_out():
    old = reading("2026-10-18T02:00:00Z", 96)
    assert "(OLD: more than 6 h)" in usage.lines(made([R1, R2, old]))[0]
    rep = usage.report(READINGS, [(2, "not JSON")], TIMELINE, NOW)
    assert usage.lines(rep)[0] == "Readings file: line 2 could not be read (not JSON): left as it is, not used."
    far = made([R1, R2, reading("2026-10-18T08:40:00Z", 99)])
    assert ("The newest reading was 3.7 points from what the readings before it estimated for its time."
            in usage.lines(far))
    two = made([dict(R1, resets="2026-10-13T02:00:00Z")] + READINGS[1:])
    assert "2 pairs spanned a reset and were left out." in "\n".join(usage.lines(two))
    one = made([dict(R1, resets="2026-10-13T02:00:00Z"), R2])
    assert "1 pair spanned a reset and was left out." in "\n".join(usage.lines(one))
