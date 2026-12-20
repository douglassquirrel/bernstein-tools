"""podium's strip: an action's words sit inside the card they belong to, and are shorter (Request 106, PLAN.md question 158). The card (tint,
edge, corners) is the entry's, not the link's, so the symbols, the question and the words are inside it; the thermometer is the card's bottom
edge, outside the link; the words say little ("asked to stop, waiting for its handover · 2 min") and the whole sentence is on the hover;
what is wrong is said in full; and "Just now" at the foot is a card of its own. Rows, words and times are invented."""

import datetime
import re

import pytest
from test_podium_now import alive
from test_podium_strip import strip
from test_podium_strip_actions import SCRIPT, li
from test_podium_thermometer import row
from test_podium_view import NOW

from bernstein import nowpage

STOP = "asked to stop, waiting up to 10 minutes for the handover"
RUNG = "asked to stop and rung (the line was delivered), waiting up to 10 minutes for the handover"
SHORT = "asked to stop, waiting for its handover"


def stamp(minutes_ago, seconds=0):
    return f"{NOW - datetime.timedelta(minutes=minutes_ago, seconds=seconds):%Y-%m-%dT%H:%M:%SZ}"


def said(words, since=None, verb="stop", failed=False, done=False):
    found = {"verb": verb, "text": words, "failed": failed, "done": done}
    if since is not None:
        found["since"] = since
    return {"soups": found}


def words_of(html):
    return re.search(r'<p class="says[^"]*"[^>]*>.*?</p>', li(html, "soups"), re.DOTALL).group(0)


# --- the box is the entry's ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_symbols_the_question_the_words_and_the_bar_are_in_the_entry_and_none_of_them_in_the_link():
    html = strip([row("soups", percent=57)], says=said(STOP, stamp(2)))
    found = li(html, "soups")
    link = re.search(r'<a class="slink".*?</a>', found, re.DOTALL).group(0)
    for part in ('class="sacts"', 'class="says', 'class="ask"', 'class="thermrow"', "<button", "<svg"):
        assert part not in link
    assert 'class="says' in found and 'class="thermrow"' in found


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_bar_is_right_after_the_link_and_the_name_and_words_are_all_that_the_link_holds():
    found = li(strip([row("soups", percent=57)]), "soups")
    assert re.match(r'<a class="slink" href="[^"]+"><span class="name">soups</span><span class="line">.*?</span></a><span class="thermrow">', found,
                    re.DOTALL)
    assert found.count('class="thermrow"') == 1


def test_nothing_that_says_or_asks_is_inside_any_link():
    html = strip([alive("soups"), alive("stews")], says=said(STOP, stamp(2)))
    for anchor in re.findall(r"<a .*?</a>", html, re.DOTALL):
        assert 'class="says' not in anchor and 'class="ask"' not in anchor and "sacts" not in anchor


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_tint_the_edge_and_the_corners_are_the_entry_s_and_the_whole_page_s_boxes_are_as_they_were():
    assert re.search(r'\.sess, body\[data-strip="1"\] \.sl \{[^}]*background: var\(--g-tint\)[^}]*border-left: 5px solid var\(--g-edge\)'
                     r'[^}]*border-radius: 6px', SCRIPT)
    assert not re.search(r'\.slink[^{,]*\{[^}]*(background|border)', SCRIPT)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_entry_has_the_padding_the_link_had_and_the_link_has_none_and_the_bar_s_room_is_the_entry_s():
    assert re.search(r'body\[data-strip="1"\] \.sl \{[^}]*padding: 2px 5px', SCRIPT)
    assert not re.search(r'\.slink \{[^}]*padding:', SCRIPT)
    assert re.search(r'body\[data-strip="1"\] \.sl\.therm-on \{[^}]*padding-bottom: 22px', SCRIPT)
    assert not re.search(r'\.therm-on \.slink', SCRIPT)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_words_have_no_side_padding_of_their_own_inside_the_card_and_the_hover_is_the_card_s():
    assert re.search(r'body\[data-strip="1"\] \.says \{[^}]*padding: 0;', SCRIPT)
    assert re.search(r'body\[data-strip="1"\] \.sl:hover \{[^}]*border-color: var\(--g-edge\)', SCRIPT)
    assert "a.slink:hover" not in SCRIPT


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_line_at_the_foot_is_a_card_of_its_own_with_an_edge_and_a_tint_that_no_group_has():
    assert re.search(r'body\[data-strip="1"\] li\.said \{[^}]*background: var\(--g-tint\)[^}]*border-left: 5px solid var\(--g-edge\)', SCRIPT)
    assert re.search(r'\[data-group="said"\] \{[^}]*--g-tint: var\(--card\)[^}]*--g-edge: var\(--muted\)', SCRIPT)


