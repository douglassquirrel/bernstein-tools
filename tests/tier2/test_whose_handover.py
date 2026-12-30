"""A handover that waits is not taken for that of whoever is alive now (PLAN.md, Request 131, point 1). One session hands over and goes; another is
opened by hand in the same folder and has not run `lobster-mail start` yet: nobody is on duty, the old handover waits, and this one has handed
nothing over. Everything is invented."""

import json

import pytest
from conftest import CLAUDE
from test_conduct import opened
from test_conduct_live import listed, transcript
from test_conduct_status import entry
from test_stop_background import ID, gone, one, ran, sent, stopped

from bernstein import bell, cancelling

NAME = "soups-tools"
NINE = ((NAME, "2026-10-18T09:00:00Z", "Handover 2026-10-18 09:00Z"),)
AGAIN = (*NINE, (NAME, "2026-10-18T09:38:00Z", "Handover 2026-10-18 09:38Z"))
BEFORE, AFTER = 1792310400000, 1792315800000            # 08:00Z and 09:30Z, on 18 October 2026


def opened_at(world, when, kind="interactive", mail=NINE):
    """soups-tools with a handover of 09:00 and one session, idle, that began at this time; its folder."""
    folder = world.project(NAME, "code", sister="")
    world.listing([entry(NAME, None, handover=True)])
    world.waiting(list(mail))
    world.live([dict(one(folder, kind=kind), startedAt=when) if kind == "background" else listed(folder, started=when)])
    world.processes(CLAUDE)
    return folder


def rung(world):
    return ran(world, "-p")


# --- stop ---

@pytest.mark.parametrize("whom", ["--all", NAME])
def test_a_session_opened_since_the_handover_is_sent_the_stop_and_rung(world, whom):
    opened_at(world, AFTER)
    code, dry, err = world.conduct("stop", whom, "--dry-run")
    assert (code, err) == (0, "") and f"Would send to {NAME}, as bernstein" in dry and f"Would ring {NAME}'s session" in dry
    code, out, err = world.conduct("stop", whom)
    assert (code, err) == (0, "") and sent(world) == [NAME] and len(rung(world)) == 1
    assert f"Sent the Stop message to {NAME}.\n" in out and "handed over already" not in out


@pytest.mark.parametrize("whom", ["--all", NAME])
def test_one_that_left_the_handover_itself_is_sent_none_as_before(world, whom):
    opened_at(world, BEFORE)
    code, _out, err = world.conduct("stop", whom)
    assert (code, err) == (0, "") and sent(world) == rung(world) == []


def test_the_wait_is_for_its_own_handover_and_not_ended_by_the_old_one(world):
    opened_at(world, AFTER)
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        if len(waits) == 3:
            world.waiting(list(AGAIN))
    code, out, err = world.conduct("stop", NAME, "--wait", "60", sleep=sleep)
    assert (code, err) == (0, "") and waits == [10, 10, 10] and out.endswith(f"{NAME} has handed over.\n")


def test_a_wait_in_which_only_the_old_handover_waits_runs_out(world):
    opened_at(world, AFTER)
    code, out, err = world.conduct("stop", NAME, "--wait", "30")
    assert code == 5 and f"after 30 seconds, still on duty: {NAME}" in err and "has handed over" not in out


def test_a_background_session_opened_since_is_ended_only_after_its_own_handover(world):
    opened_at(world, AFTER, kind="background")
    code, _out, err = world.conduct("stop", NAME)
    assert code == 5 and stopped(world) == [] and sent(world) == [NAME]
    assert (f"after 120 seconds, {NAME}'s background session {ID} is still open: it has not handed over. To end it once it has: conduct stop {NAME}") in err
    gone(world)
    world.waiting(list(AGAIN))
    code, out, err = world.conduct("stop", NAME)
    assert (code, err) == (0, "") and stopped(world) == [["stop", ID]] and sent(world) == [NAME]
    assert f"{NAME} has handed over already: no Stop was sent.\n" in out


@pytest.mark.parametrize("mail", ["not json {", []])
def test_a_background_session_is_not_ended_where_its_mail_does_not_show_whose_the_handover_is(world, mail):
    opened_at(world, BEFORE, kind="background")
    world.waiting(mail)
    code, _out, err = world.conduct("stop", NAME)
    assert code == 5 and stopped(world) == [] and "is still open: " in err


@pytest.mark.parametrize("argv", [("--all",), (NAME,), ("--all", "--dry-run")])
def test_with_an_old_session_and_one_opened_since_which_to_ring_is_not_clear_and_the_exit_says_that_one_was_left(world, argv):
    folder = opened_at(world, AFTER)
    world.live([listed(folder, started=BEFORE, name="the old"), listed(folder, started=AFTER, name="the new", sid="n" * 8)])
    code, out, err = world.conduct("stop", *argv)
    assert code == 6 and sent(world) == [] and "nothing to stop" not in out
    assert err.startswith(f"conduct: Nobody is on duty for {NAME} and 2 sessions are alive in its folder") and "which to ring is not clear" in err


