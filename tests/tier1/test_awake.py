"""What podium shows of the standing check, on Now and on the strip (PLAN.md, "The standing check", Settled 253; Request 137, part 6). Pure: every
look, project and time is invented."""

import datetime
import re
from html import unescape

import pytest

from bernstein import awake

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)


def iso(minutes):
    return f"{NOW - datetime.timedelta(minutes=minutes):%Y-%m-%dT%H:%M:%SZ}"


def row(name, *faults, says="idle, its mail watch running", awake_=None):
    """A project's row: faults are (kind, what, minutes ago, lasting, acted, told)."""
    kept = [{"kind": k, "what": w, "since": iso(m), "lasting": lasting, "acted": acted and iso(1), "told": told and iso(1)}
            for k, w, m, lasting, acted, told in faults]
    bad = [f for f in kept if f["lasting"]]
    return {"project": name, "awake": not bad if awake_ is None else awake_, "says": bad[0]["what"] if bad else says,
            "since": bad[0]["since"] if bad else None, "on_since": iso(600), "faults": kept}


def look(*rows, ago=1, blind=()):
    return {"looked": iso(ago), "expected": len(rows), "awake": sum(r["awake"] is True for r in rows), "projects": list(rows),
            "not_expected": [], "blind": list(blind), "done": [], "dry_run": False}


ASLEEP = ("asleep", "idle, with no mail watch running", 4, True, True, False)
GONE = ("gone", "no session is alive in its folder", 50, True, False, True)


def words(html):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", html)).split())


def said(kept, why=None, every=1, order=(), strip=False):
    trouble, html = awake.block({"look": kept, "why": why, "every": every, "order": list(order)}, NOW, strip)
    return trouble, words(html)


def test_all_awake_is_one_quiet_line_with_when_it_looked():
    assert said(look(row("soups"), row("stews"))) == (False, "2 expected at work, all awake · looked 1 min ago")
    assert said(look(row("soups")), strip=True) == (False, "1 expected at work, all awake · looked 1 min ago")
    assert said(look(row("soups"), ago=0)) == (False, "1 expected at work, all awake · looked just now")


def test_nobody_expected_is_said():
    assert said(look()) == (False, "nobody is expected at work · looked 1 min ago")


def test_each_that_is_not_awake_is_named_with_its_fault_how_long_and_what_was_done():
    trouble, html = said(look(row("soups", GONE), row("stews", ASLEEP), row("pies")))
    assert trouble is True
    assert html == ("At work: 1 of 3 awake looked 1 min ago "
                    "soups gone · 50 min no session is alive in its folder; bernstein was told "
                    "stews asleep · 4 min idle, with no mail watch running; it was rung")


def test_the_strip_says_the_fault_and_how_long_and_no_more():
    assert said(look(row("soups", GONE), row("pies")), strip=True) == (True, "At work: 1 of 2 awake soups gone · 50 min")


def test_a_fault_too_young_to_act_on_is_not_named():
    young = ("asleep", "idle, with no mail watch running", 0, False, False, False)
    assert said(look(row("soups", young))) == (False, "1 expected at work, all awake · looked 1 min ago")


def test_one_starting_and_one_that_could_not_be_seen_are_named_with_what_is_known():
    starting = row("soups", says="starting (its Start of 09:38Z waits for its session to open)", awake_=False)
    trouble, html = said(look(starting))
    assert trouble is True and "soups starting (its Start of 09:38Z waits for its session to open)" in html


def test_bernstein_comes_first_then_the_agreed_order_then_the_rest_by_name():
    kept = look(*(row(name, GONE) for name in ("bread", "ale", "stews", "soups", "bernstein")))
    html = said(kept, order=["soups", "nobody", "stews"], strip=True)[1]
    assert re.findall(r"(\w+) gone", html) == ["bernstein", "soups", "stews", "ale", "bread"]


@pytest.mark.parametrize("strip", [False, True])
def test_an_old_look_never_looks_like_a_quiet_factory(strip):
    trouble, html = said(look(row("soups"), ago=47), strip=strip)
    assert trouble is True and html.startswith("The check of who is awake has stopped: it last looked 47 min ago.")
    assert "all awake" not in html
    trouble, html = said(look(row("soups"), ago=5), strip=strip)
    assert trouble is False


def test_an_old_look_still_says_who_was_not_awake_then_and_why_the_last_try_failed():
    trouble, html = said(look(row("soups", GONE), ago=47), why="conduct check failed (exit 2)")
    assert trouble is True and "The last try: conduct check failed (exit 2)." in html and "soups gone" in html


def test_no_look_at_all_is_said_and_whether_podium_is_to_run_it():
    assert said(None) == (True, "Nobody has looked yet whether those expected at work are awake.")
    assert said(None, every=0) == (True, "Nobody looks whether those expected at work are awake: CHECK_EVERY is 0, so podium does not run the check.")
    assert "CHECK_EVERY is 0" in said(look(row("soups"), ago=47), every=0)[1]


def test_what_the_check_cannot_see_is_said():
    trouble, html = said(look(row("soups", says="not known at this look", awake_=False), blind=["the process list cannot be read (x)"]))
    assert trouble is True and "It cannot see everything: the process list cannot be read (x)." in html


@pytest.mark.parametrize("kept", ["x", {"looked": "lately"}, {"looked": iso(1)}, dict(look(row("soups")), projects=[{}])])
def test_a_look_that_cannot_be_read_is_said(kept):
    assert said(kept) == (True, "The last look at who is awake cannot be read.")


def test_words_from_a_project_are_data_never_markup():
    html = awake.block({"look": look(row("<b>x", ("held", "<script>", 30, True, False, False))), "why": None, "every": 1, "order": []}, NOW, False)[1]
    assert "<script>" not in html and "<b>x" not in html and "&lt;script&gt;" in html


def test_the_order_is_a_name_a_line_and_nothing_else():
    assert awake.order_of("# first\n\nsoups\n stews \n# more\npies\n") == ["soups", "stews", "pies"]


def test_a_look_of_this_minute_is_just_now_with_trouble_too():
    assert said(look(row("soups", GONE), ago=0))[1].startswith("At work: 0 of 1 awake looked just now soups gone")


def test_of_bernsteins_own_fault_it_says_that_nobody_was_told():
    html = said(look(row("bernstein", ("asleep", "idle, with no mail watch running", 8, True, True, True)), row("soups", GONE)))[1]
    assert "bernstein asleep · 8 min idle, with no mail watch running; nobody was told: this is yours to look at soups gone" in html
    assert "soups gone · 50 min no session is alive in its folder; bernstein was told" in html


def test_of_bernstein_rung_it_says_that_it_was_rung():
    assert said(look(row("bernstein", ASLEEP)))[1].endswith("bernstein asleep · 4 min idle, with no mail watch running; it was rung")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("strip", [False, True])
def test_a_look_of_a_time_still_to_come_is_no_look_of_just_now(strip):
    trouble, html = said(look(row("soups"), ago=-30), strip=strip)              # the Mac's clock was set back
    assert trouble is True and html.startswith("The check of who is awake has stopped: its last look is of a time still to come, 10:10Z.")


def test_a_look_made_while_the_page_waited_is_just_now():
    assert said(look(row("soups"), ago=-1)) == (False, "1 expected at work, all awake · looked just now")
