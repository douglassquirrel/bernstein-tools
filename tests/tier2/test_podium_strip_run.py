"""podium's strip actions through the real server, the real Popen and the conduct stand-in (Request 104, PLAN.md "`podium`'s strip: Stop and
Restart on each entry"): a POST to /strip answers 202 at once, runs the one conduct verb for that project and nothing else, and what it did
is in Activity and the log. No real session is stopped or restarted."""

import functools
import json
import os
import re
import shlex
import subprocess
import threading
import time

import pytest
from test_podium import RAW, acted, get, post, serving

from bernstein import podium


def until(check, seconds=10):
    """Wait, a little at a time, for a thread of podium's to have done what it does; the stand-in conduct takes a few milliseconds."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        found = check()
        if found:
            return found
        time.sleep(0.01)
    return check()


def test_a_shut_down_from_the_strip_is_answered_at_once_runs_conduct_stop_for_the_project_and_is_logged(world):
    world.status(RAW)
    log = os.path.join(world.home, ".bernstein", "podium.log")
    got = {}

    def talk(base):
        got["post"] = post(base + "/strip", t="tok-en", action={"verb": "stop", "project": "lone-tools"})
        got["activity"] = until(lambda: "conduct stop lone-tools --wait 600" in get(base + "/view?t=tok-en&page=activity")[2])
        got["strip"] = get(base + "/view?t=tok-en&page=now&strip=1")[2]

    assert serving(world, talk) == (0, "")
    code, said = got["post"]
    assert code == 202 and said["started"] == "stop" and said["command"] == "conduct stop lone-tools --wait 600"
    assert got["activity"] is True
    assert acted(world) == [["stop", "lone-tools", "--wait", "600"]]
    with open(log, encoding="utf-8") as f:
        assert re.sub("process [0-9]+", "process N", f.read()) == (
                            "2026-10-18T09:40:00Z  conduct stop lone-tools --wait 600  (begun, process N)\n"
                            "2026-10-18T09:40:00Z  conduct stop lone-tools --wait 600  (exit 0)\n"
                            "  conduct stub: stop lone-tools\n")
    assert 'class="strip"' in got["strip"]
    assert "lone-tools: nothing was sent: conduct stub: stop lone-tools. Its session has gone" in got["strip"]     # exit 0 and no handover is not shut down


def test_a_restart_from_the_strip_runs_conduct_restart_and_not_a_stop(world):
    world.status(RAW)

    def talk(base):
        assert post(base + "/strip", t="tok-en", action={"verb": "restart", "project": "lone-tools"})[0] == 202
        assert until(lambda: "conduct restart lone-tools" in get(base + "/view?t=tok-en&page=activity")[2])

    assert serving(world, talk) == (0, "")
    assert acted(world) == [["restart", "lone-tools"]]


def test_the_projects_page_can_not_send_a_restart_and_a_post_without_the_token_does_nothing(world):
    world.status(RAW)
    got = {}

    def talk(base):
        got["run"] = post(base + "/run", t="tok-en", action={"verb": "restart", "project": "lone-tools"})
        got["bare"] = post(base + "/strip", action={"verb": "stop", "project": "lone-tools"})
        got["wrong"] = post(base + "/strip", t="nope", action={"verb": "stop", "project": "lone-tools"})
        got["other"] = post(base + "/strip", t="tok-en", action={"verb": "stop", "project": "bernstein"})

    assert serving(world, talk) == (0, "")
    assert got["run"] == (400, {"error": "podium sends a restart from the strip only"})
    assert got["bare"][0] == 403 and got["wrong"][0] == 403
    assert got["other"][0] == 400
    assert acted(world) == []


def test_a_strip_action_is_never_given_to_a_shell_a_name_with_quotes_is_refused_as_not_in_the_listing(world):
    world.status(RAW)
    got = {}

    def talk(base):
        got["post"] = post(base + "/strip", t="tok-en", action={"verb": "stop", "project": "x'; touch /tmp/oops #"})

    assert serving(world, talk) == (0, "")
    assert got["post"][0] == 400 and acted(world) == []
    assert "is not a mailbox in the listing podium last showed" in got["post"][1]["error"]


# --- podium stopped meanwhile (gardener's Request 61, G, p4) ---

class Held:
    """A conduct that prints nothing and runs until the test lets it end; it stands in for subprocess.Popen."""

    pid, returncode = 4321, 0

    def __init__(self, over, argv, **kwargs):
        self.over = over

    def wait(self, timeout=None):
        if not self.over.wait(timeout):
            raise subprocess.TimeoutExpired("conduct", timeout)
        return 0


def test_stopped_with_a_restart_under_way_podium_says_that_it_goes_on_and_how_to_end_it(world, monkeypatch):
    world.status(RAW)
    over, panels = threading.Event(), []

    def panel(*args, **how):
        panels.append(made(*args, popen=functools.partial(Held, over), **how))
        return panels[0]
    made = podium.Panel
    monkeypatch.setattr(podium, "Panel", panel)

    def serve(server):
        panels[0].send_later({"verb": "restart", "project": "lone-tools"})
        assert until(lambda: "(process 4321)" in "".join(panels[0].going_on()))
        raise KeyboardInterrupt
    try:
        code, out, err = world.podium("--port", "0", "--no-open", serve=serve)
    finally:
        over.set()
        panels[0].idle(10)
    assert (code, err) == (0, "") and out.endswith(
        "podium stopped.\nStill under way, and goes on without podium: Restart of lone-tools (process 4321). "
        f"To end it: {shlex.quote(os.path.join(world.bin, 'conduct'))} cancel lone-tools\n")


def test_at_its_next_start_podium_logs_and_clears_what_a_run_that_has_ended_left_and_leaves_one_that_runs(world):
    folder = os.path.join(world.home, ".bernstein")
    os.makedirs(folder, exist_ok=True)
    for name, process in (("podium-run-a.txt", 4321), ("podium-run-b.txt", 4322)):
        first = {"podium": "what a conduct that podium started prints", "argv": ["stop", "lone-tools", "--wait", "600"],
                 "begun": "2026-10-18T09:00:00Z", "process": process}
        with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
            f.write(json.dumps(first) + "\nlone-tools has handed over.\n")
    world.processes(f" {os.getpid()} /usr/bin/python3 podium\n 4322 /usr/bin/python3 /x/conduct stop lone-tools --wait 600\n")
    assert world.podium("--port", "0", "--no-open")[0] == 0
    assert sorted(n for n in os.listdir(folder) if n.startswith("podium")) == ["podium-run-b.txt", "podium.log"]
    with open(os.path.join(folder, "podium.log"), encoding="utf-8") as f:
        assert f.read() == ("2026-10-18T09:40:00Z  conduct stop lone-tools --wait 600  (begun 2026-10-18T09:00:00Z, ended after podium was "
                            "stopped: its exit is not known)\n  lone-tools has handed over.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_names_what_goes_on_from_before_and_a_fault_in_looking_does_not_keep_podium_from_serving(world, monkeypatch):
    monkeypatch.setattr(podium.Panel, "clear_left", lambda self, ps: ["Still under way from before.\n"])
    code, out, err = world.podium("--port", "0", "--no-open")
    assert (code, err) == (0, "") and out.endswith("stop it with Ctrl-C.\nStill under way from before.\npodium stopped.\n")

    def fault(self, ps):
        raise RuntimeError("nobody expected it")
    monkeypatch.setattr(podium.Panel, "clear_left", fault)
    code, out, err = world.podium("--port", "0", "--no-open")
    assert code == 0 and "podium is serving at" in out
    assert err == ("podium: what was under way when podium was last stopped could not be looked at (RuntimeError: nobody expected it): "
                   "serving all the same\n")
