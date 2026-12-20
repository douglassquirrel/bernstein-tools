"""podium's strip actions through the real server, the real Popen and the conduct stand-in (Request 104, PLAN.md "`podium`'s strip: Stop and
Restart on each entry"): a POST to /strip answers 202 at once, runs the one conduct verb for that project and nothing else, and what it did
is in Activity and the log. No real session is stopped or restarted."""

import os
import time

import pytest
from test_podium import RAW, acted, get, post, serving


def until(check, seconds=10):
    """Wait, a little at a time, for a thread of podium's to have done what it does; the stand-in conduct takes a few milliseconds."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        found = check()
        if found:
            return found
        time.sleep(0.01)
    return check()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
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
        assert f.read() == ("2026-10-18T09:40:00Z  conduct stop lone-tools --wait 600  (exit 0)\n"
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
