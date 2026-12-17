"""The credits section of conduct usage (PLAN.md, "The credits section", Settled 215, Request 88): invented readings with `spent`,
`credits` and `cap`, and invented dollars. One week worked out by hand, in pounds, now 18th 09:40, the week resets on the 20th 02:00:
  readings (weekly 100): 02:00 spent 10; 05:00 spent 25; 08:40 spent 40 (the newest); credits 100, cap 150.
  dollars:  $20 at 03:00 (between the first two), $25 at 06:00 (the second and third), $4 at 09:00 (since the newest).
  per dollar: 15/20 = 0.75, 15/25 = 0.6, 30/45 = 0.667 (median).
  spend an hour: 15 in 3 h 40 min = 4.09; 30 in 6 h 40 min = 4.5; the last 3 h: $4/3 an hour times 0.667 = 0.889.
  estimate now: 40 + 4 * 0.667 = 42.67; left 100 - 42.67 = 57.33 (the credits are the smaller of the two rooms).
"""

import pytest
from test_usage import NOW, reading, t

from bernstein import usage


def credit(when, spent, **more):
    return reading(when, 100, spent=spent, credits=100.0, cap=150.0, currency="GBP", **more)


C1, C2, C3 = credit("2026-10-18T02:00:00Z", 10.0), credit("2026-10-18T05:00:00Z", 25.0), credit("2026-10-18T08:40:00Z", 40.0)
CREADINGS = [C1, C2, C3]
CTIMELINE = [(t("2026-10-18T03:00Z"), "opus", 20.0), (t("2026-10-18T06:00Z"), "opus", 25.0),
             (t("2026-10-18T09:00Z"), "opus", 4.0)]
LEFT = 100 - (40 + 4 * 2 / 3)


def made(readings=CREADINGS, timeline=CTIMELINE, **more):
    return usage.report(readings, [], timeline, NOW, **more)


def test_the_credits_week_worked_out_by_hand():
    rep = made()
    c = rep["credits"]
    assert rep["credits_why"] is None and (c["currency"], c["spent"], c["credits"], c["cap"]) == ("GBP", 40.0, 100.0, 150.0)
    assert (c["left"]["credits"], c["left"]["cap_room"], c["left"]["binding"], c["left"]["amount"]) == (60.0, 110.0, "credits", 60.0)
    assert c["left"]["amount_usd"] == pytest.approx(79.8)
    assert c["rates"]["last_pair"]["per_hour"] == pytest.approx(15 / (11 / 3))
    assert c["rates"]["last_pair"]["hours"] == pytest.approx(11 / 3)
    assert c["rates"]["longer"]["per_hour"] == pytest.approx(4.5) and c["went_down"] == []
    assert c["per_dollar"] == pytest.approx({"low": 0.6, "high": 0.75, "median": 2 / 3, "pairs": 3})
    assert c["estimate"] == pytest.approx({"spent": 40 + 4 * 2 / 3, "left": LEFT, "age_hours": 1.0})
    assert c["estimate_error"] == pytest.approx(40 - (25 + 25 * 0.75))             # the readings before it said 43.75


def test_the_projection_at_each_rate_and_the_worst_as_the_headline():
    p = made()["credits"]["projection"]
    assert p["left_now"] == pytest.approx(LEFT) and p["resets_in_hours"] == pytest.approx(40 + 1 / 3)
    pair, longer, three = p["rates"]
    assert (pair["label"], longer["label"], three["label"]) == ("last pair", "longer", "last 3 h")
    assert pair["rate"] == pytest.approx(15 / (11 / 3)) and pair["runs_out"] == "2026-10-18T23:41:00Z"
    assert pair["short_minutes"] == pytest.approx((40 + 1 / 3 - LEFT / (15 / (11 / 3))) * 60) and pair["left_at_reset"] is None
    assert pair["words"] == "credits run out before the reset (about 1 d 2 h short)"
    assert longer["runs_out"] == "2026-10-18T22:24:00Z"
    assert longer["words"] == "credits run out before the reset (about 1 d 3 h short)"
    assert three["rate"] == pytest.approx(4 / 3 * 2 / 3) and three["runs_out"] is None and three["short_minutes"] is None
    assert three["left_at_reset"] == pytest.approx(LEFT - 4 / 3 * 2 / 3 * (40 + 1 / 3))
    assert three["words"] == "credits last to the reset (about 21.48 GBP left at the reset)"
    assert p["words"] == "credits run out before the reset (about 1 d 3 h short)"


