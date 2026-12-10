"""The server's state and the card's queue, read for podium with no AWS key (PLAN.md, "The server's state and the card's
queue, steps 2 and 3", Settled 194). server-tools' commands are stood in for; every name, time and job is invented."""

import datetime
import json
import os
import subprocess

import pytest

from bernstein import server

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)
EPOCH = NOW.timestamp()          # card's times are seconds since 1970
TOOLS, SETTINGS = "/srv tools/server-tools", "/s/servers.conf"


class Ran:
    """A stand-in for subprocess.run: what each program prints and exits with, by its last part; what it was given."""

    def __init__(self, answers=None, raises=None):
        self.answers, self.raises, self.calls = answers or {}, raises or {}, []

    def __call__(self, argv, **how):
        self.calls.append((argv, how))
        name = os.path.basename(argv[0])
        if name in self.raises:
            raise self.raises[name]
        out, code = self.answers.get(name, ("", 0))
        return subprocess.CompletedProcess(argv, code, out, "words of its own\n")


def up(state="up", code=0, **more):
    return json.dumps(dict({"server": "aws", "state": state}, **more)), code


JOB = {"id": 241, "who": "soups", "name": "scene 3", "state": "running", "started": EPOCH - 600, "limit": 2700}
WAITING = [{"id": 244, "who": "stews", "name": "a", "state": "waiting", "started": None},
           {"id": 245, "who": "soups", "name": "b", "state": "waiting", "started": None}]


def queue(running=JOB, waiting=WAITING, ended=(), reservation=None):
    return json.dumps({"reservation": reservation, "running": running, "waiting": list(waiting), "ended": list(ended),
                       "reservations_waiting": [], "memory": None, "stop_after": None}), 0


# --- server-up ---

def test_server_up_is_run_with_the_settings_named_and_a_limit_and_its_json_kept():
    ran = Ran({"server-up": up(up_seconds=97189)})
    assert server.ask_up(TOOLS, SETTINGS, {"PATH": "/p"}, ran) == (
        {"server": "aws", "state": "up", "up_seconds": 97189}, None)
    (argv, how), = ran.calls
    assert argv == [os.path.join(TOOLS, "server-up"), "--json"]
    assert how["env"] == {"PATH": "/p", "SERVER_TOOLS_SETTINGS": SETTINGS} and how["timeout"] == 20


@pytest.mark.parametrize("answer", [up("not answering", 143), up("not set up", 140, why="no such file"),
                                    up("not set up", 142, why="key")])
def test_not_answering_and_not_set_up_are_answers_not_faults(answer):
    assert server.ask_up(TOOLS, SETTINGS, {}, Ran({"server-up": answer}))[0] == json.loads(answer[0])


@pytest.mark.parametrize("ran, why", [
    (Ran({"server-up": ("", 2)}), "server-up --json failed (exit 2)"),
    (Ran({"server-up": ("not json", 0)}), "server-up --json did not print the expected JSON"),
    (Ran({"server-up": ('{"server": "aws"}', 0)}), "server-up --json did not print the expected JSON"),
    (Ran({"server-up": ("[1]", 0)}), "server-up --json did not print the expected JSON"),
    (Ran(raises={"server-up": FileNotFoundError(2, "No such file")}), f"{TOOLS}/server-up was not found"),
    (Ran(raises={"server-up": PermissionError(13, "Permission denied")}),
     f"{TOOLS}/server-up could not be run (Permission denied)"),
    (Ran(raises={"server-up": subprocess.TimeoutExpired(["x"], 20)}), "server-up --json gave no answer in 20 seconds"),
])
def test_a_server_up_that_cannot_be_read_says_why(ran, why):
    assert server.ask_up(TOOLS, SETTINGS, {}, ran) == (None, why)


# --- the state file ---

STATE = {"server": "aws", "state": "running", "since": "2026-10-17T06:35:55Z", "minutes": 1624, "cost": 190.73,
         "currency": "EUR", "read": "2026-10-18T09:35:32Z"}


def test_the_state_file_beside_the_settings_is_read_by_the_servers_name(tmp_path):
    settings = tmp_path / "servers.conf"
    (tmp_path / "aws-server-state-aws.json").write_text(json.dumps(STATE), encoding="utf-8")
    assert server.read_state(str(settings), "aws") == (STATE, None)


@pytest.mark.parametrize("text, why", [(None, "there is no {path}"), ("not json", "{path} is not the expected JSON"),
                                       ('{"server": "aws"}', "{path} is not the expected JSON"),
                                       ("[]", "{path} is not the expected JSON")])
def test_a_state_file_missing_or_not_its_form_says_why(tmp_path, text, why):
    path = tmp_path / "aws-server-state-aws.json"
    if text is not None:
        path.write_text(text, encoding="utf-8")
    assert server.read_state(str(tmp_path / "servers.conf"), "aws") == (None, why.format(path=path))


def test_a_server_name_that_is_not_a_plain_name_is_never_made_into_a_path(tmp_path):
    assert server.read_state(str(tmp_path / "servers.conf"), "../x") == (None, "the server's name is not a plain name")
    assert server.read_state(str(tmp_path / "servers.conf"), None) == (None, "server-up named no server")


# --- the card's queue ---

