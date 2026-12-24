"""podium's Restart for the conductor, on the strip and on the Projects page (PLAN.md, "A Restart for the conductor in podium", Settled 251;
Request 136): shown where conduct says its session can be asked, asking first, sent as POST /strip in a thread of its own, the message's id in
podium's log at once. conduct is a stand-in, never run; rows and names are invented."""

import json
import os
import re

import pytest
from test_podium_now import alive, text
from test_podium_strip import TOKEN, strip
from test_podium_strip_actions import HOLD, Clock, Conduct, Popens, finish
from test_podium_view import NOW, row

from bernstein import podium

IDENT = "2026-10-18-0940-podium-restart-yourself"
SENT = f"Sent the Restart message to roost: {IDENT}\n"
RANG = "Rang roost's session (\"roost\", idle): the line was delivered.\n"
HANDED = "roost has handed over.\n"
UP = ['09:44Z Started, in the right folder: "roost".\n', "Its next session is up.\n"]
ASK = {"verb": "ask-restart", "project": "roost"}
QUESTION = ("Restart roost? It will hand over and open its next session; a form will then open for you to set the model and press send.")
AT_A_QUESTION = "It waits at a question to you: it will see this only once you have answered it."
NEVER = {"ok": False, "why": "never"}


def roost(ok=True, status="idle", offers=None, **more):
    """A conductor's row with a session alive, as conduct status --json gives it."""
    if offers is None:
        offers = {"stop": NEVER, "restart": NEVER, "ask_restart": {"ok": ok, "why": None if ok else "no"}}
    return alive("roost", status=status, kind="conductor", offers=offers, **more)


def said(words, done=False, failed=False, verb="ask-restart"):
    return {"roost": dict({"verb": verb, "text": words, "failed": failed, "done": done}, **({} if done else {"since": "2026-10-18T09:37:00Z"}))}


def projects(rows, **more):
    return podium.view(rows, NOW, part="projects", **more)


def the_strip(rows, says=None):
    return strip(rows, says=says)


def the_page(rows, says=None):
    return projects(rows, says=says)


BOTH = pytest.mark.parametrize("made", [the_strip, the_page])


@pytest.fixture
def popens():
    return Popens()


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def panel(popens, clock, tmp_path):
    return podium.Panel("/x/conduct", {"HOME": "/h"}, clock, str(tmp_path / "logs" / "podium.log"), run=Conduct(), popen=popens)


def log_of(panel):
    if not os.path.exists(panel.log_path):
        return ""
    with open(panel.log_path, encoding="utf-8") as f:
        return f.read()


