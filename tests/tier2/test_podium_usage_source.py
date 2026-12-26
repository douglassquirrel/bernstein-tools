"""Podium asks another command for the usage figures (PLAN.md, Settled 240, Request 122 parts 2 and 3): with the setting
USAGE_SOURCE it runs `SOURCE --json` in place of `conduct usage --json`, and when the source cannot say, or its figures
are old, it draws conduct usage's own and says the source is not known. The source here is the stand-in `figures` in
the World's bin, which prints the file figures.json. Every figure is invented."""

import datetime
import json
import os
import re
import subprocess
from html import unescape

import pytest
from conftest import NOW
from test_podium import RAW, conducted, get, serving
from test_podium_usage import found

from bernstein import fuel, podium
from bernstein.settings import read_settings


def source(world):
    return os.path.join(world.bin, "figures")


def asked(world):
    return [c["args"] for c in world.calls() if c["prog"] == "figures"]


def says(world, name, told):
    with open(os.path.join(world.bin, name), "w") as f:
        f.write(told if isinstance(told, str) else json.dumps(told))


def panel(world, clock=lambda: NOW, src=None, stale=6):
    env = {"PATH": world.bin, "HOME": world.home, "BERNSTEIN_CONF": world.conf}
    return podium.Panel(os.path.join(world.bin, "conduct"), env, clock, os.path.join(world.home, "podium.log"), usage_every=5,
                        usage_source=source(world) if src is None else src, usage_stale=stale)


def iso(when):
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


TARGET = {"reset": "2026-10-19T09:40:00Z", "percent": 97, "deadline": None}


def test_with_a_source_set_it_is_asked_in_place_of_conduct_usage_and_its_answer_is_what_podium_has(world):
    told = dict(found(), as_of=iso(NOW), target=TARGET)
    says(world, "figures.json", told)
    p = panel(world)
    assert p.usage() == (told, None) and p.usage() == (told, None)
    assert asked(world) == [["--json"]] and conducted(world) == []


def test_with_no_source_set_conduct_usage_is_asked_as_before(world):
    says(world, "usage.json", found())
    says(world, "figures.json", dict(found(), target=TARGET))
    assert panel(world, src="").usage() == (found(), None)
    assert asked(world) == [] and conducted(world) == [["usage", "--json"]]


def test_the_same_figures_from_the_source_make_the_same_block_and_the_same_sentence(world):
    says(world, "usage.json", found())
    says(world, "figures.json", dict(found(), as_of=iso(NOW), target=None))
    own, sourced = panel(world, src="").usage()[0], panel(world).usage()[0]
    assert fuel.html(sourced, NOW) == fuel.html(own, NOW) and podium.usage_strip(sourced, NOW) == podium.usage_strip(own, NOW)


@pytest.mark.parametrize("fails, why", [("figures::3", "the usage source {} failed (exit 3) figures: stub failure"),
                                        ("figures::1", "the usage source {} failed (exit 1) figures: stub failure")])
def test_a_source_that_fails_is_said_and_conduct_usage_s_own_figures_are_what_podium_has(world, fails, why):
    says(world, "usage.json", found())
    says(world, "figures.json", dict(found(), target=TARGET))
    world.fail(fails)
    got, said = panel(world).usage()
    assert said is None and got == dict(found(), source_why=why.format(source(world)), source_age=None)
    assert asked(world) == [["--json"]] and conducted(world) == [["usage", "--json"]]


@pytest.mark.parametrize("printed", ["this is not json\n", "[1, 2]\n", ""])
def test_a_source_that_prints_no_object_is_said_and_conduct_usage_is_asked(world, printed):
    says(world, "usage.json", found())
    says(world, "figures.json", printed)
    got, said = panel(world).usage()
    assert said is None and got["source_why"] == f"the usage source {source(world)} did not print the expected JSON"
    assert "target" not in got


