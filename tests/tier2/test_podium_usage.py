"""The usage strip on podium's page (PLAN.md, "`conduct usage`", Settled 214, Request 87): a line under the time, from what
`conduct usage --json` says, refreshed with the page; it never records a reading. Every figure is invented."""

import datetime
import json
import os
import subprocess

import pytest
from conftest import NOW
from test_conduct_usage import CHAND, CWEEK, HAND, RESETS, WEEK
from test_podium import NO_USAGE, RAW, ROWS, conducted, get, serving

from bernstein import podium, usage


def readings(week=WEEK, **more):
    return [{"time": w, "weekly": p, "resets": RESETS, "fable": None, "spent": None, "cap": None, "credits": None,
             "currency": None, "source": None, **m, **more} for w, p, m in week]


def found(week=WEEK, timeline=HAND, bad=(), **more):
    return usage.report(readings(week, **more), list(bad), timeline, NOW)


def test_the_strip_says_the_week_the_rates_the_line_the_pace_the_run_out_and_the_credits():
    html = podium.usage_strip(found(), NOW)
    assert html.startswith('<p class="usage pace-out">') and html.endswith("</p>")
    for said in ("Weekly 96%", "resets in 1 d 16 h", "estimated now 96.3 to 96.4%",
                 "Last 3 h $1.33 an hour (haiku $0.67, opus $0.67)", "last 24 h $3.50 an hour (haiku $0.92, opus $2.58)",
                 "Budget line $5.95 to $8.93 an hour",
                 "within the line, but the allowance runs out before the reset",
                 "allowance out Mon 22:20Z at the 3 h rate, Sun 23:38Z at the 24 h rate",
                 "about $4.89 to $92.28 of credits needed to the reset (3.68 to 69.38 GBP)", "Reading 1 h 0 min old"):
        assert said in html, said


def test_with_no_reading_the_strip_says_so():
    assert podium.usage_strip(NO_USAGE, NOW) == (
        '<p class="usage none">no usage reading yet: bernstein records one when it reads the usage tool</p>')


def test_a_failure_of_conduct_usage_is_said_on_the_strip_and_escaped():
    assert podium.usage_strip("conduct usage failed (exit 4)\n  <b>why</b>", NOW) == (
        '<p class="usage error">usage: conduct usage failed (exit 4) &lt;b&gt;why&lt;/b&gt;</p>')


def test_with_one_reading_there_are_the_rates_and_no_projection_and_it_says_so():
    html = podium.usage_strip(found(week=WEEK[2:]), NOW)
    assert html.startswith('<p class="usage pace-none">') and "Weekly 96%" in html and "Last 3 h $1.33 an hour" in html
    assert "no projection yet (it needs two readings at least 2 points apart)" in html and "Budget line" not in html


def test_an_old_reading_a_wrong_estimate_a_damaged_line_and_no_dollar_figures_are_each_said():
    old = found(week=[WEEK[0], WEEK[1], ("2026-10-18T02:00:00Z", 96, {})])
    assert "Reading 7 h 40 min old (OLD)" in podium.usage_strip(old, NOW)
    far = found(week=[WEEK[0], WEEK[1], ("2026-10-18T08:40:00Z", 99, {})])
    assert "The last estimate was out by 3.7 points." in podium.usage_strip(far, NOW)
    assert "1 line of the readings file could not be read." in podium.usage_strip(found(bad=[(4, "not JSON")]), NOW)
    assert "2 lines of the readings file could not be read." in podium.usage_strip(
        found(bad=[(4, "not JSON"), (6, "not an object")]), NOW)
    assert "no dollar figures (no prices file, or no transcripts to count)" in podium.usage_strip(
        usage.report(readings(), [], [], NOW, figures=False), NOW)


def test_a_week_that_has_ended_says_a_new_reading_is_needed():
    ended = [("2026-10-17T09:00:00Z", 90, {}), ("2026-10-18T08:40:00Z", 96, {})]
    got = usage.report([dict(r, resets="2026-10-18T09:00:00Z") for r in readings(ended)], [], HAND, NOW)
    assert "the newest reading&#x27;s week has ended: a new reading is needed" in podium.usage_strip(got, NOW)   # escaped


def test_a_pace_over_the_line_and_a_pace_within_it_have_their_own_class():
    a, b = ("2026-10-17T09:00:00Z", 10, {}), ("2026-10-18T08:40:00Z", 40, {})
    busy = [(HAND[0][0], "opus", 300.0), (datetime.datetime(2026, 10, 18, 9, 0, tzinfo=datetime.timezone.utc), "opus", 9.0)]
    assert podium.usage_strip(found(week=[a, b], timeline=busy), NOW).startswith('<p class="usage pace-over">')
    small = ("2026-10-18T08:40:00Z", 14, {})                               # 4 points for $40: $10 a point, $1.67 an hour
    assert podium.usage_strip(found(week=[a, small], timeline=[(HAND[0][0], "opus", 40.0)]), NOW).startswith(
        '<p class="usage pace-within">')


