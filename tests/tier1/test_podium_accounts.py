"""podium and a project on a further Claude account (Request 155, piece 3): the account is beside the name, its session opens at claude.ai only for one who
is signed in to that account there, and what could not be read of one account is said of its own projects alone. Rows are invented."""

import re

import pytest
from test_podium_background_link import WEB, bg
from test_podium_now import alive, one, text, view
from test_podium_strip import strip
from test_podium_view import NOW, row

from bernstein import podium

WHY = "/h/.claude-second is not the folder of an account that was ever signed in to (it has no .claude.json)"
READ = {"live_listing": {"read": True, "why": None}, "accounts": [{"account": "second", "read": True, "why": None}]}
UNREAD = {"live_listing": {"read": True, "why": None}, "accounts": [{"account": "second", "read": False, "why": WHY}]}
SAID = f"the listing of live sessions on the Claude account second could not be read ({WHY})"


def second(made, **more):
    """The row of a project on the account second, its session, if it has one, alive there."""
    live = made.get("live")
    return dict(made, account="second", live=live and dict(live, account="second"), **more)


def gone(name="a", **more):
    return dict(row(name, "stale", duty="mac"), runs_in="code", live=None, live_note=None, session=None, **more)


def projects(rows, top=READ):
    return podium.view(rows, NOW, top=top)


def test_the_account_is_beside_the_name_on_now_and_on_projects():
    rows = [second(alive("a")), alive("b")]
    for html in (view(rows, READ), projects(rows)):
        assert html.count('<span class="kind">account second</span>') == 1
        assert '<span class="name">a</span> <span class="kind">account second</span>' in html or (
            '<span class="name">a</span> <span class="kind">code</span> <span class="kind">account second</span>' in html)


def test_open_on_claude_ai_says_which_account_must_be_signed_in_there():
    made = second(bg())
    for html in (one(view([made], READ), "a"), strip([made]), projects([made])):
        assert f'href="{WEB}"' in html and "opens it on claude.ai/code, where you must be signed in to the Claude account second" in html
    for html in (one(view([bg()]), "a"), strip([bg()]), projects([bg()], None)):
        assert "signed in" not in html


def test_open_in_the_app_says_so_too():
    made = second(alive("a"))
    for html in (one(view([made], READ), "a"), projects([made])):
        assert "Open its newest session in the Claude app, signed in to the Claude account second" in html


def test_what_cannot_be_read_of_the_second_account_is_said_once_and_blinds_its_own_projects_alone():
    rows = [second(gone("a"), live_unread=WHY), gone("b"), alive("c")]
    html = projects(rows, UNREAD)
    assert html.count("live state not known") == 1
    now = text(view(rows, UNREAD))
    assert now.count(SAID) == 1 and "1 project has no session open" in now
    assert text(strip(rows, top=UNREAD)).count(SAID) == 1


def test_with_no_session_seen_and_an_account_not_read_nothing_says_that_none_is_open():
    rows = [second(gone("a"), live_unread=WHY)]
    assert "No session is open" not in view(rows, UNREAD) and "No session is open" not in strip(rows, top=UNREAD)


def test_an_account_that_is_signed_out_is_said_though_its_listing_was_read():
    top = {"live_listing": {"read": True, "why": None}, "accounts": [{"account": "second", "read": True, "why": "no session is listed there, and x"}]}
    assert "on the Claude account second could not be read (no session is listed there, and x)" in text(view([alive("c")], top))


def test_an_account_not_read_does_not_make_the_whole_answer_a_bad_one():
    """An answer that is not good is not shown for OLD_MINUTES (Panel.shown): an account may be signed out for days."""
    assert podium.unread_said(UNREAD) is None


def test_a_project_on_the_second_account_whose_session_is_seen_is_known_though_the_first_was_not_read():
    top = dict(READ, live_listing={"read": False, "why": "x"})
    assert projects([second(alive("a")), second(gone("b")), dict(gone("c"), live_unread="x")], top).count("live state not known") == 1


def verbs(html):
    return sorted(set(re.findall(r'data-verb="([a-z-]+)" data-project="a"', html)))


def test_the_verbs_that_conduct_carries_out_there_are_offered_and_a_start_in_the_app_is_not():
    assert verbs(projects([second(alive("a"))])) == ["dormant", "dream", "stop"]
    assert verbs(projects([second(dict(alive("a"), state="dormant"))])) == ["wake"]
    assert verbs(projects([second(dict(row("a"), runs_in="code", live=None, live_note=None, session=None))])) == []
    assert 'data-verb="stop" data-all="1"' in projects([second(alive("a"))]) and 'data-all="1"' not in projects([astray(alive("a"))])


