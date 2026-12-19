"""podium's four linked pages (Request 94, PLAN.md "`podium` in four linked pages"): Now at `/`, Projects, Fuel and server, and
Activity, each as a whole page and as the fragment the page refreshes, with the same few words at the top of each, the token
in every link, and the count of those who need you in the tab's title. Rows and runs are invented."""

import json
import re

import pytest
from test_podium_now import alive, without
from test_podium_requests import NOW, Fetch

from bernstein import podium

PATHS = {"now": "/", "projects": "/projects", "fuel": "/fuel", "activity": "/activity"}
ENTRY = {"time": "2026-10-18T09:30:00Z", "command": "conduct start soups-tools", "exit": 0, "output": "started\n",
         "error": "", "reminder": None}
USAGE = {"newest": {"weekly": 41, "resets_in_hours": 50.0, "age_hours": 1.0, "stale": False, "at": "2026-10-18T08:40:00Z"},
         "estimate": None, "rates": None, "budget_line": None, "projection": None, "pace": "within the line"}
SERVER = {"set_up": False}


def with_context(row):
    return dict(row, context={"tokens": 135719, "window": 1000000, "percent": 14, "as_of": "2026-10-18T09:30:07Z",
                              "warn": False}, session={"link": row["session"]["link"], "id": "x", "last_activity": None})


def rows_needing(count=2):
    return [alive(f"p{n}", asked=n < count) for n in range(3)] + [without("none-yet")]


def asked(path, rows=None, **more):
    """podium.respond for a path with the token; rows are what conduct gave."""
    rows = rows_needing() if rows is None else rows
    fetch = Fetch(rows=rows, raw=json.dumps({"root": "/m", "mailboxes": rows, "skipped": [],
                                             "live_listing": {"read": True, "why": None}}))
    more.setdefault("entries", [ENTRY])
    more.setdefault("usage", lambda: (USAGE, None))
    more.setdefault("server_fallback", SERVER)
    return podium.respond("GET", path + ("&" if "?" in path else "?") + "t=secret", "secret", fetch, NOW, **more)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("name, path", PATHS.items())
def test_each_page_is_a_whole_page_that_says_which_page_it_is(name, path):
    code, kind, body = asked(path)
    assert (code, kind) == (200, "text/html") and body.startswith("<!doctype html>")
    assert f'data-page="{name}"' in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_front_page_is_now_and_the_others_have_what_the_request_moves_to_them():
    assert 'class="now"' in asked("/")[2] and 'class="card"' not in asked("/")[2]
    assert 'class="card"' in asked("/projects")[2] and 'class="now"' not in asked("/projects")[2]
    assert 'class="usage' in asked("/fuel")[2] and '<h2>Activity</h2>' in asked("/activity")[2]
    assert "conduct start soups-tools" in asked("/activity")[2]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("name, path", PATHS.items())
def test_every_page_has_the_same_four_links_each_carrying_the_token_and_marks_its_own(name, path):
    body = asked(path)[2]
    nav = re.search(r'<nav[^>]*>(.*?)</nav>', body, re.DOTALL).group(1)
    links = re.findall(r'<a href="([^"]+)"([^>]*)>([^<]+)</a>', nav)
    assert [(href, words) for href, _rest, words in links] == [
        ("/?t=secret", "Now"), ("/projects?t=secret", "Projects"), ("/fuel?t=secret", "Fuel and server"),
        ("/activity?t=secret", "Activity")]
    assert [words for _href, rest, words in links if 'aria-current="page"' in rest] == [
        {"now": "Now", "projects": "Projects", "fuel": "Fuel and server", "activity": "Activity"}[name]]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("name", PATHS)
