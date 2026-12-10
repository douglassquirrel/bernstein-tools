"""conduct status --json says which projects wait on the card or the server, from the Mac's own processes (PLAN.md, "Waits
on the card or the server, step 1", Settled 191). Sessions, processes and jobs are invented."""

import json
import os

from test_conduct_live import listed
from test_conduct_live_verbs import claws

PS = "pid=,ppid=,etime=,command="


def rows(world):
    code, out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "")
    said = json.loads(out)
    return {r["mailbox"]: r for r in said["mailboxes"]}, said


def test_a_wait_started_by_a_projects_live_session_is_on_its_row(world):
    soups, _stews = claws(world, soups="fresh")
    world.live([listed(soups, pid=4242)])
    world.processes("    1     0 9-00:00:00 /sbin/launchd\n 4242     1 03:00:00 claude\n"
                    " 4300  4242 28:00 /bin/zsh -c /x/server-card wait 241\n"
                    " 4301  4300 28:00 /usr/bin/python3 /x/server-card wait 241\n")
    by, said = rows(world)
    assert by["soups-tools"]["server_waits"] == [
        {"what": "card", "job": 241, "tool": "server-card wait", "pid": 4300, "since": "2026-10-18T09:12:00Z"}]
    assert by["stews-tools"]["server_waits"] == []
    assert said["server_waits_listing"] == {"read": True, "why": None}


def test_a_wait_naming_a_mailbox_with_who_is_on_its_row_with_no_session_alive(world):
    claws(world)
    world.processes("  500     1 10:00 /x/server-card run --who stews-tools --name s --limit 1h -- make\n"
                    "  501     1 10:00 /x/server-card run --who pies --name p --limit 1h -- bake\n")
    by, _said = rows(world)
    assert by["stews-tools"]["server_waits"] == [
        {"what": "card", "job": None, "tool": "server-card run", "pid": 500, "since": "2026-10-18T09:30:00Z"}]
    assert by["soups-tools"]["server_waits"] == []


def test_a_process_listing_that_cannot_be_read_gives_null_waits_and_says_why_and_status_goes_on(world):
    claws(world)
    world.fail("ps")
    by, said = rows(world)
    assert by["soups-tools"]["server_waits"] is None and by["stews-tools"]["server_waits"] is None
    assert said["server_waits_listing"] == {
        "read": False, "why": f"{os.path.join(world.bin, 'ps')} -axo {PS} failed (exit 1)"}


def test_ps_is_run_once_with_its_fields_for_json_and_never_for_the_text_form(world):
    claws(world)
    rows(world)
    assert [c["args"] for c in world.calls() if c["prog"] == "ps"] == [["-axo", PS]]
    world.conduct("status")
    assert len([c for c in world.calls() if c["prog"] == "ps"]) == 1


def test_no_server_tools_command_is_ever_run(world):
    claws(world)
    world.processes("  500     1 10:00 /x/server-card run --who stews-tools -- make\n")
    rows(world)
    assert {c["prog"] for c in world.calls()} == {"lobster-mail", "claude", "ps"}
