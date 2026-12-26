"""What `conduct status --json` says each session's Stop and Restart would do (Request 105, PLAN.md "`podium`'s strip: Shut down rings and waits ...",
Settled 229): the key `offers` of a row, made by conduct's own rules for a Stop (which session is to be rung, or several, or none; a background session
that has handed over is ended) and for a Restart (conduct restart's own refusals), so that podium draws what conduct would do and does not copy the
rule. Rows, projects and sessions are invented."""

import pytest
from test_conduct_status_text import DORMANT, box, lookup_in, project

from bernstein import conduct


def session(status="idle", kind="interactive", short="abcd1234", name="s"):
    return {"name": name, "status": status, "kind": kind, "pid": 4242, "started": "2026-10-18T08:00:00Z", "short": short,
            "id": "00000000-0000-4000-8000-000000000000"}


def offers(entry, sessions=(), kind="code", name="soups-tools", alive=True, projects=None):
    """The `offers` of the one row, for a project whose folder has these sessions alive (alive=False: the listing could not be read)."""
    entry = dict(entry, mailbox=name)
    made = project(name, kind)
    made.session = "code"                    # a feeler is looked at on the Mac only when its lobster.conf says SESSION=code
    found = projects or {name: made}
    folders = {"/p/" + name: list(sessions)} if alive else None
    (row,) = conduct.status_rows({name: entry}, lookup_in(found), alive=folders)
    return row["offers"]


def says(found, verb, ok, why=None):
    assert found[verb] == {"ok": ok, "why": why}


# --- Stop ---

@pytest.mark.parametrize("what, entry, sessions", [
    ("a fresh duty at the normal pace, one session", box("fresh"), [session()]),
    ("a fresh duty, none alive in the folder", box("fresh"), []),
    ("a fresh duty, two sessions alive", box("fresh"), [session(), session(short="ef567890")]),
    ("a fresh duty at the relaxed pace, one idle session (it is rung)", box("fresh", pace="relaxed"), [session()]),
    ("a fresh duty at the relaxed pace, two sessions (it is sent and nobody is rung)", box("fresh", pace="relaxed"), [session(), session()]),
    ("quiet: a stale duty at the relaxed pace, one session", box("stale", pace="relaxed"), [session()]),
    ("quiet, the session busy", box("stale", pace="relaxed"), [session(status="busy")]),
    ("stale at the normal pace, one session", box("stale"), [session()]),
    ("dormant for 45 minutes or more, one session", box("stale", pace="relaxed", reported=DORMANT), [session()]),
    ("dormant in its first 45 minutes", box("fresh", pace="relaxed", reported=DORMANT), [session()]),
    ("no duty and no handover waiting, one session alive (conduct rings it)", box(None), [session()]),
])
def test_a_stop_is_offered_where_conduct_would_send_it(what, entry, sessions):
    says(offers(entry, sessions), "stop", True)


def test_a_stop_for_a_session_that_has_handed_over_is_offered_for_one_background_session_it_would_end_and_for_nothing_else():
    handed = box(None, handover=True)
    says(offers(handed, [session(kind="background")]), "stop", True)
    says(offers(handed, [session()]), "stop", False, "its session has handed over already: there is nothing to stop")
    says(offers(handed, [session(kind="background"), session(kind="background", short="ef567890")]), "stop", False,
         "its session has handed over already: there is nothing to stop")
    says(offers(handed, []), "stop", False, "its session has handed over already: there is nothing to stop")


@pytest.mark.parametrize("entry, sessions, why", [
    (box("stale"), [session(), session(short="ef567890")], "2 sessions are alive in its folder: which to ring is not clear"),
    (box("stale", pace="relaxed"), [session(), session(), session()], "3 sessions are alive in its folder: which to ring is not clear"),
    (box("stale"), [], "nobody is watching its mail and no session is alive in its folder: there is nothing to stop"),
    (box(None), [], "nobody is watching its mail and no session is alive in its folder: there is nothing to stop"),
])
def test_a_stop_is_not_offered_where_conduct_would_send_nothing_and_says_why(entry, sessions, why):
    says(offers(entry, sessions), "stop", False, why)


def test_a_stop_where_the_listing_of_live_sessions_could_not_be_read_is_offered_only_to_a_fresh_duty():
    unread = "whether a session is alive is not known (the listing of live sessions could not be read)"
    says(offers(box("fresh"), alive=False), "stop", True)
    says(offers(box("stale"), alive=False), "stop", False, unread)


def test_bernstein_and_a_conductor_are_never_offered_either_verb():
    gone = "bernstein's own session and a conductor's are never stopped or restarted"
    both = offers(box("fresh"), [session()], name="bernstein", projects={"bernstein": project("bernstein", "code")})
    assert both == {"stop": {"ok": False, "why": gone}, "restart": {"ok": False, "why": gone}}
    both = offers(box("fresh"), [session()], kind="conductor", name="roost")
    assert both == {"stop": {"ok": False, "why": gone}, "restart": {"ok": False, "why": gone},
                    "ask_restart": {"ok": True, "why": None}}          # but its own session can be asked to (Request 136)


