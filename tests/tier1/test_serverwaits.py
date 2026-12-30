"""Waits on the card or the server, from the Mac's own process listing (PLAN.md, "Waits on the card or the server, step 1",
Settled 191). The listings, projects and jobs here are invented."""

import datetime
import subprocess

import pytest

from bernstein import serverwaits

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)


@pytest.mark.parametrize("command, kind", [
    ("/x/server-tools/server-card wait 241", ("card", 241, "server-card wait")),
    ("/usr/bin/python3 /x y/server-card --settings /s/servers.conf --server aws wait 7 --output",
     ("card", 7, "server-card wait")),
    ("server-card --server=aws run --who soups --name s --limit 45m -- make-soup", ("card", None, "server-card run")),
    ("server-card reserve 2h --who soups --wait", ("card", None, "server-card reserve")),
    ("/x/after-job aws --card-job 12 --copy /srv/out /tmp/out", ("card", 12, "after-job")),
    ("/x/after-job aws --tmux main --log /srv/log --marker done", ("server", None, "after-job")),
    ("/x/server-run aws -- nvidia-smi", ("server", None, "server-run")),
    ("/x/server-copy get aws /srv/a /tmp/a", ("server", None, "server-copy")),
])
def test_each_waiting_command_is_known_for_what_it_waits_on(command, kind):
    found = serverwaits.kind(command)
    assert (found["what"], found["job"], found["tool"]) == kind


@pytest.mark.parametrize("command", [
    "server-card status --json", "server-card reserve 2h --who soups", "server-card release --who soups --free",
    "server-card usage --since 2026-12-01", "server-card stop 7", "/x/server-card --server wait status",
    "/x/not-server-card wait 7", "vim notes-server-run.txt", "/x/aws-server state --json", "server-card",
    "/x/card-view aws",
])
def test_a_command_that_does_not_wait_or_only_looks_like_one_is_none(command):
    assert serverwaits.kind(command) is None


def test_who_is_read_from_who_or_who_equals_and_a_job_that_is_not_a_number_is_none():
    assert serverwaits.kind("server-card run --who soups -- x")["who"] == "soups"
    assert serverwaits.kind("server-card run --who=stews -- x")["who"] == "stews"
    assert serverwaits.kind("server-card wait 7")["who"] is None
    assert serverwaits.kind("server-card wait seven")["job"] is None


@pytest.mark.parametrize("etime, seconds", [("00:05", 5), ("12:34", 754), ("01:02:03", 3723), ("2-01:00:00", 176400),
                                            ("", None), ("12", None), ("a:b", None), ("1-2:3", None)])
def test_elapsed_time_as_ps_writes_it_is_read_to_the_second(etime, seconds):
    assert serverwaits.seconds(etime) == seconds


LISTING = """\
    1     0 53-05:26:53 /sbin/launchd
  100     1 03:00:00 /Applications/Claude.app/claude
  200   100 28:00 /bin/zsh -c /x/server-card wait 241
  201   200 28:00 /usr/bin/python3 /x/server-card wait 241
  202   201 28:00 /usr/bin/ssh -T root@server card wait 241
  300     1 01:00:00 /Applications/Claude.app/claude
  301   300 05:00 /x/after-job aws --tmux main --log /l --marker m
  400     1 10:00 /x/server-card run --who stews --name s --limit 1h -- make
  500     1 10:00 /x/server-card run --who pies --name p --limit 1h -- bake
  600   100 00:30 /x/server-card status --json
  bad line
"""


def test_a_wait_belongs_to_the_project_of_the_session_it_descends_from_or_that_it_names():
    found = serverwaits.find(LISTING, {"soups": {100}, "stews": {300}}, {"soups", "stews", "menus"}, NOW)
    assert found == {
        "soups": [{"what": "card", "job": 241, "tool": "server-card wait", "pid": 200, "since": "2026-10-18T09:12:00Z"}],
        "stews": [{"what": "server", "job": None, "tool": "after-job", "pid": 301, "since": "2026-10-18T09:35:00Z"},
                  {"what": "card", "job": None, "tool": "server-card run", "pid": 400, "since": "2026-10-18T09:30:00Z"}]}


def test_a_wait_of_nobody_known_and_an_empty_listing_give_nothing():
    assert serverwaits.find(LISTING, {}, {"menus"}, NOW) == {}
    assert serverwaits.find("", {"soups": {100}}, {"soups"}, NOW) == {}


def test_a_loop_in_the_parent_numbers_does_not_hang():
    looped = "  10    11 00:10 /x/server-card wait 1\n  11    10 00:10 /bin/zsh\n"
    assert serverwaits.find(looped, {"soups": {99}}, {"soups"}, NOW) == {}


class Ran:
    def __init__(self, stdout="", code=0, raises=None):
        self.stdout, self.code, self.raises, self.calls = stdout, code, raises, []

    def __call__(self, argv, **how):
        self.calls.append((argv, how))
        if self.raises:
            raise self.raises
        return subprocess.CompletedProcess(argv, self.code, self.stdout, "ps: words\n")


def test_read_runs_ps_for_number_parent_time_and_command_with_a_limit():
    ran = Ran(LISTING)
    assert serverwaits.read("/bin/ps", {"PATH": "/p"}, run=ran) == (LISTING, None)
    assert ran.calls == [(["/bin/ps", "-axo", "pid=,ppid=,etime=,command="],
                          {"env": {"PATH": "/p"}, "capture_output": True, "text": True, "check": False, "timeout": 5,
                           "stdin": subprocess.DEVNULL})]


@pytest.mark.parametrize("ran, why", [
    (Ran(raises=FileNotFoundError(2, "No such file")), "/bin/ps was not found"),
    (Ran(raises=PermissionError(13, "Permission denied")), "/bin/ps could not be run (Permission denied)"),
    (Ran(code=1), "/bin/ps -axo pid=,ppid=,etime=,command= failed (exit 1)"),
    (Ran(raises=subprocess.TimeoutExpired(["/bin/ps"], 5)),
     "/bin/ps -axo pid=,ppid=,etime=,command= gave no answer in 5 seconds"),
])
def test_a_listing_that_cannot_be_read_gives_the_reason(ran, why):
    assert serverwaits.read("/bin/ps", {}, run=ran) == (None, why)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_card_job_given_with_equals_is_a_wait_for_the_card():
    found = serverwaits.kind("/x/after-job aws --card-job=241 --who=soups")
    assert (found["what"], found["job"], found["who"]) == ("card", 241, "soups")
    assert serverwaits.kind("/x/after-job aws --card-job=soon")["what"] == "card"
