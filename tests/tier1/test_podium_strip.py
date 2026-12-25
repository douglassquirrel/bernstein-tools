"""podium's strip (Request 97, PLAN.md "`podium`'s Now page as a strip, and who waits for whom in one sentence", step 1): the Now page
as a page for a window about 180 points wide, at `/?strip=1`, and the small link on the full Now page that opens it. Rows are invented."""

import json
import re

import pytest
from test_podium_now import LINK, TOKEN, alive, waits, without
from test_podium_pages import asked
from test_podium_view import NOW

from bernstein import nowpage, podium

WHOLE = "2026-10-18T09:10:00Z"           # 30 minutes before NOW


def strip(rows, **more):
    return nowpage.strip_view(rows, NOW, token=TOKEN, **more)


def text(html):
    return " ".join(re.sub(r"<[^>]*>", " ", html).split())


def entry(html, project):
    """The link of the project's entry, with its words. Beside it are the symbols and their questions (Request 104) and what an action says:
    they are in the entry too, but are not what the entry says of the session."""
    whole = re.search(rf'<li class="sl[^"]*" data-project="{re.escape(project)}">(.*?)</li>', html, re.DOTALL).group(1)
    return re.split(r'<span class="sacts">|<p class="says', whole)[0]


# --- the page ---

def test_the_strip_is_a_whole_page_of_now_with_no_header_navigation_or_refresh_button():
    code, kind, body = asked("/?strip=1")
    assert (code, kind) == (200, "text/html") and body.startswith("<!doctype html>")
    assert 'data-page="now"' in body and 'data-strip="1"' in body and 'class="strip"' in body
    assert "<header" not in body and "<nav" not in body and "Refresh" not in body and 'class="mark"' not in body


def test_the_strip_has_one_small_link_to_the_whole_now_page_carrying_the_token():
    body = asked("/?strip=1")[2]
    assert re.findall(r'<a class="whole" href="([^"]+)">podium</a>', body) == ["/?t=secret"]
    assert 'id="lost"' in body                               # the line that says podium has stopped


def test_the_fragment_the_strip_refreshes_is_the_strip_and_not_the_full_page():
    code, kind, body = asked("/view?page=now&strip=1")
    assert (code, kind) == (200, "text/html") and 'class="strip"' in body and 'class="now"' not in body
    assert "<!doctype" not in body and '<span id="needs" data-needs="2" hidden></span>' in body


def test_the_strip_s_script_asks_for_the_strip_and_the_full_page_s_does_not():
    assert '"&strip=1"' in podium.page("x", current="now", token="s", strip=True)
    assert '<body data-page="now">' in podium.page("x", current="now", token="s")
    assert "document.body.dataset.strip" in podium.page("x", current="now", token="s")


@pytest.mark.parametrize("target", ["/?strip=0", "/?strip=", "/?strip=1&strip=1", "/projects?strip=1", "/fuel?strip=1",
                                    "/activity?strip=1", "/view?page=fuel&strip=1", "/view?page=projects&strip=1", "/view?strip=1"])
def test_strip_is_for_now_alone_and_means_one_and_nothing_else(target):
    assert asked(target)[0] == 404


def test_a_failing_conduct_is_said_in_the_strip_too():
    html = strip([], error="conduct said no")
    assert '<p class="error">conduct said no</p>' in html and 'data-needs="0"' in html


def test_with_no_session_the_strip_says_so_and_nothing_else():
    assert text(strip([without("a")])) == "No session is open."


# --- the entries ---

def test_the_strip_has_the_four_groups_in_their_order_each_with_its_count_and_an_empty_one_left_out():
    rows = [alive("f-idle"), alive("e-busy", status="busy"), alive("a-asked", asked=True), alive("g-idle")]
    html = strip(rows)
    assert re.findall(r'<section class="grp" data-group="(\w+)">', html) == ["needs", "working", "idle"]
    assert re.findall(r"<h2[^>]*>([^<]+)</h2>", html) == ["Needs you (1)", "Working (1)", "Idle (2)"]
    assert 'data-needs="1"' in html


def test_the_whole_entry_is_the_link_to_its_session_and_has_no_separate_open_button():
    html = strip([alive("soups-tools", **waits(["stews-tools"], since=WHOLE, words="waiting for stews-tools: the new spoon"))])
    found = entry(html, "soups-tools")
    assert re.fullmatch(r'<a class="slink" href="[^"]+">.*</a>', found, re.DOTALL)
    assert f'href="{LINK}"' in found and "Open" not in text(html) and 'class="open"' not in html


def test_a_session_waiting_on_a_project_is_one_sentence_with_the_name_the_words_and_how_long():
    html = strip([alive("soups-tools", **waits(["stews-tools"], since=WHOLE, words="waiting for stews-tools: the new spoon"))])
    assert text(entry(html, "soups-tools")) == "soups-tools waiting for stews-tools: the new spoon · 30 min"