# --- Restart ---

@pytest.mark.parametrize("entry, sessions", [
    (box("fresh"), [session()]),
    (box("fresh", pace="relaxed"), [session()]),
    (box("stale", pace="relaxed"), [session()]),
    (box("stale"), [session()]),
    (box("fresh"), []),
])
def test_a_restart_is_offered_where_conduct_restart_would_go_on_and_its_stop_would_send(entry, sessions):
    says(offers(entry, sessions), "restart", True)


def test_a_restart_is_not_offered_for_a_dormant_session_or_a_project_with_nobody_on_duty_and_no_session():
    says(offers(box("stale", pace="relaxed", reported=DORMANT), [session()]), "restart", False, "it is dormant: speak to its session in the app first")
    says(offers(box(None), []), "restart", False, "nobody is on duty and no session is alive in its folder: there is nothing to restart")
    says(offers(box(None, handover=True), [session()]), "restart", False,
         "its session has handed over already: there is nothing to stop")


def test_a_restart_is_not_offered_where_its_own_stop_would_send_nothing():
    says(offers(box("stale"), [session(), session(short="ef567890")]), "restart", False,
         "2 sessions are alive in its folder: which to ring is not clear")


WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
FINISHED = "it was asked to finish at 08:00Z: start it with conduct start if there is more to do"


def feelers(entry, sessions, finished):
    """(the `offers` of the feeler peep on the Mac, whose mail was asked for); finished: what is said of a Finish to it, or None."""
    made, asked = project("peep", "feeler"), []
    made.session = "code"

    def finished_of(name):
        asked.append(name)
        return finished
    (row,) = conduct.status_rows({"peep": dict(entry, mailbox="peep")}, lookup_in({"peep": made}), alive={"/p/peep": list(sessions)},
                                 finished=finished_of)
    return row["offers"], asked


@WAITING
def test_a_feeler_has_both_as_a_claw_has_and_no_restart_once_it_is_asked_to_finish():
    both = {"stop": {"ok": True, "why": None}, "restart": {"ok": True, "why": None}}
    assert feelers(box("fresh"), [session()], None) == (both, ["peep"])
    assert feelers(box("fresh"), [session()], FINISHED) == (dict(both, restart={"ok": False, "why": FINISHED}), ["peep"])


@WAITING
def test_a_feelers_mail_is_not_read_where_no_restart_would_be_offered_anyway():
    said, asked = feelers(box("stale", pace="relaxed", reported=DORMANT), [session()], None)
    assert said["restart"] == {"ok": False, "why": "it is dormant: speak to its session in the app first"} and asked == []
    said, asked = feelers(box("stale"), [session(), session(short="ef567890")], None)
    assert said["restart"] == said["stop"] and asked == []


@WAITING
def test_a_feeler_of_whom_it_was_not_asked_whether_it_is_to_finish_has_no_restart():
    says(offers(box("fresh"), [session()], kind="feeler"), "restart", False, "whether it was asked to finish is not known")


def test_a_dormant_session_has_a_stop():
    assert offers(box("stale", pace="relaxed", reported=DORMANT), [session()])["stop"] == {"ok": True, "why": None}


# --- the key ---

def test_a_row_that_does_not_run_on_the_mac_or_whose_project_cannot_be_read_has_offers_null():
    boxes = {"recipes": dict(box("fresh"), mailbox="recipes"), "lost": dict(box("fresh"), mailbox="lost")}
    rows = {r["mailbox"]: r for r in conduct.status_rows(boxes, lookup_in({"recipes": project("recipes", "non-code")}))}
    assert rows["recipes"]["offers"] is None and rows["lost"]["offers"] is None


def test_the_key_is_in_every_row_of_status_json_and_nothing_else_of_the_row_is_changed():
    (row,) = conduct.status_rows({"soups-tools": dict(box("fresh"), mailbox="soups-tools")},
                                 lookup_in({"soups-tools": project("soups-tools", "code")}), alive={"/p/soups-tools": [session()]})
    assert sorted(row) == sorted(["mailbox", "state", "kind", "folder", "model", "effort", "sister", "claws", "serves", "refused", "duty", "pace",
                                  "new", "open", "handover_waiting", "reported", "session", "context", "live", "live_note", "runs_in",
                                  "waiting_for", "waiting_since", "offers"])



# --- the listing could not be read, and nobody is on duty: nothing is said to be so that nobody saw (gardener's Request 61, G; c6) ---

NOT_KNOWN = "whether a session is alive is not known (the listing of live sessions could not be read)"


def test_with_nobody_on_duty_and_the_listing_unread_neither_offer_says_that_no_session_is_alive():
    found = offers(box(None), alive=False)
    says(found, "stop", False, NOT_KNOWN)
    says(found, "restart", False, NOT_KNOWN)


def test_nor_does_the_restart_of_one_that_has_handed_over():
    found = offers(box(None, handover=True), alive=False)
    says(found, "stop", False, "its session has handed over already: there is nothing to stop")
    says(found, "restart", False, NOT_KNOWN)
