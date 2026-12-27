"""conduct check: one look at every project expected at work, what it mends, and what it tells bernstein (PLAN.md, "The standing check",
Settled 253; Request 137). lobster-mail, claude and ps are the stand-ins; every project, session and message is invented."""

import datetime
import fcntl
import json
import os

import pytest
from conftest import NOW, tree
from test_conduct_status import entry

from bernstein import bell

SOUPS, STEWS = "soups-tools", "stews-tools"


def at(minutes):
    return NOW + datetime.timedelta(minutes=minutes)


def iso(minutes):
    return f"{at(minutes):%Y-%m-%dT%H:%M:%SZ}"


class Factory:
    """Lone tools projects with, for each, its mailbox's entry, the sessions in its folder and whether its mail watch runs."""

    def __init__(self, world):
        self.world, self.boxes, self.sessions, self.watches, self.pids, self.jobs = world, {}, {}, {}, {}, {}
        os.makedirs(os.path.join(world.mail, "podium"))

    def has(self, name, *statuses, duty="fresh", watch=True, since="2026-10-18T09:00:00Z", folder=None, started=None, window=10, **how):
        """window: how full the window of each of its sessions is, in percent; None: session-check cannot tell. watch: whether its mail watch runs, which is
        the newest session's, or the number of the session whose it is. Each session began a second after the one before."""
        if name not in self.pids:
            self.pids[name] = (4000 + 10 * len(self.pids), folder or self.world.project(name, "code", sister=""))
        pid, where = self.pids[name]
        self.boxes[name] = entry(name, duty, **how)
        if duty:
            self.boxes[name]["duty"]["since"] = since
        self.sessions[name] = [{"pid": pid + n, "cwd": where, "kind": "interactive", "startedAt": 1000 * n + (
                                   1792051200000 if started is None else int(at(started).timestamp() * 1000)),
                                "sessionId": f"{pid + n:08d}-0000-4000-8000-000000000000", "name": f"{name} {n}", "status": status}
                               for n, status in enumerate(statuses)]
        self.watches[name] = pid + (len(statuses) - 1 if watch is True else watch) if statuses and watch is not False else None
        for session in self.sessions[name] if window is not None else ():
            self.world.figure(session["sessionId"], percent=window)
        return self

    def ident(self, name, n=0):
        return self.sessions[name][n]["sessionId"]

    def runs(self, name, *jobs):
        """What its session runs of its own: (minutes it has run, its description or None, the program) each; the calls are in its transcript."""
        self.jobs[name] = jobs
        folder = os.path.join(self.world.home, ".claude", "projects", "-invented-folder")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, self.ident(name) + ".jsonl"), "w", encoding="utf-8") as f:
            for _minutes, described, program in jobs:
                given = {"command": program, "run_in_background": True, **({"description": described} if described else {})}
                f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": given}]}}) + "\n")
        return self

    def timed(self, name, n):
        """The app's own record of a session says that a scheduled task started it."""
        self.world.app_record(self.ident(name, n), scheduledTaskId="hourly")
        return self

    def mail(self, name, *messages):
        """What waits unread: (minutes ago, sender, subject) each."""
        self.world.new_mail(name, [(f"id-{name}-{i}", sender, iso(-ago), subject) for i, (ago, sender, subject) in enumerate(messages)])
        self.boxes[name]["new"] = len(messages)
        return self

    def gathers(self, name, until, urgent=False):
        """Its watch gathers mail until this many minutes after NOW (or the text given); urgent: what waits is marked so."""
        self.boxes[name]["duty"]["gathering_until"] = until if isinstance(until, str) else iso(until)
        path = os.path.join(self.world.bin, f"check-{name}.json")
        with open(path, encoding="utf-8") as f:
            listed = json.load(f)
        with open(path, "w", encoding="utf-8") as f:
            json.dump([dict(m, urgent=urgent) for m in listed], f)
        return self

    def look(self, minutes, *flags):
        """Run conduct check at this many minutes after NOW; (exit code, what it said, what it said on standard error)."""
        self.lay()
        return self.world.conduct("check", *flags, now=at(minutes))

    def lay(self):
        self.world.listing(list(self.boxes.values()))
        self.world.live([session for there in self.sessions.values() for session in there])
        self.world.processes("".join(f"{9000 + pid} {pid} 10:00 /usr/bin/python3 /x/lobster-mail wait --as {name} --session mac\n{pid} 1 "
                                     f"02:00:00 claude\n" for name, pid in self.watches.items() if pid)
                             + "".join(self.job_lines(self.pids[name][0], jobs) for name, jobs in self.jobs.items()))

    @staticmethod
    def job_lines(pid, jobs):
        return f"{pid} 1 02:00:00 claude\n" + "".join(
            f"{100 * pid + 2 * n} {pid} {minutes}:00 /bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval '{program}'\n"
            f"{100 * pid + 2 * n + 1} {100 * pid + 2 * n} {minutes}:00 /usr/bin/python3 {program}\n"
            for n, (minutes, _described, program) in enumerate(jobs))

    def state(self, name="at-work.json"):
        with open(os.path.join(self.world.home, ".bernstein", name), encoding="utf-8") as f:
            return json.load(f)

    def log(self):
        path = os.path.join(self.world.home, ".bernstein", "check.log")
        return open(path, encoding="utf-8").read() if os.path.exists(path) else ""

    def did(self):
        """What was done so far: ("pace", project, level), ("ring", session's name), ("send", as, to, subject, body)."""
        done = []
        for c in self.world.calls():
            a = c["args"]
            if c["prog"] == "lobster-mail" and a[0] == "pace":
                done.append(("pace", a[a.index("--as") + 1], a[3]))
            elif c["prog"] == "lobster-mail" and a[0] == "send":
                done.append(("send", a[a.index("--as") + 1], a[a.index("--to") + 1], a[a.index("--subject") + 1], c["stdin"]))
            elif c["prog"] == "claude" and a[0] == "-p":
                (data,) = [line for line in c["stdin"].splitlines() if line.startswith("{")]
                assert json.loads(data)["message"] in (bell.WATCH[0], getattr(bell, "RELAXED", bell.WATCH)[0])
                done.append(("ring", json.loads(data)["to"]))
        return done


