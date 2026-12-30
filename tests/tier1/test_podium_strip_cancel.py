"""podium's strip: Cancel on an entry whose Shut down or Restart is under way, which runs `conduct cancel NAME`, and "cancelled" for what
the signal ended (Request 116, part 1; PLAN.md Settled 238, open question 168). conduct is a stand-in, never run; every name is invented."""

import re
import subprocess

import pytest
from test_podium_now import alive
from test_podium_strip import strip
from test_podium_strip_actions import (
    HOLD,
    RESTART,
    Clock,
    Conduct,
    Panel,
    Popens,
    finish,
    li,
    said_now,
)

from bernstein import podium


@pytest.fixture
def popens():
    return Popens()


@pytest.fixture
def conduct():
    return Conduct()


@pytest.fixture
def panel(conduct, popens, tmp_path):
    popens.ordinary = conduct
    return Panel("/x/conduct", {"HOME": "/h"}, Clock(), str(tmp_path / "logs" / "podium.log"), run=conduct, popen=popens)


def terminated(proc, conduct, panel=None, seen=None):
    """Make the stand-in conduct's next ordinary run (conduct cancel) end the held process by SIGTERM, as the real one does; what the entry says
    meanwhile is kept in seen."""
    def during():
        if seen is not None:
            seen.append(panel.says()["soups"]["text"])
        proc.code = -15
        proc.release()
    conduct.during = during


def test_cancel_runs_conduct_cancel_for_the_project_and_the_entry_then_says_cancelled(panel, popens, conduct):
    popens.script = ["Sent the Stop message to soups.\n", HOLD]
    assert panel.send_later({"verb": "stop", "project": "soups"})[0] == 202
    proc = popens.procs[0]
    assert proc.held.wait(10)
    meanwhile = []
    terminated(proc, conduct, panel, meanwhile)
    code, said = panel.send_later({"verb": "cancel", "project": "soups"})
    assert (code, said) == (202, {"started": "cancel", "project": "soups", "command": "conduct cancel soups"})
    finish(panel)
    assert meanwhile == ["cancelling, telling its session"]                 # what the entry said while conduct cancel ran
    assert ["/x/conduct", "cancel", "soups"] in conduct.calls
    assert not [c for c in conduct.calls if "--dry-run" in c or "--no-ring" in c]
    assert panel.says()["soups"] == {"verb": "stop", "text": "cancelled", "failed": False, "done": True}
    assert sorted((e["command"], e["exit"]) for e in panel.entries) == [("conduct cancel soups", 0), ("conduct stop soups --wait 600", -15)]


