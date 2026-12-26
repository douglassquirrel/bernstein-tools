"""podium and a session alive in the background beside the app's record of an earlier one (Request 155, piece 1): what the app keeps is taken for the
live session's only where it is of that very session, so that the link opens the one that is alive and an old session's reply, or question, is not
said of it. A link to claude.ai/code opens beside podium's page, never in its place. Rows, links and words are invented."""

import pytest
from test_podium_now import alive, groups, one, text, view, waits
from test_podium_strip import strip
from test_podium_view import LINK, NOW, row

from bernstein import podium

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
WEB = "https://claude.ai/code/session_01Invented-Name_9"
MINE, OTHERS = "00000000-0000-4000-8000-000000000000", "99999999-9999-4999-8999-999999999999"      # the live session's id is the first
BESIDE = ' target="_blank" rel="noopener noreferrer"'


def record(transcript=OTHERS, **more):
    """What the app keeps of a session whose transcript this is."""
    return dict({"link": LINK, "last_activity": "2026-10-18T08:00:00Z", "transcript": transcript}, **more)


def bg(name="a", link=WEB, session=None, **more):
    base = alive(name, **more)
    return dict(base, session=session, live=dict(base["live"], kind="background", link=link))


def projects(made):
    return podium.view([made], NOW)


# --- the link ---

@WAITING
@pytest.mark.parametrize("session", [record(), record(None), {"link": LINK, "last_activity": None}])
def test_the_link_is_the_background_session_s_and_not_that_of_the_app_s_earlier_one(session):
    made = bg(session=session)
    for html in (one(view([made]), "a"), strip([made]), projects(made)):
        assert f'href="{WEB}"{BESIDE}' in html and LINK not in html


@WAITING
def test_with_its_link_not_known_an_earlier_session_is_not_offered_in_its_place():
    made = bg(link=None, session=record())
    for html in (one(view([made]), "a"), strip([made]), projects(made)):
        assert "link not known" in html and LINK not in html


def test_a_background_session_that_the_app_has_itself_is_opened_in_the_app():
    made = bg(session=record(MINE))
    for html in (one(view([made]), "a"), strip([made]), projects(made)):
        assert f'href="{LINK}"' in html and WEB not in html and "_blank" not in html


@WAITING
def test_the_projects_page_has_the_link_where_the_app_has_no_session():
    assert f'<a class="open" href="{WEB}"{BESIDE}' in projects(bg())


@WAITING
def test_open_says_where_it_goes():
    for html in (one(view([bg()]), "a"), projects(bg())):
        assert ">Open on claude.ai</a>" in html and "A session in the background, which the Claude app does not show" in html
    assert "A session in the background, which the Claude app does not show" in strip([bg()])


@WAITING
def test_a_project_waited_for_is_opened_at_its_background_session():
    html = view([alive("a", **waits(["b-tools"], words="waiting for b-tools: x")), bg("b-tools", session=record())])
    assert f'<a class="to" href="{WEB}"{BESIDE}' in one(html, "a") and "in the Claude app" not in one(html, "a").split('class="to"')[1]


@pytest.mark.parametrize("link", ["https://evil.example/code/session_1", WEB + '"onmouseover="x', "javascript:alert(1)", 7])
def test_a_link_of_another_shape_is_never_put_on_the_projects_page(link):
    html = projects(bg(link=link))
    assert "evil.example" not in html and "onmouseover" not in html and "javascript:" not in html


def test_a_session_in_the_app_is_opened_as_ever_whatever_its_transcript():
    made = alive("a", session=record())
    for html in (one(view([made]), "a"), strip([made]), projects(made)):
        assert f'href="{LINK}"' in html and "_blank" not in html and "link not known" not in html


def test_a_project_with_nothing_alive_keeps_the_link_to_the_app_s_newest_session():
    assert f'href="{LINK}"' in projects(dict(row("a", "off"), live=None, session=record()))


# --- where it stands ---

ASKS = {"category": "blocked", "detail": "d", "needs_action": "choose a spoon", "asks_user": True, "newest": True}


@WAITING
@pytest.mark.parametrize("session", [record(focused="2026-10-18T08:00:00Z"), record(summary=ASKS, focused="2026-10-18T09:30:00Z")])
def test_an_earlier_session_s_unopened_reply_or_question_is_not_the_background_session_s(session):
    html = view([bg(session=session)])
    assert groups(html) == {"idle": ["a"]} and "choose a spoon" not in text(html)


def test_its_own_record_puts_it_where_an_app_session_would_be():
    assert groups(view([bg(session=record(MINE, focused="2026-10-18T08:00:00Z"))])) == {"new": ["a"]}
    assert groups(view([bg(session=record(MINE, summary=ASKS))])) == {"needs": ["a"]}