@pytest.fixture
def factory(world):
    return Factory(world)


# --- who is expected ---

def test_the_first_look_puts_every_project_seen_at_work_on_the_list_and_does_nothing(factory):
    factory.has(SOUPS, "idle").has(STEWS, "busy", watch=False).has("pies-tools", duty=None)
    code, out, err = factory.look(0)
    assert (code, err, factory.did()) == (0, "", [])
    assert out == ("2026-10-18T09:40Z: 2 expected at work, 2 awake.\n"
                   "soups-tools: awake (idle, its mail watch running), 10%\n"
                   "stews-tools: awake (busy), 10%\n")
    assert factory.state()["projects"] == {name: {"on": True, "since": "2026-10-18T09:40:00Z", "why": "its session was up and on duty",
                                                  "opening": False} for name in (SOUPS, STEWS)}
    assert factory.log() == ""


def test_a_project_in_cowork_and_a_mailbox_with_no_project_are_never_expected(factory):
    factory.world.project("recipes", "non-code")
    factory.world.project("recipes-tools", "code")
    factory.has(SOUPS, "idle")
    factory.boxes["recipes"], factory.boxes["nobody"] = entry("recipes", "fresh"), entry("nobody", "fresh")
    assert factory.look(0)[1].startswith("2026-10-18T09:40Z: 1 expected at work, 1 awake.\n")


def test_nobody_expected_is_said(factory):
    assert factory.look(0) == (0, "2026-10-18T09:40Z: nobody is expected at work.\n", "")


@pytest.mark.parametrize(("verb", "why"), [(("stop",), "its Stop was sent"), (("dormant",), "its Dormant was sent"),
                                           (("dream", "--then", "stop"), "its Dream was sent"), (("dream",), "its Dream was sent")])
def test_a_project_that_conduct_lets_go_is_off_the_list_and_nothing_is_said_when_it_is_gone(factory, verb, why):
    factory.has(SOUPS, "idle").look(0)
    assert factory.world.conduct(verb[0], SOUPS, *verb[1:], now=at(1))[0] == 0
    assert factory.state()["projects"][SOUPS] == {"on": False, "since": iso(1), "why": why, "opening": False}
    before = factory.did()
    factory.has(SOUPS, duty=None)
    for minutes in (2, 4, 6, 8):
        assert factory.look(minutes)[1] == (f"{at(minutes):%Y-%m-%dT%H:%MZ}: nobody is expected at work.\n"
                                            f"Not expected: soups-tools ({why}, 2026-10-18T09:41Z).\n")
    assert factory.did() == before


def test_a_feeler_s_finish_lets_it_go(factory):
    folder = factory.world.project("taster", "non-code", sister="")
    with open(os.path.join(folder, "lobster.conf"), "w") as f:
        f.write("KIND=feeler\nSELF=taster\nSESSION=code\nMODEL=opus\nEFFORT=high\n")
    factory.has("taster", "idle", folder=folder).look(0)
    assert factory.world.conduct("finish", "taster", now=at(1))[0] == 0
    assert factory.state()["projects"]["taster"]["why"] == "its Finish was sent"


def test_a_dream_that_ends_in_ordinary_work_and_a_dry_run_let_nobody_go(factory):
    factory.has(SOUPS, "idle").look(0)
    before = factory.state()
    factory.world.conduct("dream", SOUPS, "--until-work", now=at(1))
    factory.world.conduct("stop", SOUPS, "--dry-run", now=at(1))
    assert factory.state() == before


def test_a_wake_and_a_withdrawn_stop_put_it_back(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.world.conduct("dormant", SOUPS, now=at(1))
    factory.world.conduct("wake", SOUPS, now=at(2))
    assert factory.state()["projects"][SOUPS] == {"on": True, "since": iso(2), "why": "its Wake was sent", "opening": False}
    factory.world.conduct("stop", SOUPS, now=at(3))
    factory.world.boxed("new", [("s1", "bernstein", "Stop: hand over")])
    listing = os.path.join(factory.world.bin, "list-new.json")
    with open(listing, encoding="utf-8") as f:
        held = json.load(f)
    held[0]["date"] = iso(3)
    with open(listing, "w", encoding="utf-8") as f:
        json.dump(held, f)
    assert factory.world.conduct("cancel", SOUPS, now=at(4))[0] == 0
    assert factory.state()["projects"][SOUPS]["why"] == "its Stop was withdrawn"


def test_a_list_that_cannot_be_written_never_stops_the_stop(factory):
    factory.has(SOUPS, "idle").look(0)
    path = os.path.join(factory.world.home, ".bernstein", "at-work.json")
    with open(path, "w") as f:
        f.write("{")
    code, out, err = factory.world.conduct("stop", SOUPS, now=at(1))
    assert code == 0 and "Sent the Stop message to soups-tools.\n" in out
    assert err == (f"conduct: {path} is not the list conduct check keeps: soups-tools could not be taken off it (conduct check --out "
                   "soups-tools does it)\n")


def test_a_restart_keeps_it_expected_whatever_the_old_handover_says(factory):
    factory.has(SOUPS, "idle").look(0)
    world = factory.world

    def napping(seconds):
        factory.has(SOUPS, duty=None, handover=True)
        factory.lay()
    code, _out, err = world.conduct("restart", SOUPS, sleep=napping, now=at(1))
    assert code == 8 and "no new session was opened" in err
    assert factory.state()["projects"][SOUPS] == {"on": True, "since": iso(1), "why": "its restart was asked for", "opening": True}
    world.new_mail(SOUPS, [("h1", SOUPS, iso(2), "Handover 2026-10-18 09:42Z")])
    with open(os.path.join(world.bin, "read-h1.txt"), "w") as f:
        f.write("Carry on now: no.\n")
    factory.look(3)
    assert factory.state()["projects"][SOUPS]["on"] is True


@pytest.mark.parametrize(("says", "expected"), [("Carry on now: no. All done.", False), ("Carry on now: yes, the pie.", True), ("Done.", True)])
def test_a_handover_takes_it_off_only_when_it_says_no(factory, says, expected):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, duty=None, handover=True).mail(SOUPS, (-1, SOUPS, "Handover 2026-10-18 09:41Z"))
    with open(os.path.join(factory.world.bin, f"read-id-{SOUPS}-0.txt"), "w") as f:
        f.write(f"Handed over at a pause.\n{says}\nSecret words.\n")
    outs = [factory.look(minutes)[1] for minutes in (2, 4, 6)]
    assert factory.state()["projects"][SOUPS]["on"] is expected
    assert [d[3] for d in factory.did()] == (["Factory check: soups-tools is gone"] if expected else [])
    assert "Secret" not in "".join(outs) + json.dumps(factory.did()) + factory.log()