@pytest.mark.parametrize("whom", ["--all", NAME])
def test_with_no_ring_the_session_opened_since_is_named_and_sent_nothing(world, whom):
    opened_at(world, AFTER)
    code, out, err = world.conduct("stop", whom, "--no-ring")
    assert (code, err) == (0, "") and sent(world) == [] and "nothing to stop" not in out
    assert out.startswith(f"{NAME}: a session is alive in its folder (") and out.endswith(
        "), opened since the handover that waits, which is an earlier session's. It has handed nothing over; with --no-ring it was sent no Stop.\n")


@pytest.mark.parametrize("failing", ["claude:agents", "lobster-mail:check"])
def test_a_look_at_the_sessions_or_the_mail_that_fails_in_the_wait_makes_the_old_handover_no_answer(world, failing):
    opened_at(world, AFTER)
    waits = []

    def sleep(seconds):
        waits.append(seconds)
        world.fail(failing if len(waits) == 2 else "")
    code, out, err = world.conduct("stop", NAME, "--wait", "40", sleep=sleep)
    assert code == 5 and waits == [10] * 4 and "has handed over" not in out and f"after 40 seconds, still on duty: {NAME}" in err


def test_where_its_mail_cannot_be_read_at_the_last_look_that_is_said(world):
    opened_at(world, AFTER)
    code, out, err = world.conduct("stop", NAME, "--wait", "20", sleep=lambda seconds: world.fail("lobster-mail:check"))
    assert code == 5 and "has handed over" not in out
    assert f"whether {NAME} has handed over by now is not known (lobster-mail check for {NAME} failed (exit 1))" in err


def test_one_that_was_closed_without_a_handover_is_not_said_to_have_handed_over(world):
    opened_at(world, AFTER)
    code, out, err = world.conduct("stop", NAME, "--wait", "20", sleep=lambda seconds: world.live([]))
    assert code == 5 and "has handed over" not in out and NAME in err


@pytest.mark.parametrize("kind", ["interactive", "background"])
def test_an_old_session_that_the_app_has_started_again_since_is_still_the_one_that_left_the_handover(world, kind):
    opened_at(world, AFTER, kind=kind)                              # its process is new, and its transcript began before the handover
    transcript(world, when="2026-10-18T08:12:00.000Z")
    gone(world)
    code, _out, err = world.conduct("stop", NAME)
    assert (code, err) == (0, "") and sent(world) == rung(world) == []
    assert stopped(world) == ([["stop", ID]] if kind == "background" else [])


def test_one_whose_transcript_began_since_too_is_the_new_one(world):
    opened_at(world, AFTER)
    transcript(world, when="2026-10-18T09:31:00.000Z")
    assert world.conduct("stop", NAME)[0] == 0 and sent(world) == [NAME]


# --- the other verbs that ring ---

def test_a_ring_reaches_a_session_opened_since_and_passes_over_the_one_that_left_the_handover(world):
    opened_at(world, AFTER)
    world.boxed("new", [("m9", "bernstein", "Notice: soup")])
    code, out, err = world.conduct("ring", NAME)
    assert (code, err) == (0, "") and len(rung(world)) == 1 and f"Rang {NAME}'s session" in out
    opened_at(world, BEFORE)
    code, out, err = world.conduct("ring", NAME)
    assert (code, err) == (0, "") and len(rung(world)) == 1
    assert f"Passed over: {NAME}: it has handed over: the mail waits for its next session.\n" in out


# --- restart ---

def test_a_restart_stops_a_session_opened_since_and_opens_nothing_until_it_has_handed_over_itself(world):
    opened_at(world, AFTER)
    code, _out, err = world.conduct("restart", NAME, "--wait", "30")
    assert code == 5 and sent(world) == [NAME] and opened(world) == []
    assert f"after 30 seconds, still on duty: {NAME}" in err and "the handover has not come: nothing was started" in err


def test_a_restart_never_says_of_a_session_opened_since_that_it_handed_over(world):
    folder = opened_at(world, BEFORE)
    waits = []

    def sleep(seconds):                 # the old session's place is taken, in the wait for it to go, by one that has its id but began since
        waits.append(seconds)
        world.live([listed(folder, started=AFTER)])
    code, _out, err = world.conduct("restart", NAME, sleep=sleep)
    assert code == 5 and sent(world) == opened(world) == [] and "it started after the newest handover, so it is the new one" in err


# --- status ---

@pytest.mark.parametrize("when, note, stop", [
    (AFTER, "alive, not on duty", {"ok": True, "why": None}),
    (BEFORE, "alive after its handover: not archived", {"ok": False, "why": "its session has handed over already: there is nothing to stop"})])
def test_status_asks_nobody_to_archive_a_session_opened_since(world, when, note, stop):
    opened_at(world, when)
    code, out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "")
    (row,) = [r for r in json.loads(out)["mailboxes"] if r["mailbox"] == NAME]
    assert row["live_note"] == note and row["offers"]["stop"] == stop
    assert row["handover_waiting"] is True and row["state"] == "handed-over"           # what the mailbox holds is said as ever


