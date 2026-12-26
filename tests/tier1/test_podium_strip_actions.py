"""podium's strip: Shut down and Restart on each entry (Request 104, PLAN.md "`podium`'s strip: Stop and Restart on each entry", Settled 228):
two small symbols beside the link, a question that says what is running before anything is sent, an action that runs in a thread of its own
(`POST /strip`) and holds nothing but its project, and what happened said on the entry. conduct is a stand-in, never run; rows, names and
descriptions are invented."""

import datetime
import html as markup
import json
import os
import re
import subprocess
import threading
import time

import pytest
from test_podium_background import OFF, bg, working
from test_podium_now import alive, text
from test_podium_strip import strip
from test_podium_view import NOW

from bernstein import podium

HOLD = object()


class Proc:
    """Stands in for a running conduct: writes its lines, as the test lets them go, to the file it was given for its output, and ends with a code.
    It gets on only while it is waited for, and podium waits again when it has read all there is: so at a HOLD in the script, which waits for
    release(), held is set once everything before it has been read."""

    def __init__(self, argv, kwargs, script, code, pid):
        self.argv, self.kwargs, self.code, self.pid, self.returncode, self.killed = argv, kwargs, code, pid, None, False
        self.held, self.go = threading.Event(), threading.Semaphore(0)     # a count, so that two releases close together are two
        self.script, self.at_hold = iter(script), False
        if kwargs["stdout"] == subprocess.PIPE:
            self.stdout = self.lines()
        else:
            self.out = os.fdopen(os.dup(kwargs["stdout"]), "w", encoding="utf-8")

    def lines(self):
        for item in self.script:
            if item is HOLD:
                self.hold()
                if self.killed:
                    return
            else:
                yield item

    def hold(self):
        self.held.set()
        self.go.acquire(timeout=10)

    def release(self):
        self.held.clear()
        self.go.release()

    def kill(self):
        self.killed, self.code = True, -9
        self.go.release()

    def wait(self, timeout=None):
        if self.returncode is None and timeout is not None:
            if self.at_hold:
                self.hold()
                self.at_hold = False
            for item in () if self.killed else self.script:
                if item is HOLD:
                    self.at_hold = True
                    self.out.flush()
                    raise subprocess.TimeoutExpired(self.argv, timeout)
                self.out.write(item)
            self.out.close()
        self.returncode = self.code
        return self.code


def answering(run):
    """A stand-in for subprocess.Popen that answers as run, a stand-in for subprocess.run, does."""
    def popen(argv, **kwargs):
        done = run(argv, **kwargs)
        return Proc(argv, kwargs, [done.stdout + done.stderr], done.returncode, pid=3999)
    return popen


class Popens:
    """Stands in for subprocess.Popen: the script and code set before an action are what its conduct prints and ends with."""

    def __init__(self):
        self.script, self.code, self.procs, self.error, self.asked = [], 0, [], None, 0
        self.ordinary = None            # called with the arguments of a conduct cancel or an action of the Projects page, for what it gives; none of procs

    def __call__(self, argv, **kwargs):
        try:
            return self.start(argv, kwargs)
        finally:
            self.asked += 1

    def start(self, argv, kwargs):
        if argv[1] not in ("stop", "restart", "ask-restart") or "--no-ring" in argv:
            return answering(self.ordinary)(argv, **kwargs)
        if self.error:
            raise self.error
        proc = Proc(argv, kwargs, list(self.script), self.code, pid=4000 + len(self.procs))
        self.procs.append(proc)
        return proc


class Panel(podium.Panel):
    """podium's Panel, whose send_later comes back only when the action's thread has asked for its conduct, so that a test may then look at that
    process and set the script for the next. (That the page is answered at once is tests/tier2/test_podium_strip_run.py's to show.)"""

    def send_later(self, action):
        before = self.popen.asked
        answer = super().send_later(action)
        while answer[0] == 202 and answer[1]["started"] != "cancel" and self.popen.asked == before and self.threads[-1].is_alive():
            time.sleep(0.0005)
        return answer


KINDS = {"bernstein": "conductor", "roost": "conductor", "peep": "feeler", "soups": "code", "stews": "code", "pies-tools": "code"}
RAW = json.dumps({"root": "/m", "skipped": [], "mailboxes": [{"mailbox": name, "state": "running", "kind": kind}
                                                              for name, kind in KINDS.items()]})


class Conduct:
    """Stands in for conduct's ordinary runs (the listing, and a synchronous action from the Projects page)."""

    def __init__(self):
        self.calls, self.during = [], None

    def __call__(self, argv, **kwargs):
        self.calls.append(argv)
        if argv[1:] == ["status", "--json"]:
            return subprocess.CompletedProcess(argv, 0, RAW, "")
        if self.during:
            self.during()
        return subprocess.CompletedProcess(argv, 0, "done\n", "")


class Clock:
    def __init__(self):
        self.now = NOW

    def __call__(self):
        return self.now


@pytest.fixture
def popens():
    return Popens()


@pytest.fixture
def conduct():
    return Conduct()


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def panel(conduct, popens, clock, tmp_path):
    popens.ordinary = conduct
    return Panel("/x/conduct", {"HOME": "/h"}, clock, str(tmp_path / "logs" / "podium.log"), run=conduct, popen=popens)


def finish(panel):
    panel.idle(10)


# --- the symbols ---

def li(html, project):
    return re.search(rf'<li class="sl[^"]*" data-project="{re.escape(project)}">(.*?)</li>', html, re.DOTALL).group(1)


def test_an_entry_that_conduct_would_accept_has_a_square_and_an_arrow_beside_its_link_each_with_its_words():
    found = li(strip([alive("soups")]), "soups")
    link = re.search(r'<a class="slink".*?</a>', found, re.DOTALL).group(0)
    assert "<button" not in link and "<svg" not in link                  # pressing a symbol never opens the session
    acts = re.search(r'<span class="sacts">(.*?)</span>\s*(?=<div class="ask")', found, re.DOTALL).group(1)
    assert re.findall(r'<button type="button" class="sact" data-verb="(\w+)" data-project="soups" aria-label="([^"]+)" title="([^"]+)">',
                      acts) == [("stop", "Shut down soups", "Shut down soups"), ("restart", "Restart soups", "Restart soups")]
    assert acts.count("<svg") == 2 and acts.count('aria-hidden="true"') == 2 and text(acts) == ""      # symbols alone