# --- by hand ---

def test_in_and_out_change_the_list_and_look_at_nothing(factory):
    factory.has(SOUPS, duty=None).lay()
    assert factory.world.conduct("check", "--in", SOUPS) == (0, "soups-tools is expected at work now.\n", "")
    assert factory.state()["projects"][SOUPS] == {"on": True, "since": iso(0), "why": "put on by hand", "opening": False}
    assert factory.world.conduct("check", "--out", SOUPS) == (0, "soups-tools is no longer expected at work.\n", "")
    assert factory.state()["projects"][SOUPS]["on"] is False and factory.state()["projects"][SOUPS]["why"] == "taken off by hand"
    assert factory.did() == [] and not os.path.exists(os.path.join(factory.world.home, ".bernstein", "check-state.json"))


def test_one_taken_off_by_hand_stays_off_while_its_session_lives(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.world.conduct("check", "--out", SOUPS, now=at(1))
    assert "nobody is expected" in factory.look(2)[1]
    assert "1 expected" in factory.has(SOUPS, "idle", since=iso(3)).look(4)[1]


@pytest.mark.parametrize("way", ["--in", "--out"])
def test_a_dry_run_by_hand_writes_nothing(factory, way):
    factory.has(SOUPS, duty=None).lay()
    code, out, err = factory.world.conduct("check", way, SOUPS, "--dry-run")
    assert (code, err) == (0, "") and out.endswith("Dry run: nothing was written.\n")
    assert not os.path.exists(os.path.join(factory.world.home, ".bernstein"))


def test_by_hand_it_refuses_a_mailbox_that_is_not_there_a_cowork_project_and_a_dormant_one(factory):
    factory.world.project("recipes", "non-code")
    factory.world.project("recipes-tools", "code")
    factory.has(SOUPS, "idle", reported={"status": "dormant", "set": iso(-5), "until": None})
    factory.boxes["recipes"] = entry("recipes")
    factory.lay()
    for name, why in (("nobody", "there is no mailbox nobody in"), ("recipes", "recipes runs in Claude Cowork"), (SOUPS, "soups-tools is dormant")):
        code, out, err = factory.world.conduct("check", "--in", name)
        assert (code, out) == (3, "") and why in err
    assert not os.path.exists(os.path.join(factory.world.home, ".bernstein"))


def test_usage(factory):
    assert factory.look(0)[0] == 0
    for flags in (("--in", SOUPS, "--out", SOUPS), ("--in", SOUPS, "--json"), (SOUPS,), ("--dry",)):
        assert factory.world.conduct("check", *flags)[0] == 2


# --- asleep, and at the wrong pace ---

def test_alive_idle_relaxed_with_mail_unread_is_set_to_normal_and_rung_once_and_quiet_once_it_watches(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, "idle", watch=False, pace="relaxed").mail(SOUPS, (50, "stews", "Pies"))
    assert factory.look(1)[1].splitlines()[0] == "2026-10-18T09:41Z: 1 expected at work, 1 awake."
    assert factory.did() == []
    out = factory.look(3)[1]
    assert factory.did() == [("pace", SOUPS, "normal"), ("ring", "soups-tools 0")]
    assert out == ('2026-10-18T09:43Z: 1 expected at work, 0 awake.\n'
                   'soups-tools: WRONG PACE since 09:41Z: its mail pace is relaxed, 10%\n'
                   'soups-tools: ASLEEP since 09:41Z: idle, with no mail watch running\n'
                   'Set the pace of soups-tools to normal.\n'
                   'Rang soups-tools\'s session ("soups-tools 0", idle).\n')
    assert factory.log() == ("2026-10-18T09:43Z soups-tools: its mail pace is relaxed: set to normal\n"
                             "2026-10-18T09:43Z soups-tools: idle, with no mail watch running: rung\n")
    factory.has(SOUPS, "idle").look(4)
    factory.look(9)
    assert len(factory.did()) == 2


def test_idle_with_no_watch_at_one_look_and_a_watch_at_the_next_is_nothing(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, "idle", watch=False).look(1)
    factory.has(SOUPS, "idle").look(2)
    factory.has(SOUPS, "idle", watch=False).look(3)
    assert factory.did() == [] and "1 awake" in factory.look(4)[1]


def test_rung_and_still_asleep_is_told_once_and_never_rung_again(factory):
    factory.has(SOUPS, "idle", watch=False)
    for minutes in range(16):
        factory.look(minutes)
    ring, told = factory.did()
    assert ring == ("ring", "soups-tools 0")
    assert told[:4] == ("send", "podium", "bernstein", "Factory check: soups-tools is asleep")
    assert "- soups-tools is asleep, since 09:40Z: idle, with no mail watch running, 5 minutes after it was rung.\n" in told[4]


def test_a_session_that_stopped_being_idle_since_the_look_is_not_rung(factory):
    factory.has(SOUPS, "idle", watch=False).look(0)
    factory.look(1)
    factory.lay()
    asks = os.path.join(factory.world.bin, "claude")
    os.remove(asks)                                         # idle when first listed, busy when listed again
    first, then = (os.path.join(factory.world.bin, name) for name in ("live.json", "live-then.json"))
    with open(first, encoding="utf-8") as f:
        text = f.read()
    with open(then, "w", encoding="utf-8") as f:
        f.write(text.replace('"idle"', '"busy"'))
    with open(asks, "w") as f:
        f.write(f"#!/bin/sh\n/bin/cat '{first}'\n/bin/cp '{then}' '{first}'\n")
    os.chmod(asks, 0o755)
    code, out, err = factory.world.conduct("check", now=at(2))
    assert (code, err, factory.did()) == (0, "", [])
    assert "Did not ring soups-tools: its session is no longer idle, or no longer alone in its folder.\n" in out


@pytest.mark.parametrize("state", [
    {"statuses": ("busy",)}, {"statuses": ("waiting",)}, {"statuses": ("idle",), "reported": {"status": "dormant", "set": iso(0), "until": None}}])
def test_a_busy_one_one_at_a_question_and_a_dormant_one_are_left_alone(factory, state):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, *state["statuses"], watch=False, reported=state.get("reported"))
    assert [factory.look(minutes)[0] for minutes in range(1, 9)] == [0] * 8
    assert factory.did() == []


