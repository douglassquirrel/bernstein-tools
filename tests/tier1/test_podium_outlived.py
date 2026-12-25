"""A Shut down or Restart that the strip started goes on when podium is stopped (gardener's Request 61, G, p4): what the log says when it begins,
what podium says when it is stopped, and what it does with what an earlier podium left. conduct is a stand-in, never run; names are invented."""

import json
import os
import subprocess
import threading

import pytest
from test_podium_strip_actions import HOLD, Clock, Conduct, Panel, Popens, finish

from bernstein import podium

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")
AT = "2026-10-18T09:40:05Z"
PS = "/bin/ps"


@pytest.fixture
def popens():
    return Popens()


@pytest.fixture
def conduct():
    return Conduct()


@pytest.fixture
def panel(conduct, popens, tmp_path):
    return Panel("/x y/conduct", {"HOME": "/h"}, Clock(), str(tmp_path / "state" / "podium.log"), run=conduct, popen=popens)


def state(panel):
    folder = os.path.dirname(panel.log_path)
    return sorted(n for n in os.listdir(folder) if n != "podium.log") if os.path.isdir(folder) else []


def log_of(panel):
    with open(panel.log_path, encoding="utf-8") as f:
        return f.read()


@pytest.mark.parametrize("verb, command", [("stop", "conduct stop soups --wait 600"), ("restart", "conduct restart soups")])
def test_the_log_says_at_once_that_it_has_begun_and_with_which_process_and_the_file_goes_when_it_ends(panel, popens, verb, command):
    popens.script = [HOLD]
    panel.send_later({"verb": verb, "project": "soups"})
    assert popens.procs[0].held.wait(10)
    assert log_of(panel) == f"{AT}  {command}  (begun, process 4000)\n"
    assert len(state(panel)) == 1 and popens.procs[0].kwargs["start_new_session"] is True
    popens.procs[0].release()
    finish(panel)
    assert state(panel) == [] and log_of(panel).splitlines()[1] == f"{AT}  {command}  (exit 0)"


def test_where_its_output_cannot_be_kept_nothing_is_run_and_the_entry_says_so(popens, tmp_path):
    (tmp_path / "state").write_text("not a folder")
    panel = Panel("/x/conduct", {}, Clock(), str(tmp_path / "state" / "podium.log"), run=Conduct(), popen=popens)
    panel.send_later({"verb": "restart", "project": "soups"})
    finish(panel)
    said = panel.says()["soups"]
    assert len(popens.procs) == 0 and said["failed"] is True and said["text"].startswith("restart failed: nothing was run: what conduct prints is kept in")


@waiting
def test_a_cancel_is_not_broken_off_with_podium_either_for_it_is_started_as_they_are(panel, popens):
    seen, start = [], popens.start

    def watched(argv, kwargs):
        seen.append((argv, kwargs))
        return start(argv, kwargs)
    popens.start = watched

    def cancel(argv):
        popens.procs[0].code = -15
        popens.procs[0].release()
        return subprocess.CompletedProcess(argv, 0, "Ended conduct stop soups (process 4000).\n", "")
    popens.cancel = cancel
    popens.script = [HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    assert popens.procs[0].held.wait(10)
    panel.send_later({"verb": "cancel", "project": "soups"})
    finish(panel)
    _stop, (argv, kwargs) = seen
    assert argv == ["/x y/conduct", "cancel", "soups"] and kwargs["start_new_session"] is True and kwargs["stdout"] >= 0
    assert state(panel) == [] and "  Ended conduct stop soups (process 4000).\n" in log_of(panel)


# --- when podium is stopped ---

def test_stopped_podium_names_what_goes_on_without_it_and_how_to_end_it(panel, popens):
    popens.script = [HOLD]
    panel.send_later({"verb": "stop", "project": "stews"})
    assert popens.procs[0].held.wait(10)
    popens.script = ["10:00Z Restart of pies-tools, step 1 of 3: stop its session\n", HOLD]
    panel.send_later({"verb": "restart", "project": "pies-tools"})
    assert popens.procs[1].held.wait(10)
    popens.script = ["10:00Z Restart of soups, step 2 of 3: start the next\n", HOLD]
    panel.send_later({"verb": "restart", "project": "soups"})
    assert popens.procs[2].held.wait(10)
    popens.script = [HOLD]
    panel.send_later({"verb": "ask-restart", "project": "roost"})
    assert popens.procs[3].held.wait(10)
    assert panel.going_on() == [
        "Still under way, and goes on without podium: Restart of pies-tools (process 4001). To end it: '/x y/conduct' cancel pies-tools\n",
        "Still under way, and goes on without podium: Restart of roost (process 4003). It only waits to see roost restart itself.\n",
        "Still under way, and goes on without podium: Restart of soups (process 4002). Its session has handed over: there is nothing to cancel.\n",
        "Still under way, and goes on without podium: Shut down of stews (process 4000). To end it: '/x y/conduct' cancel stews\n"]
    panel.cancelling.add("stews")
    assert panel.going_on()[3] == ("Still under way, and goes on without podium: Shut down of stews (process 4000). It is being cancelled; to do it again: "
                                   "'/x y/conduct' cancel stews\n")
    panel.cancelling.clear()
    for proc in popens.procs:
        proc.release()
    finish(panel)
    assert panel.going_on() == []


@waiting
def test_one_stopped_before_its_conduct_is_known_to_run_is_named_too(panel, popens):
    asked, go, start = threading.Event(), threading.Event(), popens.start

    def slow(argv, kwargs):
        asked.set()
        go.wait(10)
        return start(argv, kwargs)
    popens.start = slow
    podium.Panel.send_later(panel, {"verb": "restart", "project": "soups"})
    assert asked.wait(10)
    assert panel.going_on() == [("Just being started as podium stopped: Restart of soups. Whether it goes on is not known: look in the project. To "
                                "end it: '/x y/conduct' cancel soups\n")]
    go.set()
    finish(panel)
    assert panel.going_on() == []


@waiting
def test_a_conductors_restart_not_yet_sent_when_podium_stops_is_said_not_to_count(panel, popens):
    popens.script = [HOLD, "Sent the Restart message to roost: 2026-10-18-0940-podium-x\n", HOLD]
    panel.send_later({"verb": "ask-restart", "project": "roost"})
    assert popens.procs[0].held.wait(10)
    assert panel.going_on() == [("Still under way, and goes on without podium: Restart of roost (process 4000). Its message was not sent yet, and "
                                "roost will not act on one sent now: ask again when podium runs.\n")]
    popens.procs[0].release()
    assert popens.procs[0].held.wait(10)
    assert "It only waits to see roost restart itself." in panel.going_on()[0]
    popens.procs[0].release()
    finish(panel)


# --- what an earlier podium left ---

def left_over(panel, popens, printed=("Restart of soups, step 1 of 3: stop its session\n", "conduct: it went wrong\n")):
    """A run whose podium is gone, its file still there; the file's name."""
    folder = os.path.dirname(panel.log_path)
    os.makedirs(folder)
    first = {"podium": "what a conduct that podium started prints", "argv": ["restart", "soups"], "begun": "2026-10-18T08:00:00Z", "process": 4321}
    with open(os.path.join(folder, "podium-run-abc.txt"), "w", encoding="utf-8") as f:
        f.write(json.dumps(first) + "\n" + "".join(printed))
    return "podium-run-abc.txt"


def processes(panel, text, code=0):
    """Make the stand-in for ps print this; the calls made of it."""
    calls = []

    def ps(argv, **kwargs):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, code, text, "")
    panel.run = ps
    return calls