def test_the_text_of_the_credits_week():
    got = usage.lines(made())
    assert got[-9:] == [
        ("Credits (GBP): spent 40.00; credits left 60.00 of 100.00; room under the monthly cap 110.00 of 150.00; the credits "
         "would stop sessions first (60.00 GBP, about $79.80)."),
        ("Spend an hour (GBP): 4.09 over the 3 h 40 min since the reading before, 4.50 over the 6 h 40 min since the earliest "
         "of the week."),
        "Per API-priced dollar (GBP): 0.60 to 0.75 (median 0.67), from 3 pairs of readings.",
        "Credits estimated now (not a reading): spent 42.67, 57.33 left, from the reading 1 h 0 min old.",
        "The newest reading's spend was 3.75 from what the readings before it estimated for its time.",
        ("At the last pair rate (4.09 GBP an hour): credits run out before the reset (about 1 d 2 h short): out about "
         "2026-10-18T23:41Z."),
        ("At the longer rate (4.50 GBP an hour): credits run out before the reset (about 1 d 3 h short): out about "
         "2026-10-18T22:24Z."),
        "At the last 3 h rate (0.89 GBP an hour): credits last to the reset (about 21.48 GBP left at the reset).",
        "Credits: credits run out before the reset (about 1 d 3 h short)."]


def test_one_reading_gives_what_is_left_and_says_there_is_no_rate_yet():
    rep = made([C3])
    c = rep["credits"]
    assert c["left"]["credits"] == 60.0 and c["rates"] == {"last_pair": None, "longer": None}
    assert c["per_dollar"] is None and c["estimate"] is None and c["projection"] is None
    assert c["projection_why"] == "no rate yet (it takes two readings with spent at least 30 minutes apart)"
    got = usage.lines(rep)
    assert ("Spend an hour (GBP): not enough readings yet (it takes two readings with --spent at least 30 minutes apart)."
            in got)
    assert "Per API-priced dollar (GBP): not enough readings yet." in got
    assert got[-1] == "Credits: no rate yet (it takes two readings with spent at least 30 minutes apart)."


def test_a_spent_that_fell_ends_a_run_is_said_and_the_pairs_across_it_are_not_used():
    new_month = credit("2026-10-18T08:40:00Z", 5.0)
    rep = made([C1, C2, new_month])
    c = rep["credits"]
    assert c["went_down"] == ["2026-10-18T08:40:00Z"] and c["rates"] == {"last_pair": None, "longer": None}
    assert c["per_dollar"] == pytest.approx({"low": 0.75, "high": 0.75, "median": 0.75, "pairs": 1})
    assert c["estimate"]["spent"] == pytest.approx(5 + 4 * 0.75)
    assert ("A spent that went down at 2026-10-18T08:40Z (a new month, or credits added) was not used."
            in usage.lines(rep))


def test_readings_less_than_thirty_minutes_apart_make_no_rate_and_no_pair():
    close = credit("2026-10-18T08:50:00Z", 41.0)
    c = made([C3, close])["credits"]
    assert c["rates"] == {"last_pair": None, "longer": None} and c["per_dollar"] is None


def test_the_estimate_is_never_over_the_cap_and_the_room_is_never_below_nothing():
    capped = [dict(r, cap=45.0) for r in CREADINGS]
    c = made(capped, CTIMELINE + [(t("2026-10-18T09:10Z"), "opus", 100.0)])["credits"]
    assert c["estimate"]["spent"] == 45.0 and c["estimate"]["left"] == 0.0
    assert c["left"]["binding"] == "cap" and c["left"]["amount"] == 5.0


def test_the_credits_alone_or_the_cap_alone_is_enough_and_the_smaller_room_is_the_one_said():
    only_credits = made([dict(r, cap=None) for r in CREADINGS])["credits"]
    assert only_credits["left"]["cap_room"] is None and only_credits["left"]["binding"] == "credits"
    only_cap = made([dict(r, credits=None) for r in CREADINGS])["credits"]
    assert only_cap["left"]["credits"] is None and only_cap["left"]["binding"] == "cap"
    assert only_cap["left"]["amount"] == 110.0