def test_what_conduct_said_is_escaped_whatever_it_is():
    html = podium.usage_strip(found(currency="<i>x</i>"), NOW)
    assert "<i>" not in html and "&lt;i&gt;" in html


def test_the_strip_is_under_the_time_and_before_the_server_line_whatever_became_of_the_listing():
    top = {"server": {"set_up": False}}
    html = podium.view(ROWS, NOW, top=top, usage=NO_USAGE)
    assert html.index("As of 09:40:00 UTC") < html.index('<p class="usage none">') < html.index('<p class="server">')
    assert 'class="usage' not in podium.view(ROWS, NOW, top=top)
    broken = podium.view([], NOW, error="conduct status failed", usage=NO_USAGE)
    assert 'class="usage none"' in broken and "conduct status failed" in broken


def test_the_page_has_no_button_that_records_a_reading_and_podium_offers_no_such_verb():
    page = podium.page(podium.view(ROWS, NOW, top={"server": {"set_up": False}}, usage=found()))
    assert 'data-verb="usage"' not in page and 'data-verb="record"' not in page and "<button" in page
    for verb in ("usage", "record"):
        with pytest.raises(podium.Refused):
            podium.command_for({"verb": verb, "project": "lone-tools"}, {"lone-tools"})


def panel(world, clock, every=5):
    env = {"PATH": world.bin, "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    return podium.Panel(os.path.join(world.bin, "conduct"), env, clock, os.path.join(world.home, "podium.log"),
                        usage_every=every)


def test_conduct_usage_is_asked_at_most_every_so_many_minutes_and_its_answer_is_kept_between(world):
    told = found()
    with open(os.path.join(world.bin, "usage.json"), "w") as f:
        f.write(json.dumps(told))
    now = [NOW]
    p = panel(world, lambda: now[0])
    assert p.usage() == (told, None) and p.usage() == (told, None)
    now[0] = NOW + datetime.timedelta(minutes=4, seconds=59)
    assert p.usage() == (told, None)
    assert conducted(world) == [["usage", "--json"]]
    now[0] = NOW + datetime.timedelta(minutes=5)
    assert p.usage() == (told, None)
    assert conducted(world) == [["usage", "--json"]] * 2


def test_with_the_cache_at_nought_every_look_asks_and_with_no_setting_podium_never_asks(world):
    p = panel(world, lambda: NOW, every=0)
    p.usage(), p.usage()
    assert conducted(world) == [["usage", "--json"]] * 2
    assert panel(world, lambda: NOW, every=None).usage() == (None, None)
    assert conducted(world) == [["usage", "--json"]] * 2


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_failure_is_said_and_kept_for_a_minute_so_that_not_every_look_asks_again(world):
    world.fail("conduct:usage:4")
    now = [NOW]
    p = panel(world, lambda: now[0])
    got, why = p.usage()
    assert got is None and why.startswith("conduct usage failed (exit 4)")
    assert p.usage() == (got, why) and conducted(world) == [["usage", "--json"]]
    now[0] = NOW + datetime.timedelta(minutes=1)
    p.usage()
    assert conducted(world) == [["usage", "--json"]] * 2


def test_an_answer_that_is_not_json_is_said(world):
    with open(os.path.join(world.bin, "usage.json"), "w") as f:
        f.write("this is not json\n")
    assert panel(world, lambda: NOW).usage() == (None, "conduct usage --json did not print the expected JSON")


def test_over_the_socket_the_strip_is_on_the_page_and_the_view_and_not_in_status(world):
    world.status(RAW)
    told = found()
    with open(os.path.join(world.bin, "usage.json"), "w") as f:
        f.write(json.dumps(told))
    got = {}

    def talk(base):
        got["page"], got["view"], got["status"] = (get(base + p + "?t=tok-en") for p in ("/fuel", "/view", "/status"))

    assert serving(world, talk) == (0, "")
    strip = podium.usage_strip(told, NOW)
    assert strip in got["page"][2] and strip in got["view"][2] and "usage" not in got["status"][2]
    assert conducted(world) == [["status", "--json"], ["usage", "--json"], ["status", "--json"], ["status", "--json"]]


def test_over_the_socket_a_failing_conduct_usage_is_on_the_strip_and_the_rest_of_the_page_goes_on(world):
    world.status(RAW)
    world.fail("conduct:usage:4")
    got = {}

    def talk(base):
        got["view"] = get(base + "/view?t=tok-en")

    assert serving(world, talk) == (0, "")
    assert got["view"][0] == 200 and '<p class="usage error">usage: conduct usage failed (exit 4)' in got["view"][2]
    assert '<span class="name">lone-tools</span>' in got["view"][2]