def test_the_fragment_of_a_page_is_what_its_refresh_fetches_and_is_inside_the_page(name):
    code, kind, fragment = asked(f"/view?page={name}")
    assert (code, kind) == (200, "text/html")
    assert fragment in asked(PATHS[name])[2]
    assert {"now": 'class="now"', "projects": 'class="card"', "fuel": 'class="usage', "activity": "<h2>Activity</h2>"}[
        name] in fragment


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_view_with_no_page_is_the_whole_view_as_before_and_an_unknown_page_is_not_found():
    rows = rows_needing()
    assert podium.respond("GET", "/view?t=secret", "secret", Fetch(), NOW) == (200, "text/html", podium.view(Fetch().answer[0], NOW))
    assert asked("/view?page=nowhere", rows)[0] == 404
    assert asked("/view?page=now&page=fuel", rows)[0] == 404
    assert asked("/projects/?x=1", rows)[0] == 404


def test_the_pages_are_refused_without_the_token_and_conduct_is_not_asked():
    for path in ("/projects", "/fuel", "/activity", "/view?page=now", "/projects?t=wrong"):
        fetch = Fetch()
        assert podium.respond("GET", path, "secret", fetch, NOW)[0] == 403 and fetch.calls == 0


# --- what each page holds ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_projects_has_the_cards_and_all_buttons_and_not_the_strip_the_server_or_the_runs():
    body = asked("/view?page=projects")[2]
    assert 'class="card"' in body and 'class="usage' not in body and 'class="server' not in body and "<h2>Activity</h2>" not in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_fuel_has_the_usage_strip_the_server_line_and_each_live_session_s_context_and_budgets():
    rows = [with_context(alive("p0")), alive("p1"), without("p2")]
    body = asked("/view?page=fuel", rows, server_fallback={"set_up": False})[2]
    assert 'class="usage' in body and 'class="server">server: not set up' in body
    assert podium.context_item(rows[0], NOW) in body and 'class="card"' not in body
    assert "p0" in body and "none-yet" not in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_fuel_says_so_when_no_session_has_a_figure():
    assert "No live session has a context figure" in asked("/view?page=fuel", [alive("p0")])[2]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_activity_has_the_runs_and_says_so_when_there_are_none():
    assert "conduct start soups-tools" in asked("/view?page=activity")[2]
    assert "Nothing has been run yet" in asked("/view?page=activity", entries=[])[2]


def test_a_failing_conduct_is_shown_on_every_page_and_never_as_nobody():
    failed = Fetch(rows=[], raw=None, error="conduct status failed (exit 4)")
    for name in PATHS:
        code, _kind, body = podium.respond("GET", f"/view?page={name}&t=secret", "secret", failed, NOW)
        assert code == 200 and "conduct status failed (exit 4)" in body and "No session is open" not in body


# --- the tab's title ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("count", [0, 1, 2])
@pytest.mark.parametrize("name", PATHS)
def test_the_title_starts_with_how_many_need_you_when_someone_does(name, count):
    body = asked(PATHS[name], rows_needing(count))[2]
    assert f"<title>{f'({count}) ' if count else ''}podium</title>" in body
    assert f'<span id="needs" data-needs="{count}" hidden></span>' in asked(f"/view?page={name}", rows_needing(count))[2]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_page_s_script_asks_for_its_own_page_and_sets_the_title_from_the_count():
    html = podium.page("<p>V</p>", current="fuel", token="secret", needs=3)
    assert 'fetch("/view?t="' in html and "&page=" in html and 'document.body.dataset.page' in html
    assert "document.title" in html and "data-needs" in html and "<title>(3) podium</title>" in html


def test_the_page_made_with_no_page_named_is_the_one_it_always_was():
    html = podium.page("<p>THE VIEW</p>")
    assert "<title>podium</title>" in html and '<main id="view"><p>THE VIEW</p></main>' in html and "<nav" not in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_stylesheet_keeps_the_narrow_page_from_scrolling_sideways():
    css = podium.page("x")
    assert "overflow-wrap: anywhere" in css and "overflow-x: hidden" in css and "max-width: 100%" in css