def test_two_sessions_in_one_folder_and_one_that_waits_for_squirrel_are_told_of_and_not_rung(factory):
    factory.has(SOUPS, "idle", "idle", watch=False)
    factory.has(STEWS, "idle", watch=False, reported={"status": "waiting for user: his word", "set": iso(-9), "until": None})
    for minutes in range(9):
        factory.look(minutes)
    ((what, _me, _to, subject, body),) = factory.did()
    assert (what, subject) == ("send", "Factory check: 2 things need you")
    assert "it was not rung: 2 sessions are alive in its folder" in body and "it was not rung: it waits for Squirrel's answer" in body


def test_a_watch_that_an_earlier_session_left_is_not_its_own(factory):
    factory.has(SOUPS, "idle", watch=False)
    for minutes in (0, 1, 2):
        factory.lay()
        factory.world.processes("77 1 05:00:00 /usr/bin/python3 /x/lobster-mail wait --as soups-tools --session mac\n4000 1 02:00:00 claude\n")
        factory.world.conduct("check", now=at(minutes))
    assert factory.did() == [("ring", "soups-tools 0")]


def test_a_ring_that_fails_is_told_at_once_and_exits_6(factory):
    factory.has(SOUPS, "idle", watch=False).look(0)
    factory.look(1)
    with open(os.path.join(factory.world.bin, "ring.txt"), "w") as f:
        f.write(json.dumps({"type": "result", "result": "I would rather not."}) + "\n")
    code, _out, err = factory.look(2)
    assert code == 6 and "soups-tools's session was not rung" in err
    assert factory.did()[-1][3] == "Factory check: soups-tools is asleep" and "I would rather not." in factory.did()[-1][4]
    factory.look(3)
    assert len(factory.did()) == 2


def test_a_pace_that_cannot_be_set_exits_4_and_is_tried_again(factory):
    factory.has(SOUPS, "busy", pace="relaxed").look(0)
    factory.world.fail("lobster-mail:pace")
    code, _out, err = factory.look(2)
    assert code == 4 and "lobster-mail pace normal failed" in err
    factory.world.fail()
    factory.look(3)
    assert factory.did() == [("pace", SOUPS, "normal")] * 2


# --- gone, and held up ---

def test_a_project_whose_session_ended_without_a_word_is_told_of_once_and_nothing_is_started(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, duty="stale")
    for minutes in range(1, 12):
        factory.look(minutes)
    ((_send, me, to, subject, body),) = factory.did()
    assert (me, to, subject) == ("podium", "bernstein", "Factory check: soups-tools is gone")
    assert "- soups-tools is gone, since 09:41Z: no session is alive in its folder.\n" in body
    assert [c for c in factory.world.calls() if c["prog"] == "open" or c["args"][0] in ("--bg", "stop")] == []


def test_a_start_just_sent_is_a_project_starting(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, duty=None).mail(SOUPS, (-1, "bernstein", "Start: soups-tools"))
    for minutes in range(1, 11):
        out = factory.look(minutes)[1]
    assert factory.did() == [] and "soups-tools: starting (its Start of 09:41Z waits for its session to open)\n" in out


def test_mail_unread_behind_a_long_turn_is_told_of(factory):
    factory.has(SOUPS, "busy").mail(SOUPS, (0, "stews", "Pies"))
    for minutes in range(26):
        factory.look(minutes)
    ((_send, _me, _to, subject, body),) = factory.did()
    assert subject == "Factory check: soups-tools is held up" and '"Pies" from stews' in body


# --- blind ---

