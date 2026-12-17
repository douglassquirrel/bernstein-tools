"""The usage strip on podium's page (PLAN.md, "`conduct usage`", Settled 214, Request 87): a line under the time, from what
`conduct usage --json` says, refreshed with the page; it never records a reading. Every figure is invented."""

import datetime
import json
import os

import pytest
from conftest import NOW
from test_conduct_usage import HAND, RESETS, WEEK
from test_podium import NO_USAGE, RAW, ROWS, conducted, get, serving

from bernstein import podium, usage


def readings(week=WEEK, **more):
    return [{"time": w, "weekly": p, "resets": RESETS, "fable": None, "spent": None, "cap": None, "credits": None,
             "currency": None, "source": None, **m, **more} for w, p, m in week]


def found(week=WEEK, timeline=HAND, bad=(), **more):
    return usage.report(readings(week, **more), list(bad), timeline, NOW)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_reading_the_strip_says_so():
    assert podium.usage_strip(NO_USAGE, NOW) == (
        '<p class="usage none">no usage reading yet: bernstein records one when it reads the usage tool</p>')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_failure_of_conduct_usage_is_said_on_the_strip_and_escaped():
    assert podium.usage_strip("conduct usage failed (exit 4)\n  <b>why</b>", NOW) == (
        '<p class="usage error">usage: conduct usage failed (exit 4) &lt;b&gt;why&lt;/b&gt;</p>')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_one_reading_there_are_the_rates_and_no_projection_and_it_says_so():
    html = podium.usage_strip(found(week=WEEK[2:]), NOW)
    assert html.startswith('<p class="usage pace-none">') and "Weekly 96%" in html and "Last 3 h $1.33 an hour" in html
    assert "no projection yet (it needs two readings at least 2 points apart)" in html and "Budget line" not in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_week_that_has_ended_says_a_new_reading_is_needed():
    ended = [("2026-10-17T09:00:00Z", 90, {}), ("2026-10-18T08:40:00Z", 96, {})]
    got = usage.report([dict(r, resets="2026-10-18T09:00:00Z") for r in readings(ended)], [], HAND, NOW)
    assert "the newest reading's week has ended: a new reading is needed" in podium.usage_strip(got, NOW)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_pace_over_the_line_and_a_pace_within_it_have_their_own_class():
    a, b = ("2026-10-17T09:00:00Z", 10, {}), ("2026-10-18T08:40:00Z", 40, {})
    busy = [(HAND[0][0], "opus", 300.0), (datetime.datetime(2026, 10, 18, 9, 0, tzinfo=datetime.timezone.utc), "opus", 9.0)]
    assert podium.usage_strip(found(week=[a, b], timeline=busy), NOW).startswith('<p class="usage pace-over">')
    calm = [(HAND[0][0], "opus", 300.0)]
    assert podium.usage_strip(found(week=[a, b], timeline=calm), NOW).startswith('<p class="usage pace-within">')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_conduct_said_is_escaped_whatever_it_is():
    html = podium.usage_strip(found(currency="<i>x</i>"), NOW)
    assert "<i>" not in html and "&lt;i&gt;" in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_strip_is_under_the_time_and_before_the_server_line_whatever_became_of_the_listing():
    top = {"server": {"set_up": False}}
    html = podium.view(ROWS, NOW, top=top, usage=NO_USAGE)
    assert html.index("As of 09:40:00 UTC") < html.index('<p class="usage none">') < html.index('<p class="server">')
    assert 'class="usage' not in podium.view(ROWS, NOW, top=top)
    broken = podium.view([], NOW, error="conduct status failed", usage=NO_USAGE)
    assert 'class="usage none"' in broken and "conduct status failed" in broken


@pytest.mark.xfail(strict=True, reason="waiting for the code")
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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_the_cache_at_nought_every_look_asks_and_with_no_setting_podium_never_asks(world):
    p = panel(world, lambda: NOW, every=0)
    p.usage(), p.usage()
    assert conducted(world) == [["usage", "--json"]] * 2
    assert panel(world, lambda: NOW, every=None).usage() == (None, None)
    assert conducted(world) == [["usage", "--json"]] * 2


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_failure_is_said_and_not_kept_so_the_next_look_asks_again(world):
    world.fail("conduct:usage:4")
    p = panel(world, lambda: NOW)
    got, why = p.usage()
    assert got is None and why.startswith("conduct usage failed (exit 4)")
    p.usage()
    assert conducted(world) == [["usage", "--json"]] * 2


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_answer_that_is_not_json_is_said(world):
    with open(os.path.join(world.bin, "usage.json"), "w") as f:
        f.write("this is not json\n")
    assert panel(world, lambda: NOW).usage() == (None, "conduct usage --json did not print the expected JSON")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_over_the_socket_the_strip_is_on_the_page_and_the_view_and_not_in_status(world):
    world.status(RAW)
    told = found()
    with open(os.path.join(world.bin, "usage.json"), "w") as f:
        f.write(json.dumps(told))
    got = {}

    def talk(base):
        got["page"], got["view"], got["status"] = (get(base + p + "?t=tok-en") for p in ("/", "/view", "/status"))

    assert serving(world, talk) == (0, "")
    strip = podium.usage_strip(told, NOW)
    assert strip in got["page"][2] and strip in got["view"][2] and "usage" not in got["status"][2]
    assert conducted(world) == [["status", "--json"], ["usage", "--json"], ["status", "--json"], ["status", "--json"]]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_over_the_socket_a_failing_conduct_usage_is_on_the_strip_and_the_rest_of_the_page_goes_on(world):
    world.status(RAW)
    world.fail("conduct:usage:4")
    got = {}

    def talk(base):
        got["view"] = get(base + "/view?t=tok-en")

    assert serving(world, talk) == (0, "")
    assert got["view"][0] == 200 and '<p class="usage error">usage: conduct usage failed (exit 4)' in got["view"][2]
    assert '<span class="name">lone-tools</span>' in got["view"][2]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_cache_is_a_setting_in_minutes(world):
    world.status(RAW)
    world.write_conf("USAGE_CACHE=0\n")

    def talk(base):
        for _ in range(2):
            get(base + "/view?t=tok-en")

    assert serving(world, talk) == (0, "")
    assert conducted(world) == [["status", "--json"], ["usage", "--json"]] * 2
