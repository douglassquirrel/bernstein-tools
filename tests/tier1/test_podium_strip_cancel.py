"""podium's strip: Cancel on an entry whose Shut down or Restart is under way, which runs `conduct cancel NAME`, and "cancelled" for what
the signal ended (Request 116, part 1; PLAN.md Settled 238, open question 168). conduct is a stand-in, never run; every name is invented."""

import re

import pytest
from test_podium_now import alive
from test_podium_strip import strip
from test_podium_strip_actions import HOLD, RESTART, Clock, Conduct, Popens, finish, li, said_now

from bernstein import podium

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")


@pytest.fixture
def popens():
    return Popens()


@pytest.fixture
def conduct():
    return Conduct()


@pytest.fixture
def panel(conduct, popens, tmp_path):
    return podium.Panel("/x/conduct", {"HOME": "/h"}, Clock(), str(tmp_path / "logs" / "podium.log"), run=conduct, popen=popens)


def terminated(proc, conduct):
    """Make the stand-in conduct's next ordinary run (conduct cancel) end the held process by SIGTERM, as the real one does."""
    def during():
        proc.code = -15
        proc.release()
    conduct.during = during


@WAITING
def test_cancel_runs_conduct_cancel_for_the_project_and_the_entry_then_says_cancelled(panel, popens, conduct):
    popens.script = ["Sent the Stop message to soups.\n", HOLD]
    assert panel.send_later({"verb": "stop", "project": "soups"})[0] == 202
    proc = popens.procs[0]
    assert proc.held.wait(10)
    terminated(proc, conduct)
    code, said = panel.send_later({"verb": "cancel", "project": "soups"})
    assert (code, said) == (202, {"started": "cancel", "project": "soups", "command": "conduct cancel soups"})
    finish(panel)
    assert ["/x/conduct", "cancel", "soups"] in conduct.calls
    assert not [c for c in conduct.calls if "--dry-run" in c or "--no-ring" in c]
    assert panel.says()["soups"] == {"verb": "stop", "text": "cancelled", "failed": False, "done": True}
    assert [e["command"] for e in panel.entries] == ["conduct cancel soups", "conduct stop soups --wait 600"]
    assert [e["exit"] for e in panel.entries] == [0, -15]


