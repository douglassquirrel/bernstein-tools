"""podium's page By result (PLAN.md, Request 11): who works for which result, the results and their order from the `== ` lines of the file
NEEDS_ORDER names. Every result, name and session is invented."""

import json
import re

import pytest
from test_podium_needs_order import FORM, MID, NEW, OLD, asked, order, unopened
from test_podium_now import NOW, TOKEN, alive, one, text, waits, without
from test_podium_requests import Fetch

from bernstein import awake, podium

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")

FILE = """# kept by hand
bernstein

== the pond
soups-tools
pies-tools
  stews-tools

== the stews
spoons-tools
"""
READ = {"live_listing": {"read": True, "why": None}}
UNREAD = {"live_listing": {"read": False, "why": "claude said no"}}


def plan(file=FILE):
    from bernstein import resultpage
    return resultpage.results_of(file)


def view(rows, file=FILE, top=READ, found=None, **more):
    from bernstein import resultpage
    more.setdefault("order", order(*awake.order_of(file)))
    return resultpage.result_view(rows, NOW, plan=found or plan(file), top=top, token=TOKEN, **more)


def results(html):
    """[(result, what its heading says beside it, [project, ...])], in the page's order."""
    return [(title, text(beside), re.findall(r'<li class="sess[^"]*" data-project="([^"]+)"', body)) for title, beside, body in re.findall(
        r'<section class="grp result" data-result="([^"]*)"><h2[^>]*>[^<]*(<span.*?</span>)</h2>(.*?)</section>', html, re.DOTALL)]


def needs_now(html):
    (body,) = re.findall(r'<section class="grp" data-group="needs">(.*?)</section>', html, re.DOTALL) or [""]
    return body


# --- the file ---

@waiting
def test_a_heading_line_starts_a_result_and_the_names_under_it_serve_it():
    assert plan() == {"results": [("the pond", ["soups-tools", "pies-tools", "stews-tools"]), ("the stews", ["spoons-tools"])],
                      "twice": [], "refused": [], "why": None}


@waiting
@pytest.mark.parametrize("line", ["==", "==   ", "  == ", "==the stews", "===", "=== the stews"])
def test_a_line_that_begins_as_a_heading_and_is_none_is_refused_and_the_names_under_it_have_no_result(line):
    found = plan(f"== the pond\nsoups-tools\n{line}\npies-tools\n")
    assert found["results"] == [("the pond", ["soups-tools"])] and found["refused"] == [line.strip()]


@waiting
def test_a_name_under_two_headings_serves_the_first_and_is_told():
    found = plan("== the pond\nsoups-tools\n== the stews\nsoups-tools\npies-tools\n")
    assert found["results"] == [("the pond", ["soups-tools"]), ("the stews", ["pies-tools"])] and found["twice"] == ["soups-tools"]


@waiting
def test_a_result_named_twice_is_one_at_its_first_place_and_a_name_twice_under_it_is_not_told():
    found = plan("== the pond\nsoups-tools\n== the stews\n== the pond\npies-tools\nsoups-tools\n")
    assert found["results"] == [("the pond", ["soups-tools", "pies-tools"]), ("the stews", [])] and found["twice"] == []


@waiting
@pytest.mark.parametrize("file", ["", "# == the pond\nsoups-tools\n", "==\nsoups-tools\n"])
def test_a_file_with_no_heading_says_so(file):
    assert plan(file)["why"] == 'the order file has no line that starts with "== " and names a result'


@waiting
def test_the_order_of_needs_you_passes_over_the_lines_that_begin_as_a_heading():
    assert awake.order_of(FILE + "==\n==x\n") == ["bernstein", "soups-tools", "pies-tools", "stews-tools", "spoons-tools"]


# --- the page ---

@waiting
def test_the_results_come_in_the_file_s_order_each_with_its_projects():
    html = view([alive("spoons-tools"), alive("pies-tools", status="busy"), alive("soups-tools"), without("stews-tools")])
    assert results(html) == [("the pond", "0 need you", ["pies-tools", "soups-tools"]), ("the stews", "0 need you", ["spoons-tools"])]