def test_a_source_that_cannot_be_run_or_takes_too_long_is_said_and_conduct_usage_is_asked(world):
    says(world, "usage.json", found())
    real = subprocess.run

    def too_slow(argv, **kwargs):
        if argv[0].endswith("figures"):
            raise subprocess.TimeoutExpired(argv, 120)
        return real(argv, **kwargs)

    env = {"PATH": world.bin, "HOME": world.home}
    conduct = os.path.join(world.bin, "conduct")
    slow = podium.Panel(conduct, env, lambda: NOW, "log", run=too_slow, usage_every=5, usage_source=source(world), usage_stale=6)
    assert slow.usage()[0]["source_why"] == f"the usage source {source(world)} did not answer within 120 seconds"
    gone = podium.Panel(conduct, env, lambda: NOW, "log", usage_every=5, usage_source="/no/such/figures", usage_stale=6)
    assert gone.usage()[0]["source_why"] == "the usage source /no/such/figures could not be run (No such file or directory)"


def test_figures_older_than_the_stale_hours_are_not_drawn_conduct_usage_s_are_and_the_age_is_said(world):
    says(world, "usage.json", found())
    old = NOW - datetime.timedelta(hours=7, minutes=12)
    says(world, "figures.json", dict(found(), as_of=iso(old), target=TARGET))
    got, said = panel(world).usage()
    assert said is None and got == dict(found(), source_why="the usage source's figures are 7 h 12 min old",
                                        source_age=pytest.approx(7.2))
    assert panel(world, stale=8).usage()[0]["target"] == TARGET                  # within the hours: the source's own


@pytest.mark.parametrize("as_of", [None, "yesterday", 12, "2026-10-18T09:40:00Z", "2026-10-18T03:40:00Z"])
def test_figures_with_no_time_of_their_own_or_exactly_at_the_limit_are_the_source_s(world, as_of):
    told = dict(found(), target=TARGET)
    if as_of is not None:
        told["as_of"] = as_of
    says(world, "figures.json", told)
    assert panel(world).usage() == (told, None) and conducted(world) == []


def test_when_the_source_and_conduct_usage_both_fail_it_is_not_known_and_both_reasons_are_said(world):
    world.fail("figures::3", "conduct:usage:4")
    p = panel(world)
    got, why = p.usage()
    assert got is None
    assert why.startswith(f"the usage source {source(world)} failed (exit 3) figures: stub failure; and conduct usage failed (exit 4)")
    p.usage()
    assert len(asked(world)) == 2                                                # a failure is not kept: the next look asks again


def test_a_fallen_back_answer_is_kept_for_the_minutes_of_the_cache_like_any_other(world):
    says(world, "usage.json", found())
    world.fail("figures::3")
    now = [NOW]
    p = panel(world, lambda: now[0])
    p.usage(), p.usage()
    assert len(asked(world)) == 1
    now[0] = NOW + datetime.timedelta(minutes=5)
    p.usage()
    assert len(asked(world)) == 2 and conducted(world) == [["usage", "--json"]] * 2


def test_the_setting_is_a_path_with_home_filled_in_and_empty_by_default():
    assert read_settings("", "/home/sq")["USAGE_SOURCE"] == ""
    assert read_settings("USAGE_SOURCE=~/tools/figures\n", "/home/sq")["USAGE_SOURCE"] == "/home/sq/tools/figures"
    assert read_settings("USAGE_SOURCE='/a b/$(x)'\n", "/home/sq")["USAGE_SOURCE"] == "/a b/$(x)"


def test_over_the_socket_the_source_named_in_the_settings_is_asked_and_its_target_is_on_the_strip(world):
    world.status(RAW)
    world.write_conf(f"USAGE_SOURCE={source(world)}\n")
    told = dict(found(), as_of=iso(NOW), target=TARGET)
    says(world, "figures.json", told)
    got = {}

    def talk(base):
        got["fuel"], got["strip"] = (get(base + p) for p in ("/fuel?t=tok-en", "/?t=tok-en&strip=1"))

    assert serving(world, talk) == (0, "")
    assert "Target: 97% used by Mon 09:40Z." in got["fuel"][2] and 'class="ftarget"' in got["strip"][2]
    assert asked(world) == [["--json"]] and ["usage", "--json"] not in conducted(world)