def test_live_sessions_that_cannot_be_listed_are_blind_never_gone_and_never_all_well(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.lay()
    factory.world.live("not JSON")
    for minutes in (1, 2, 3, 4):
        code, out, _err = factory.world.conduct("check", now=at(minutes))
        assert code == 4 and "awake" not in out.splitlines()[0] and "gone" not in out.lower()
        assert out.startswith(f"{at(minutes):%Y-%m-%dT%H:%MZ}: 1 expected at work, and how they are is not known.\n")
    ((_send, _me, _to, subject, body),) = factory.did()
    assert subject == "Factory check: the check is blind" and "the listing of live sessions cannot be read" in body


@pytest.mark.parametrize(("broken", "words"), [("duty", "the duty listing cannot be read"), ("list", "is not the list conduct check keeps"),
                                               ("ps", "the process list cannot be read"), ("mail", "its new mail cannot be read"),
                                               ("conf", "its project cannot be read"), ("box", "there is no mailbox of its name"),
                                               ("handover", "its handover cannot be read")])
def test_every_source_that_cannot_be_read_is_told_of_once_and_exits_4(factory, broken, words):
    factory.has(SOUPS, "idle").look(0)
    folder = factory.pids[SOUPS][1]
    if broken == "mail":
        factory.boxes[SOUPS]["new"] = 1
        factory.world.new_mail(SOUPS, "not JSON")
    if broken == "handover":
        factory.has(SOUPS, duty=None, handover=True).mail(SOUPS, (-1, SOUPS, "Handover 2026-10-18 09:41Z"))
    if broken == "conf":
        os.remove(os.path.join(folder, "lobster.conf"))
    if broken == "box":
        del factory.boxes[SOUPS]
    if broken == "list":
        with open(os.path.join(factory.world.home, ".bernstein", "at-work.json"), "w") as f:
            f.write("{")
    factory.world.fail(*{"duty": ["lobster-mail:duty"], "ps": ["ps"], "handover": ["lobster-mail:read"]}.get(broken, []))
    for minutes in (1, 2, 3, 4, 5):
        assert factory.look(minutes)[0] == 4
    assert [d[0] for d in factory.did()] == ["send"] and words in factory.did()[0][4]


def test_a_state_file_that_cannot_be_read_is_said_and_begun_afresh(factory):
    factory.has(SOUPS, "idle").look(0)
    path = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    with open(path, "w") as f:
        f.write("[]")
    code, _out, err = factory.look(1)
    assert code == 0 and err == f"conduct check: {path} cannot be read: what earlier looks saw is forgotten\n"
    assert factory.look(2)[2] == ""


# --- bernstein itself, and the message ---

def test_bernstein_asleep_is_rung_and_never_mailed_about_itself(factory):
    folder = factory.world.conductor("bernstein", claw="soups-tools")
    factory.has(SOUPS, "idle").has("bernstein", "idle", watch=False, folder=folder)
    for minutes in range(12):
        out = factory.look(minutes)[1]
    assert factory.did() == [("ring", "bernstein 0")]
    assert "bernstein: ASLEEP since 09:40Z" in out and "5 minutes after it was rung" in factory.log()


def test_without_the_mailbox_podium_the_message_waits_and_the_run_says_how_to_make_it(factory):
    os.rmdir(os.path.join(factory.world.mail, "podium"))
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, duty=None)
    factory.look(1)
    code, _out, err = factory.look(4)
    assert code == 4 and "there is no mailbox podium to send it from; make it once with: " in err and factory.did() == []
    os.makedirs(os.path.join(factory.world.mail, "podium"))
    factory.look(5)
    assert len(factory.did()) == 1


def test_a_message_that_could_not_be_sent_is_sent_at_the_next_look(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, duty=None).look(1)
    factory.world.fail("lobster-mail:send")
    assert factory.look(4)[0] == 4
    factory.world.fail()
    assert factory.look(5)[0] == 0
    factory.look(6)
    assert [d[0] for d in factory.did()] == ["send", "send"]


# --- after a gap, one at a time, and a dry run ---

def test_after_two_hours_nobody_is_rung_at_the_first_look(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, "idle", watch=False).mail(SOUPS, (0, "stews", "Pies"))
    factory.look(1)
    factory.look(121)
    factory.look(122)
    assert factory.did() == []
    factory.look(123)
    assert factory.did() == [("ring", "soups-tools 0")]


def test_a_second_look_under_way_is_refused(factory):
    factory.has(SOUPS, "idle", watch=False).look(0)
    path = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    with open(path + ".lock", "a", encoding="utf-8") as other:
        fcntl.flock(other, fcntl.LOCK_EX)
        assert factory.look(3) == (3, "", "conduct: another conduct check is looking now: nothing was done\n")

    assert factory.did() == []


def test_a_dry_run_says_every_fault_and_what_it_would_do_and_does_nothing(factory):
    names = ["a-tools", "b-tools", "c-tools", "d-tools"]
    for name in names:
        factory.has(name, "idle")
    factory.look(0)
    factory.has("a-tools", duty=None).has("b-tools", "idle", watch=False, pace="relaxed").has("c-tools", "idle", watch=False)
    factory.has("d-tools", "busy").mail("d-tools", (30, "stews", "Pies"))
    before = tree(factory.world.home)
    out = factory.look(1, "--dry-run")[1]
    for words in ("a-tools: gone for 0 minutes", "Would tell bernstein that a-tools is gone, if it still is at 09:44Z.\n",
                  "Would set the pace of b-tools to normal, if it is still so at 09:43Z.\n",
                  "Would ring b-tools's session, if it still is asleep at 09:43Z.\n", "Would ring c-tools's session, if it still is asleep at 09:43Z.\n"):
        assert words in out
    assert out.endswith("Dry run: nothing was written, set, rung or sent.\n") and tree(factory.world.home) == before
    factory.look(1)
    factory.look(3)
    factory.look(3.5)
    done, before = factory.did(), tree(factory.world.home)
    out = factory.look(4, "--dry-run")[1]
    assert 'Would send to bernstein, as podium, subject "Factory check: a-tools is gone":\n' in out
    assert factory.did() == done and tree(factory.world.home) == before


def test_a_dry_run_of_what_has_lasted_says_whom_it_would_ring_and_what_it_would_set(factory):
    factory.has(SOUPS, "idle", watch=False, pace="relaxed").look(0)
    factory.look(1)
    before = tree(factory.world.home)
    code, out, err = factory.look(2, "--dry-run")
    assert (code, err, factory.did()) == (0, "", []) and tree(factory.world.home) == before
    assert "Would set the pace of soups-tools to normal.\n" in out
    assert f'Would ring soups-tools\'s session ("soups-tools 0", idle) with this line: {bell.WATCH[0]}\n' in out


# --- what it says as JSON, and keeps ---

def test_json_gives_each_project_and_is_kept_for_podium(factory):
    factory.has(SOUPS, "idle").has(STEWS, "idle", watch=False).look(0)
    code, out, err = factory.look(2, "--json")
    said = json.loads(out)
    assert (code, err) == (0, "")
    assert {k: said[k] for k in ("looked", "expected", "awake", "blind", "dry_run")} == {
        "looked": iso(2), "expected": 2, "awake": 1, "blind": [], "dry_run": False}
    assert said["projects"] == [
        {"project": STEWS, "awake": False, "says": "idle, with no mail watch running", "since": iso(0), "on_since": iso(0),
         "faults": [{"kind": "asleep", "what": "idle, with no mail watch running", "since": iso(0), "lasting": True, "acted": iso(2), "told": None}],
         "windows": [{"session": factory.ident(STEWS), "percent": 10}]},
        {"project": SOUPS, "awake": True, "says": "idle, its mail watch running", "since": None, "on_since": iso(0), "faults": [],
         "windows": [{"session": factory.ident(SOUPS), "percent": 10}]}]
    assert said["not_expected"] == [] and said["done"] == [{"project": STEWS, "do": "ring", "words": "Rang stews-tools's session (\"stews-tools 0\", idle)."}]
    assert factory.state("check-state.json")["look"] == said


