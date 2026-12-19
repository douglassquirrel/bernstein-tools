"""podium's Now page (Request 94, PLAN.md "`podium` in four linked pages"): the sessions alive on the Mac in four groups, from
what conduct status --json says. Rows and sessions are invented; the words of a session's status are never trusted as markup."""

import re

import pytest
from test_podium_view import NOW, row

from bernstein import nowpage

TOKEN = "tok-123"
LINK = "claude://claude.ai/epitaxy/local_11111111-1111-4111-8111-111111111111"


def alive(name, status="idle", last="2026-10-18T09:28:00Z", asked=False, tool=None, jobs=None, count=1, **more):
    """A row with a live session in it. last is its last real reply; jobs is own_jobs."""
    live = {"name": name + " · 18 October", "status": status, "kind": "interactive", "started": "2026-10-18T07:36:00Z",
            "pid": 4242, "count": count, "id": "00000000-0000-4000-8000-000000000000", "model": None, "effort": None,
            "last_reply": last, "asked": asked, "tool": tool, "own_jobs": jobs}
    base = dict(row(name, "running", duty="mac"), runs_in="code", live=live, live_note=None, waiting_for=[],
                waiting_since=None, session={"link": LINK, "last_activity": "2026-10-18T09:28:00Z"})
    return dict(base, **more)


def without(name, state="off"):
    return dict(row(name, state), runs_in="code", live=None, live_note=None, waiting_for=[], waiting_since=None,
                session=None)


def waits(names, since="2026-10-18T09:10:00Z", words="waiting for user: which spoon"):
    return {"waiting_for": names, "waiting_since": since,
            "reported": {"status": words, "set": since, "until": None}}


def view(rows, top=None, **more):
    return nowpage.now_view(rows, NOW, top=top, token=TOKEN, **more)


def text(html):
    return " ".join(re.sub(r"<[^>]*>", " ", html).split())


def groups(html):
    """{group: [project, ...]} in the order the page has them, and the order of the groups."""
    found = {}
    for g in re.finditer(r'<section class="grp" data-group="(\w+)">(.*?)</section>', html, re.DOTALL):
        found[g.group(1)] = re.findall(r'<li class="sess" data-project="([^"]+)"', g.group(2))
    return found


def one(html, project):
    return re.search(rf'<li class="sess" data-project="{re.escape(project)}".*?</li>', html, re.DOTALL).group(0)


# --- the four groups ---

def test_each_session_is_in_the_group_its_state_puts_it_in():
    rows = [alive("a-waiting", status="waiting", tool="AskUserQuestion"), alive("b-asked", asked=True),
            alive("c-status", **waits(["user"])), alive("d-project", **waits(["stews-tools"], words="waiting for stews-tools: a tool")),
            alive("e-busy", status="busy"), alive("f-idle")]
    found = groups(view(rows))
    assert list(found) == ["needs", "project", "working", "idle"]
    assert sorted(found["needs"]) == ["a-waiting", "b-asked", "c-status"]
    assert (found["project"], found["working"], found["idle"]) == (["d-project"], ["e-busy"], ["f-idle"])


def test_the_groups_come_in_this_order_each_with_its_count_and_an_empty_one_is_left_out():
    rows = [alive("f-idle"), alive("e-busy", status="busy"), alive("a-asked", asked=True), alive("g-idle")]
    html = view(rows)
    assert list(groups(html)) == ["needs", "working", "idle"]
    assert "Needs you (1)" in text(html) and "Working (1)" in text(html) and "Idle (2)" in text(html)
    assert "Waiting on a project" not in text(html)