@pytest.mark.parametrize("verb, command", [("stop", "conduct stop soups --wait 600"), ("restart", "conduct restart soups")])
def test_a_process_ended_by_sigterm_is_cancelled_in_the_entry_and_the_log_whoever_sent_the_signal(panel, popens, verb, command):
    popens.script = ["Sent the Stop message to soups.\n"] if verb == "stop" else RESTART[:1]
    popens.code = -15
    panel.send_later({"verb": verb, "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": verb, "text": "cancelled", "failed": False, "done": True}
    with open(panel.log_path, encoding="utf-8") as f:
        begun, ended = f.read().splitlines()[:2]
    assert begun.endswith(f"  {command}  (begun, process 4000)") and ended.endswith(f"  {command}  (cancelled)")


def test_a_process_that_failed_by_another_signal_or_code_is_still_a_failure(panel, popens):
    popens.script = ["Sent the Stop message to soups.\n"]
    popens.code = -9
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    said = panel.says()["soups"]
    assert said["failed"] is True and said["text"].startswith("shut down failed (exit -9)")


def test_cancel_with_nothing_of_podiums_under_way_is_refused_and_nothing_is_run(panel, conduct):
    code, said = panel.send_later({"verb": "cancel", "project": "soups"})
    assert code == 409 and said == {"error": "nothing of podium's is under way for soups: there is nothing to cancel here (conduct "
                                             "cancel soups from Terminal ends one sent from there)"}
    assert ["/x/conduct", "cancel", "soups"] not in conduct.calls


def test_cancel_after_the_handover_is_refused_for_a_restart_and_the_entry_has_no_cancel(panel, popens, conduct):
    popens.script = RESTART
    panel.send_later({"verb": "restart", "project": "soups"})
    proc = popens.procs[0]
    assert proc.held.wait(10)
    proc.release()
    assert proc.held.wait(10)                      # step 2 of 3: handed over, starting the next
    assert said_now(panel) == "handed over, starting the next"
    code, said = panel.send_later({"verb": "cancel", "project": "soups"})
    assert code == 409 and said == {"error": "soups's session has handed over already: a Stop cannot be taken back, and there is "
                                             "nothing to cancel; a Start is the way on"}
    assert "scancel" not in li(strip([alive("soups")], says=panel.says()), "soups")
    assert ["/x/conduct", "cancel", "soups"] not in conduct.calls
    proc.release()
    proc.release()
    finish(panel)


def test_a_second_cancel_while_one_runs_is_refused(panel, popens, conduct):
    popens.script = [HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    proc = popens.procs[0]
    assert proc.held.wait(10)
    seen = []

    def during():
        seen.append(panel.send_later({"verb": "cancel", "project": "soups"}))
        proc.code = -15
        proc.release()
    conduct.during = during
    assert panel.send_later({"verb": "cancel", "project": "soups"})[0] == 202
    finish(panel)
    assert seen == [(409, {"error": "podium is already cancelling soups"})]


@pytest.mark.parametrize("action, why", [
    ({"verb": "cancel", "project": "bernstein"}, "podium does not act on bernstein's own session"),
    ({"verb": "cancel", "project": "roost"}, "roost is a conductor: podium does not stop or restart it"),
    ({"verb": "cancel", "project": "nobody"}, "'nobody' is not a mailbox in the listing podium last showed"),
    ({"verb": "cancel", "project": "--all"}, "'--all' is not a mailbox in the listing podium last showed"),
    ({"verb": "cancel", "all": True}, "name one project: the strip acts on one at a time"),
    ({"verb": "cancel", "project": "soups", "wait": 5}, "cancel does not take wait"),
    ({"verb": "cancel"}, "name one project: the strip acts on one at a time")])
def test_what_podium_will_not_cancel_is_refused_with_its_reason(panel, conduct, action, why):
    assert panel.send_later(action) == (400, {"error": why})
    assert not [c for c in conduct.calls if c[1:2] == ["cancel"]]


ASKED = "asked to stop, waiting up to 10 minutes for the handover"


ENDED = "Ended conduct stop soups (process 4000).\n"


def cancel_ends(panel, popens, conduct, code, words="", first=lambda: None, out=""):
    """Make conduct cancel print out, and end with this code and these words on standard error, once first has been called."""
    def answer(argv, **kwargs):
        if argv[1:2] == ["cancel"]:
            first()
            return subprocess.CompletedProcess(argv, code, out, words)
        return conduct(argv, **kwargs)
    panel.run = popens.ordinary = answer


def stopping(panel, popens):
    """The held process of a Shut down of soups whose Stop has been sent."""
    popens.script = ["Sent the Stop message to soups.\n", HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    proc = popens.procs[0]
    assert proc.held.wait(10)
    return proc


@pytest.mark.parametrize("code, words", [
    (3, "conduct: soups's session has handed over already: a Stop cannot be taken back"),
    (4, "conduct: the processes on this Mac could not be listed (it was refused), so nothing was ended"),
    (5, "conduct: conduct stop soups (process 4000) did not end: nothing was sent; look at it, and cancel again")])
def test_a_cancel_that_failed_leaves_the_stop_s_own_words_with_the_reason_behind_them_and_its_cancel(panel, popens, conduct, code, words):
    proc = stopping(panel, popens)
    cancel_ends(panel, popens, conduct, code, words + "\n")
    assert panel.send_later({"verb": "cancel", "project": "soups"})[0] == 202
    panel.threads[-1].join(10)                        # the Cancel's own thread; the Shut down's is still held
    said = panel.says()["soups"]
    assert said == {"verb": "stop", "text": f"{ASKED}; the cancel failed (exit {code}): {words}", "failed": False, "done": False,
                    "since": said["since"]}
    entry = li(strip([alive("soups")], says=panel.says()), "soups")
    assert "scancel" in entry and "sact" not in entry and "the cancel failed" in entry
    cancel_ends(panel, popens, conduct, code, "conduct: again\n")
    assert panel.send_later({"verb": "cancel", "project": "soups"})[0] == 202                   # and it can be pressed again
    panel.threads[-1].join(10)
    assert said_now(panel) == f"{ASKED}; the cancel failed (exit {code}): conduct: again"       # the last reason alone
    proc.release()
    finish(panel)


def test_a_cancel_that_failed_after_its_stop_had_ended_is_said_as_a_failure(panel, popens, conduct):
    proc = stopping(panel, popens)

    def ends():
        proc.release()
        panel.threads[0].join(10)
    cancel_ends(panel, popens, conduct, 3, "conduct: soups's session has handed over meanwhile\n", first=ends)
    panel.send_later({"verb": "cancel", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": "cancel", "text": "cancel failed (exit 3): conduct: soups's session has handed over meanwhile",
                                     "failed": True, "done": True}


def test_what_a_restart_said_while_it_was_being_cancelled_stays_and_after_the_handover_there_is_no_cancel(panel, popens, conduct):
    popens.script = RESTART
    panel.send_later({"verb": "restart", "project": "soups"})
    proc = popens.procs[0]
    assert proc.held.wait(10)

    def hands_over():
        proc.release()
        assert proc.held.wait(10)                      # step 2 of 3: handed over, starting the next
    cancel_ends(panel, popens, conduct, 3, "conduct: soups's session has handed over already\n", first=hands_over)
    panel.send_later({"verb": "cancel", "project": "soups"})
    panel.threads[-1].join(10)
    assert said_now(panel) == "handed over, starting the next; the cancel failed (exit 3): conduct: soups's session has handed over already"
    assert "scancel" not in li(strip([alive("soups")], says=panel.says()), "soups")
    assert "has handed over already: a Stop cannot be taken back" in panel.send_later({"verb": "cancel", "project": "soups"})[1]["error"]
    assert "there is nothing to cancel" in "".join(panel.going_on())
    proc.release()
    proc.release()
    finish(panel)


@pytest.mark.parametrize("last", ["the cancel", "the stop"])
def test_a_cancel_whose_ring_failed_is_said_to_have_worked_whichever_of_the_two_ends_last(panel, popens, conduct, last):
    proc = stopping(panel, popens)

    def ended():
        proc.code = -15
        proc.release()
        panel.threads[0].join(10)
    cancel_ends(panel, popens, conduct, 6, "conduct: soups could not be rung\n", first=ended if last == "the cancel" else lambda: None, out=ENDED)
    panel.send_later({"verb": "cancel", "project": "soups"})
    panel.threads[-1].join(10)
    ended()
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "text": "cancelled, and its session could not be rung", "failed": False, "done": True}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_cancel_that_ended_nothing_and_whose_ring_failed_leaves_the_stop_that_goes_on_its_words(panel, popens, conduct):
    proc = stopping(panel, popens)                              # the processes could not be listed: exit 6 says the ring alone
    cancel_ends(panel, popens, conduct, 6, "conduct: soups could not be rung\n")
    panel.send_later({"verb": "cancel", "project": "soups"})
    panel.threads[-1].join(10)
    assert said_now(panel) == f"{ASKED}; the cancel failed (exit 6): conduct: soups could not be rung"
    proc.release()
    finish(panel)


def test_a_cancel_whose_ring_failed_leaves_what_was_sent_since_alone(panel, popens, conduct):
    proc = stopping(panel, popens)

    def sent_again():
        proc.code = -15
        proc.release()
        panel.threads[0].join(10)
        popens.script = [HOLD]
        assert panel.send_later({"verb": "stop", "project": "soups"})[0] == 202
    cancel_ends(panel, popens, conduct, 6, "conduct: soups could not be rung\n", first=sent_again, out=ENDED)
    panel.send_later({"verb": "cancel", "project": "soups"})
    panel.threads[1].join(10)
    assert said_now(panel) == "sending the Stop"
    popens.procs[1].release()
    finish(panel)


def test_a_cancel_that_worked_and_could_not_print_all_it_said_is_no_failure(panel, popens, conduct):
    proc = stopping(panel, popens)

    def ended():
        proc.code = -15
        proc.release()
    cancel_ends(panel, popens, conduct, 9, first=ended)
    panel.send_later({"verb": "cancel", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"]["text"] == "cancelled"


def test_a_cancel_of_a_stop_that_was_not_sent_from_the_strip_is_not_refused_with_nothing_is_under_way(panel, conduct):
    assert panel.take("soups", "stop") is None                   # as the Projects page's own Stop holds it
    assert panel.send_later({"verb": "cancel", "project": "soups"}) == (409, {"error": "the stop under way for soups is not the strip's to cancel: "
                                                                                       "conduct cancel soups from Terminal ends it"})
    assert ["/x/conduct", "cancel", "soups"] not in conduct.calls


def test_a_stop_that_failed_for_another_reason_is_logged_with_its_exit(panel, popens):
    popens.script = ["Sent the Stop message to soups.\n"]
    popens.code = 5
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    with open(panel.log_path, encoding="utf-8") as f:
        assert f.read().splitlines()[1].endswith("  conduct stop soups --wait 600  (exit 5)")


# --- the entry and the script ---

def under_way(words):
    return {"soups": {"verb": "stop", "text": words, "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"}}


@pytest.mark.parametrize("words", ["sending the Stop", "asked to stop, waiting up to 10 minutes for the handover",
                                   "stopping, waiting for the handover"])
def test_an_entry_whose_shut_down_or_restart_is_under_way_has_a_cancel_button_and_no_symbols(words):
    found = li(strip([alive("soups"), alive("stews")], says=under_way(words)), "soups")
    assert re.findall(r'<button type="button" class="scancel" data-verb="cancel" data-project="soups">Cancel</button>', found)
    assert len(re.findall("scancel", found)) == 1 and "sact" not in found


@pytest.mark.parametrize("said", [
    {"verb": "restart", "text": "handed over, starting the next", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"},
    {"verb": "restart", "text": "waiting for you to send the form", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"},
    {"verb": "stop", "text": "cancelling, telling its session", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"},
    {"verb": "stop", "text": "shut down", "failed": False, "done": True},
    {"verb": "stop", "text": "cancelled", "failed": False, "done": True},
    {"verb": "cancel", "text": "asked to stop, waiting for its handover", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"},
    {"verb": "cancel", "text": "cancel failed (exit 3): refused", "failed": True, "done": True}])
def test_an_entry_has_no_cancel_after_the_handover_while_cancelling_or_when_the_action_has_ended(said):
    assert "scancel" in li(strip([alive("soups")], says=under_way("sending the Stop")), "soups")      # the button is drawn where it is to be
    assert "scancel" not in li(strip([alive("soups"), alive("stews")], says={"soups": said}), "soups")
    assert "scancel" not in li(strip([alive("soups"), alive("stews")], says={"soups": said}), "stews")


SCRIPT = podium.page("x", current="now", token="s", strip=True)


def test_the_cancel_button_posts_cancel_for_its_project_at_once_with_no_question():
    assert 'closest("button.scancel")' in SCRIPT
    assert 'post("/strip", {action: {verb: "cancel", project: ' in SCRIPT
    assert ".scancel" in SCRIPT.split("<style>", 1)[1].split("</style>", 1)[0]
    assert 'if (!got.ok) { say(project + ": " + (got.said.error || "podium refused that")); }' in SCRIPT      # a refusal is said at the top, not lost
    assert "button.disabled = true;" in SCRIPT.split("function cancelThat", 1)[1].split("function ", 1)[0]    # one press, one cancel


def test_the_cancel_button_is_big_enough_to_hit_and_has_a_visible_focus():
    css = SCRIPT.split("<style>", 1)[1].split("</style>", 1)[0]
    rule = re.search(r"\.scancel \{([^}]*)\}", css).group(1)
    assert "min-height: 22px" in rule and "cursor: pointer" in rule
    assert ".scancel:focus-visible" in css