@pytest.mark.parametrize("name, row, verbs", [
    ("a running session", alive("soups"), ["stop", "restart"]),
    ("bernstein's own", alive("bernstein"), []),
    ("a conductor's", alive("roost", kind="conductor"), []),
    ("a feeler's, from a conduct so old that it gives no offers: that one refuses its Restart", alive("peep", kind="feeler"), ["stop"]),
    ("a dormant one", alive("sleepy", state="dormant"), []),
    ("a missing one", alive("gone", missing=True), []),
])
def test_which_entries_have_which_symbols(name, row, verbs):
    html = strip([row])
    assert re.findall(r'class="sact" data-verb="(\w+)"', html) == verbs
    assert re.findall(r'<div class="ask" data-verb="(\w+)"', html) == verbs
    assert podium.strip_verbs(row) == verbs
    assert ('class="sacts"' in html) == bool(verbs)                        # no empty group, no dead symbol


def test_each_entry_has_its_own_questions_for_its_own_project_hidden_until_a_symbol_is_pressed():
    html = strip([alive("soups"), alive("stews")])
    asks = re.findall(r'<div class="ask" data-verb="(\w+)" data-project="(\w+)" role="group" aria-label="([^"]+)" hidden>', html)
    assert asks == [("stop", "soups", "Shut down soups?"), ("restart", "soups", "Restart soups?"),
                    ("stop", "stews", "Shut down stews?"), ("restart", "stews", "Restart stews?")]
    assert 'class="askgo" data-verb="restart" data-project="stews">Restart</button>' in html
    assert 'class="askgo" data-verb="stop" data-project="soups">Shut down</button>' in html
    assert html.count('<button type="button" class="askno">Cancel</button>') == 4


def runs(jobs=(), helpers=0):
    """What conduct says of a session that is not working in the background, but runs these."""
    return dict(OFF, runs={"jobs": list(jobs), "helpers": helpers})


def ask_text(html, project, verb):
    found = re.search(rf'<div class="ask" data-verb="{verb}" data-project="{project}".*?</div>\s*</div>', html, re.DOTALL).group(0)
    return markup.unescape(text(found))


def test_the_question_says_what_will_be_done_to_which_project_and_the_buttons():
    html = strip([bg("soups", OFF)])
    assert ask_text(html, "soups", "stop") == (
        "Shut down soups? Its session is rung if it is not watching its mail and asked to hand over, and is then ended: podium waits up to "
        "10 minutes for the handover. Nothing is running under it. Shut down Cancel")
    assert ask_text(html, "soups", "restart") == (
        "Restart soups? Its session is asked to hand over, then a new one is started and a form opens in the app for you to send: "
        "this can take many minutes. Nothing is running under it. Restart Cancel")


@pytest.mark.parametrize("what, row, said", [
    ("a job with its own description, how long, and a helper agent writing",
     bg("soups", working(kinds=["job", "helpers"], helpers=1)),
     "Running under it: tonight's seven items · 1 h 24 min; a helper agent writing. Shutting down ends them."),
    ("a declared end", bg("soups", working(kinds=["declared"], label=None, seconds=None, declared={"until": "2026-10-18T11:00:00Z", "what": "a download", "passed": False})),
     "Running under it: a declared end · until 11:00 UTC. Shutting down ends them."),
    ("a job that has not moved", bg("soups", working(still_minutes=12, stilled=True)),
     "Running under it: tonight's seven items · 1 h 24 min · has not moved for 12 min. Shutting down ends them."),
    ("conduct looked and nothing runs", bg("soups", OFF), "Nothing is running under it."),
    ("the session is in a turn", bg("soups", OFF, status="busy"), "It is in the middle of a turn."),
    ("conduct did not say", alive("soups"), "What is running under it is not known."),
])
def test_the_question_says_what_runs_under_the_session_from_what_conduct_said_and_nothing_is_refused_for_it(what, row, said):
    html = strip([row])
    assert said in ask_text(html, "soups", "stop")
    assert ask_text(html, "soups", "stop").endswith("Shut down Cancel") and "hidden" in html   # asked first, then sent


@pytest.mark.parametrize("what, row, said", [
    ("a job that was never seen to move", bg("soups", runs([{"seconds": 720, "what": "a server"}])),
     'It has a command of its own running ("a server", for 12 minutes). Shutting down ends them.'),
    ("a helper agent that is silent", bg("soups", runs(helpers=2)), "It has 2 helper agents at work. Shutting down ends them."),
    ("both, in a turn", bg("soups", runs([{"seconds": None, "what": None}], 1), status="busy"),
     ("It is in the middle of a turn. It has a command of its own running (with no description, for a time that is not known) and a helper agent at work. "
      "Shutting down ends them.")),
    ("conduct could not see what runs", bg("soups", dict(OFF, runs=None)), "What is running under it is not known."),
    ("conduct could not see it, in a turn", bg("soups", dict(OFF, runs=None), status="busy"),
     "It is in the middle of a turn. What is running under it is not known."),
    ("an older conduct, which does not say", bg("soups", {key: OFF[key] for key in OFF if key != "runs"}), "What is running under it is not known."),
    ("words that are not understood", bg("soups", dict(OFF, runs={"jobs": "many", "helpers": 0})), "What is running under it is not known."),
    ("a job that is not understood", bg("soups", runs([{"seconds": "long"}])), "What is running under it is not known."),
])
def test_the_question_never_says_that_nothing_runs_on_a_guess(what, row, said):
    found = ask_text(strip([row]), "soups", "stop")
    assert f"for the handover. {said} Shut down Cancel" in found and "Nothing is running" not in found