def test_what_a_run_that_has_ended_printed_goes_to_the_log_and_its_file_is_cleared(panel, popens):
    left_over(panel, popens)
    calls = processes(panel, "    1 /sbin/launchd\n")
    panel.clear_left(PS)
    assert calls == [[PS, "-axo", "pid=,command="]] and state(panel) == []
    assert log_of(panel) == (f"{AT}  conduct restart soups  (begun 2026-10-18T08:00:00Z, ended after podium was stopped: its exit is not known)\n"
                             "  Restart of soups, step 1 of 3: stop its session\n  conduct: it went wrong\n")
    assert panel.entries == []                          # Activity is what this podium has run


@pytest.mark.parametrize("listing, code", [("  4321 /usr/bin/python3 /x y/conduct restart soups\n", 0), ("", 1)])
def test_one_that_still_runs_or_may_is_left_alone(panel, popens, listing, code):
    name = left_over(panel, popens)
    processes(panel, listing, code)
    panel.clear_left(PS)
    assert state(panel) == [name] and not os.path.exists(panel.log_path)


def test_what_cannot_be_put_in_the_log_is_not_cleared(panel, popens):
    name = left_over(panel, popens)
    os.mkdir(panel.log_path)
    processes(panel, "    1 /sbin/launchd\n")
    panel.clear_left(PS)
    assert state(panel) == [name]


def test_a_file_that_is_not_podiums_is_never_touched_and_with_none_left_the_processes_are_not_listed(panel):
    os.makedirs(os.path.dirname(panel.log_path))
    with open(os.path.join(os.path.dirname(panel.log_path), "podium-run-mine.txt"), "w", encoding="utf-8") as f:
        f.write("my own notes\n")
    calls = processes(panel, "")
    panel.clear_left(PS)
    assert state(panel) == ["podium-run-mine.txt"] and calls == []


@waiting
def test_one_that_goes_while_the_processes_are_listed_is_no_fault_and_the_next_is_still_cleared(panel, popens):
    folder, name = os.path.dirname(panel.log_path), left_over(panel, popens)
    with open(os.path.join(folder, name), encoding="utf-8") as f, open(os.path.join(folder, "podium-run-later.txt"), "w", encoding="utf-8") as g:
        g.write(f.read())

    def ps(argv, **kwargs):
        os.unlink(os.path.join(folder, name))
        return subprocess.CompletedProcess(argv, 0, "    1 /sbin/launchd\n", "")
    panel.run = ps
    panel.clear_left(PS)
    assert state(panel) == [] and log_of(panel).count("ended after podium was stopped") == 1


@waiting
def test_one_that_another_podium_is_still_reading_is_left_to_it(panel, popens):
    popens.script = [HOLD]
    panel.send_later({"verb": "restart", "project": "soups"})
    assert popens.procs[0].held.wait(10)
    before, listed = log_of(panel), panel.run
    processes(panel, "    1 /sbin/launchd\n")                  # its conduct has ended, and that podium has not recorded it yet
    panel.clear_left(PS)
    assert len(state(panel)) == 1 and log_of(panel) == before
    panel.run = listed
    popens.procs[0].release()
    finish(panel)
    assert state(panel) == []


@waiting
def test_one_that_podium_did_not_live_to_see_begun_is_not_said_to_have_run(panel, popens):
    path = os.path.join(os.path.dirname(panel.log_path), left_over(panel, popens, printed=()))
    with open(path, encoding="utf-8") as f:
        held = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write(held.replace("4321", "null"))
    processes(panel, "    1 /sbin/launchd\n")
    panel.clear_left(PS)
    assert log_of(panel) == f"{AT}  conduct restart soups  (podium was stopped as it began it, 2026-10-18T08:00:00Z: whether it ran is not known)\n"
    assert state(panel) == []