def test_the_mail_is_read_only_where_a_handover_waits_and_a_session_is_alive(world):
    folder = opened_at(world, AFTER)
    world.live([])
    assert world.conduct("status")[0] == 0
    world.listing([entry(NAME, None)])
    world.live([listed(folder)])
    assert world.conduct("status")[0] == 0
    assert [c for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "check"] == []


# --- whose the handover is cannot be told (gardener's I1, 30 December) ---

UNSURE = {"claude:agents": "claude agents --json failed (exit 1)", "lobster-mail:check": f"lobster-mail check for {NAME} failed (exit 1)"}


@pytest.mark.parametrize("failing", UNSURE)
@pytest.mark.parametrize("argv", [("--all",), (NAME,), (NAME, "--dry-run"), ("--all", "--dry-run"), ("--all", "--no-ring")])
def test_a_stop_that_cannot_tell_whose_the_handover_is_says_so_and_does_not_end_well(world, argv, failing):
    opened_at(world, AFTER)
    world.fail(failing)
    code, out, err = world.conduct("stop", *argv)
    assert code == 6 and sent(world) == rung(world) == [] and "nothing to stop" not in out
    assert err == (f"conduct: a handover waits for {NAME}, and whether a session opened since is at work there is not known ({UNSURE[failing]}): "
                   "no Stop was sent. Run this again, or look in the app\n")


def test_all_of_whom_the_listing_says_nothing_are_named_in_one_line_and_the_others_are_stopped(world):
    opened_at(world, AFTER)
    world.project("pies-tools", "code", sister="")
    world.listing([entry("jams-tools", "fresh"), entry(NAME, None, handover=True), entry("pies-tools", None, handover=True)])
    world.project("jams-tools", "code", sister="")
    world.fail("claude:agents")
    code, _out, err = world.conduct("stop", "--all")
    assert code == 6 and sent(world) == ["jams-tools"]
    assert f"a handover waits for 2 projects ({NAME}, pies-tools), and whether a session opened since is at work there is not known (" in err


def test_a_cancel_that_cannot_tell_whose_the_handover_is_ends_and_sends_nothing(world):
    opened_at(world, AFTER)
    world.fail("lobster-mail:check")
    code, out, err = world.conduct("cancel", NAME)
    assert (code, out) == (4, "") and sent(world) == rung(world) == []
    assert err == (f"conduct: a handover waits for {NAME}, and whether it is that of its session now is not known ({UNSURE['lobster-mail:check']}): nothing was "
                   "ended or sent. Run this again, or look with conduct status\n")


def test_a_ring_that_cannot_tell_whose_the_handover_is_rings_nobody_and_says_so(world):
    opened_at(world, AFTER)
    world.boxed("new", [("m9", "bernstein", "Notice: soup")])
    world.fail("lobster-mail:check")
    code, _out, err = world.conduct("ring", NAME)
    assert code == 6 and rung(world) == []
    assert err == (f"conduct: whether {NAME} has handed over is not known (the duty listing or its mail could not be read), so nothing was rung\n")


def test_status_says_what_it_said_where_whose_the_handover_is_cannot_be_told(world):
    opened_at(world, AFTER)
    world.fail("lobster-mail:check")
    code, out, _err = world.conduct("status", "--json")
    (row,) = json.loads(out)["mailboxes"]
    assert code == 0 and row["handover_waiting"] is True and "unsure" not in row


def test_a_cancel_that_ended_a_stop_and_cannot_tell_then_whose_the_handover_is_sends_nothing(world, monkeypatch):
    opened_at(world, AFTER)
    world.processes(f"  4242 /usr/bin/python3 /Users/x/bernstein-tools/conduct stop {NAME} --wait 600\n")

    def end(_pid, _sleep):
        world.fail("lobster-mail:check")
    monkeypatch.setattr(cancelling, "end", end)
    code, out, err = world.conduct("cancel", NAME)
    assert code == 4 and out == f"Ended conduct stop {NAME} (process 4242).\n" and sent(world) == []
    assert err.startswith(f"conduct: whose the handover is that waits for {NAME} is not known ({UNSURE['lobster-mail:check']})\n")
    assert f"whether a Stop had reached {NAME} by then is not known, and no withdrawal was sent" in err


def test_one_whose_mail_fails_after_the_others_were_rung_is_not_rung_and_that_is_said(world, monkeypatch):
    soups = opened_at(world, AFTER)
    jams = world.project("jams-tools", "code", sister="")
    world.listing([entry("jams-tools", "stale"), entry(NAME, None, handover=True)])
    world.live([listed(jams, sid="00000000-0000-4000-8000-00000000000a", name="jams"), listed(soups, started=AFTER)])
    world.boxed("new", [("s1", "bernstein", "Stop: hand over")])
    names = []

    def ring(_claude, session, *_more):
        names.append(session["name"])
        world.fail("lobster-mail:check")
        return "rung", None
    monkeypatch.setattr(bell, "ring", ring)
    code, _out, err = world.conduct("stop", "--all")
    assert (code, names) == (6, ["jams"])
    assert (f"the Stop message was sent to {NAME} and was not seen to be read: whether it has handed over is not known (the duty listing or its mail could "
            "not be read)") in err