def test_the_settings_say_where_its_files_are(factory):
    world = factory.world
    base = os.path.join(world.home, "kept")
    world.write_conf("".join(f"{key}=~/kept/{name}\n" for key, name in (("AT_WORK", "w.json"), ("CHECK_STATE", "s.json"), ("CHECK_LOG", "c.log"))))
    factory.has(SOUPS, "idle", watch=False).look(0)
    factory.look(2)
    assert sorted(n for n in os.listdir(base) if not n.endswith(".lock")) == ["c.log", "s.json", "w.json"]
    assert not os.path.exists(os.path.join(world.home, ".bernstein"))


def test_it_writes_nothing_in_a_project_s_folder(factory):
    folder = factory.has(SOUPS, "idle", watch=False, pace="relaxed").pids[SOUPS][1]
    before = tree(folder)
    for minutes in range(9):
        factory.look(minutes)
    assert tree(folder) == before and factory.did()[0] == ("pace", SOUPS, "normal")


# --- error paths (written after the code, from what coverage showed) ---

def test_podium_s_own_outbox_and_a_duty_with_no_time_put_nobody_on_the_list(factory):
    factory.has(SOUPS, "idle")
    factory.boxes[SOUPS]["duty"]["since"] = "lately"
    factory.boxes["podium"] = dict(entry("podium"), send_only=True)
    assert factory.look(0)[1] == "2026-10-18T09:40Z: nobody is expected at work.\n"


def unplaced(factory, name=STEWS, **how):
    """A project on duty whose lobster.conf is no text, so that conduct cannot say what it is; the path of that file."""
    factory.has(name, "idle", **how)
    path = os.path.join(factory.pids[name][1], "lobster.conf")
    with open(path, "wb") as f:
        f.write(b"KIND=code\nMODEL=\xff\n")
    return path


def test_a_project_on_duty_that_cannot_be_read_is_out_of_sight_though_it_was_never_on_the_list(factory):
    path = unplaced(factory.has(SOUPS, "idle"))
    code, out, _err = factory.look(0)
    why = f"its project cannot be read ({path} is not plain UTF-8 text: save it again as UTF-8)"
    assert code == 4 and out.startswith("2026-10-18T09:40Z: 2 expected at work, 1 awake.\n")
    assert f"stews-tools: out of sight for 0 minutes, looked at again: {why}\n" in out and factory.did() == []
    outs = [factory.look(minutes) for minutes in range(1, 9)]
    ((_send, _me, to, subject, body),) = factory.did()                      # once, however long it stays so
    assert (to, subject) == ("bernstein", "Factory check: stews-tools is out of sight") and why in body
    assert outs[-1][0] == 4 and f"stews-tools: OUT OF SIGHT since 09:40Z: {why}\n" in outs[-1][1]
    assert list(factory.state()["projects"]) == [SOUPS]


def test_the_json_says_that_it_is_on_no_list(factory):
    unplaced(factory)
    (row,) = json.loads(factory.look(0, "--json")[1])["projects"]
    assert (row["project"], row["awake"], row["on_since"], row["faults"][0]["kind"]) == (STEWS, None, None, "blind")


def test_once_it_can_be_read_it_is_expected_like_any_other(factory):
    path = unplaced(factory)
    factory.look(0)
    with open(path, "w", encoding="utf-8") as f:
        f.write("KIND=code\nMODEL=opus\nEFFORT=high\n")
    assert factory.look(1)[:2] == (0, "2026-10-18T09:41Z: 1 expected at work, 1 awake.\nstews-tools: awake (idle, its mail watch running), 10%\n")


@pytest.mark.parametrize("duty", ["stale", None])
def test_one_that_cannot_be_read_and_is_not_on_duty_is_nobody_s_business(factory, duty):
    unplaced(factory, duty=duty)
    assert factory.look(0) == (0, "2026-10-18T09:40Z: nobody is expected at work.\n", "")


@pytest.mark.parametrize(("messages", "why"), [
    ("not JSON", "lobster-mail check --json did not print the expected JSON"), ([], "it is not in its new mail"),
    ('[{"id": "a"}]', "lobster-mail check --json did not print the expected JSON"),
    ([("h1", SOUPS, "lately", "Handover")], "a message's date cannot be read")])
def test_a_handover_that_cannot_be_found_is_said_and_the_project_stays_expected(factory, messages, why):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, duty=None, handover=True)
    factory.world.new_mail(SOUPS, messages)
    code, out, _err = factory.look(1)
    assert code == 4 and f"soups-tools: out of sight for 0 minutes, looked at again: its handover cannot be read ({why})\n" in out
    assert factory.state()["projects"][SOUPS]["on"] is True


def test_by_hand_a_mailbox_with_no_project_and_a_list_that_cannot_be_read_or_written(factory):
    factory.boxes["nobody"] = entry("nobody")
    factory.has(SOUPS, "idle").look(0)
    path = os.path.join(factory.world.home, ".bernstein", "at-work.json")
    assert factory.world.conduct("check", "--in", "nobody")[0] == 3
    os.chmod(os.path.dirname(path), 0o500)
    os.remove(path + ".lock") if os.access(os.path.dirname(path), os.W_OK) else os.chmod(path + ".lock", 0o400)
    try:
        assert factory.world.conduct("check", "--out", SOUPS) == (4, "", f"conduct: {path} cannot be written (Permission denied)\n")
        code, _out, err = factory.look(1)
        assert code == 4 and err == f"conduct: {os.path.join(os.path.dirname(path), 'check-state.json')} cannot be written (Permission denied)\n"
    finally:
        os.chmod(os.path.dirname(path), 0o700)
        os.chmod(path + ".lock", 0o600)
    with open(path, "w") as f:
        f.write("[]")
    assert factory.world.conduct("check", "--out", SOUPS) == (4, "", f"conduct: {path} is not the list conduct check keeps\n")


