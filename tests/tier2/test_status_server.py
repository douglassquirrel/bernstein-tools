"""conduct status --json --server: the rented server's state and its card's queue, with no AWS key (PLAN.md, "The server's
state and the card's queue, steps 2 and 3", Settled 194). server-tools' commands are stand-ins; all is invented."""

import json
import os

from conftest import NOW
from test_conduct_live_verbs import claws

EPOCH = NOW.timestamp()
STATE = {"server": "aws", "state": "running", "since": "2026-10-17T06:35:55Z", "minutes": 1624, "cost": 190.73,
         "currency": "EUR", "read": "2026-10-18T09:35:32Z"}
QUEUE = {"reservation": None, "running": {"id": 241, "who": "soups-tools", "name": "s", "started": EPOCH - 600},
         "waiting": [{"id": 244, "who": "stews-tools", "name": "a", "started": None},
                     {"id": 245, "who": "soups-tools", "name": "b", "started": None}],
         "ended": [], "reservations_waiting": [], "memory": None, "stop_after": None}


def set_up(world, state=STATE):
    settings = os.path.join(world.home, "servers", "servers.conf")
    os.makedirs(os.path.dirname(settings))
    if state is not None:
        with open(os.path.join(os.path.dirname(settings), "aws-server-state-aws.json"), "w") as f:
            json.dump(state, f)
    world.write_conf(f"SERVER_TOOLS={world.bin}\nSERVER_SETTINGS={settings}\n")
    return settings


def status(world, *more):
    code, out, err = world.conduct("status", "--json", *more)
    assert (code, err) == (0, "")
    said = json.loads(out)
    return said, {r["mailbox"]: r for r in said["mailboxes"]}


def server_calls(world):
    return [c for c in world.calls() if c["prog"] in ("server-up", "server-card")]


def test_an_up_server_is_said_with_its_state_file_and_queue_and_each_projects_places(world):
    claws(world)
    settings = set_up(world)
    world.server(up={"server": "aws", "state": "up", "up_seconds": 97189}, card=QUEUE)
    said, rows = status(world, "--server")
    found = said["server"]
    assert (found["set_up"], found["asked"], found["up"]["up_seconds"], found["state"]) == (
        True, "2026-10-18T09:40:00Z", 97189, STATE)
    assert found["queue"]["running"] == {"id": 241, "who": "soups-tools", "name": "s", "started": "2026-10-18T09:30:00Z"}
    assert (found["up_why"], found["state_why"], found["queue_why"]) == (None, None, None)
    assert rows["soups-tools"]["card_places"] == [{"job": 241, "place": 0}, {"job": 245, "place": 2}]
    assert rows["stews-tools"]["card_places"] == [{"job": 244, "place": 1}]
    assert [(c["prog"], c["args"], c["settings"]) for c in server_calls(world)] == [
        ("server-up", ["--json"], settings), ("server-card", ["status", "--json"], settings)]


def test_a_server_not_answering_has_no_queue_asked_and_null_places(world):
    claws(world)
    set_up(world, dict(STATE, state="stopped", since=None, minutes=None, cost=None))
    world.server(up={"server": "aws", "state": "not answering"}, up_exit=143)
    said, rows = status(world, "--server")
    assert said["server"]["up"]["state"] == "not answering" and said["server"]["state"]["state"] == "stopped"
    assert (said["server"]["queue"], said["server"]["queue_why"]) == (None, "the server is not up")
    assert rows["soups-tools"]["card_places"] is None
    assert [c["prog"] for c in server_calls(world)] == ["server-up"]


def test_not_set_up_runs_nothing_of_server_tools(world):
    claws(world)
    said, rows = status(world, "--server")
    assert said["server"]["set_up"] is False and rows["soups-tools"]["card_places"] is None
    assert server_calls(world) == []


def test_without_server_nothing_of_the_server_is_asked_or_said(world):
    claws(world)
    set_up(world)
    world.server(up={"server": "aws", "state": "up", "up_seconds": 5}, card=QUEUE)
    said, rows = status(world)
    assert "server" not in said and "card_places" not in rows["soups-tools"]
    assert server_calls(world) == []


def test_a_part_that_fails_is_said_and_status_goes_on(world):
    claws(world)
    set_up(world, None)
    world.server(up={"server": "aws", "state": "up", "up_seconds": 5}, card="not json")
    said, _rows = status(world, "--server")
    assert said["server"]["state_why"].startswith("there is no ") and said["server"]["state_why"].endswith(
        "aws-server-state-aws.json")
    assert said["server"]["queue_why"] == "server-card status --json did not print the expected JSON"


def test_server_without_json_is_refused(world):
    claws(world)
    code, out, err = world.conduct("status", "--server")
    assert (code, out) == (2, "")
    assert err == "conduct: --server goes with --json (conduct status --json --server)\n"