def test_a_session_waiting_on_two_projects_names_both_and_with_no_words_says_only_whom():
    html = strip([alive("a", **waits(["x-tools", "y-tools"], since=WHOLE, words=None)),
                  alive("b", **waits(["x-tools"], since=WHOLE, words="waiting for x-tools: a long reason"))])
    assert text(entry(html, "a")) == "a waiting for x-tools, y-tools · 30 min"
    assert text(entry(html, "b")) == "b waiting for x-tools: a long reason · 30 min"


def test_one_that_needs_you_says_what_it_waits_for_and_how_long_and_working_and_idle_say_what_they_are():
    rows = [alive("a", asked=True, last=WHOLE), alive("b", status="busy"), alive("c", last="2026-10-18T09:28:00Z"),
            alive("d", **waits(["user"], since=WHOLE, words="waiting for user: which spoon"))]
    html = strip(rows)
    assert text(entry(html, "a")) == "a its last reply ends in a question · 30 min"
    assert text(entry(html, "b")) == "b working"
    assert text(entry(html, "c")) == "c idle 12 min"
    assert text(entry(html, "d")) == "d which spoon · 30 min · said at 09:10Z"


def test_the_words_are_whole_in_the_markup_with_nothing_cut_and_no_hover_text():
    long = "waiting for " + "z" * 20 + "-tools: " + "w" * 60
    html = strip([alive("a-very-long-project-name-indeed", **waits(["z" * 20 + "-tools"], since=WHOLE, words=long))])
    found = entry(html, "a-very-long-project-name-indeed")
    assert re.search(r'<span class="words">[^<]*w{60}[^<]*</span>', found) and "title=" not in found


def test_a_session_with_no_known_link_is_plain_text_that_says_so_on_hover():
    plain = dict(alive("a"), session=None)
    found = entry(strip([plain]), "a")
    assert "<a " not in found and 'class="slink"' in found and "link not known" in found


def test_a_link_that_is_not_the_apps_own_kind_is_never_put_on_the_strip():
    bad = dict(alive("a"), session={"link": "javascript:alert(1)", "last_activity": None})
    html = strip([bad])
    assert "javascript" not in html and "<a " not in html


def test_a_background_session_s_kept_link_is_the_link_of_its_entry():
    kept = "https://claude.ai/code/session_01ABCDEFGHJKMNPQRSTUVWXYZ0"
    row = dict(alive("a"), session=None)
    row["live"] = dict(row["live"], kind="background", link=kept)
    assert f'href="{kept}"' in entry(strip([row]), "a")


def test_what_a_session_says_is_never_markup_in_the_strip():
    html = strip([alive("<b>x</b>", **waits(["<i>y</i>"], since=WHOLE, words="waiting for <i>y</i>: <script>alert(1)</script>"))])
    assert "<script>" not in html and "<i>" not in html and "&lt;script&gt;" in html


def test_the_strip_has_no_foot_saying_how_many_projects_have_no_session():
    said = text(strip([alive("a"), without("b")]))
    assert "no session open" not in said and "have no session" not in said


def test_how_long_is_its_own_span_that_the_style_never_cuts_so_a_long_status_cannot_hide_it():
    long = "waiting for z-tools: " + "w" * 60
    found = entry(strip([alive("a", **waits(["z-tools"], since=WHOLE, words=long))]), "a")
    assert re.search(r'<span class="words">waiting for z-tools: w{60}</span><span class="when"> · 30 min</span>', found)
    idle = entry(strip([alive("b", last="2026-10-18T09:28:00Z")]), "b")
    assert '<span class="words">idle</span><span class="when"> 12 min</span>' in idle
    assert '<span class="when">' not in entry(strip([alive("c", status="busy")]), "c")


# --- the style ---

def rules():
    css = podium.page("x", current="now", token="s", strip=True)
    return [line for line in css.splitlines() if line.startswith('body[data-strip="1"]')]


def test_the_strip_s_style_forces_no_width_cuts_nothing_and_scrolls_nowhere():
    found = "\n".join(line for line in rules() if ".words.doing" not in line)        # Request 111: what a session at work is at is one line, cut, with the rest on the hover
    assert found and "text-overflow" not in found and "overflow-x: hidden" in podium.page("x")
    assert "min-width" not in found and not re.search(r"(?<!max-)(?<!-)width:\s*\d", found)



# --- the Strip link on the full Now page ---

def test_the_full_now_page_has_a_strip_link_with_the_token_that_opens_its_own_window():
    html = nowpage.now_view([alive("a")], NOW, token=TOKEN)
    assert re.findall(r'<a class="stripopen" href="([^"]+)" target="podium-strip">Strip</a>', html) == ["/?t=tok-123&amp;strip=1"]
    assert "Strip" not in strip([alive("a")])


def test_the_strip_link_quotes_the_token_and_is_left_out_when_there_is_none():
    assert 'href="/?t=a%20b%26c%2Fd&amp;strip=1"' in nowpage.now_view([alive("a")], NOW, token="a b&c/d")
    assert "stripopen" not in nowpage.now_view([alive("a")], NOW, token="")
    assert "stripopen" not in nowpage.now_view([], NOW, token=TOKEN, error="x")