def test_over_the_socket_a_failing_source_shows_conduct_usage_s_figures_and_says_so(world):
    world.status(RAW)
    world.write_conf(f"USAGE_SOURCE={source(world)}\n")
    says(world, "usage.json", found())
    world.fail("figures::3")
    got = {}

    def talk(base):
        got["fuel"], got["strip"] = (get(base + p) for p in ("/fuel?t=tok-en", "/?t=tok-en&strip=1"))

    assert serving(world, talk) == (0, "")
    assert "Not known from the usage source: the usage source" in got["fuel"][2] and "Weekly 96%" in got["fuel"][2]
    assert '<span class="fnote strong">usage source not known</span>' in got["strip"][2]


@pytest.mark.parametrize("conf, fell_back", [("", False), ("USAGE_STALE=2\n", True)])
def test_over_the_socket_how_old_the_source_s_figures_may_be_is_the_setting_usage_stale(world, conf, fell_back):
    world.status(RAW)
    world.write_conf(f"USAGE_SOURCE={source(world)}\n{conf}")
    says(world, "usage.json", found())
    says(world, "figures.json", dict(found(), as_of=iso(NOW - datetime.timedelta(hours=3)), target=TARGET))
    got = {}

    def talk(base):
        got["fuel"] = get(base + "/fuel?t=tok-en")

    assert serving(world, talk) == (0, "")
    assert ("the usage source's figures are 3 h 0 min old" in unescape(got["fuel"][2])) is fell_back
    assert ("Target: 97% used" in got["fuel"][2]) is not fell_back


ALLOWANCE = {"time": "2026-10-18T09:00:00Z", "weekly": 96, "state": "CLICK NOW", "bar": "all models", "target_applies": True,
             "per_point": {"used": 3.5}, "forecast": {"points_a_day": 6.0, "at_target": 100.0, "lasts_to": "2026-10-19T02:10Z"},
             "fable": {"percent": 17, "state": "on course", "reaches": "the reset"}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_over_the_socket_the_source_s_fable_bar_and_forecast_are_on_both_pages_and_the_list_price_pace_is_not(world):
    """Request 127 (Settled 243), through the stand-in source: written after the code, and seen to fail by breaking it on purpose."""
    world.status(RAW)
    world.write_conf(f"USAGE_SOURCE={source(world)}\n")
    told = dict(found(), as_of=iso(NOW), target=TARGET, allowance=ALLOWANCE, allowance_why=None)
    told["newest"] = dict(told["newest"], fable=17)
    says(world, "figures.json", told)
    got = {}

    def talk(base):
        got["fuel"], got["strip"] = (unescape(get(base + p)[2]) for p in ("/fuel?t=tok-en", "/?t=tok-en&strip=1"))

    assert serving(world, talk) == (0, "")
    cells = re.findall("<t[hd][^>]*>([^<]*)", got["fuel"])
    assert cells[:5] == ["", "Used now", "At the target", "97% reached", "Cost a point"] and cells[7:10] == ["100%", "Mon 02:10Z", "$3.50"]
    assert cells[10:] == ["Fable (on course)", "17%", "not known", "not before the reset", "not known"]
    assert "<strong>CLICK NOW</strong> against the target<" in got["fuel"] and "quartermaster-tools' forecast, from the reading at Sun 09:00Z" in got["fuel"]
    assert "Pace" not in got["fuel"] and "Budget line" not in got["fuel"] and 'class="usage forecast pace-out"' in got["fuel"]
    assert "Fable 83% left · on course" in got["strip"] and 'class="recent"' in got["strip"]


def test_over_the_socket_a_failing_source_names_the_pace_it_falls_back_to(world):
    world.status(RAW)
    world.write_conf(f"USAGE_SOURCE={source(world)}\n")
    says(world, "usage.json", found())
    world.fail("figures::3")
    got = {}

    def talk(base):
        got["fuel"] = unescape(get(base + "/fuel?t=tok-en")[2])

    assert serving(world, talk) == (0, "")
    assert "Pace against the week's own reset (no click), conduct usage's own figures at list prices: within the line, but" in got["fuel"]
    assert "forecast, from the reading" not in got["fuel"] and "<table" not in got["fuel"]