@waiting
def test_within_a_result_they_come_as_the_groups_of_now_do():
    file = "== the pond\na-idle\nb-busy\nc-project\nd-new\ne-needs\nf-needs\n"
    rows = [alive("a-idle"), alive("b-busy", status="busy"), alive("c-project", **waits(["x"], words="waiting for x: a spoon")),
            alive("d-new", last=NEW, session={"link": None, "last_activity": None, "focused": OLD}), asked("f-needs", OLD), asked("e-needs", NEW)]
    assert results(view(rows, file)) == [("the pond", "2 need you", ["e-needs", "f-needs", "d-new", "c-project", "b-busy", "a-idle"])]


@waiting
def test_one_that_needs_him_is_at_the_top_with_its_result_s_name_and_first_under_its_heading():
    html = view([alive("spoons-tools", **waits(["user"])), alive("soups-tools"), asked("lone-tools", OLD)])
    top = needs_now(html)
    assert "Needs you now (2)" in text(top) and re.findall(r'data-project="([^"]+)"', top) == ["spoons-tools", "lone-tools"]
    assert '<span class="small res">the stews</span>' in one(top, "spoons-tools") and '<span class="small res">not placed</span>' in one(top, "lone-tools")
    assert html.index('data-group="needs"') < html.index('data-result="the pond"')
    assert results(html)[1] == ("the stews", "1 needs you", ["spoons-tools"]) and 'data-needs="2"' in html
    assert 'class="small res"' not in html.replace(top, "")          # under its heading the name is not said again


@waiting
def test_an_entry_is_the_very_one_now_shows():
    from bernstein import nowpage
    rows = [alive("soups-tools", **waits(["pies-tools"], words="waiting for pies-tools: a spoon")), alive("pies-tools", status="busy")]
    html, now = view(rows), nowpage.now_view(rows, NOW, token=TOKEN)
    assert all(one(now, name) in html for name in ("soups-tools", "pies-tools"))


@waiting
def test_with_nobody_needing_him_the_top_says_so():
    html = view([alive("soups-tools")])
    assert needs_now(html) == "" and "Nobody needs you now." in text(html)


@waiting
def test_a_result_with_nothing_alive_is_one_line_that_says_so():
    html = view([alive("soups-tools"), without("spoons-tools")])
    assert '<p class="noresult">the stews: no session</p>' in html and [name for name, _beside, _who in results(html)] == ["the pond"]


@waiting
def test_with_the_listing_unread_nothing_is_said_to_have_no_session_or_to_need_nobody():
    html = view([without("soups-tools")], top=UNREAD)
    assert "the pond: not known" in text(html) and "no session" not in text(html) and "Nobody needs you" not in text(html)
    assert "the listing of live sessions could not be read (claude said no)" in text(html)


@waiting
def test_a_start_whose_session_has_not_come_counts_as_something_under_its_result():
    html = view([unopened("spoons-tools", link=FORM)])
    assert results(html) == [("the stews", "1 needs you", ["spoons-tools"])]
    assert "press send in the app" in text(needs_now(html)) and '<span class="small res">the stews</span>' in needs_now(html)


@waiting
def test_those_the_file_does_not_place_come_last_bernstein_too():
    html = view([alive("lone-tools"), alive("bernstein"), alive("soups-tools"), alive("spoons-tools")])
    assert results(html)[-1] == ("Not placed", "0 need you", ["lone-tools", "bernstein"])          # the file names it above every heading
    assert "Not placed" not in view([alive("soups-tools")])