# --- the button, on both pages ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_a_conductor_whose_session_can_be_asked_has_one_restart_and_its_question_and_no_shut_down(made):
    html = made([roost()])
    assert re.findall(r'<button type="button" class="sact[^"]*" data-verb="([\w-]+)" data-project="(\w+)"', html) == [("ask-restart", "roost")]
    (ask,) = re.findall(r'<div class="ask" data-verb="ask-restart" data-project="roost"[^>]* hidden>(.*?)</div></div>', html, re.DOTALL)
    assert QUESTION in text(ask) and AT_A_QUESTION not in text(ask)
    assert re.findall(r'class="(askgo|askno)"[^>]*>([^<]+)<', ask) == [("askgo", "Restart"), ("askno", "Cancel")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_a_session_that_waits_at_a_question_to_him_is_said_in_the_question(made):
    assert AT_A_QUESTION in text(made([roost(status="waiting")]))


@pytest.mark.xfail(strict=False, reason="waiting for the code; some cases hold already")
@BOTH
@pytest.mark.parametrize("offers", [
    {"stop": NEVER, "restart": NEVER, "ask_restart": {"ok": False, "why": "no"}}, {"stop": NEVER, "restart": NEVER}, {"ask_restart": "yes"},
    {"ask_restart": {"ok": "yes"}}, {},
])
def test_where_conduct_does_not_offer_it_there_is_no_button(made, offers):
    html = made([roost(offers=offers)])
    assert "ask-restart" not in html and "roost" in html


@pytest.mark.xfail(strict=False, reason="waiting for the code; some cases hold already")
@BOTH
def test_a_project_that_is_no_conductor_never_has_it_whatever_the_listing_says(made):
    html = made([alive("soups", offers={"stop": NEVER, "restart": NEVER, "ask_restart": {"ok": True, "why": None}})])
    assert "ask-restart" not in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_projects_pages_button_says_restart_in_words_and_every_other_line_is_as_it_was():
    rows = [roost(), row("soups", "running", duty="mac"), row("stews", "off")]
    html = projects(rows)
    assert re.search(r'<button type="button" class="sact worded"[^>]*>Restart</button>', html)
    without = projects([roost(ok=False), *rows[1:]])
    assert html.replace(re.search(r'<button type="button" class="sact worded".*?</button>', html).group(0), "") != html
    for name in ("soups", "stews"):
        line = rf'<div class="row">(?:(?!<div class="row">).)*?<span class="name">{name}</span>.*?</div></div>'
        assert re.search(line, html, re.DOTALL).group(0) == re.search(line, without, re.DOTALL).group(0)
    assert 'class="act" data-verb="stop" data-project="roost"' not in html


@pytest.mark.xfail(strict=False, reason="waiting for the code; some cases hold already")
@BOTH
def test_a_name_with_markup_in_it_is_text(made):
    html = made([dict(roost(), mailbox='ro"<b>')])
    assert "<b>" not in html and "ro&quot;&lt;b&gt;" in html


# --- what is said while it goes on, on both pages ---

@pytest.mark.xfail(strict=False, reason="waiting for the code; some cases hold already")
@BOTH
def test_while_it_is_under_way_its_words_are_there_with_the_minutes_and_neither_button_nor_cancel(made):
    html = made([roost()], said("asked to restart, waiting for its handover"))
    assert "asked to restart, waiting for its handover · 3 min" in text(html)
    assert 'data-verb="ask-restart"' not in html and "scancel" not in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_once_it_has_ended_its_words_stay_and_the_button_is_back(made):
    html = made([roost()], said("restarted", done=True))
    assert "restarted" in text(html) and 'class="says"' in html and 'data-verb="ask-restart"' in html
    html = made([roost()], said("has not handed over", done=True, failed=True))
    assert 'class="says failed"' in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_projects_page_says_nothing_of_what_the_strip_did_to_a_project():
    says = {"soups": {"verb": "stop", "text": "shut down", "failed": False, "done": True}}
    assert projects([row("soups", "off")], says=says) == projects([row("soups", "off")])


# --- sending it ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_runs_ask_restart_with_a_wait_for_the_conductor_and_answers_at_once(panel, popens):
    popens.script = [HOLD]
    code, answer = panel.send_later(ASK)
    assert (code, answer) == (202, {"started": "ask-restart", "project": "roost", "command": "conduct ask-restart roost --wait 900"})
    assert popens.procs[0].argv == ["/x/conduct", "ask-restart", "roost", "--wait", "900"]
    assert panel.says()["roost"]["text"] == "asking it to restart"
    again = panel.send_later(ASK)
    assert again == (409, {"error": "podium is already working on roost (ask-restart): wait for it to finish"})
    popens.procs[0].release()
    finish(panel)
    assert len(popens.procs) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_bernsteins_own_session_is_asked_the_same_way_for_it_is_a_conductor(panel, popens):
    assert panel.send_later({"verb": "ask-restart", "project": "bernstein"})[0] == 202
    finish(panel)
    assert popens.procs[0].argv[1:3] == ["ask-restart", "bernstein"]


@pytest.mark.xfail(strict=False, reason="waiting for the code; some cases hold already")
@pytest.mark.parametrize("action, why", [
    ({"verb": "ask-restart", "project": "soups"}, "soups is not a conductor: its own Restart is the one for a project"),
    ({"verb": "ask-restart", "project": "peep"}, "peep is not a conductor"),
    ({"verb": "ask-restart", "project": "nobody"}, "'nobody' is not a mailbox in the listing podium last showed"),
    ({"verb": "ask-restart", "all": True}, "name one project"),
    ({"verb": "ask-restart", "project": "roost", "wait": 5}, "ask-restart does not take wait"),
    ({"verb": "stop", "project": "roost"}, "roost is a conductor: podium does not stop or restart it"),
    ({"verb": "restart", "project": "roost"}, "roost is a conductor: podium does not stop or restart it"),
    ({"verb": "cancel", "project": "roost"}, "roost is a conductor: podium does not stop or restart it"),
])
def test_what_it_will_not_send_is_refused_and_nothing_is_started(panel, popens, action, why):
    code, answer = panel.send_later(action)
    assert code == 400 and why in answer["error"]
    assert popens.procs == [] and panel.says() == {} and log_of(panel) == ""


def test_the_other_address_does_not_take_it(panel, popens):
    assert panel.send(ASK)[0] == 400 and popens.procs == [] and [c for c in panel.run.calls if c[1] != "status"] == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_conductor_called_like_a_flag_is_refused(panel, popens):
    panel.names, panel.kinds = {"-x"}, {"-x": "conductor"}
    code, answer = panel.send_later({"verb": "ask-restart", "project": "-x"})
    assert code == 400 and "starts with a dash" in answer["error"] and popens.procs == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_messages_id_is_in_the_log_as_soon_as_conduct_says_it_and_the_whole_run_at_its_end(panel, popens, clock):
    popens.script = [SENT, HOLD, RANG, HANDED, *UP]
    panel.send_later(ASK)
    assert popens.procs[0].held.wait(5)
    at_once = f"2026-10-18T09:40:00Z  conduct ask-restart roost --wait 900  (sent {IDENT})\n"
    assert log_of(panel) == at_once and panel.entries == []
    popens.procs[0].release()
    finish(panel)
    assert log_of(panel) == at_once + "2026-10-18T09:40:00Z  conduct ask-restart roost --wait 900  (exit 0)\n" + "".join(
        "  " + line for line in [SENT, RANG, HANDED, *UP])
    assert [entry["exit"] for entry in panel.entries] == [0]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_each_step_is_said_as_conduct_reaches_it_and_it_ends_with_restarted(panel, popens):
    popens.script = [HOLD, SENT, HOLD, RANG, HOLD, HANDED, HOLD, *UP]
    panel.send_later(ASK)
    proc, seen = popens.procs[0], []
    for _ in range(4):
        assert proc.held.wait(5)
        seen.append(panel.says()["roost"]["text"])
        proc.release()
    finish(panel)
    assert seen == ["asking it to restart", "asked to restart, waiting for its handover", "asked to restart, waiting for its handover",
                    "handed over: set the model in its form and press send"]
    now = panel.says()["roost"]
    assert (now["text"], now["done"], now["failed"]) == ("restarted", True, False)
    assert panel.send_later(ASK)[0] == 202                     # and it can be asked again
    finish(panel)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("script, code, words, failed", [
    ([SENT, "conduct: roost has not handed over after 900 seconds: the message was sent, and it may still act on it\n"], 5,
     "asked 15 minutes ago, has not handed over", True),
    ([SENT, HANDED, "conduct: roost has handed over, and no new session of its is alive after 900 seconds: x\n"], 8,
     "handed over, and no next session is up yet: its form may wait for you to press send", True),
    (["conduct: a handover of roost's waits in its mailbox: a restart is under way already; nothing was sent\n"], 3,
     "not asked: a handover of roost's waits in its mailbox: a restart is under way already; nothing was sent", True),
    ([SENT, HANDED, *UP, "conduct: the Restart message was sent to roost, but its session (x) was not rung: y.\n"], 6, "restarted", False),
    ([SENT, "conduct: lobster-mail duty status --all failed (exit 1)\n"], 4,
     "asked to restart, and then conduct failed (exit 4): lobster-mail duty status --all failed (exit 1)", True),
])
def test_how_it_ended_is_said_in_his_words(panel, popens, script, code, words, failed):
    popens.script, popens.code = script, code
    panel.send_later(ASK)
    finish(panel)
    now = panel.says()["roost"]
    assert (now["text"], now["failed"], now["done"]) == (words, failed, True)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_log_that_cannot_be_written_is_said_for_the_session_will_not_act_without_it(popens, clock):
    panel = podium.Panel("/x/conduct", {}, clock, "/nonexistent/podium.log", run=Conduct(), popen=popens)
    popens.script = [SENT, HOLD, "conduct: roost has not handed over after 900 seconds: x\n"]
    popens.code = 5
    panel.send_later(ASK)
    assert popens.procs[0].held.wait(5)
    words = panel.says()["roost"]["text"]
    assert words.startswith("asked, but the log /nonexistent/podium.log could not be written (") and words.endswith("): it will not act on it")
    popens.procs[0].release()
    finish(panel)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_conduct_is_stopped_only_after_both_its_waits(panel, popens, monkeypatch):
    limits = []

    class Timer:
        def __init__(self, seconds, what):
            limits.append(seconds)
            self.daemon = False

        def start(self):
            pass

        cancel = start
    monkeypatch.setattr(podium.threading, "Timer", Timer)
    panel.send_later(ASK)
    finish(panel)
    assert limits == [2100]                                    # 900 for the handover, 900 for the next session, and room


# --- the pages as they are served ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_both_pages_get_what_the_actions_say_and_the_projects_page_styles_its_question():
    raw = json.dumps({"root": "/m", "skipped": [], "mailboxes": [roost()]})

    def get(target):
        return podium.respond("GET", target, TOKEN, lambda: (json.loads(raw)["mailboxes"], raw, None), NOW,
                              says=lambda: said("asked to restart, waiting for its handover"))
    for target in (f"/view?t={TOKEN}&page=projects", f"/projects?t={TOKEN}", f"/view?t={TOKEN}&page=now&strip=1"):
        code, _kind, body = get(target)
        assert code == 200 and "asked to restart, waiting for its handover · 3 min" in text(body)
    css = podium.page("x", current="projects", token="s")
    for rule in (".row .ask", ".row .says", ".sact.worded"):
        assert re.search(r"^" + re.escape(rule) + r"[ ,{]", css, re.MULTILINE), rule