def test_in_dollars_the_amounts_are_not_converted_and_another_currency_is_said_not_guessed():
    usd = made([dict(r, currency="USD") for r in CREADINGS])["credits"]
    assert usd["left"]["amount_usd"] == usd["left"]["amount"] == 60.0
    eur = made([dict(r, currency="EUR") for r in CREADINGS])
    assert eur["credits"] is None
    assert eur["credits_why"] == "credits are worked out for GBP and USD only; the reading says EUR"
    none = made([dict(r, currency=None) for r in CREADINGS])
    assert none["credits_why"] == "credits are worked out for GBP and USD only; the reading says no currency"


def test_when_there_is_no_credits_figure_it_says_so():
    assert made([dict(r, spent=None) for r in CREADINGS])["credits_why"] == "no credits figure in the readings"
    assert made([C1, C2, dict(C3, spent=None)])["credits_why"] == "the newest reading has no --spent"
    neither = made([dict(r, credits=None, cap=None) for r in CREADINGS])
    assert neither["credits_why"] == "the newest reading has --spent but neither --credits nor --cap"
    assert usage.lines(neither)[-1] == "Credits: the newest reading has --spent but neither --credits nor --cap."
    assert usage.report([], [], [], NOW)["credits_why"] is None and usage.report([], [], [], NOW)["credits"] is None


def test_a_week_that_has_ended_gets_no_credits_projection_and_says_why():
    ended = [dict(r, resets="2026-10-18T09:00:00Z") for r in CREADINGS]
    c = made(ended)["credits"]
    assert c["projection"] is None and c["projection_why"] == "the newest reading's week has ended"
    assert c["left"]["credits"] == 60.0


def test_without_dollar_figures_the_left_and_the_rates_from_the_readings_still_show():
    c = made(figures=False)["credits"]
    assert c["left"]["credits"] == 60.0 and c["rates"]["last_pair"]["per_hour"] == pytest.approx(15 / (11 / 3))
    assert c["per_dollar"] is None and c["estimate"] is None
    assert [r["label"] for r in c["projection"]["rates"]] == ["last pair", "longer"]


def test_credits_that_will_run_out_within_six_hours_say_so():
    low = [credit("2026-10-18T02:00:00Z", 90.0), credit("2026-10-18T05:00:00Z", 94.0), credit("2026-10-18T08:40:00Z", 98.0)]
    words = made(low)["credits"]["projection"]["rates"][0]["words"]
    assert words == "credits run out within 6 hours"


def test_credits_are_worked_out_in_any_state_of_the_weekly_percent():
    c = made([dict(r, weekly=70) for r in CREADINGS])["credits"]
    assert c["left"]["credits"] == 60.0


def test_readings_less_than_thirty_minutes_apart_make_no_pair_even_with_dollars_between_them():
    close = credit("2026-10-18T08:50:00Z", 41.0)
    c = made([C3, close], CTIMELINE + [(t("2026-10-18T08:45Z"), "opus", 1.0)])["credits"]
    assert c["per_dollar"] is None and c["rates"]["last_pair"] is None


def test_pairs_and_rates_are_made_only_within_a_run_whatever_the_spend_afterwards():
    again = [C1, C2, credit("2026-10-18T06:00:00Z", 2.0), credit("2026-10-18T08:40:00Z", 30.0)]
    c = made(again)["credits"]
    assert c["went_down"] == ["2026-10-18T06:00:00Z"] and c["per_dollar"]["pairs"] == 2
    assert c["rates"]["last_pair"]["hours"] == pytest.approx(8 / 3) and c["rates"]["longer"] is None


def test_the_longer_rate_is_only_given_when_it_is_from_another_reading_than_the_last_pairs_and_within_a_day():
    assert made([C2, C3])["credits"]["rates"]["longer"] is None
    old = credit("2026-10-17T02:00:00Z", 5.0)                      # 30 hours before the newest: too far back for the longer rate
    assert made([old, C2, C3])["credits"]["rates"]["longer"] is None


def test_the_error_of_an_estimate_is_not_worked_across_a_fall_in_spent():
    assert made([C1, C2, credit("2026-10-18T08:40:00Z", 5.0)])["credits"]["estimate_error"] is None


def test_with_the_cap_alone_it_is_the_cap_that_is_said_to_stop_sessions():
    got = usage.lines(made([dict(r, credits=None) for r in CREADINGS]))
    assert ("Credits (GBP): spent 40.00; room under the monthly cap 110.00 of 150.00; the cap would stop sessions first "
            "(110.00 GBP, about $146.30).") in got
