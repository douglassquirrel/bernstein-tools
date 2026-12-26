"""conduct ring: after bernstein has sent a message, ring every session alive that has something from bernstein waiting
unread, busy or idle, at any pace, but never one at a question or a Cowork one (PLAN.md, "`conduct ring` and `notice
--ring`", Settled 195). The claude here is the stand-in of the doorbell's tests; every name and folder is invented."""

import json
import os

import pytest
from conftest import write_tree
from test_conduct_live import NAME, listed
from test_conduct_live_verbs import claws
from test_conduct_ring import one_shot
from test_conduct_status import entry
from test_conduct_waiting import lists
from test_notice import waits_unread
from test_session_setting import ganglion

from bernstein import bell, conduct

NOTICE = [{"id": "m1", "from": "bernstein", "date": "2026-10-18T09:30:00Z", "subject": "Notice: on battery"}]
LINE = f"with this line: {bell.LINE}"


def soups(world, status="idle", pace="normal", duty="fresh", sessions=1, waiting=NOTICE):
    """soups-tools and stews-tools, lone claws; soups-tools on duty with this many sessions alive, and this waiting."""
    folder, stews = claws(world, soups=duty, pace=pace)
    world.live([listed(folder, name=NAME if n == 0 else f"second {n}", status=status) for n in range(sessions)])
    lists(world, "new", "soups-tools", waiting)
    return folder, stews


def ran(world, first):
    return [c for c in world.calls() if c["prog"] == "claude" and c["args"][:1] == [first]]


def sends(world):
    return [c for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "send"]


@pytest.mark.parametrize("status, pace, heard", [("idle", "relaxed", "was delivered"), ("idle", "normal", "was delivered"),
                                                 ("busy", "normal", "is queued behind its turn"),
                                                 ("busy", "relaxed", "is queued behind its turn")])
def test_a_session_busy_or_idle_at_any_pace_with_mail_from_bernstein_waiting_is_rung_once(world, status, pace, heard):
    soups(world, status, pace)
    code, out, err = world.conduct("ring", "soups-tools")
    assert (code, err) == (0, "")
    assert out == f'Rang soups-tools\'s session ("{NAME}", {status}): the line {heard}.\n'
    (ring,) = ran(world, "-p")
    (data,) = [line for line in ring["stdin"].splitlines() if line.startswith("{")]
    assert json.loads(data) == {"to": NAME, "message": bell.LINE}
    assert sends(world) == []


@pytest.mark.parametrize("waiting", [[], [dict(NOTICE[0], **{"from": "stews-tools"})]])
def test_nothing_from_bernstein_waiting_unread_is_passed_over(world, waiting):
    soups(world, waiting=waiting)
    lists(world, "open", "soups-tools", NOTICE)                   # claimed: it has been read
    assert world.conduct("ring", "soups-tools") == (
        0, "Passed over: soups-tools: nothing from bernstein waits unread for it.\n", "")
    assert ran(world, "-p") == []


def test_no_session_and_several_are_passed_over_and_named(world):
    soups(world, sessions=0)
    assert world.conduct("ring", "soups-tools")[1] == (
        "Passed over: soups-tools: no session is alive in its folder: the mail waits for its next session.\n")
    soups(world, sessions=2)
    assert world.conduct("ring", "soups-tools")[1] == (
        f'Passed over: soups-tools: 2 sessions are alive in its folder ("{NAME}", idle; "second 1", idle): which to '
        "ring is not clear.\n")
    assert ran(world, "-p") == []


def test_a_session_at_a_question_or_an_approval_is_rung_and_its_line_waits_for_the_answer(world):   # Settled 196
    soups(world, status="waiting")
    assert world.conduct("ring", "soups-tools") == (
        0, f'Rang soups-tools\'s session ("{NAME}", waiting): the line waits until its question is answered.\n', "")
    assert len(ran(world, "-p")) == 1


def test_a_cowork_project_and_bernsteins_own_mailbox_are_never_rung(world):
    ganglion(world)
    world.listing([entry("recipes", "fresh"), entry("bernstein", "fresh")])
    lists(world, "new", "recipes", NOTICE)
    code, out, err = world.conduct("ring", "recipes", "bernstein")
    assert (code, err) == (0, "")
    assert out == ("Passed over: recipes: it runs as a Claude Cowork session, which cannot be rung.\n"
                   "Passed over: bernstein: bernstein's own mailbox is never rung.\n")
    assert ran(world, "-p") == []


def test_all_rings_every_project_and_says_why_of_each_other(world):
    soups(world)
    world.listing([entry("soups-tools", "fresh"), entry("stews-tools"), entry("bernstein", "fresh")])
    code, out, err = world.conduct("ring", "--all")
    assert (code, err) == (0, "")
    assert out == (f'Rang soups-tools\'s session ("{NAME}", idle): the line was delivered.\n'
                   "Passed over: stews-tools: nothing from bernstein waits unread for it.\n")
    assert len(ran(world, "-p")) == 1


