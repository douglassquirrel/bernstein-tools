"""A Shut down or Restart that the strip started goes on when podium is stopped (gardener's Request 61, G, p4): what the log says when it begins,
what podium says when it is stopped, and what it does with what an earlier podium left. conduct is a stand-in, never run; names are invented."""

import json
import os

import pytest
from test_podium_strip_actions import HOLD, Clock, Conduct, Popens, finish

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
    return podium.Panel("/x y/conduct", {"HOME": "/h"}, Clock(), str(tmp_path / "state" / "podium.log"), run=conduct, popen=popens)


def state(panel):
    folder = os.path.dirname(panel.log_path)
    return sorted(n for n in os.listdir(folder) if n != "podium.log") if os.path.isdir(folder) else []


def log_of(panel):
    with open(panel.log_path, encoding="utf-8") as f:
        return f.read()


@waiting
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


@waiting
def test_where_its_output_cannot_be_kept_nothing_is_run_and_the_entry_says_so(popens, tmp_path):
    (tmp_path / "state").write_text("not a folder")
    panel = podium.Panel("/x/conduct", {}, Clock(), str(tmp_path / "state" / "podium.log"), run=Conduct(), popen=popens)
    panel.send_later({"verb": "restart", "project": "soups"})
    finish(panel)
    said = panel.says()["soups"]
    assert len(popens.procs) == 0 and said["failed"] is True and said["text"].startswith("restart failed: nothing was run: what conduct prints is kept in")


@waiting
def test_a_cancel_is_not_broken_off_with_podium_either(panel, popens):
    seen = []

    def ordinary(argv, **kwargs):
        if argv[1] == "cancel":
            seen.append(kwargs.get("start_new_session"))
            popens.procs[0].code = -15
            popens.procs[0].release()
        return Conduct()(argv, **kwargs)
    panel.run = ordinary
    popens.script = [HOLD]
    panel.send_later({"verb": "stop", "project": "soups"})
    assert popens.procs[0].held.wait(10)
    panel.send_later({"verb": "cancel", "project": "soups"})
    finish(panel)
    assert seen == [True]


# --- when podium is stopped ---

@waiting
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
        import subprocess
        calls.append(argv)
        return subprocess.CompletedProcess(argv, code, text, "")
    panel.run = ps
    return calls


@waiting
def test_what_a_run_that_has_ended_printed_goes_to_the_log_and_its_file_is_cleared(panel, popens):
    left_over(panel, popens)
    calls = processes(panel, "    1 /sbin/launchd\n")
    panel.clear_left(PS)
    assert calls == [[PS, "-axo", "pid=,command="]] and state(panel) == []
    assert log_of(panel) == (f"{AT}  conduct restart soups  (begun 2026-10-18T08:00:00Z, ended after podium was stopped: its exit is not known)\n"
                             "  Restart of soups, step 1 of 3: stop its session\n  conduct: it went wrong\n")
    assert panel.entries == []                          # Activity is what this podium has run


@waiting
@pytest.mark.parametrize("listing, code", [("  4321 /usr/bin/python3 /x y/conduct restart soups\n", 0), ("", 1)])
def test_one_that_still_runs_or_may_is_left_alone(panel, popens, listing, code):
    name = left_over(panel, popens)
    processes(panel, listing, code)
    panel.clear_left(PS)
    assert state(panel) == [name] and not os.path.exists(panel.log_path)


@waiting
def test_what_cannot_be_put_in_the_log_is_not_cleared(panel, popens):
    name = left_over(panel, popens)
    os.mkdir(panel.log_path)
    processes(panel, "    1 /sbin/launchd\n")
    panel.clear_left(PS)
    assert state(panel) == [name]


@waiting
def test_a_file_that_is_not_podiums_is_never_touched_and_with_none_left_the_processes_are_not_listed(panel):
    os.makedirs(os.path.dirname(panel.log_path))
    with open(os.path.join(os.path.dirname(panel.log_path), "podium-run-mine.txt"), "w", encoding="utf-8") as f:
        f.write("my own notes\n")
    calls = processes(panel, "")
    panel.clear_left(PS)
    assert state(panel) == ["podium-run-mine.txt"] and calls == []