def test_no_start_is_offered_there_beside_the_name_of_one_waited_for():
    html = view([alive("b", waiting_for=["a"], waiting_since="2026-10-18T09:00:00Z", reported={"status": "waiting for a: x"}), second(gone("a"))], READ)
    assert 'data-verb="start"' not in one(html, "b")


def test_a_session_on_the_wrong_account_is_said_on_both_pages():
    note = "its session is on the Claude account second, and the project is on the first Claude account"
    made = dict(second(alive("a")), live_note=note)
    del made["account"]
    assert note in text(projects([made])) and note in text(view([made], READ))


@pytest.mark.parametrize("accounts", [None, 7, "x", [], [7], [{}], [{"account": 7, "read": False}]])
def test_accounts_of_another_shape_are_passed_over(accounts):
    assert "could not be read" not in view([alive("a")], dict(READ, accounts=accounts))


def test_a_name_and_a_reason_are_text_never_markup():
    made = dict(second(alive("a")), account='<b>"')
    top = dict(READ, accounts=[{"account": "<i>", "read": False, "why": "<u>"}])
    html = view([made], top) + projects([made], top) + strip([made], top=top)
    assert "<b>" not in html and "<i>" not in html.replace('<i class="to">', "") and "<u>" not in html and "&lt;u&gt;" in html


# --- the mends of a fresh reader's review ---



def astray(made):
    """The row of a project on the first account whose session is alive on the second."""
    made = second(made)
    del made["account"]
    return made


def test_no_verb_is_offered_where_the_session_is_on_another_account_than_its_project():
    for state in ("running", "off"):
        html = projects([astray(dict(alive("a"), state=state))])
        assert "data-verb=" not in html and "a Start is refused" not in html


def test_a_session_of_the_second_account_is_not_taken_for_a_start_that_went_wrong():
    start = {"a": {"at": NOW, "entry": 0, "right": None}}
    away = {"folder": "/h/elsewhere", "name": "x", "status": "idle", "kind": "interactive", "started": "2026-10-18T09:40:30Z", "pid": 1}
    none = dict(gone("a"), state="off", duty=None)
    (check,) = podium.start_checks(dict(start), [none], dict(READ, live_elsewhere=[dict(away, account="second")]), NOW)
    assert check["state"] == "waiting"
    (check,) = podium.start_checks(dict(start), [none], dict(READ, live_elsewhere=[away]), NOW)
    assert check["state"] == "wrong"
    here = astray(alive("a"))
    here["live"]["started"] = "2026-10-18T09:41:00Z"
    (check,) = podium.start_checks({"a": {"at": NOW, "entry": 0, "right": None}}, [here], READ, NOW)
    assert check["state"] == "waiting"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_badge_of_a_project_on_the_second_account_advises_what_works_there():
    made = second(gone("a"), live_note="no session alive: it ended without a handover")
    html = projects([made])
    assert "ended without a handover" in html
    assert "No session is alive in its folder: conduct reset a clears its duty, and conduct start a --background then starts it afresh." in html
    made = second(alive("a"), live_note="alive, not watching mail")
    html = projects([dict(made, state="stale")])
    assert "it reads mail only at its next turn, so speak to it where it was opened." in html and ">Open</a>" not in html
    made = second(bg(), live_note="alive, not watching mail")
    assert "so speak to it by its link." in projects([dict(made, state="stale")])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_app_s_own_link_is_given_there_only_for_the_very_session_that_is_alive():
    made = second(alive("a"))
    assert ">Open</a>" in projects([dict(made, session=dict(made["session"], transcript="t-1"), live=dict(made["live"], id="t-1"))])
    assert ">Open</a>" not in projects([dict(made, session=dict(made["session"], transcript="t-1"), live=dict(made["live"], id="t-2"))])
    assert ">Open</a>" in projects([alive("a")])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("more", [{"astray": True}, {"account_unusable": "ACCOUNTS names no account second"}])
def test_no_verb_is_offered_where_conduct_says_that_none_works(more):
    html = projects([dict(second(alive("a")), **more)])
    assert "data-verb=" not in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_badge_of_a_session_on_another_account_than_its_project_advises_no_verb():
    made = astray(dict(alive("a"), state="stale", live_note="alive, not watching mail"))
    assert "Its session is on another Claude account than the project, where podium offers no verb: conduct stop a --dry-run, in Terminal, says how to go on." in (
        projects([made]))