def test_the_queue_is_read_with_its_times_as_stamps_and_nothing_else_kept():
    ran = Ran({"server-card": queue(reservation={"who": "ana", "until": EPOCH + 3600, "from": 1})})
    found, why = server.ask_queue(TOOLS, SETTINGS, {}, ran, 97189, NOW)
    assert why is None
    assert found == {"running": {"id": 241, "who": "soups", "name": "scene 3", "started": "2026-10-18T09:30:00Z"},
                     "waiting": [{"id": 244, "who": "stews", "name": "a", "started": None},
                                 {"id": 245, "who": "soups", "name": "b", "started": None}],
                     "reservation": {"who": "ana", "until": "2026-10-18T10:40:00Z"}, "idle_since": None}
    (argv, how), = ran.calls
    assert argv == [os.path.join(TOOLS, "server-card"), "status", "--json"] and how["timeout"] == 45
    assert how["env"]["SERVER_TOOLS_SETTINGS"] == SETTINGS


def test_an_idle_card_is_idle_since_the_last_job_ended_or_else_since_the_server_started():
    ended = [{"id": 1, "who": "soups", "ended": EPOCH - 7200}, {"id": 2, "who": "stews", "ended": EPOCH - 3000}]
    found, _ = server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": queue(None, [], ended)}), 97189, NOW)
    assert found["idle_since"] == "2026-10-18T08:50:00Z"
    found, _ = server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": queue(None, [])}), 3600, NOW)
    assert found["idle_since"] == "2026-10-18T08:40:00Z"
    early = [{"id": 1, "who": "soups", "ended": EPOCH - 7200}]                       # ended before this start
    found, _ = server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": queue(None, [], early)}), 3600, NOW)
    assert found["idle_since"] == "2026-10-18T08:40:00Z"


@pytest.mark.parametrize("answer, why", [
    (("", 143), "server-card status --json failed (exit 143)"),
    (("nope", 0), "server-card status --json did not print the expected JSON"),
    (('{"running": null}', 0), "server-card status --json did not print the expected JSON"),
    (('{"running": 5, "waiting": []}', 0), "server-card status --json did not print the expected JSON"),
])
def test_a_queue_that_cannot_be_read_says_why(answer, why):
    assert server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": answer}), 10, NOW) == (None, why)


# --- the whole look ---

def settings(**more):
    return dict({"SERVER_TOOLS": TOOLS, "SERVER_SETTINGS": SETTINGS}, **more)


def test_not_set_up_runs_nothing():
    ran = Ran()
    for s in (settings(SERVER_TOOLS=""), settings(SERVER_SETTINGS="")):
        assert server.look(s, {}, NOW, ran) == {"set_up": False, "asked": "2026-10-18T09:40:00Z", "up": None,
                                                "up_why": None, "state": None, "state_why": None, "queue": None,
                                                "queue_why": None}
    assert ran.calls == []


def test_a_server_that_is_up_is_looked_at_three_ways(tmp_path):
    (tmp_path / "aws-server-state-aws.json").write_text(json.dumps(STATE), encoding="utf-8")
    ran = Ran({"server-up": up(up_seconds=97189), "server-card": queue()})
    found = server.look(settings(SERVER_SETTINGS=str(tmp_path / "servers.conf")), {}, NOW, ran)
    assert (found["set_up"], found["up"]["state"], found["state"], found["queue"]["running"]["id"]) == (
        True, "up", STATE, 241)
    assert [os.path.basename(argv[0]) for argv, _ in ran.calls] == ["server-up", "server-card"]


def test_a_server_that_is_not_up_has_its_queue_never_asked():
    ran = Ran({"server-up": up("not answering", 143)})
    found = server.look(settings(), {}, NOW, ran)
    assert (found["queue"], found["queue_why"]) == (None, "the server is not up")
    assert [os.path.basename(argv[0]) for argv, _ in ran.calls] == ["server-up"]


def test_a_server_up_that_cannot_be_read_leaves_the_rest_unknown():
    found = server.look(settings(), {}, NOW, Ran({"server-up": ("", 9)}))
    assert found["up_why"] == "server-up --json failed (exit 9)"
    assert found["state_why"] == "server-up named no server" and found["queue_why"] == "the server is not up"


# --- each project's places ---

def test_each_project_has_its_jobs_places_running_first_and_none_where_none():
    found, _ = server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": queue()}), 10, NOW)
    assert server.places(found, ["soups", "stews", "pies"]) == {
        "soups": [{"job": 241, "place": 0}, {"job": 245, "place": 2}], "stews": [{"job": 244, "place": 1}], "pies": []}
    assert server.places(None, ["soups"]) == {"soups": None}


def test_a_time_that_is_no_date_and_an_idle_card_with_nothing_to_date_it_from_are_not_known():
    odd = dict(JOB, started=1e300)
    found, _ = server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": queue(odd, [])}), 10, NOW)
    assert found["running"]["started"] is None
    found, _ = server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": queue(None, [])}), None, NOW)
    assert found["idle_since"] is None


def test_a_state_file_that_cannot_be_read_says_why(tmp_path):
    os.mkdir(tmp_path / "aws-server-state-aws.json")
    found, why = server.read_state(str(tmp_path / "servers.conf"), "aws")
    assert found is None and why == f"{tmp_path / 'aws-server-state-aws.json'} cannot be read (Is a directory)"


def test_with_nothing_running_the_first_waiting_is_first_in_the_queue_not_on_the_card():
    found, _ = server.ask_queue(TOOLS, SETTINGS, {}, Ran({"server-card": queue(None)}), 10, NOW)
    assert server.places(found, ["soups", "stews"]) == {"soups": [{"job": 245, "place": 2}],
                                                        "stews": [{"job": 244, "place": 1}]}