def test_the_script_opens_the_strip_in_a_window_of_its_own_about_184_wide_at_the_left_edge_and_the_same_one_twice():
    html = podium.page("x", current="now", token="s")
    call = html[html.index('window.open(link.href, "podium-strip"'):].split(");")[0]
    assert "popup=yes" in call and "width=184" in call and 'height=" + screen.availHeight + ",left=" + (screen.availLeft || 0) + ",top=0"' in call
    assert "availWidth" not in html and "right edge" not in html and html.count('"podium-strip"') == 1


def test_the_navigation_has_its_five_links_with_the_strip_link_beside_them():
    body = asked("/")[2]
    assert len(re.findall(r"<a ", re.search(r"<nav[^>]*>(.*?)</nav>", body, re.DOTALL).group(1))) == 5
    assert "Strip</a>" in body


def test_what_the_strip_styles_is_only_what_the_strip_has():
    css = podium.page("x", current="now", token="s", strip=True)
    lines = [line for line in css.splitlines() if re.match(r"\s*(\.slink|\.words|\.strip|\.whole)\b", line)]
    assert lines == []                                           # each of them begins with the body's attribute
    assert any(".slink" in r and ".words" not in r for r in rules()) and any(".words" in r for r in rules())


# --- found by breaking the code on purpose (kept-scripts/2026-12-19-break-97-on-purpose.py) ---

@pytest.mark.parametrize("link", [LINK + '"onmouseover="x', LINK + "/more", LINK[:-1]])
def test_a_link_that_only_begins_like_the_apps_own_is_never_put_on_the_strip(link):
    row = dict(alive("a"), session={"link": link, "last_activity": None})
    html = strip([row])
    assert "<a " not in html and "link not known" in html


@pytest.mark.parametrize("kept", ['https://claude.ai/code/session_01ABC"onmouseover="x', "https://claude.ai/code/session_01ABC/x",
                                  "https://claude.ai/code/session_"])
def test_a_kept_link_that_only_begins_like_a_background_one_is_never_put_on_the_strip(kept):
    row = dict(alive("a"), session=None)
    row["live"] = dict(row["live"], kind="background", link=kept)
    assert "<a " not in strip([row])


def test_the_kept_link_of_a_session_that_is_not_a_background_one_is_never_used():
    row = dict(alive("a"), session=None)
    row["live"] = dict(row["live"], kind="interactive", link="https://claude.ai/code/session_01ABCDEFGHJKMNPQRSTUVWXYZ0")
    assert "<a " not in strip([row])


def test_those_that_need_you_are_on_the_strip_in_the_order_of_the_longest_wait_first():
    rows = [alive("b-late", asked=True, last="2026-10-18T09:30:00Z"), alive("a-early", asked=True, last="2026-10-18T08:00:00Z"),
            alive("c-status", **waits(["user"], since="2026-10-18T08:30:00Z"))]
    assert re.findall(r'<li class="sl[^"]*" data-project="([^"]+)"', strip(rows)) == ["a-early", "c-status", "b-late"]


def test_the_page_made_for_the_strip_says_so_in_the_tag_of_its_body_and_the_full_page_does_not():
    assert '<body data-page="now" data-strip="1">' in podium.page("x", current="now", token="s", strip=True)
    assert '<body data-page="now">' in podium.page("x", current="now", token="s")


def test_the_script_does_not_stop_on_a_page_with_no_refresh_button():
    assert 'if (again) { again.addEventListener("click", refresh); }' in podium.page("x", current="now", token="s", strip=True)


# --- the listing of live sessions could not be read: nothing is said to be so that nobody saw (gardener's Request 61, G; p3) ---

UNREAD = {"live_listing": {"read": False, "why": "claude <gave> no answer in 5 seconds"}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_the_listing_unread_the_strip_says_that_it_is_not_known_and_why_and_never_that_none_is_open():
    html = strip([without("soups")], top=UNREAD)
    assert "No session is open" not in html
    assert text(html) == ("Which sessions are open is not known: the listing of live sessions could not be read "
                          "(claude &lt;gave&gt; no answer in 5 seconds).")
    assert '<p class="error">' in html
    assert text(strip([without("soups")], top={"live_listing": {"read": True, "why": None}})) == "No session is open."


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_nor_is_the_session_of_an_action_said_to_have_gone():
    said = {"soups": {"text": "stopping", "failed": False, "at": NOW}, "stews": {"text": "not shut down", "failed": True, "at": NOW}}
    words = text(strip([], says=said, top=UNREAD))
    assert "has gone" not in words
    assert "soups: stopping. Whether its session is open is not known." in words
    assert "stews: not shut down. Whether its session is open is not known: the whole output is in Activity." in words
    assert "soups: stopping. Its session has gone." in text(strip([], says=said))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_strip_s_page_is_told_that_the_listing_was_unread():
    raw = json.dumps({"root": "/m", "mailboxes": [], "skipped": [], **UNREAD})
    code, _kind, body = podium.respond("GET", f"/?t={TOKEN}&strip=1", TOKEN, lambda: ([], raw, None), NOW)
    assert code == 200 and "Which sessions are open is not known" in body and "No session is open" not in body
    assert '<span id="needs" data-needs="0" hidden></span>' in body            # so no count in the title