def test_the_dry_run_says_whom_it_would_ring_and_runs_no_one_shot(world):
    soups(world, status="busy")
    code, out, err = world.conduct("ring", "--dry-run", "soups-tools", "stews-tools")
    assert (code, err) == (0, "")
    assert out == (f'Would ring soups-tools\'s session ("{NAME}", busy) {LINE}\n'
                   "Passed over: stews-tools: nothing from bernstein waits unread for it.\n"
                   "Dry run: nothing was rung.\n")
    assert ran(world, "-p") == [] and ran(world, "auth") == []


def test_a_ring_that_fails_is_said_at_the_end_with_exit_6_and_the_others_are_rung(world):
    soups(world)
    world.fail("claude:auth")
    code, out, err = world.conduct("ring", "soups-tools")
    assert (code, out) == (6, "")
    assert err.startswith(f'conduct: soups-tools\'s session ("{NAME}", idle) was not rung: ') and "not signed in" in err


def test_a_listing_of_live_sessions_that_cannot_be_read_is_exit_6(world):
    soups(world)
    world.fail("claude:agents")
    code, out, err = world.conduct("ring", "soups-tools")
    assert (code, out) == (6, "")
    assert err == ("conduct: whether a session is alive for soups-tools is not known (the listing of live sessions could "
                   "not be read: claude agents --json failed (exit 1)), so nothing was rung\n")


@pytest.mark.parametrize("argv, code, said", [
    ((), 2, "conduct: name the projects to ring, or --all\n"),
    (("--all", "soups-tools"), 2, "conduct: name the projects to ring, or --all, not both\n"),
    (("soups-tools", "soups-tools"), 2, "conduct: soups-tools is named twice\n"),
])
def test_a_ring_with_no_project_both_forms_or_a_name_twice_is_exit_2(world, argv, code, said):
    soups(world)
    assert world.conduct("ring", *argv) == (code, "", said)
    assert ran(world, "-p") == []


def test_a_project_with_no_mailbox_is_exit_3_before_anything_is_rung(world):
    soups(world)
    assert world.conduct("ring", "soups-tools", "menus") == (
        3, "", f"conduct: there is no mailbox menus in {world.mail}: nothing was rung\n")
    assert ran(world, "-p") == []


def test_a_ring_done_wrongly_is_said_at_the_end_with_exit_6(world):
    soups(world)
    write_tree(world.bin, {"ring.txt": one_shot({"type": "tool_use", "id": "a", "name": "SendMessage",
                                                 "input": {"to": NAME, "message": "Stop at once"}})})
    assert world.conduct("ring", "soups-tools")[::2] == (
        6, (f'conduct: soups-tools\'s session ("{NAME}", idle) was rung wrongly: the one-shot sent other words: '
            '"Stop at once". Look at that session in the app.\n'))


def test_a_mailbox_whose_project_cannot_be_found_is_passed_over_saying_why(world):
    soups(world)
    world.listing([entry("soups-tools", "fresh"), entry("menus", "fresh")])
    lists(world, "new", "menus", NOTICE)
    code, out, err = world.conduct("ring", "menus")
    assert (code, err) == (0, "")
    assert out.startswith("Passed over: menus: its project cannot be read (") and out.endswith(
        "), so it cannot be rung.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv", [("soups-tools",), ("--all",), ("soups-tools", "--dry-run")])
def test_one_that_has_handed_over_is_passed_over(world, argv):
    """The line would make it check in, and so take its duty back (gardener, 26 December 2026)."""
    soups(world)
    world.listing([entry("soups-tools", None, handover=True)])
    code, out, err = world.conduct("ring", *argv)
    assert (code, err) == (0, "") and ran(world, "-p") == []
    assert "Passed over: soups-tools: it has handed over: the mail waits for its next session.\n" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_hands_over_while_another_is_rung_is_passed_over(world, monkeypatch):
    soups(world)
    folder = world.project("jams-tools", "code", sister="")
    world.live([listed(folder, name="j"), listed(os.path.join(world.code, "soups-tools"), name="s")])
    waits_unread(world, "jams-tools", "m2", "x")
    world.listing([entry("jams-tools", "fresh"), entry("soups-tools", "fresh")])
    rung = []

    def ring(_claude, session, _every, _env):
        rung.append(session["name"])
        world.listing([entry("jams-tools", "fresh"), entry("soups-tools", None, handover=True)])
        return "rung", None
    monkeypatch.setattr(bell, "ring", ring)
    code, out, _ = world.conduct("ring", "jams-tools", "soups-tools")
    assert (code, rung) == (0, ["j"]) and "Passed over: soups-tools: it has handed over" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_that_cannot_be_read_it_is_not_rung_and_that_is_a_failure(world, monkeypatch):
    soups(world)
    monkeypatch.setattr(conduct, "duty_now", lambda *_: None)
    code, _, err = world.conduct("ring", "soups-tools")
    assert code == 6 and ran(world, "-p") == []
    assert err == "conduct: whether soups-tools has handed over is not known (the duty listing could not be read), so nothing was rung\n"