@waiting
def test_the_foot_says_which_name_is_under_two_headings_and_which_line_is_no_heading():
    html = view([alive("soups-tools"), alive("pies-tools")], "== the pond\nsoups-tools\n== the stews\nsoups-tools\n==\npies-tools\n")
    assert results(html) == [("the pond", "0 need you", ["soups-tools"]), ("Not placed", "0 need you", ["pies-tools"])]
    said = text(html).replace("&quot;", '"')
    assert "Under two headings in the order file, shown under the first: soups-tools (the pond)." in said
    assert 'Not a heading in the order file: "==" (a heading is "== " and the result\'s name). The names under it are not placed.' in said.replace("&#x27;", "'")
    clean = text(view([alive("soups-tools")]))
    assert "Under two headings" not in clean and "Not a heading" not in clean


@waiting
@pytest.mark.parametrize("why", ["no order file is set (NEEDS_ORDER)", "the order file could not be read (Permission denied)"])
def test_with_no_result_to_go_by_one_line_says_why_and_now_s_groups_follow(why):
    from bernstein import nowpage
    rows = [asked("soups-tools", OLD), alive("pies-tools", status="busy"), asked("stews-tools", MID)]
    html = view(rows, found={"results": [], "twice": [], "refused": [], "why": why}, order={"names": None, "why": why})
    assert text(html).count(why) == 1 and f"Not by result: {why}. As on Now:" in text(html) and results(html) == []
    now = nowpage.now_view(rows, NOW, token=TOKEN)
    assert re.findall(r'data-(?:group|project)="([^"]+)"', html) == re.findall(r'data-(?:group|project)="([^"]+)"', now)


@waiting
def test_with_only_a_refused_heading_the_line_and_the_foot_both_say_so():
    said = text(view([alive("soups-tools")], "==\nsoups-tools\n"))
    assert "Not by result: the order file has no line" in said and "Not a heading in the order file" in said and "Idle (1)" in said


@waiting
def test_an_old_picture_and_an_error_are_said_as_on_now():
    import datetime
    old = {"as_of": NOW - datetime.timedelta(minutes=3), "why": "conduct status has not answered yet"}
    html = view([asked("soups-tools", OLD)], old=old)
    assert podium.old_line(old, NOW) in html and f"as of {podium.as_of(old)}" in text(needs_now(html))
    assert view([], error="conduct status failed (exit 4)") == '<div class="now" data-needs="0"><p class="error">conduct status failed (exit 4)</p></div>'


@waiting
def test_what_comes_from_the_file_goes_on_the_page_as_text():
    html = view([asked("soups-tools", OLD), alive("pies-tools")], '== <b>"x"\nsoups-tools\n== <i>y\n==<u>\n== z\nsoups-tools\n')
    assert "<b>" not in html and "<i>y" not in html and "<u>" not in html and "&lt;b&gt;&quot;x&quot;" in html


@waiting
def test_no_session_at_all_is_said_result_by_result():
    html = view([without("soups-tools"), without("spoons-tools")])
    assert re.findall(r'<p class="noresult">([^<]+)</p>', html) == ["the pond: no session", "the stews: no session"]


# --- its address ---

@waiting
@pytest.mark.parametrize("path", ["/results", "/view?page=results"])
def test_the_page_has_an_address_of_its_own_and_is_given_the_results_and_the_order(path):
    rows, seen = [alive("soups-tools"), alive("spoons-tools")], []

    def given(what, name):
        return lambda: seen.append(name) or what
    fetch = Fetch(rows=rows, raw=json.dumps(dict(READ, mailboxes=rows)))
    code, _kind, body = podium.respond("GET", path + ("&" if "?" in path else "?") + "t=k", "k", fetch, NOW,
                                       results=given(plan(), "results"), order=given(order("soups-tools"), "order"))
    assert code == 200 and [name for name, *_rest in results(body)] == ["the pond", "the stews"] and sorted(seen) == ["order", "results"]


@waiting
def test_the_strip_is_not_this_page_s():
    assert podium.respond("GET", "/results?t=k", "k", Fetch(), NOW)[0] == 200
    assert podium.respond("GET", "/results?t=k&strip=1", "k", Fetch(), NOW)[0] == 404