def test_a_look_that_cannot_write_the_list_says_so_and_judges_by_what_it_knows(factory):
    factory.has(SOUPS, "idle").look(0)
    lock = os.path.join(factory.world.home, ".bernstein", "at-work.json.lock")
    os.chmod(lock, 0o400)
    factory.has(STEWS, "idle")
    code, out, _err = factory.look(1)
    os.chmod(lock, 0o600)
    assert code == 4 and "1 expected at work, 1 awake.\nNOT SEEN: " in out and "at-work.json cannot be written" in out


def test_a_log_that_cannot_be_written_is_said_and_the_ring_is_made(factory):
    factory.has(SOUPS, "idle", watch=False).look(0)
    os.makedirs(os.path.join(factory.world.home, ".bernstein", "check.log"))
    code, _out, err = factory.look(2)
    assert code == 4 and "check.log cannot be written (Is a directory)" in err and factory.did() == [("ring", "soups-tools 0")]


def test_one_taken_off_the_list_since_the_look_is_not_rung(factory):
    factory.has(SOUPS, "idle", watch=False).look(0)
    factory.look(1)
    factory.lay()
    asks, first = os.path.join(factory.world.bin, "claude"), os.path.join(factory.world.bin, "live.json")
    path = os.path.join(factory.world.home, ".bernstein", "at-work.json")
    os.remove(asks)                                         # the second listing finds the list changed: a Stop was sent meanwhile
    with open(asks, "w") as f:
        f.write(f"#!/bin/sh\n/bin/cat '{first}'\n[ -e '{asks}.once' ] && /usr/bin/sed -i '' 's/\"on\": true/\"on\": false/' '{path}'\n: > '{asks}.once'\n")
    os.chmod(asks, 0o755)
    _code, out, _err = factory.world.conduct("check", now=at(2))
    assert factory.did() == [] and "Did not ring soups-tools: it is no longer expected at work.\n" in out


def test_a_dry_run_says_that_bernstein_is_not_mailed_about_itself(factory):
    folder = factory.world.conductor("bernstein", claw="soups-tools")
    factory.has(SOUPS, "idle").has("bernstein", "idle", folder=folder).look(0)
    factory.has("bernstein", duty=None, folder=folder).look(1)
    assert "Would say here only that bernstein is gone: it is not mailed about itself.\n" in factory.look(4, "--dry-run")[1]


# --- corrections after bernstein's trial (Settled 258) ---

SUITE = (2, "the whole suite", "/x/pytest")


def test_an_idle_session_whose_own_command_still_runs_is_not_called_asleep(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, "idle", watch=False).runs(SOUPS, SUITE)            # as at 02:46Z on 25 December: its watch had ended, its suite ran
    outs = [factory.look(minutes)[1] for minutes in range(1, 9)]
    assert factory.did() == []
    assert outs[-1] == ("2026-10-18T09:48Z: 1 expected at work, 1 awake.\n"
                        'soups-tools: awake (idle, with a command of its own running ("the whole suite", for 2 minutes)), 10%\n')


def test_mail_unread_for_a_few_minutes_rings_nobody_while_the_processes_cannot_be_read(factory):
    factory.has(SOUPS, "idle").runs(SOUPS, SUITE).mail(SOUPS, (0, "stews", "Pies")).look(0)
    factory.world.fail("ps")
    outs = [factory.look(minutes)[1] for minutes in range(1, 13)]
    assert [done for done in factory.did() if done[0] == "ring"] == [] and "asleep" not in outs[-1]


def test_a_helper_agent_that_writes_keeps_its_session_awake(factory):
    factory.has(SOUPS, "idle", watch=False)
    folder = os.path.join(factory.world.home, ".claude", "projects", "-invented-folder", factory.ident(SOUPS), "subagents")
    os.makedirs(folder)
    path = os.path.join(folder, "agent-1.jsonl")
    open(path, "w").close()
    for minutes in (0, 1, 2, 3):
        os.utime(path, (at(minutes).timestamp(),) * 2)
        out = factory.look(minutes)[1]
    assert factory.did() == [] and "soups-tools: awake (idle, with a helper agent at work), 10%\n" in out


@pytest.mark.parametrize("job", [(60, "a server", "/x/serve"), (2, "keep the cache warm", "/x/keep-warm")])
def test_a_command_of_an_hour_and_a_keep_warm_hide_nobody(factory, job):
    factory.has(SOUPS, "idle", watch=False).runs(SOUPS, job)
    for minutes in (0, 1, 2):
        factory.look(minutes)
    assert factory.did() == [("ring", "soups-tools 0")]


def test_mail_unread_for_twenty_minutes_is_told_though_a_command_runs(factory):
    factory.has(SOUPS, "idle", watch=False).runs(SOUPS, SUITE).mail(SOUPS, (0, "stews", "Pies"))
    for minutes in range(26):
        factory.look(minutes)
    ((_send, _me, _to, subject, body),) = factory.did()
    assert subject == "Factory check: soups-tools is held up"
    assert 'idle, with a command of its own running ("the whole suite", for 2 minutes) and 1 message unread' in body


def test_a_timed_run_beside_the_session_does_not_stop_it_being_rung(factory):
    factory.has(SOUPS, "idle", "idle", watch=False).timed(SOUPS, 1)
    for minutes in (0, 1, 2):
        factory.look(minutes)
    assert factory.did() == [("ring", "soups-tools 0")]


def test_a_timed_run_alone_is_no_session_of_the_project(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, "idle", watch=False).timed(SOUPS, 0).has(STEWS, "idle").timed(STEWS, 0)
    out = factory.look(1)[1]
    assert out.startswith("2026-10-18T09:41Z: 1 expected at work, ")
    assert "soups-tools: gone for 0 minutes, looked at again: no session is alive in its folder\n" in out