def test_the_cache_is_a_setting_in_minutes(world):
    world.status(RAW)
    world.write_conf("USAGE_CACHE=0\n")

    def talk(base):
        for _ in range(2):
            get(base + "/view?t=tok-en")

    assert serving(world, talk) == (0, "")
    assert conducted(world) == [["status", "--json"], ["usage", "--json"]] * 2


def test_a_conduct_that_cannot_be_run_or_takes_too_long_or_prints_the_wrong_thing_is_said(world):
    def too_slow(argv, **kwargs):
        raise subprocess.TimeoutExpired(argv, 120)

    def not_there(argv, **kwargs):
        raise FileNotFoundError(2, "No such file or directory")

    env = {"PATH": world.bin}
    assert podium.Panel("conduct", env, lambda: NOW, "log", run=too_slow, usage_every=5).usage() == (
        None, "conduct usage did not answer within 120 seconds")
    assert podium.Panel("/x/conduct", env, lambda: NOW, "log", run=not_there, usage_every=5).usage() == (
        None, "/x/conduct could not be run (No such file or directory)")
    with open(os.path.join(world.bin, "usage.json"), "w") as f:
        f.write("[1, 2]\n")
    assert panel(world, lambda: NOW).usage() == (None, "conduct usage --json did not print the expected JSON")


# Request 88: the credits sentence of the strip (the credits week of tests/tier1/test_usage_credits.py)
CREADINGS, CTIMELINE = readings(CWEEK), CHAND
def credits_found(weekly=100, **more):
    rs = [dict(r, weekly=weekly, **more) for r in CREADINGS]
    return usage.report(rs, [], CTIMELINE, NOW)


def test_the_strip_says_the_credits_and_puts_them_first_at_a_hundred_percent():
    html = podium.usage_strip(credits_found(), NOW)
    assert html.startswith('<p class="usage pace-out">')
    for said in ("Credits £60.00 left of £100.00, spent £40.00 (estimated £42.67 spent now).",
                 "Spend an hour: last pair £4.09, longer £4.50, last 3 h £0.89;",
                 "credits run out before the reset (about 1 d 3 h short), out about Sun 22:24Z."):
        assert said in html, said
    assert html.index("Credits £60.00") < html.index("Weekly 100%")


def test_under_a_hundred_percent_the_credits_come_after_the_allowance_part():
    html = podium.usage_strip(credits_found(weekly=96), NOW)
    assert html.index("Weekly 96%") < html.index("Credits £60.00") and html.startswith('<p class="usage pace-none">')


def test_credits_that_last_to_the_reset_are_within_in_words_and_class():
    html = podium.usage_strip(credits_found(credits=1000.0, cap=2000.0), NOW)
    assert html.startswith('<p class="usage pace-within">') and "credits last to the reset (about " in html
    assert "out about" not in html


def test_credits_in_dollars_have_the_dollar_sign_and_the_cap_alone_says_the_room_under_it():
    assert "Credits $60.00 left of $100.00" in podium.usage_strip(credits_found(currency="USD"), NOW)
    assert "Room under the cap £110.00 of £150.00, spent £40.00" in podium.usage_strip(credits_found(credits=None), NOW)


def test_why_there_are_no_credits_is_said_and_escaped_and_a_week_that_ended_has_no_projection():
    assert "Credits: no credits figure in the readings." in podium.usage_strip(credits_found(spent=None), NOW)
    html = podium.usage_strip(credits_found(currency="<b>"), NOW)
    assert "&lt;b&gt;" in html and "<b>" not in html
    ended = usage.report([dict(r, resets="2026-10-18T09:00:00Z") for r in CREADINGS], [], CTIMELINE, NOW)
    assert "the newest reading&#x27;s week has ended." in podium.usage_strip(ended, NOW)


def test_a_week_that_has_ended_is_not_said_as_the_week_s_figure_nor_estimated():
    ended = [("2026-10-17T09:00:00Z", 90, {}), ("2026-10-18T08:40:00Z", 100, {})]
    got = usage.report([dict(r, resets="2026-10-18T09:00:00Z") for r in readings(ended)], [], HAND, NOW)
    html = podium.usage_strip(got, NOW)
    assert "Weekly 100%" not in html and "estimated" not in html and "Pace:" not in html
    assert "100% at the last reading, but its week has ended" in html and "a new reading is needed" in html
    assert "Last 3 h" in html            # the dollar figures are another matter


def test_an_estimate_of_an_ended_week_is_not_said():
    newest = {"weekly": 100, "resets_in_hours": -1.0, "age_hours": 1.0, "stale": False}
    html = podium.usage_strip({"newest": newest, "estimate": {"low": 99.0, "high": 99.5}, "rates": None, "budget_line": None,
                               "projection": None, "pace": None, "projection_why": "the newest reading's week has ended"}, NOW)
    assert "estimated" not in html and "100% at the last reading, but its week has ended." in html