@WAITING
@pytest.mark.parametrize("verb, command", [("stop", "conduct stop soups --wait 600"), ("restart", "conduct restart soups")])
def test_a_process_ended_by_sigterm_is_cancelled_in_the_entry_and_the_log_whoever_sent_the_signal(panel, popens, verb, command):
    popens.script = ["Sent the Stop message to soups.\n"] if verb == "stop" else RESTART[:1]
    popens.code = -15
    panel.send_later({"verb": verb, "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": verb, "text": "cancelled", "failed": False, "done": True}
    with open(panel.log_path, encoding="utf-8") as f:
        first = f.read().splitlines()[0]
    assert first.endswith(f"  {command}  (cancelled)")


def test_a_process_that_failed_by_another_signal_or_code_is_still_a_failure(panel, popens):
    popens.script = ["Sent the Stop message to soups.\n"]
    popens.code = -9
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    said = panel.says()["soups"]
    assert said["failed"] is True and said["text"].startswith("shut down failed (exit -9)")


@WAITING
def test_cancel_with_nothing_of_podiums_under_way_is_refused_and_nothing_is_run(panel, conduct):
    code, said = panel.send_later({"verb": "cancel", "project": "soups"})
    assert code == 409 and said == {"error": "nothing of podium's is under way for soups: there is nothing to cancel here (conduct "
                                             "cancel soups from Terminal ends one sent from there)"}
    assert ["/x/conduct", "cancel", "soups"] not in conduct.calls


@WAITING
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


@WAITING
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


@WAITING
@pytest.mark.parametrize("action, why", [
    ({"verb": "cancel", "project": "bernstein"}, "podium does not act on bernstein's own session"),
    ({"verb": "cancel", "project": "roost"}, "roost is a conductor: podium does not stop or restart it"),
    ({"verb": "cancel", "project": "nobody"}, "'nobody' is not a mailbox in the listing podium last showed"),
    ({"verb": "cancel", "project": "--all"}, "'--all' is not a mailbox in the listing podium last showed"),
    ({"verb": "cancel", "all": True}, "cancel does not take all"),
    ({"verb": "cancel", "project": "soups", "wait": 5}, "cancel does not take wait"),
    ({"verb": "cancel"}, "name one project: the strip acts on one at a time")])
def test_what_podium_will_not_cancel_is_refused_with_its_reason(panel, conduct, action, why):
    assert panel.send_later(action) == (400, {"error": why})
    assert not [c for c in conduct.calls if c[1:2] == ["cancel"]]


@WAITING
def test_a_cancel_conduct_refuses_is_said_on_the_entry_as_a_failure_in_its_words(panel, popens, conduct, monkeypatch):
    popens.script = [HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    proc = popens.procs[0]
    assert proc.held.wait(10)

    def refuse(argv, **kwargs):
        import subprocess
        if argv[1:2] == ["cancel"]:
            return subprocess.CompletedProcess(argv, 3, "", "conduct: soups's session has handed over already: a Stop cannot be taken back\n")
        return conduct(argv, **kwargs)
    panel.run = refuse
    assert panel.send_later({"verb": "cancel", "project": "soups"})[0] == 202
    panel.idle(10)
    said = panel.says()["soups"]
    assert said["verb"] == "cancel" and said["failed"] is True and said["done"] is True
    assert said["text"] == "cancel failed (exit 3): conduct: soups's session has handed over already: a Stop cannot be taken back"
    proc.release()
    finish(panel)


# --- the entry and the script ---

def under_way(words):
    return {"soups": {"verb": "stop", "text": words, "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"}}


@WAITING
@pytest.mark.parametrize("words", ["sending the Stop", "asked to stop, waiting up to 10 minutes for the handover",
                                   "stopping, waiting for the handover"])
def test_an_entry_whose_shut_down_or_restart_is_under_way_has_a_cancel_button_and_no_symbols(words):
    found = li(strip([alive("soups"), alive("stews")], says=under_way(words)), "soups")
    assert re.findall(r'<button type="button" class="scancel" data-verb="cancel" data-project="soups">Cancel</button>', found)
    assert len(re.findall("scancel", found)) == 1 and "sact" not in found


@WAITING
@pytest.mark.parametrize("said", [
    {"verb": "restart", "text": "handed over, starting the next", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"},
    {"verb": "restart", "text": "waiting for you to send the form", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"},
    {"verb": "stop", "text": "cancelling, telling its session", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"},
    {"verb": "stop", "text": "shut down", "failed": False, "done": True},
    {"verb": "stop", "text": "cancelled", "failed": False, "done": True},
    {"verb": "cancel", "text": "cancel failed (exit 3): refused", "failed": True, "done": True}])
def test_an_entry_has_no_cancel_after_the_handover_while_cancelling_or_when_the_action_has_ended(said):
    assert "scancel" in li(strip([alive("soups")], says=under_way("sending the Stop")), "soups")      # the button is drawn where it is to be
    assert "scancel" not in li(strip([alive("soups"), alive("stews")], says={"soups": said}), "soups")
    assert "scancel" not in li(strip([alive("soups"), alive("stews")], says={"soups": said}), "stews")


SCRIPT = podium.page("x", current="now", token="s", strip=True)


@WAITING
def test_the_cancel_button_posts_cancel_for_its_project_at_once_with_no_question():
    assert 'closest("button.scancel")' in SCRIPT
    assert 'post("/strip", {action: {verb: "cancel", project: ' in SCRIPT
    assert ".scancel" in SCRIPT.split("<style>", 1)[1].split("</style>", 1)[0]


@WAITING
def test_the_cancel_button_is_big_enough_to_hit_and_has_a_visible_focus():
    css = SCRIPT.split("<style>", 1)[1].split("</style>", 1)[0]
    rule = re.search(r"\.scancel \{([^}]*)\}", css).group(1)
    assert "min-height: 22px" in rule and "cursor: pointer" in rule
    assert ".scancel:focus-visible" in css