def test_gone_names_the_command_its_old_session_still_runs(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.has(SOUPS, "idle", duty=None, watch=False, handover=True).runs(SOUPS, (75, "the proofs", "/x/prove --secret"))
    factory.mail(SOUPS, (-1, SOUPS, "Handover 2026-10-18 09:41Z"))
    for minutes in (1, 2, 3, 4):
        factory.look(minutes)
    ((_send, _me, _to, subject, body),) = factory.did()
    assert subject == "Factory check: soups-tools is gone"
    assert 'its old session is still alive, with a command of its own running ("the proofs", for 75 minutes).\n' in body
    assert "secret" not in body + factory.log() + json.dumps(factory.state("check-state.json"))


def test_the_session_after_one_that_ended_without_a_handover_is_expected_again(factory):
    factory.has(SOUPS, "idle").look(0)
    factory.world.conduct("stop", SOUPS, now=at(1))
    factory.has(SOUPS, duty="stale").look(2)
    assert factory.state()["projects"][SOUPS]["on"] is False
    factory.has(SOUPS, "idle", started=3).look(4)                 # the duty is taken up with the start it had
    assert factory.state()["projects"][SOUPS]["on"] is True


def second_listing(factory, then):
    """`claude agents --json` gives the sessions the first time, and runs `then` (shell) in place of an answer after that."""
    asks, first = os.path.join(factory.world.bin, "claude"), os.path.join(factory.world.bin, "live.json")
    os.remove(asks)
    with open(asks, "w") as f:
        f.write(f"#!/bin/sh\nif [ -e '{asks}.once' ]; then\n{then}\nelse\n: > '{asks}.once'\n/bin/cat '{first}'\nfi\n")
    os.chmod(asks, 0o755)


@pytest.mark.parametrize("broken", ["the sessions", "the list"])
def test_a_second_look_that_cannot_be_read_is_said_as_that(factory, broken):
    factory.has(SOUPS, "idle", watch=False).look(0)
    factory.look(1)
    factory.lay()
    path = os.path.join(factory.world.home, ".bernstein", "at-work.json")
    live_json = os.path.join(factory.world.bin, "live.json")
    second_listing(factory, "echo no" if broken == "the sessions" else f"echo no > '{path}'\n/bin/cat '{live_json}'")
    why = ("the listing of live sessions cannot be read (claude agents --json did not print the expected JSON)"
           if broken == "the sessions" else f"{path} is not the list conduct check keeps")
    code, out, err = factory.world.conduct("check", now=at(2))
    assert (code, factory.did()) == (4, [])
    assert f"Did not ring soups-tools: {why}.\n" in out and "no longer" not in out + factory.log()
    assert err == f"conduct check: soups-tools was not rung: {why}\n"
    assert factory.log() == f"2026-10-18T09:42Z soups-tools: idle, with no mail watch running: not rung, {why}\n"


# --- a watch that gathers mail (lobster-tools' Request 96, Settled 260) ---

def test_a_session_whose_watch_gathers_is_not_rung_for_the_mail_it_gathers(factory):
    factory.has(SOUPS, "idle").mail(SOUPS, (2, "stews", "Pies")).gathers(SOUPS, 8)
    outs = [factory.look(minutes)[1] for minutes in range(9)]
    assert factory.did() == [] and "soups-tools: awake (idle, its mail watch running), 10%\n" in outs[-1]


@pytest.mark.parametrize("sign", [{"until": 1}, {"until": "soon"}, {"until": 30, "urgent": True}])
def test_a_gathering_past_or_no_time_and_urgent_mail_left_unread_are_rung_as_ever(factory, sign):
    factory.has(SOUPS, "idle").mail(SOUPS, (2, "stews", "Pies")).gathers(SOUPS, **sign)
    for minutes in range(9):
        factory.look(minutes)
    assert factory.did()[0] == ("ring", "soups-tools 0")


# --- a session whose state is not known is not said to be awake (gardener's Request 61, G; c5) ---

ODD = "in a state that is not known (the app says \"compacting é\")"


def test_a_session_in_a_state_we_do_not_know_is_not_counted_awake_and_its_state_is_said(factory):
    factory.has(SOUPS, "compacting é").has(STEWS, "idle").has("pies-tools", None)
    code, out, err = factory.look(0)
    assert (code, err, factory.did()) == (0, "", [])
    assert out == ("2026-10-18T09:40Z: 3 expected at work, 1 awake.\n"
                   "pies-tools: in a state that is not known (the app gives none), 10%\n"
                   f"soups-tools: {ODD}, 10%\n"
                   "stews-tools: awake (idle, its mail watch running), 10%\n")
    said = json.loads(factory.look(1, "--json")[1])
    assert said["awake"] == 1 and [(row["project"], row["awake"], row["faults"]) for row in said["projects"]] == [
        ("pies-tools", None, []), (SOUPS, None, []), (STEWS, True, [])]


def test_where_no_session_s_state_is_known_the_check_is_blind_and_bernstein_is_told_once(factory):
    factory.has(SOUPS, "resting").has(STEWS, "resting")
    for minutes in range(8):
        code, out, _err = factory.look(minutes)
        assert code == 4 and "NOT SEEN: no session is in a state that is known (the app says \"resting\"), so who is awake is not known\n" in out
    ((_send, _me, _to, subject, body),) = factory.did()
    assert subject == "Factory check: the check is blind" and "no session is in a state that is known" in body


def test_one_project_alone_in_such_a_state_is_no_blindness(factory):
    factory.has(SOUPS, "resting")
    code, out, _err = factory.look(0)
    assert code == 0 and "NOT SEEN" not in out and out.startswith("2026-10-18T09:40Z: 1 expected at work, 0 awake.\n")


def test_podium_lists_it_by_itself_and_never_says_all_awake(factory):
    from bernstein import awake
    factory.has(SOUPS, "compacting é").has(STEWS, "idle").look(0)
    told = {"look": factory.state("check-state.json")["look"], "why": None, "every": 1, "order": []}
    trouble, html = awake.block(told, at(0))
    assert trouble and "all awake" not in html and "At work: 1 of 2 awake" in html
    assert '<span class="name">soups-tools</span> in a state that is not known (the app says &quot;compacting é&quot;)' in html
