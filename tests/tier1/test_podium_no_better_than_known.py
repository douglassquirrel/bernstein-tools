"""podium says no figure as better than it is, and no state as known that is not (gardener's Request 134, points 6, 7 and 9): the week used is that of
now with the reading's age, models with no price are named, and a session in no known state is not idle. Every figure and name is invented."""

import re
from html import unescape

import pytest
from test_fuel import found, iso
from test_podium_now import alive, groups, one, text, view, waits, without
from test_podium_strip import strip
from test_podium_view import NOW

from bernstein import fuel, nowpage, podium


def foot(usage):
    return text(re.search(r'<p class="foot">.*?</p>', view([alive("a")], usage=usage)).group(0))


# --- the week used, at the foot of Now and By result ---

@pytest.mark.parametrize("how, said", [
    ({"weekly": 42, "estimate": {"low": 70.0, "high": 72.0}}, "about 71% of the week used"),
    ({"weekly": 42, "estimate": {"low": 70.0, "high": 72.0}, "age": 22, "stale": True}, "about 71% of the week used (reading 22 h old)"),
    ({"weekly": 42, "age": 22, "stale": True}, "42% of the week used (reading 22 h old)"),
    ({"weekly": 92, "estimate": {"low": 101.0, "high": 103.0}}, "about 100% of the week used"),
])
def test_the_foot_gives_the_week_used_by_now_as_the_gauge_does_and_the_reading_s_age_once_it_is_old(how, said):
    assert foot(found(**how)).endswith("; " + said)


@pytest.mark.parametrize("how, said", [
    ({"weekly": 42}, "42% of the week used"), ({"weekly": 100}, "100% of the week used"),
    ({"weekly": 42, "estimate": {"low": 42.1, "high": 42.3}}, "42% of the week used")])
def test_the_foot_gives_a_new_reading_as_it_is(how, said):
    assert foot(found(**how)).endswith("; " + said)


# --- models with no price ---

def test_models_with_no_price_are_named_on_the_fuel_page_and_in_the_block():
    usage = found(unpriced=["claude-new-1", "claude-<b>"])
    said = unescape(podium.usage_strip(usage, NOW))
    assert "Not in the dollars, having no price: claude-new-1, claude-<b>." in said
    assert "<b>" not in podium.usage_strip(usage, NOW)
    block = fuel.html(usage, NOW)
    assert "Not in the dollars, having no price: claude-new-1, claude-<b>." in unescape(block) and ">2 models have no price<" in block
    assert ">1 model has no price<" in fuel.html(found(unpriced=["claude-new-1"]), NOW)


@pytest.mark.parametrize("unpriced", [[], None, "claude", 3, [4], {"a": 1}])
def test_nothing_is_said_of_prices_where_every_model_has_one_or_it_is_not_known(unpriced):
    usage = found(unpriced=unpriced)
    assert "price:" not in podium.usage_strip(usage, NOW) and "no price<" not in fuel.html(usage, NOW)


# --- transcripts that may not be read ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("paths, said, short", [
    (["/t/<a>.jsonl"], "The dollars may be too low: 1 transcript cannot be read (/t/<a>.jsonl).", "1 transcript not read"),
    (["/t/a.jsonl", "/t/b.jsonl", "/t/c.jsonl"], "The dollars may be too low: 3 transcripts cannot be read (/t/a.jsonl and 2 more).", "3 transcripts not read")])
def test_transcripts_that_may_not_be_read_are_told_on_the_fuel_page_and_in_the_block(paths, said, short):
    usage = found(unread_transcripts=paths)
    assert said in unescape(podium.usage_strip(usage, NOW)) and "<a>" not in podium.usage_strip(usage, NOW)
    block = fuel.html(usage, NOW)
    assert said in unescape(block) and f">{short}<" in block and "<a>" not in block


@pytest.mark.parametrize("paths", [[], None, "/t/a.jsonl", 3, [4], {"a": 1}])
def test_nothing_is_said_of_transcripts_where_all_were_read_or_it_is_not_known(paths):
    usage = found(unread_transcripts=paths)
    assert "may be too low" not in podium.usage_strip(usage, NOW) and "not read<" not in fuel.html(usage, NOW)


# --- a session whose state is not known ---

@pytest.mark.parametrize("status, said", [(None, "status not known"), (7, "status not known"), ("compacting", "compacting")])
def test_a_session_in_no_known_state_is_never_called_idle(status, said):
    row = alive("soups", status=status)
    assert groups(view([row])) == {"idle": ["soups"]}
    line = text(one(view([row]), "soups"))
    assert f"{said}; last reply 12 min ago" in line and "idle" not in line
    entry = text(re.search(r'<li class="sl[^"]*" data-project="soups".*?</li>', strip([row]), re.DOTALL).group(0))
    assert said in entry and "idle" not in entry


def test_with_no_last_reply_known_either_only_its_state_is_said():
    assert "last reply" not in text(one(view([alive("soups", status=None, last=None)]), "soups"))


@pytest.mark.parametrize("how", [{"asked": True}, waits(["user"])])
def test_one_in_no_known_state_that_waits_for_him_is_under_needs_you_and_in_the_count(how):
    row = alive("soups", status=None, **how)
    assert groups(view([row])) == {"needs": ["soups"]} and nowpage.needs_count([row], NOW) == 1


def test_one_in_no_known_state_that_waits_for_a_project_is_there():
    assert groups(view([alive("soups", status="compacting", **waits(["stews"], words="waiting for stews: a tool"))])) == {"project": ["soups"]}


# --- a time a little later than the page's own ---

def test_a_start_sent_while_the_page_waited_has_waited_under_a_minute():
    row = dict(without("soups"), start_waiting={"sent": iso(NOW.replace(second=30)), "link": "claude://code/new?q=x"})
    line = text(one(view([row]), "soups"))
    assert "under a minute" in line and "unknown" not in line


@pytest.mark.parametrize("minutes", [None, -3])
def test_a_length_of_time_is_never_cut_off(minutes):
    assert podium.span(minutes) == "under a minute"