def in_background(row):
    """The row, its session one in the background."""
    return dict(row, live=dict(row["live"], kind="background"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("found, said", [
    (working(), "Running under it: tonight's seven items · 1 h 24 min. "),
    (runs([{"seconds": 720, "what": "a server"}]), 'It has a command of its own running ("a server", for 12 minutes). ')])
def test_of_a_session_in_the_background_it_says_that_what_runs_is_waited_for_since_conduct_never_ends_it(found, said):
    html = strip([in_background(bg("soups", found))])
    assert said + "Shutting down waits for them; if they go on, the session is left open. Shut down Cancel" in ask_text(html, "soups", "stop")
    assert said + "Restarting waits for them; if they go on, the session is left open. Restart Cancel" in ask_text(html, "soups", "restart")


def test_a_restart_names_its_own_word_in_what_it_says_is_running():
    html = strip([bg("soups", working())])
    assert "Running under it: tonight's seven items · 1 h 24 min. Restarting ends them." in ask_text(html, "soups", "restart")


def test_what_runs_under_a_session_with_html_in_its_description_is_text_in_the_question_and_never_markup():
    row = bg("soups", working(label='<img src=x onerror="steal()"> & <b>bold</b>'))
    html = strip([row])
    assert "<img" not in html and "<b>bold" not in html and "onerror=\"" not in html
    assert '&lt;img src=x onerror=&quot;steal()&quot;&gt; &amp; &lt;b&gt;bold&lt;/b&gt;' in html
    assert '<img src=x onerror="steal()"> & <b>bold</b>' in ask_text(html, "soups", "stop")


def test_the_questions_are_kept_by_project_so_the_entries_may_come_in_any_order():
    one = strip([alive("soups", last="2026-10-18T09:28:00Z"), alive("stews", status="busy")])
    other = strip([alive("stews", status="busy"), alive("soups", asked=True)])
    def pairs(html):
        return sorted(re.findall(r'<div class="ask" data-verb="(\w+)" data-project="(\w+)"', html))

    assert pairs(one) == pairs(other) and len(pairs(one)) == 4
    for html in (one, other):
        for project in ("soups", "stews"):
            assert f'data-project="{project}"' in li(html, project)
            assert ask_text(html, project, "stop").startswith(f"Shut down {project}?")


# --- what happened, said on the entry ---

def says(project="soups", verb="restart", words="waiting for you to send the form", failed=False, done=False):
    return {project: {"verb": verb, "text": words, "failed": failed, "done": done}}


def test_an_entry_with_an_action_under_way_says_so_and_has_no_symbols_meanwhile():
    html = strip([alive("soups"), alive("stews")], says=says())
    found = li(html, "soups")
    assert '<p class="says" role="status">waiting for you to send the form</p>' in found
    assert "sact" not in found and "ask" not in found
    assert "sact" in li(html, "stews") and "says" not in li(html, "stews")


def test_a_failure_is_said_on_the_entry_in_conduct_s_words_and_marked_as_one():
    html = strip([alive("soups")], says=says(words="restart failed (exit 5): the handover did not come", failed=True, done=True))
    assert '<p class="says failed" role="status">restart failed (exit 5): the handover did not come</p>' in li(html, "soups")
    assert "sact" in li(html, "soups")               # it is finished: the symbols are back


def test_words_with_html_in_them_are_text():
    html = strip([alive("soups")], says=says(words="<b>no</b>"))
    assert "<b>no</b>" not in html and "&lt;b&gt;no&lt;/b&gt;" in html


def test_an_action_whose_entry_has_gone_is_said_in_a_section_at_the_foot_with_the_project_s_name():
    html = strip([alive("stews")], says=says("soups", "stop", "shut down", done=True))
    foot = re.search(r'<section class="grp" data-group="said"><h2 class="g-said">Just now</h2><ul>(.*?)</ul></section>', html, re.DOTALL).group(1)
    assert foot == '<li class="said" data-project="soups">soups: shut down. Its session has gone.</li>'
    assert html.rindex('data-group="said"') > html.rindex('data-group="idle"')          # last of all


def test_a_failure_whose_session_has_gone_says_where_it_stands_and_keeps_its_words():
    html = strip([], says=says("soups", "restart", "restart failed (exit 8): no new session was opened", failed=True, done=True))
    assert ('<li class="said failed" data-project="soups">soups: restart failed (exit 8): no new session was opened. '
            'Its session has gone: the whole output is in Activity.</li>') in html
    assert "No session is open." in html


def test_with_no_actions_there_is_no_section_at_the_foot():
    assert 'data-group="said"' not in strip([alive("soups")]) and 'data-group="said"' not in strip([alive("soups")], says={})


# --- /strip: the action ---

def test_a_shut_down_goes_to_conduct_stop_for_that_project_with_no_ring_and_no_dry_run_and_is_answered_at_once(panel, popens):
    popens.script = [HOLD]
    code, said = panel.send_later({"verb": "stop", "project": "soups"})
    assert (code, said["started"], said["project"], said["command"]) == (202, "stop", "soups", "conduct stop soups --wait 600")
    proc = popens.procs[0]
    assert proc.argv == ["/x/conduct", "stop", "soups", "--wait", "600"] and "--dry-run" not in proc.argv
    assert proc.kwargs["env"] == {"HOME": "/h", "PYTHONUNBUFFERED": "1"}
    assert proc.kwargs["stdout"] >= 0 and proc.kwargs["stderr"] == subprocess.STDOUT and proc.kwargs["stdin"] == subprocess.DEVNULL
    assert panel.says() == {"soups": {"verb": "stop", "text": "sending the Stop", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"}}
    proc.release()
    finish(panel)


def test_a_feelers_restart_goes_to_conduct_too(panel, popens):
    popens.script = [HOLD]
    code, said = panel.send_later({"verb": "restart", "project": "peep"})
    assert (code, said.get("command")) == (202, "conduct restart peep")
    assert popens.procs[0].argv == ["/x/conduct", "restart", "peep"]
    popens.procs[0].release()
    finish(panel)


def test_a_restart_goes_to_conduct_restart_for_that_project(panel, popens):
    popens.script = [HOLD]
    code, said = panel.send_later({"verb": "restart", "project": "stews"})
    assert (code, said["command"]) == (202, "conduct restart stews")
    assert popens.procs[0].argv == ["/x/conduct", "restart", "stews"]
    assert panel.says()["stews"]["text"] == "stopping, waiting for the handover"
    popens.procs[0].release()
    finish(panel)


@pytest.mark.parametrize("action, why", [
    ({"verb": "restart", "project": "bernstein"}, "podium does not act on bernstein's own session"),
    ({"verb": "stop", "project": "bernstein"}, "podium does not act on bernstein's own session"),
    ({"verb": "stop", "project": "roost"}, "roost is a conductor: podium does not stop or restart it"),
    ({"verb": "restart", "project": "roost"}, "roost is a conductor: podium does not stop or restart it"),
    ({"verb": "stop", "project": "nobody"}, "'nobody' is not a mailbox in the listing podium last showed"),
    ({"verb": "stop", "project": "--all"}, "'--all' is not a mailbox in the listing podium last showed"),
    ({"verb": "dormant", "project": "soups"}, "the strip offers Shut down and Restart only"),
    ({"verb": "stop", "all": True}, "name one project"),
    ({"verb": "stop", "project": "soups", "wait": 5}, "stop does not take wait"),
    ({"verb": "restart", "project": "soups", "brief": "x"}, "restart does not take brief"),
    ({"verb": "stop"}, "name one project"),
    ({"verb": "stop", "project": ["soups"]}, "name one project"),
    ("stop soups", "an action must be a JSON object"),
    (None, "an action must be a JSON object"),
])
def test_what_podium_will_not_send_is_refused_with_its_reason_and_nothing_is_started(panel, popens, action, why):
    code, said = panel.send_later(action)
    assert code == 400 and why in said["error"]
    assert popens.procs == [] and panel.says() == {} and panel.entries == []


def test_a_project_name_starting_with_a_dash_is_refused_even_if_it_were_in_the_listing(panel, popens):
    panel.names = {"-x"}
    panel.kinds = {"-x": "code"}
    code, said = panel.send_later({"verb": "stop", "project": "-x"})
    assert code == 400 and "starts with a dash" in said["error"] and popens.procs == []


def test_the_restart_is_not_for_the_projects_page_which_is_synchronous_and_asks_for_a_verb_it_has(panel, popens, conduct):
    code, said = panel.send({"verb": "restart", "project": "soups"})
    assert code == 400 and said == {"error": "podium sends a restart from the strip only"}
    assert popens.procs == [] and not [c for c in conduct.calls if c[1:2] == ["restart"]]


# --- what is said, line by line ---

RESTART = ["10:00Z Restart of soups, step 1 of 3: stop its session and wait up to 600 seconds for its handover.\n",
           HOLD,
           "10:03Z Step 2 of 3: start the next session.\n",
           HOLD,
           "10:03Z Step 3 of 3: wait up to 900 seconds for Squirrel to open it.\n",
           HOLD,
           '10:07Z Started, in the right folder: "soups · 20 December".\n']


def said_now(panel, project="soups"):
    return panel.says()[project]["text"]


def test_a_restart_says_each_step_on_its_entry_as_conduct_reaches_it_and_ends_with_restarted(panel, popens):
    popens.script = RESTART
    assert panel.send_later({"verb": "restart", "project": "soups"})[0] == 202
    proc = popens.procs[0]
    seen = []
    for _ in range(3):
        assert proc.held.wait(10)
        seen.append(said_now(panel))
        proc.release()
    finish(panel)
    assert seen == ["stopping, waiting for the handover", "handed over, starting the next", "waiting for you to send the form"]
    assert panel.says()["soups"] == {"verb": "restart", "text": "restarted", "failed": False, "done": True}


def test_a_shut_down_ends_with_shut_down_and_both_runs_go_to_activity_and_the_log(panel, popens, clock):
    popens.script = ["Sent the Stop message to soups.\n", "soups has handed over.\n"]
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "text": "shut down", "failed": False, "done": True}
    assert panel.entries == [{"time": "2026-10-18T09:40:05Z", "command": "conduct stop soups --wait 600", "exit": 0,
                              "output": "Sent the Stop message to soups.\nsoups has handed over.\n", "error": "", "reminder": None,
                              "log_error": None}]
    with open(panel.log_path, encoding="utf-8") as f:
        assert f.read() == ("2026-10-18T09:40:05Z  conduct stop soups --wait 600  (begun, process 4000)\n"
                            "2026-10-18T09:40:05Z  conduct stop soups --wait 600  (exit 0)\n"
                            "  Sent the Stop message to soups.\n  soups has handed over.\n")


def test_a_failure_is_said_with_the_exit_and_conduct_s_last_line_and_goes_to_activity_whole(panel, popens):
    popens.script = ["10:00Z Restart of soups, step 1 of 3: stop its session\n",
                     "conduct: the Stop was sent and the handover has not come: nothing was started\n", "\n"]
    popens.code = 5
    panel.send_later({"verb": "restart", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": "restart", "failed": True, "done": True,
                                     "text": "restart failed (exit 5): conduct: the Stop was sent and the handover has not come: nothing was started"}
    assert panel.entries[0]["exit"] == 5 and "step 1 of 3" in panel.entries[0]["output"]


def test_a_refusal_by_conduct_is_a_failure_with_its_reason(panel, popens):
    popens.script = ["conduct: soups is dormant: speak to its session in the app first: nothing was sent\n"]
    popens.code = 3
    panel.send_later({"verb": "restart", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"]["text"] == "restart failed (exit 3): conduct: soups is dormant: speak to its session in the app first: nothing was sent"


def test_a_long_reason_is_cut_to_a_few_words_and_the_whole_is_in_activity(panel, popens):
    popens.script = ["conduct: " + "w" * 300 + "\n"]
    popens.code = 8
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    words = panel.says()["soups"]["text"]
    assert words == "shut down failed (exit 8): conduct: " + "w" * 131 + "…" and len(words.split(": ", 1)[1]) == 141
    assert "w" * 300 in panel.entries[0]["output"]


def test_a_failed_exit_with_nothing_printed_still_says_it_failed(panel, popens):
    popens.code = 7
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"]["text"] == "shut down failed (exit 7): conduct printed nothing"


@pytest.mark.parametrize("verb, script, text, failed", [
    ("restart", [], "restarted", False),
    ("stop", ["Sent the Stop message to soups.\n", "soups has handed over.\n"], "shut down", False),
    ("stop", [], "ended, and not all it said could be printed: whether it was sent and has handed over is not known", True)])
def test_exit_9_is_a_run_that_did_its_work_and_could_not_print_all_of_it(panel, popens, verb, script, text, failed):
    popens.script, popens.code = script, 9
    panel.send_later({"verb": verb, "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": verb, "text": text, "failed": failed, "done": True}


def test_exit_9_of_a_conductor_s_asked_restart_is_that_it_has_restarted():
    saw = {"handed": False, "already": False, "ended": False, "asked": False, "up": False}
    assert podium.asked_ended(9, saw, "conduct printed nothing") == ("restarted", False)


def test_conduct_that_cannot_be_run_is_a_failure_in_words_and_nothing_is_left_active(panel, popens):
    popens.error = FileNotFoundError(2, "No such file or directory")
    assert panel.send_later({"verb": "stop", "project": "soups"})[0] == 202
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "failed": True, "done": True,
                                     "text": "shut down failed: /x/conduct could not be run (No such file or directory)"}
    assert panel.entries[0]["exit"] is None and panel.entries[0]["error"] == "/x/conduct could not be run (No such file or directory)"
    popens.error = None
    assert panel.send_later({"verb": "stop", "project": "soups"})[0] == 202
    finish(panel)


def test_conduct_that_does_not_finish_is_stopped_at_its_limit_and_the_entry_says_so(panel, popens, monkeypatch):
    monkeypatch.setitem(podium.LATER_LIMITS, "restart", 0.05)
    popens.script = [HOLD]
    panel.send_later({"verb": "restart", "project": "soups"})
    finish(panel)
    assert popens.procs[0].killed
    assert panel.says()["soups"]["failed"] is True
    assert panel.says()["soups"]["text"] == ("restart failed: conduct was stopped after 0.05 seconds without finishing; some of it may have "
                                             "been done: look at the project")


def test_the_limits_are_fifteen_minutes_for_a_shut_down_and_an_hour_for_a_restart():
    assert podium.LATER_LIMITS == {"stop": 900, "restart": 3600, "ask-restart": 2100}


def test_a_success_is_shown_for_ten_minutes_and_a_failure_for_an_hour(panel, popens, clock):
    popens.script = ["soups has handed over.\n"]
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    popens.code = 5
    panel.send_later({"verb": "stop", "project": "stews"})
    finish(panel)
    assert set(panel.says()) == {"soups", "stews"}
    clock.now = NOW + datetime.timedelta(minutes=9, seconds=59)
    assert "stews" in panel.says()
    clock.now = NOW + datetime.timedelta(minutes=10, seconds=1)
    assert set(panel.says()) == {"stews"}                      # the success has gone, the failure has not
    clock.now = NOW + datetime.timedelta(minutes=60, seconds=1)
    assert panel.says() == {}


def test_a_new_action_on_the_project_takes_the_place_of_what_the_last_one_said(panel, popens):
    popens.code = 5
    panel.send_later({"verb": "restart", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"]["failed"] is True
    popens.code, popens.script = 0, [HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    assert panel.says()["soups"] == {"verb": "stop", "text": "sending the Stop", "failed": False, "done": False, "since": "2026-10-18T09:40:05Z"}
    popens.procs[1].release()
    finish(panel)
    assert [entry["command"] for entry in panel.entries] == ["conduct restart soups", "conduct stop soups --wait 600"]


# --- at the same time ---

def test_a_second_action_on_the_same_project_is_refused_whichever_it_is_and_the_first_goes_on(panel, popens, conduct):
    popens.script = [HOLD]
    assert panel.send_later({"verb": "restart", "project": "soups"})[0] == 202
    for later in ({"verb": "restart", "project": "soups"}, {"verb": "stop", "project": "soups"}):
        assert panel.send_later(later) == (409, {"error": "podium is already working on soups (restart): wait for it to finish"})
    assert panel.send({"verb": "stop", "project": "soups"}) == (409, {"error": "podium is already working on soups (restart): wait for it to finish"})
    assert len(popens.procs) == 1 and not [c for c in conduct.calls if c[1:2] == ["stop"]]
    popens.procs[0].release()
    finish(panel)
    popens.script = []
    assert panel.send_later({"verb": "stop", "project": "soups"})[0] == 202      # it is free again
    finish(panel)


def test_a_restart_under_way_stops_nothing_else_another_entry_and_the_projects_page_work_meanwhile(panel, popens, conduct):
    popens.script = [HOLD]
    panel.send_later({"verb": "restart", "project": "soups"})
    assert popens.procs[0].held.wait(10)
    assert panel.send_later({"verb": "stop", "project": "stews"})[0] == 202                # another entry
    assert panel.send({"verb": "start", "project": "pies-tools"})[0] == 200               # the Start button on Projects
    assert panel.send({"verb": "stop", "project": "pies-tools"})[0] == 200                # and the Stop button
    assert [c[1:3] for c in conduct.calls if c[1:2] in (["start"], ["stop"])] == [["start", "pies-tools"], ["stop", "pies-tools"]]
    for proc in popens.procs:
        proc.release()
    finish(panel)
    assert {"conduct restart soups", "conduct stop stews --wait 600"} <= {e["command"] for e in panel.entries}


def test_the_projects_page_does_not_hold_the_strip_up_either(panel, popens, conduct):
    seen = []
    conduct.during = lambda: seen.append(panel.send_later({"verb": "stop", "project": "stews"})[0])
    popens.script = ["ok\n"]
    assert panel.send({"verb": "dormant", "project": "soups"})[0] == 200
    assert seen == [202]
    finish(panel)


def test_a_synchronous_action_holds_its_own_project_while_it_runs(panel, popens, conduct):
    seen = []
    conduct.during = lambda: seen.append(panel.send_later({"verb": "stop", "project": "soups"}))
    assert panel.send({"verb": "dormant", "project": "soups"})[0] == 200
    assert seen == [(409, {"error": "podium is already working on soups (dormant): wait for it to finish"})] and popens.procs == []
    assert panel.send_later({"verb": "stop", "project": "soups"})[0] == 202               # and lets it go afterwards
    finish(panel)


def test_an_action_on_everything_leaves_no_room_for_a_strip_action_and_waits_for_none_that_is_running(panel, popens, conduct):
    seen = []
    conduct.during = lambda: seen.append(panel.send_later({"verb": "stop", "project": "soups"})[0])
    assert panel.send({"verb": "stop", "all": True})[0] == 200
    assert seen == [409] and popens.procs == []
    popens.script = [HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    assert panel.send({"verb": "wake", "all": True}) == (409, {"error": "podium is already working on soups (stop): wait for it to finish"})
    popens.procs[0].release()
    finish(panel)
    conduct.during = None
    assert panel.send({"verb": "wake", "all": True})[0] == 200


def test_the_one_action_at_a_time_of_the_projects_page_is_still_so(panel, conduct):
    seen = []
    conduct.during = lambda: seen.append(panel.send({"verb": "wake", "all": True}))
    assert panel.send({"verb": "dormant", "project": "soups"})[0] == 200
    assert seen == [podium.BUSY]


# --- the request ---

class Later:
    """A panel that answers a strip action as podium.answer hands it over."""

    def __init__(self):
        self.asked, self.entries = [], []

    def listing(self):
        return [], "", "x"

    def send_later(self, action):
        self.asked.append(action)
        return 202, {"started": action["verb"], "project": action["project"], "command": "conduct ..."}


def post(target, token="secret", **fields):
    body = json.dumps(dict(fields, **({} if token is None else {"t": token}))).encode("utf-8")
    return podium.answer("POST", target, body, "secret", Later(), NOW)


def test_post_strip_gives_the_action_to_the_panel_and_its_answer_as_json():
    panel = Later()
    code, kind, said = podium.answer("POST", "/strip", json.dumps({"t": "secret", "action": {"verb": "stop", "project": "soups"}}).encode(),
                                     "secret", panel, NOW)
    assert (code, kind) == (202, "application/json") and json.loads(said) == {"started": "stop", "project": "soups", "command": "conduct ..."}
    assert panel.asked == [{"verb": "stop", "project": "soups"}]


@pytest.mark.parametrize("token", [None, "wrong", ""])
def test_post_strip_does_nothing_without_the_token(token):
    panel = Later()
    body = json.dumps({"action": {"verb": "stop", "project": "soups"}, **({} if token is None else {"t": token})}).encode()
    assert podium.answer("POST", "/strip", body, "secret", panel, NOW) == podium.NO_TOKEN
    assert panel.asked == []


def test_post_strip_passes_a_refusal_and_a_busy_on_as_they_are():
    class Refusing(Later):
        def send_later(self, action):
            return 409, {"error": "podium is already working on soups (restart): wait for it to finish"}

    code, _kind, said = podium.answer("POST", "/strip", json.dumps({"t": "secret", "action": {}}).encode(), "secret", Refusing(), NOW)
    assert code == 409 and json.loads(said)["error"].startswith("podium is already working on soups")


def test_post_strip_is_bounded_like_post_run():
    assert podium.answer("POST", "/strip", b"x" * (podium.BODY_LIMIT + 1), "secret", Later(), NOW)[0] == 413


def test_the_strip_page_is_made_with_what_the_panel_says_and_the_whole_now_page_is_not_changed():
    class Saying(Later):
        def listing(self):
            rows = [alive("soups")]
            return rows, json.dumps({"root": "/m", "mailboxes": rows, "skipped": []}), None

        def says(self):
            return says()

    code, _kind, narrow = podium.answer("GET", "/view?t=secret&page=now&strip=1", b"", "secret", Saying(), NOW)
    assert code == 200 and "waiting for you to send the form" in narrow
    whole = podium.answer("GET", "/view?t=secret&page=now", b"", "secret", Saying(), NOW)[2]
    assert "sact" not in whole and "waiting for you to send the form" not in whole


def test_a_panel_with_no_says_makes_the_strip_as_before():
    plain = podium.answer("GET", "/view?t=secret&page=now&strip=1", b"", "secret", Later(), NOW)
    assert plain[0] == 200


# --- the page's script and style ---

SCRIPT = podium.page("x", current="now", token="s", strip=True)


def test_the_page_posts_a_strip_action_to_strip_and_remembers_only_which_project_and_verb_is_asked():
    assert 'post("/strip", {action: {verb: asking.verb, project: asking.project}})' in SCRIPT
    assert "var asking = null;" in SCRIPT
    assert "closest(\"button.sact\")" in SCRIPT and "closest(\"button.askgo\")" in SCRIPT and "closest(\"button.askno\")" in SCRIPT


def test_a_refresh_shows_the_open_question_again_for_the_same_project_wherever_it_now_is_and_gives_back_the_focus():
    assert "function reask()" in SCRIPT
    assert '.ask[data-project="' in SCRIPT and 'CSS.escape(asking.project)' in SCRIPT
    assert "reask();" in SCRIPT.split("function refresh()", 1)[1].split("function post", 1)[0]
    assert "focusKey" in SCRIPT                                  # which button had the focus, put back after the entry is made again


def test_a_question_whose_entry_has_gone_is_dropped_and_a_line_at_the_top_says_nothing_was_sent():
    assert 'id="stripnote"' in SCRIPT
    assert "its session has gone: nothing was sent." in SCRIPT


def test_escape_cancels_the_question():
    assert 'event.key === "Escape"' in SCRIPT


def test_the_full_pages_and_the_strip_share_one_script_and_the_whole_page_has_no_note_line():
    assert 'id="stripnote"' in SCRIPT and 'id="stripnote"' not in podium.page("x", current="now", token="s")


def test_the_symbols_are_big_enough_to_hit_apart_from_each_other_and_the_entry_leaves_them_room():
    css = SCRIPT
    assert re.search(r'body\[data-strip="1"\] \.sl \{[^}]*position: relative', css)
    assert re.search(r'body\[data-strip="1"\] \.sacts \{[^}]*position: absolute[^}]*gap: 6px', css)
    assert re.search(r'\.sact \{[^}]*width: 22px; height: 22px', css)
    assert re.search(r'\.slink \.name \{[^}]*padding-right: 56px', css)
    assert re.search(r'body\[data-strip="1"\] \.ask \{[^}]*overflow-wrap: anywhere', css)
    assert "[hidden]" in css and re.search(r'\.ask\[hidden\] \{ display: none', css)


def test_the_symbols_have_a_visible_focus_for_the_keyboard_and_follow_the_light_and_dark_colours():
    assert re.search(r'\.sact:focus-visible \{[^}]*outline', SCRIPT)
    assert re.search(r'\.sact \{[^}]*color: var\(--ink\)', SCRIPT)


def test_a_long_project_name_wraps_inside_the_window_and_the_question_does_too():
    html = strip([alive("p" * 70 + "-tools")])
    assert 'data-project="' + "p" * 70 + '-tools"' in html
    assert re.search(r'body\[data-strip="1"\] \.slink \{[^}]*overflow-wrap: anywhere', SCRIPT)


def test_nothing_in_the_strip_markup_is_a_link_around_a_button():
    html = strip([alive("soups"), alive("stews")])
    for anchor in re.findall(r"<a .*?</a>", html, re.DOTALL):
        assert "<button" not in anchor


def test_the_symbols_are_not_on_the_whole_now_page():
    from test_podium_now import view
    assert "sact" not in view([alive("soups")])





def test_a_row_conduct_gave_too_few_facts_of_has_no_symbols_and_is_no_fault():
    assert podium.strip_verbs({"mailbox": "soups", "state": "off"}) == []
    assert podium.strip_verbs({}) == []


# --- Request 105: the symbols follow conduct's offers, Shut down rings and waits, and the entry says what is true ---

def offered(row, stop=True, restart=True):
    """The row as an `offers`-giving conduct says it."""
    return dict(row, offers={"stop": {"ok": stop, "why": None if stop else "conduct would send nothing"},
                             "restart": {"ok": restart, "why": None if restart else "conduct would send nothing"}})


def verbs_of(html):
    return re.findall(r'class="sact" data-verb="(\w+)"', html)


def test_the_symbols_are_those_conduct_says_it_would_accept_for_a_session_that_is_only_quiet():
    quiet = alive("soups", state="quiet")
    assert verbs_of(strip([quiet])) == []                                       # what the earlier rule said: conduct was not asked
    assert verbs_of(strip([offered(quiet)])) == ["stop", "restart"]
    assert verbs_of(strip([offered(alive("soups", state="stale"))])) == ["stop", "restart"]


def test_a_feelers_symbols_are_those_conduct_offers():
    assert verbs_of(strip([offered(alive("peep", kind="feeler"))])) == ["stop", "restart"]
    assert verbs_of(strip([offered(alive("peep", kind="feeler"), restart=False)])) == ["stop"]


def test_one_verb_alone_is_drawn_where_conduct_offers_that_one_alone():
    assert verbs_of(strip([offered(alive("soups"), restart=False)])) == ["stop"]
    assert verbs_of(strip([offered(alive("soups"), stop=False)])) == ["restart"]
    assert verbs_of(strip([offered(alive("soups"), stop=False, restart=False)])) == []
    assert 'class="sacts"' not in strip([offered(alive("soups"), stop=False, restart=False)])


def test_what_conduct_offers_is_drawn_for_every_state_and_not_what_podium_would_work_out():
    for state in ("running", "quiet", "stale", "dormant", "handed-over", "off"):
        assert verbs_of(strip([offered(alive("soups", state=state), restart=False)])) == ["stop"]
        assert verbs_of(strip([offered(alive("soups", state=state), stop=False, restart=False)])) == []


def test_a_row_with_offers_null_or_none_falls_back_to_the_earlier_rule():
    assert verbs_of(strip([dict(alive("soups"), offers=None)])) == ["stop", "restart"]
    assert podium.strip_verbs(dict(alive("soups"), offers=None)) == ["stop", "restart"]
    assert podium.strip_verbs(dict(alive("soups", state="quiet"), offers=None)) == []


def test_offers_with_a_missing_or_odd_verb_offer_nothing_for_that_verb():
    assert podium.strip_verbs(dict(alive("soups"), offers={"stop": {"ok": True, "why": None}})) == ["stop"]
    assert podium.strip_verbs(dict(alive("soups"), offers={"stop": "yes", "restart": {"ok": "yes"}})) == []


def test_the_strip_s_shut_down_rings_and_waits_so_it_is_conduct_stop_with_wait_600_and_no_no_ring(panel, popens):
    assert podium.STOP_WAIT == 600
    popens.script = [HOLD]
    code, said = panel.send_later({"verb": "stop", "project": "soups"})
    assert (code, said["command"]) == (202, "conduct stop soups --wait 600")
    assert popens.procs[0].argv == ["/x/conduct", "stop", "soups", "--wait", "600"] and "--no-ring" not in popens.procs[0].argv
    popens.procs[0].release()
    finish(panel)


def test_the_limit_for_a_stop_is_over_its_wait_so_that_a_busy_session_s_handover_is_not_cut_off():
    assert podium.LATER_LIMITS["stop"] > podium.STOP_WAIT + 120


def test_the_projects_page_is_not_changed_it_still_asks_for_no_ring(panel, conduct):
    assert panel.send({"verb": "stop", "project": "soups"})[0] == 200
    assert [c for c in conduct.calls if c[1:2] == ["stop"]] == [["/x/conduct", "stop", "soups", "--no-ring"]]


STOP = ["Sent the Stop message to soups.\n",
        HOLD,
        "Rang soups's session (\"soups · 20 December\", idle): the line was delivered.\n",
        HOLD,
        "soups has handed over.\n"]


def test_a_shut_down_says_asked_to_stop_from_the_sending_and_shut_down_only_after_the_handover(panel, popens):
    popens.script = STOP
    panel.send_later({"verb": "stop", "project": "soups"})
    proc = popens.procs[0]
    assert panel.says()["soups"]["text"] in ("sending the Stop", "asked to stop, waiting up to 10 minutes for the handover")
    assert proc.held.wait(10)
    assert said_now(panel) == "asked to stop, waiting up to 10 minutes for the handover"
    proc.release()
    assert proc.held.wait(10)
    assert said_now(panel) == "asked to stop and rung (the line was delivered), waiting up to 10 minutes for the handover"
    assert panel.says()["soups"]["done"] is False
    proc.release()
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "text": "shut down", "failed": False, "done": True}


def test_a_busy_session_s_ring_is_said_as_queued_behind_its_turn(tmp_path):
    popens = Popens()
    popens.script = ["Sent the Stop message to soups.\n", "Rang soups's session (\"x\", busy): the line is queued behind its turn.\n", HOLD]
    panel = Panel("/x/conduct", {}, Clock(), str(tmp_path / "podium.log"), run=Conduct(), popen=popens)
    panel.send_later({"verb": "stop", "project": "soups"})
    assert popens.procs[0].held.wait(10)
    assert said_now(panel) == "asked to stop and rung (the line is queued behind its turn), waiting up to 10 minutes for the handover"
    popens.procs[0].release()
    panel.idle(10)


def test_a_session_that_had_handed_over_already_is_said_so_and_is_not_a_failure(panel, popens):
    popens.script = ["soups has handed over already: no Stop was sent.\n", "Ended soups's background session abcd1234: the conversation is kept.\n"]
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "text": "shut down", "failed": False, "done": True}
    popens.script = ["soups has handed over already: no Stop was sent.\n"]
    panel.send_later({"verb": "stop", "project": "stews"})
    finish(panel)
    assert panel.says()["stews"] == {"verb": "stop", "text": "had handed over already: nothing was sent", "failed": False, "done": True}


def test_exit_0_with_nothing_sent_is_not_shut_down_it_says_what_conduct_said(panel, popens):
    popens.script = [("Nobody is on duty for soups and 2 sessions are alive in its folder: which to ring is not clear, and no Stop was sent. "
                      "Speak to them in the app first.\n")]
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    found = panel.says()["soups"]
    assert found["failed"] is True and found["done"] is True
    said = ("Nobody is on duty for soups and 2 sessions are alive in its folder: which to ring is not clear, and no Stop was sent. "
            "Speak to them in the app first.")
    assert found["text"] == "nothing was sent: " + said[:140] + "…"          # cut to a few words; the whole of it is in Activity
    assert said in panel.entries[0]["output"]


def test_no_handover_within_the_wait_is_said_as_such_and_is_not_a_success(panel, popens):
    popens.script = ["Sent the Stop message to soups.\n", "Rang soups's session (\"x\", busy): the line is queued behind its turn.\n",
                     "conduct: after 600 seconds, still on duty: soups\n"]
    popens.code = 5
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "text": "asked to stop 10 minutes ago, has not handed over", "failed": True, "done": True}
    assert "still on duty: soups" in panel.entries[0]["output"] and panel.entries[0]["exit"] == 5


def test_a_ring_that_failed_is_said_as_the_stop_sent_and_nobody_told(panel, popens):
    popens.script = ["Sent the Stop message to soups.\n", "soups has handed over.\n",
                     "conduct: soups was not rung: claude is not signed in\n"]
    popens.code = 6
    panel.send_later({"verb": "stop", "project": "soups"})
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "failed": True, "done": True,
                                     "text": "the Stop was sent and nobody was told (exit 6): conduct: soups was not rung: claude is not signed in"}


def test_a_restart_is_said_as_before_and_does_not_borrow_the_stop_s_words(panel, popens):
    popens.script = ["10:00Z Restart of soups, step 1 of 3: stop its session.\n", "Sent the Stop message to soups.\n", HOLD]
    panel.send_later({"verb": "restart", "project": "soups"})
    assert popens.procs[0].held.wait(10)
    assert said_now(panel) == "stopping, waiting for the handover"
    popens.procs[0].release()
    finish(panel)


def test_a_shut_down_whose_entry_has_gone_when_the_handover_comes_is_still_said_under_just_now():
    html = strip([], says=says("soups", "stop", "shut down", done=True))
    assert '<li class="said" data-project="soups">soups: shut down. Its session has gone.</li>' in html


def test_a_podium_that_was_stopped_during_the_wait_has_nothing_to_say_when_it_is_started_again(conduct, popens, clock, tmp_path):
    again = Panel("/x/conduct", {"HOME": "/h"}, clock, str(tmp_path / "again.log"), run=conduct, popen=popens)
    assert again.says() == {} and "says" not in strip([alive("soups")])


def test_the_question_for_a_shut_down_says_it_is_rung_and_how_long_podium_waits():
    html = strip([alive("soups")])
    assert "rung if it is not watching its mail" in ask_text(html, "soups", "stop") and "waits up to 10 minutes" in ask_text(html, "soups", "stop")
    assert "rung" not in ask_text(html, "soups", "restart")




# --- Request 106: when an action was sent, for the minutes on its card ---

def test_what_an_action_says_carries_when_it_was_sent_and_keeps_it_through_its_steps_and_its_end(panel, popens, clock):
    popens.script = ["Sent the Stop message to soups.\n", HOLD, "Rang soups's session: the line was delivered.\n", HOLD, "soups has handed over.\n"]
    panel.send_later({"verb": "stop", "project": "soups"})
    proc = popens.procs[0]
    assert proc.held.wait(10)
    assert panel.says()["soups"]["since"] == "2026-10-18T09:40:05Z"
    clock.now = NOW + datetime.timedelta(minutes=2)
    proc.release()
    assert proc.held.wait(10)
    assert "rung" in said_now(panel) and panel.says()["soups"]["since"] == "2026-10-18T09:40:05Z"          # a step does not start the clock again
    clock.now = NOW + datetime.timedelta(minutes=3)
    proc.release()
    finish(panel)
    assert panel.says()["soups"] == {"verb": "stop", "text": "shut down", "failed": False, "done": True}          # the time of sending goes with the end


def test_a_new_action_on_the_project_has_its_own_time_of_sending(panel, popens, clock):
    popens.code, popens.script = 5, [HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    assert panel.says()["soups"]["since"] == "2026-10-18T09:40:05Z"
    popens.procs[0].release()
    finish(panel)
    clock.now = NOW + datetime.timedelta(minutes=30)
    popens.code, popens.script = 0, [HOLD]
    panel.send_later({"verb": "restart", "project": "soups"})
    assert panel.says()["soups"]["since"] == "2026-10-18T10:10:05Z"
    popens.procs[1].release()
    finish(panel)