def test_the_foot_keeps_its_heading_and_names_the_project():
    html = strip([alive("stews")], says=said("shut down", done=True))
    assert '<h2 class="g-said">Just now</h2>' in html and '<li class="said" data-project="soups">soups: shut down. Its session has gone.</li>' in html


# --- shorter words ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stop_that_was_sent_says_it_waits_for_the_handover_and_for_how_long_and_the_whole_sentence_is_on_the_hover():
    found = words_of(strip([alive("soups")], says=said(STOP, stamp(2))))
    assert found == f'<p class="says" role="status" title="{STOP}">{SHORT} · 2 min</p>'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stop_that_rang_says_no_more_on_the_card_and_the_ring_is_on_the_hover():
    found = words_of(strip([alive("soups")], says=said(RUNG, stamp(2))))
    assert found == f'<p class="says" role="status" title="{RUNG}">{SHORT} · 2 min</p>'
    queued = RUNG.replace("was delivered", "is queued behind its turn")
    assert words_of(strip([alive("soups")], says=said(queued, stamp(2)))) == f'<p class="says" role="status" title="{queued}">{SHORT} · 2 min</p>'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_steps_of_a_restart_and_the_sending_say_how_long_too_and_have_no_hover_when_they_are_short_already():
    for verb, words in (("stop", "sending the Stop"), ("restart", "stopping, waiting for the handover"),
                        ("restart", "handed over, starting the next"), ("restart", "waiting for you to send the form")):
        assert words_of(strip([alive("soups")], says=said(words, stamp(3), verb=verb))) == f'<p class="says" role="status">{words} · 3 min</p>'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_minutes_move_on_at_each_refresh_and_say_nothing_under_a_minute_and_hours_when_long():
    rows = [alive("soups")]
    assert words_of(nowpage.strip_view(rows, NOW, says=said(STOP, stamp(0, 59)))).endswith(f">{SHORT}</p>")
    assert words_of(nowpage.strip_view(rows, NOW, says=said(STOP, stamp(1)))).endswith(f">{SHORT} · 1 min</p>")
    later = NOW + datetime.timedelta(minutes=9)
    assert words_of(nowpage.strip_view(rows, later, says=said(STOP, stamp(1)))).endswith(f">{SHORT} · 10 min</p>")
    assert words_of(nowpage.strip_view(rows, NOW, says=said("stopping, waiting for the handover", stamp(70), verb="restart"))).endswith(
        ">stopping, waiting for the handover · 1 h 10 min</p>")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("since", [None, "yesterday", 5, "2026-10-18T09:45:00Z"])
def test_where_it_is_not_known_when_it_was_sent_or_it_is_in_the_future_the_words_carry_no_time(since):
    found = words_of(strip([alive("soups")], says=said(STOP, since)))
    assert found == f'<p class="says" role="status" title="{STOP}">{SHORT}</p>'


@pytest.mark.parametrize("words, failed, done", [
    ("asked to stop 10 minutes ago, has not handed over", True, True),
    ("the Stop was sent and nobody was told (exit 6): the line could not be read", True, True),
    ("nothing was sent: conduct said no", True, True),
    ("restart failed (exit 5): the handover did not come", True, True),
    ("shut down", False, True), ("restarted", False, True), ("had handed over already: nothing was sent", False, True)])
def test_what_is_wrong_and_what_has_ended_are_said_in_full_with_no_minutes_and_no_hover(words, failed, done):
    found = words_of(strip([alive("soups")], says=said(words, stamp(12), failed=failed, done=done)))
    assert found == f'<p class="says{" failed" if failed else ""}" role="status">{words}</p>'


def test_words_with_html_in_them_are_text_on_the_card_and_on_the_hover():
    found = words_of(strip([alive("soups")], says=said('asked to stop, waiting up to 10 minutes for the "<b>"', stamp(2))))
    assert "<b>" not in found
