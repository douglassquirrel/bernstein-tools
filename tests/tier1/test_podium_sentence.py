"""podium's Now page, step 2 of Request 97 (PLAN.md "`podium`'s Now page as a strip, and who waits for whom in one sentence"): a session that
waits for a project is one sentence, `waiting for stews-tools: the new spoon · 40 min`, with each project's name a small link (Open where a
session is alive in it, Start where none is, plain where it cannot be started), and not a bold name with a button of its own, so that it never
reads as a second session of that name. Rows are invented."""

import html as htmllib
import re

import pytest
from test_podium_now import LINK, alive, groups, one, view, waits, without

from bernstein import podium

SINCE = "2026-10-18T09:00:05Z"            # 40 minutes before NOW


def sentence(html, project):
    """The words of a session's entry as the eye reads them: the markup taken out, nothing put in its place."""
    inner = re.search(r'<span class="said">(.*?)</span>', one(html, project), re.DOTALL).group(1)
    return htmllib.unescape(re.sub(r"<[^>]*>", "", inner))


# --- one sentence, not a second session ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_waiting_on_a_project_is_one_sentence_with_the_project_the_words_and_how_long():
    html = view([alive("soups", **waits(["stews-tools"], since=SINCE, words="waiting for stews-tools: the new spoon")), alive("stews-tools")])
    assert sentence(html, "soups") == "waiting for stews-tools: the new spoon · 40 min"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_two_projects_are_named_in_the_one_sentence_and_with_no_words_it_ends_at_the_names():
    html = view([alive("a", **waits(["x-tools", "y-tools"], since=SINCE, words=None))])
    assert sentence(html, "a") == "waiting for x-tools, y-tools · 40 min"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_waits_on_you_and_on_a_project_has_the_project_in_the_same_sentence_after_the_words():
    html = view([alive("a", **waits(["user", "stews-tools"], since=SINCE, words="waiting for user and stews-tools: which spoon"))])
    assert groups(html) == {"needs": ["a"]}
    assert sentence(html, "a") == "which spoon · also waiting for stews-tools · 40 min"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_that_asks_a_question_and_waits_on_a_project_says_what_it_asks_then_whom():
    html = view([alive("a", asked=True, last=SINCE, **waits(["stews-tools"], since=SINCE, words=None))])
    assert sentence(html, "a") == "its last reply ends in a question · also waiting for stews-tools · 40 min"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_there_is_no_bold_name_and_no_row_of_buttons_for_the_project_waited_for():
    html = view([alive("a", **waits(["stews-tools", "pies-tools"], since=SINCE, words="waiting for stews-tools: x")),
                 alive("stews-tools"), without("pies-tools")])
    assert 'class="wait-on"' not in html and 'class="acts"' not in one(html, "a")
    assert re.findall(r'class="name">([^<]+)<', one(html, "a")) == ["a"]


# --- each name a small link ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_project_with_a_session_alive_is_a_link_that_opens_it_in_the_app():
    html = view([alive("a", **waits(["stews-tools"], since=SINCE, words="waiting for stews-tools: x")), alive("stews-tools")])
    assert re.findall(r'<a class="to" href="([^"]+)" title="[^"]+">stews-tools</a>', one(html, "a")) == [LINK]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_project_with_no_session_is_a_start_button_in_the_look_of_a_link():
    html = view([alive("a", **waits(["pies-tools"], since=SINCE, words="waiting for pies-tools: x")), without("pies-tools")])
    found = re.findall(r'<button type="button" class="act to" data-verb="start" data-project="pies-tools"([^>]*)>pies-tools</button>',
                       one(html, "a"))
    assert len(found) == 1 and 'title="Start pies-tools"' in found[0]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_project_with_no_mailbox_or_that_cannot_be_started_is_named_in_plain_text():
    refused = dict(without("stews-tools"), refused="no lobster.conf")
    html = view([alive("a", **waits(["ghost-tools", "stews-tools"], since=SINCE, words="waiting for ghost-tools and stews-tools: x")), refused])
    line = one(html, "a")
    assert '<i class="to">ghost-tools</i>' in line and '<i class="to">stews-tools</i>' in line
    assert 'data-project="ghost-tools"' not in line and 'data-verb="start"' not in line and "<a class=\"to\"" not in line
    assert sentence(html, "a") == "waiting for ghost-tools, stews-tools: x · 40 min"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_background_session_in_the_project_waited_for_is_opened_by_the_link_conduct_kept():
    kept = "https://claude.ai/code/session_01ABCDEFGHJKMNPQRSTUVWXYZ0"
    other = dict(alive("stews-tools"), session=None)
    other["live"] = dict(other["live"], kind="background", link=kept)
    html = view([alive("a", **waits(["stews-tools"], since=SINCE, words="waiting for stews-tools: x")), other])
    assert f'<a class="to" href="{kept}"' in one(html, "a")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_project_whose_session_has_no_link_to_open_is_named_in_plain_text():
    other = dict(alive("stews-tools"), session=None)
    html = view([alive("a", **waits(["stews-tools"], since=SINCE, words="waiting for stews-tools: x")), other])
    assert '<i class="to">stews-tools</i>' in one(html, "a")


# --- what stays, and what is never trusted ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_session_keeps_its_own_open_beside_its_name_and_the_sentence_is_on_the_same_line():
    html = view([alive("a", **waits(["pies-tools"], since=SINCE, words="waiting for pies-tools: x")), without("pies-tools")])
    head = re.search(r'<div class="head">(.*?)</div>', one(html, "a"), re.DOTALL).group(1)
    assert head.index('class="name"') < head.index('class="said"') < head.index('class="open"') and f'href="{LINK}"' in head
    assert 'data-verb="start" data-project="pies-tools"' in head


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_a_session_says_and_the_names_it_waits_for_are_never_markup():
    html = view([alive("a", **waits(["<i>y</i>"], since=SINCE, words='waiting for <i>y</i>: <script>alert(1)</script>"x'))])
    assert "<script>" not in html and "&lt;script&gt;" in html and "<i>y</i>" not in html
    assert sentence(html, "a") == 'waiting for <i>y</i>: <script>alert(1)</script>"x · 40 min'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_look_of_a_link_is_given_to_the_names_and_the_old_row_of_buttons_is_gone_from_the_style():
    css = podium.page("x")
    assert re.search(r"a\.to, button\.to \{[^}]*text-decoration: underline", css) and ".wait-on" not in css
