"""Where the Fuel block is (Request 110, PLAN.md question 161, Settled 233): the first thing on podium's strip, above every group and above
podium's own line (the small link to the whole page, and the line an action's words appear on), always: with every group filled, with none, with an
error in the listing, with a question open on an entry. It is made again with the strip at every refresh and is not on the other pages. It scrolls
with the strip. Rows and figures are invented."""

import re

import pytest
from test_fuel import found
from test_podium_now import TOKEN, alive, without
from test_podium_pages import USAGE, asked, rows_needing
from test_podium_requests import Fetch
from test_podium_view import NOW

from bernstein import fuel, nowpage, podium


def strip(rows, usage, **more):
    return nowpage.strip_view(rows, NOW, token=TOKEN, usage=usage, **more)


def everything():
    """Rows that fill the groups: sessions that need him, work, idle, and a project with none."""
    return rows_needing() + [alive("busy", status="busy"), without("none")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("rows", [everything(), [without("a")], [], rows_needing(3)])
def test_the_block_comes_first_in_the_strip_with_every_group_filled_with_none_and_with_no_session_at_all(rows):
    html = strip(rows, found())
    assert html.startswith('<a class="fuel') and html.count('class="fuel') == 1
    assert html.index(fuel.MARK) < html.index('<div class="strip"')
    assert "data-group=" not in html or html.index(fuel.MARK) < html.index("data-group=")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_block_comes_first_when_conduct_status_failed():
    html = strip([], found(), error="conduct said no")
    assert html.startswith('<a class="fuel') and html.index(fuel.MARK) < html.index('<p class="error">conduct said no</p>')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_block_comes_before_an_open_question_on_an_entry_and_before_what_an_action_says():
    html = strip(everything(), found(), says={"p0": {"text": "asked to stop, waiting", "done": False, "since": None}})
    assert "class=\"ask\"" in html and 'class="says' in html
    assert html.index('class="fuel') < html.index('class="ask"') and html.index('class="fuel') < html.index('class="says')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_a_podium_not_asked_to_say_there_is_no_block_and_the_strip_is_as_it_was():
    assert strip(everything(), None) == nowpage.strip_view(everything(), NOW, token=TOKEN)
    assert fuel.MARK not in strip(everything(), None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_failure_of_conduct_usage_is_a_block_that_says_so_in_the_same_place():
    html = strip(everything(), "conduct usage failed (exit 4)")
    assert html.startswith('<a class="fuel fuel-none"') and "not known: conduct usage failed (exit 4)" in html


# --- on the page ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_page_has_a_place_for_the_block_above_podiums_own_line_and_the_block_is_in_it():
    body = asked("/?strip=1", usage=lambda: (found(), None))[2]
    slot = body.index('<div id="fuelslot">')
    assert slot < body.index('class="more"') < body.index('id="stripnote"') < body.index('id="lost"') < body.index('<main id="view">')
    assert body.index('class="fuel') < body.index('class="more"') and fuel.MARK not in body
    assert body.count('class="fuel') == 1 and 'class="fuel' not in body.split('<main id="view">')[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_usage_the_place_is_there_and_empty_so_that_a_later_refresh_can_fill_it():
    body = asked("/?strip=1", usage=lambda: (None, None))[2]
    assert '<div id="fuelslot"></div>' in body and 'class="fuel' not in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_block_is_above_podiums_line_when_conduct_status_failed_too():
    fetch = Fetch(rows=[], raw=None, error="conduct said no")
    code, _kind, body = podium.respond("GET", "/?strip=1&t=secret", "secret", fetch, NOW, usage=lambda: (found(), None))
    assert code == 200 and body.index('class="fuel') < body.index('class="more"') and "conduct said no" in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_fragment_the_strip_refreshes_begins_with_the_block_and_its_end_mark_and_then_the_strip():
    body = asked("/view?page=now&strip=1", usage=lambda: (found(), None))[2]
    assert body.startswith('<a class="fuel') and body.index(fuel.MARK) < body.index('<div class="strip"')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_pages_script_puts_what_comes_before_the_mark_in_the_place_and_the_rest_in_the_view():
    script = podium.page("x", current="now", token="s", strip=True)
    assert 'getElementById("fuelslot")' in script and fuel.MARK in script


@pytest.mark.parametrize("path", ["/", "/projects", "/fuel", "/activity", "/view?page=now", "/view?page=fuel"])
def test_no_other_page_has_the_block(path):
    body = asked(path, usage=lambda: (found(), None))[2]
    assert 'class="fuel' not in body and fuel.MARK not in body and "fuelslot" not in re.sub(r"<script.*?</script>", "", body, flags=re.DOTALL)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_block_links_to_fuel_and_server_with_the_pages_token():
    body = asked("/?strip=1", usage=lambda: (found(), None))[2]
    assert re.findall(r'<a class="fuel[^"]*" href="([^"]+)"', body) == ["/fuel?t=secret"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_usage_that_conduct_gave_to_the_page_is_what_the_block_is_made_from():
    assert USAGE["newest"]["weekly"] == 41
    body = asked("/?strip=1")[2]
    assert "59% left" in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_style_has_a_rule_for_each_state_and_picture_and_none_uses_the_colour_of_needs_you():
    css = podium.page("x", current="now", token="s", strip=True).split("</style>")[0]
    rules = [line for line in css.splitlines() if re.search(r"\.fuel|\.gbar|\.gfill|\.gmark|\.col|\.rbar|\.thick|\.dot|\.post|\.cross|\.fsay", line)]
    for state in ("lasts", "out", "soon", "used", "none", "unknown"):
        assert any(f".fuel-{state}" in line for line in rules) or state in ("lasts", "none", "unknown"), state
    assert any(".col.over" in line for line in rules) and any(".fuel-soon" in line for line in rules) and len(rules) >= 15
    assert not any("needs-" in line or "--gold" in line for line in rules)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_link_opens_in_a_window_of_its_own_so_that_the_strip_stays_where_it_is():
    html = fuel.html(found(), NOW, "s")
    assert 'target="podium-main"' in html and 'rel="noopener"' in html