def test_those_that_need_you_are_in_the_order_of_the_longest_wait_first():
    rows = [alive("b-late", asked=True, last="2026-10-18T09:30:00Z"), alive("a-early", asked=True, last="2026-10-18T08:00:00Z"),
            alive("c-status", **waits(["user"], since="2026-10-18T08:30:00Z")),
            alive("d-listing", status="waiting", last="2026-10-18T09:35:00Z")]
    assert groups(view(rows))["needs"] == ["a-early", "c-status", "b-late", "d-listing"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_need_says_what_the_session_is_waiting_at_or_the_words_of_its_status_and_for_how_long():
    html = view([alive("a", status="waiting", tool="AskUserQuestion", last="2026-10-18T09:28:05Z"),
                 alive("b", status="waiting", tool="ExitPlanMode", last="2026-10-18T09:28:05Z"),
                 alive("c", status="waiting", tool="Bash", last="2026-10-18T09:28:05Z"),
                 alive("d", asked=True, last="2026-10-18T09:28:05Z"),
                 alive("e", **waits(["user"], since="2026-10-18T06:34:05Z"))])
    assert "at a question" in text(one(html, "a")) and "12 min" in text(one(html, "a"))
    assert "to accept a plan" in text(one(html, "b"))
    assert "to approve a call of Bash" in text(one(html, "c"))
    assert "ends in a question" in text(one(html, "d"))
    assert "which spoon" in text(one(html, "e")) and "waiting for user" not in text(one(html, "e")) and "3 h 6 min" in text(one(html, "e"))


def test_a_session_waiting_on_you_and_on_projects_is_shown_once_under_needs_you_with_each_project_named():
    rows = [alive("a-both", **waits(["user", "stews-tools", "pies-tools"], words="waiting for user and others: x")),
            alive("stews-tools"), without("pies-tools")]
    html = view(rows)
    assert groups(html)["needs"] == ["a-both"] and [p for g in groups(html).values() for p in g].count("a-both") == 1
    line = one(html, "a-both")
    assert "stews-tools" in text(line) and "pies-tools" in text(line)
    assert 'data-verb="start" data-project="pies-tools"' in line          # no session alive: Start
    assert f'href="{LINK}"' in line                                        # the session itself and stews-tools: Open


def test_a_session_waiting_only_on_projects_says_what_for_how_long_and_names_each():
    html = view([alive("a", **waits(["stews-tools", "pies-tools"], since="2026-10-18T09:00:05Z",
                                    words="waiting for stews-tools and pies-tools: a spoon"))])
    assert groups(html) == {"project": ["a"]}
    said = text(one(html, "a"))
    assert "a spoon" in said and "40 min" in said and "stews-tools" in said and "pies-tools" in said


def test_a_busy_session_that_also_reports_a_wait_is_working_and_says_so_small_on_its_line():
    html = view([alive("a", status="busy", **waits(["user"]))])
    assert groups(html) == {"working": ["a"]}
    assert 'class="small"' in one(html, "a") and "waiting for user: which spoon" in text(one(html, "a"))


def test_an_idle_session_says_how_long_it_has_been_idle_and_a_job_of_its_own_with_how_long():
    html = view([alive("a", last="2026-10-18T06:40:05Z", jobs={"count": 1, "seconds": 3 * 3600 + 6 * 60}),
                 alive("b", last="2026-10-18T09:20:05Z", jobs={"count": 0, "seconds": None}),
                 alive("c", last="2026-10-18T09:20:05Z", jobs=None),
                 alive("d", last="2026-10-18T09:20:05Z", jobs={"count": 3, "seconds": 600})])
    assert "idle 3 h" in text(one(html, "a")) and "a job of its own for 3 h 6 min" in text(one(html, "a"))
    assert "idle 20 min" in text(one(html, "b")) and "job" not in text(one(html, "b"))
    assert "job" not in text(one(html, "c"))
    assert "3 jobs of its own, the oldest for 10 min" in text(one(html, "d"))


def test_a_session_whose_last_reply_is_not_known_is_idle_with_no_time():
    html = view([alive("a", last=None)])
    assert groups(html) == {"idle": ["a"]} and "idle" in text(one(html, "a")) and " min" not in text(one(html, "a"))


# --- who is shown ---

def test_only_sessions_alive_on_the_mac_are_shown_and_a_cowork_project_or_one_with_none_is_not():
    rows = [alive("a"), without("b-none"), dict(alive("c-cowork"), runs_in="cowork", live=None)]
    assert groups(view(rows)) == {"idle": ["a"]}


def test_two_sessions_in_one_folder_are_one_line_saying_so():
    html = view([alive("a", count=2, live_names=None)])
    assert groups(html) == {"idle": ["a"]} and "2 sessions in this folder" in text(one(html, "a"))


def test_nobody_alive_is_said_and_an_unreadable_listing_is_never_shown_as_nobody():
    rows = [without("a"), without("b")]
    assert "No session is open" in text(view(rows, top={"live_listing": {"read": True, "why": None}}))
    said = text(view(rows, top={"live_listing": {"read": False, "why": "claude agents --json failed (exit 1)"}}))
    assert "could not be read" in said and "No session is open" not in said


# --- one click ---

def test_each_session_has_an_open_button_that_is_the_apps_own_link_and_nothing_else_is_linked_out():
    html = view([alive("a"), alive("b", session={"link": "https://evil.example/x", "last_activity": None})])
    assert f'href="{LINK}"' in one(html, "a")
    assert "evil.example" not in html and "<a " not in one(html, "b").replace('class="open"', "")


def test_a_project_waited_for_with_no_mailbox_is_named_without_a_button():
    html = view([alive("a", **waits(["ghost-tools"], words="waiting for ghost-tools: x"))])
    line = one(html, "a")
    assert "ghost-tools" in text(line) and 'data-project="ghost-tools"' not in line


# --- the foot, the other pages and the title ---

def test_the_foot_says_how_many_projects_have_no_session_whether_the_server_is_up_and_the_weeks_allowance():
    top = {"live_listing": {"read": True, "why": None}, "server": {"set_up": True, "up": {"state": "up", "server": "s"}}}
    usage = {"newest": {"weekly": 41, "resets_in_hours": 50.0, "age_hours": 1.0, "stale": False}}
    said = text(view([alive("a"), without("b"), without("c")], top=top, usage=usage))
    assert "2 projects have no session open" in said and "server up" in said and "41% of the week" in said


def test_the_foot_leaves_out_what_is_not_known_the_server_and_the_allowance():
    said = text(view([alive("a"), without("b")]))
    assert "1 project has no session open" in said and "server" not in said and "week" not in said


def test_something_wrong_elsewhere_is_one_short_line_that_links_to_the_page_where_it_is():
    gone = dict(without("b"), live_note="no session alive: it ended without a handover")
    html = view([alive("a"), gone])
    assert f'href="/projects?t={TOKEN}"' in html and "ended without a handover" in text(html)


def test_the_view_carries_how_many_need_you_for_the_tab_title():
    assert 'data-needs="2"' in view([alive("a", asked=True), alive("b", asked=True), alive("c")])
    assert 'data-needs="0"' in view([alive("c")])


def test_a_status_with_markup_in_it_is_shown_as_text():
    html = view([alive("a", **waits(["user"], words="<img src=x onerror=alert(1)>&amp;"))])
    assert "<img" not in html and "&lt;img src=x onerror=alert(1)&gt;" in html


def test_there_is_no_button_other_than_open_and_start_and_no_figure_beyond_the_foot():
    html = view([alive("a", asked=True, jobs={"count": 1, "seconds": 60}), alive("b")])
    assert 'data-verb="stop"' not in html and 'data-verb="dormant"' not in html and "context" not in text(html).lower()


@pytest.mark.parametrize("bad", [None, "x", 7, []])
def test_rows_not_the_shape_expected_do_not_break_the_page(bad):
    assert groups(view([alive("a"), dict(alive("b"), live=bad)])) == {"idle": ["a"]}


def test_a_project_waited_for_that_cannot_be_started_has_no_start_button():
    refused = dict(without("stews-tools"), refused="no lobster.conf")
    line = one(view([alive("a", **waits(["stews-tools"], words="waiting for stews-tools: x")), refused]), "a")
    assert "stews-tools" in text(line) and 'data-verb="start"' not in line


# --- Request 96: Open for a background session, the week's allowance, the words under a group, Open beside the name ---

CODE_LINK = "https://claude.ai/code/session_01Invented-Name_9"


def background(name, link, **more):
    base = alive(name, **more)
    return dict(base, session=None, live=dict(base["live"], kind="background", link=link))


def head_of(line):
    return re.search(r'<div class="head">(.*?)</div>', line, re.DOTALL).group(1)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_background_session_with_its_link_known_has_open_going_to_it():
    html = view([background("a", CODE_LINK, status="waiting", tool="AskUserQuestion")])
    assert f'<a class="open" href="{CODE_LINK}"' in one(html, "a")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_background_session_with_no_link_known_says_so_in_place_of_the_button():
    html = view([background("a", None, asked=True)])
    assert "link not known" in text(one(html, "a")) and "<a " not in one(html, "a")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("link", ["https://evil.example/code/session_1", 'https://claude.ai/code/session_1"onmouseover="x',
                                  "javascript:alert(1)", 7])
def test_a_link_that_is_not_the_apps_own_is_never_put_on_the_page(link):
    html = view([background("a", link)])
    assert "link not known" in text(one(html, "a")) and "evil.example" not in html and "onmouseover" not in html
    assert "javascript:" not in html


def test_an_ordinary_session_beside_a_background_one_keeps_its_open_and_says_nothing_of_a_link():
    html = view([background("a", None), alive("b")])
    assert f'href="{LINK}"' in one(html, "b") and "link not known" not in text(one(html, "b"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_open_is_on_the_line_of_the_session_s_name_and_the_projects_waited_for_are_not():
    html = view([alive("a", **waits(["user", "pies-tools"], words="waiting for user and pies-tools: x")), without("pies-tools")])
    line = one(html, "a")
    assert f'href="{LINK}"' in head_of(line) and head_of(line).index('class="name"') < head_of(line).index("Open")
    assert 'data-verb="start"' not in head_of(line) and 'data-verb="start"' in line


@pytest.mark.parametrize("words, shown", [
    pytest.param("waiting for user: which spoon", "which spoon", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")),
    pytest.param("Waiting for user: which spoon", "which spoon", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")),
    pytest.param("waiting for user and stews-tools: which spoon", "which spoon", marks=pytest.mark.xfail(strict=True, reason="waiting for the code")),
    ("waiting for user", "waiting for user"),
    ("which spoon?", "which spoon?"),
])
def test_under_needs_you_the_words_leave_out_what_the_group_says(words, shown):
    html = view([alive("a", **waits(["user"], words=words))])
    said = text(head_of(one(html, "a")) + one(html, "a").split('<div class="head">', 1)[1])
    assert shown in said
    if words != shown:
        assert "waiting for user" not in said.lower()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_under_waiting_on_a_project_the_words_leave_out_who_the_group_names():
    html = view([alive("a", **waits(["stews-tools"], words="waiting for stews-tools: a tool"))])
    assert "a tool" in text(one(html, "a")) and "waiting for stews-tools:" not in text(one(html, "a"))


def test_a_working_session_keeps_the_whole_of_the_wait_it_reports():
    html = view([alive("a", status="busy", **waits(["user"], words="waiting for user: which spoon"))])
    assert "waiting for user: which spoon" in text(one(html, "a"))


@pytest.mark.parametrize("hours, said", [
    (50.0, True), (0.01, True), pytest.param(0, False, marks=pytest.mark.xfail(strict=True, reason="waiting for the code")), pytest.param(-3.5, False, marks=pytest.mark.xfail(strict=True, reason="waiting for the code"))])
def test_the_foot_says_nothing_of_the_allowance_once_the_readings_week_has_ended(hours, said):
    usage = {"newest": {"weekly": 100, "resets_in_hours": hours, "age_hours": 1.0, "stale": False}}
    assert ("100% of the week used" in text(view([alive("a")], usage=usage))) is said
