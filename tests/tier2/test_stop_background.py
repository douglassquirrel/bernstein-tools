"""conduct stop ends a background session once it has handed over, and never otherwise (PLAN.md, "`conduct stop` ends a
background session", Settled 187). The claude and lobster-mail here are the stand-ins. Every name, folder and id is invented."""

import json
import os

import pytest
from conftest import tree, write_tree
from test_conduct_live import CLI, DORMANT, listed
from test_conduct_ring import watching
from test_conduct_status import entry
from test_session_setting import ganglion

from bernstein import conduct

ID = "0a1b2c3d"
ENDED = f"Ended soups-tools's background session {ID}: the conversation is kept.\n"


def one(folder, ident=ID, name="soups · é", status="idle", kind="background"):
    session = listed(folder, name=name, status=status, kind=kind)
    return dict(session, id=ident) if ident is not None else session


def claw(world, duty="fresh", session=True, name="soups-tools", **how):
    """A lone tools project with this duty and, unless session is False, one idle background session; its folder."""
    folder = world.project(name, "code", sister="")
    world.listing([entry(name, duty, **how)])
    world.live([one(folder)] if session else [])
    if duty == "fresh":
        world.processes(watching(name))                 # a fresh duty is a session that watches its mail: its watch is running
    return folder


def gone(world, *left):
    """What `claude agents --json` shows once `claude stop` has run."""
    write_tree(world.bin, {"live-stopped.json": json.dumps(list(left))})


def ran(world, *first):
    return [c["args"] for c in world.calls() if c["prog"] == "claude" and c["args"][: len(first)] == list(first)]


def stopped(world):
    return ran(world, "stop")


def sent(world):
    return [c["args"][c["args"].index("--to") + 1] for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "send"]


def after(world, *steps):
    """A sleep that makes the world each step in turn, one at each wait; waits keeps the seconds asked for."""
    waits, left = [], list(steps)

    def sleep(seconds):
        waits.append(seconds)
        if left:
            left.pop(0)()
    sleep.waits = waits
    return sleep


def handed(world, name="soups-tools"):
    return lambda: world.listing([entry(name, None, handover=True)])


# --- ended ---

def test_a_background_session_is_ended_once_it_has_handed_over(world):
    claw(world)
    gone(world)
    sleep = after(world, handed(world))
    code, out, err = world.conduct("stop", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "") and out == "Sent the Stop message to soups-tools.\n" + ENDED
    assert stopped(world) == [["stop", ID]] and sleep.waits == [10] and sent(world) == ["soups-tools"]


def test_the_session_is_ended_only_after_its_message_and_its_handover(world):
    claw(world)
    gone(world)
    world.conduct("stop", "soups-tools", sleep=after(world, handed(world)))
    told = [(c["prog"], c["args"][0]) for c in world.calls()]
    assert told.index(("lobster-mail", "send")) < told.index(("claude", "stop"))
    before = told[: told.index(("claude", "stop"))]
    assert before[-5:] == [("claude", "agents"), ("lobster-mail", "check"), ("ps", "-axo"), ("lobster-mail", "duty"),
                           ("claude", "agents")]        # whose the handover is and what it runs first, its turn last


def test_a_busy_session_that_has_handed_over_is_waited_for(world):
    folder = claw(world)
    gone(world)

    def busy():
        handed(world)()
        world.live([one(folder, status="busy")])
    sleep = after(world, busy, lambda: world.live([one(folder)]))
    code, out, _err = world.conduct("stop", "soups-tools", sleep=sleep)
    assert code == 0 and out.endswith(ENDED) and sleep.waits == [10, 10]


@pytest.mark.parametrize("extra", [(), ("--wait", "30")])
def test_a_session_that_has_handed_over_already_is_ended_and_sent_no_stop(world, extra):
    claw(world, None, handover=True)
    gone(world)
    code, out, err = world.conduct("stop", "soups-tools", *extra)
    assert (code, err) == (0, "") and sent(world) == [] and stopped(world) == [["stop", ID]]
    assert out == "soups-tools has handed over already: no Stop was sent.\n" + ENDED


def test_a_ganglion_on_the_mac_is_ended_too(world):
    folder = ganglion(world, "SESSION=code")
    world.listing([entry("recipes", None, handover=True)])
    world.live([one(folder)])
    gone(world)
    assert "Ended recipes's background session" in world.conduct("stop", "recipes")[1]


def test_all_ends_each_in_its_turn(world):
    folders = {n: world.project(n, "code", sister="") for n in ("pies-tools", "soups-tools", "stews-tools", "jams-tools")}
    world.listing([entry("pies-tools", "fresh"), entry("soups-tools", "fresh"), entry("stews-tools", None, handover=True),
                   entry("jams-tools", "fresh"), entry("bernstein", "fresh")])
    sessions = [one(folders["pies-tools"], "aaaa1111"), one(folders["soups-tools"], "bbbb2222"),
                one(folders["stews-tools"], "cccc3333"), one(folders["jams-tools"], None, kind="interactive")]
    world.live(sessions)
    world.processes(watching("pies-tools", "soups-tools", "jams-tools"))     # the fresh ones are watching
    write_tree(world.bin, {"live-stopped-cccc3333.json": json.dumps([sessions[0], sessions[1], sessions[3]]),
                           "live-stopped-aaaa1111.json": json.dumps([sessions[1], sessions[3]]),
                           "live-stopped-bbbb2222.json": json.dumps([sessions[3]])})

    def over():
        world.listing([entry(n, None, handover=True) for n in ("pies-tools", "soups-tools", "stews-tools")]
                      + [entry("jams-tools", "fresh"), entry("bernstein", "fresh")])
    code, out, err = world.conduct("stop", "--all", sleep=after(world, over))
    assert (code, err) == (0, "") and sent(world) == ["pies-tools", "soups-tools", "jams-tools"]
    assert [i[1] for i in stopped(world)] == ["cccc3333", "aaaa1111", "bbbb2222"] and out.count("Ended ") == 3
    assert "stews-tools has handed over already: no Stop was sent.\n" in out


# --- never ended ---

def test_a_session_that_has_not_handed_over_is_never_ended_and_the_wait_runs_out(world):
    claw(world)
    sleep = after(world)
    code, out, err = world.conduct("stop", "soups-tools", sleep=sleep)
    assert code == 5 and stopped(world) == [] and sum(sleep.waits) == 120
    assert err == (f"conduct: after 120 seconds, soups-tools's background session {ID} is still open: it has not handed over. "
                   f"To end it once it has: conduct stop soups-tools\n") and out == "Sent the Stop message to soups-tools.\n"


def test_a_wait_is_used_in_place_of_the_default(world):
    claw(world)
    sleep = after(world)
    code, _out, err = world.conduct("stop", "soups-tools", "--wait", "20", sleep=sleep)
    assert code == 5 and sum(sleep.waits) == 20 and stopped(world) == []
    assert err.startswith("conduct: after 20 seconds, still on duty: soups-tools\nconduct: ")


def test_a_session_that_stays_busy_is_left_open_with_the_line_that_ends_it(world):
    folder = claw(world, None, handover=True)
    world.live([one(folder, status="busy")])
    write_tree(world.home, {f".claude/projects/-invented/{CLI}.jsonl": '{"type": "user", "message": {"content": "private words"}}\n'})
    code, _out, err = world.conduct("stop", "soups-tools", sleep=after(world))
    assert code == 5 and stopped(world) == [] and sent(world) == []
    assert err == (f"conduct: after 120 seconds, soups-tools's background session {ID} is still open: it is busy. To end it:\n"
                   f"  claude stop {ID}\n")


@pytest.mark.parametrize("status", [None, "shell"])
def test_only_idle_is_idle(world, status):
    folder = claw(world, None, handover=True)
    world.live([one(folder, status=status)])
    code, _out, err = world.conduct("stop", "soups-tools", sleep=after(world))
    assert code == 5 and stopped(world) == [] and "is still open: it is not idle. To end it:" in err


def test_a_session_waiting_for_an_answer_or_an_approval_is_never_ended(world):
    folder = claw(world, None, handover=True)
    world.live([dict(one(folder, status="waiting"), waitingFor="input needed", state="blocked")])
    code, _out, err = world.conduct("stop", "soups-tools", sleep=after(world))
    assert code == 5 and stopped(world) == []
    assert err == (f"conduct: after 120 seconds, soups-tools's background session {ID} is still open: it is waiting for an answer. "
                   "Answer it, then: conduct stop soups-tools\n")
    out = world.conduct("stop", "soups-tools", "--dry-run")[1]
    assert f"Would end soups-tools's background session {ID} once it is idle.\n" in out


def test_a_session_waiting_that_is_answered_in_the_time_is_ended(world):
    folder = claw(world, None, handover=True)
    world.live([one(folder, status="waiting")])
    gone(world)
    code, out, _err = world.conduct("stop", "soups-tools", sleep=after(world, lambda: world.live([one(folder)])))
    assert code == 0 and out.endswith(ENDED)


@pytest.mark.parametrize("status", ["waiting for user: which fix first?", "Waiting for user"])
def test_a_mailbox_that_reports_it_waits_for_the_user_is_not_ended(world, status):
    folder = claw(world, None, handover=True, reported={"status": status, "set": "2026-10-18T09:20:00Z", "until": None})
    world.live([one(folder)])
    code, _out, err = world.conduct("stop", "soups-tools", sleep=after(world))
    assert code == 5 and stopped(world) == [] and "it is waiting for an answer. Answer it, then: conduct stop" in err


def test_a_duty_taken_up_again_just_before_is_seen_and_the_session_is_not_ended(world, monkeypatch):
    claw(world)
    real, answers = conduct.read_listing, []

    def flicker(s, env):
        answers.append(1)
        if len(answers) % 2 == 0:
            world.listing([entry("soups-tools", None, handover=True)])
        else:
            world.listing([entry("soups-tools", "fresh")])
        return real(s, env)
    monkeypatch.setattr(conduct, "read_listing", flicker)
    code, _out, _err = world.conduct("stop", "soups-tools", sleep=after(world))
    assert code == 5 and stopped(world) == []


@pytest.mark.parametrize("sessions, said", [
    (("bg", "bg"), '2 sessions are alive in its folder ("soups · é", idle, background; "other", idle, background)'),
    (("bg", "app"), '2 sessions are alive in its folder ("soups · é", idle, background; "other", idle)')])
def test_more_than_one_session_is_left_alone_and_named(world, sessions, said):
    folder = claw(world)
    kinds = {"bg": "background", "app": "interactive"}
    world.live([one(folder, kind=kinds[sessions[0]]), one(folder, "ffff0000", "other", kind=kinds[sessions[1]])])
    sleep = after(world)
    code, out, err = world.conduct("stop", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "") and stopped(world) == [] and sleep.waits == []
    assert out.endswith(f"soups-tools's background session was left open: {said}. Look at them in the app.\n")


def test_a_session_opened_meanwhile_is_seen_and_both_are_left_alone(world):
    folder = claw(world)

    def two():
        handed(world)()
        world.live([one(folder), one(folder, None, "other", kind="interactive")])
    code, out, _err = world.conduct("stop", "soups-tools", sleep=after(world, two))
    assert code == 0 and stopped(world) == [] and "was left open: 2 sessions are alive in its folder" in out


def test_a_different_session_there_at_the_end_is_not_the_one_to_end(world):
    folder = claw(world)

    def another():
        handed(world)()
        world.live([one(folder, "ffff0000", "other")])
    code, out, _err = world.conduct("stop", "soups-tools", sleep=after(world, another))
    assert code == 0 and stopped(world) == [] and "was left open: a session is alive in its folder" in out


def test_a_session_that_ended_itself_is_said_to_be_gone(world):
    claw(world)

    def over():
        handed(world)()
        world.live([])
    code, out, err = world.conduct("stop", "soups-tools", sleep=after(world, over))
    assert (code, err) == (0, "") and stopped(world) == []
    assert out.endswith("soups-tools's background session is no longer alive: there was nothing to end.\n")


@pytest.mark.parametrize("ident", [None, "", "-rf", "a b", "x;y", 'q"', "é"])
def test_a_session_with_no_usable_id_is_left_alone(world, ident):
    folder = claw(world)
    world.live([one(folder, ident)])
    sleep = after(world)
    code, out, _err = world.conduct("stop", "soups-tools", sleep=sleep)
    assert code == 0 and stopped(world) == [] and sleep.waits == []
    assert out.endswith('soups-tools\'s background session ("soups · é", idle, background) was left open: the listing gives '
                        "no id for it. claude agents shows it.\n")


def test_a_desktop_session_is_never_ended_and_not_waited_for(world):
    folder = claw(world)
    world.live([one(folder, None, kind="interactive")])
    sleep = after(world)
    assert world.conduct("stop", "soups-tools", sleep=sleep) == (0, "Sent the Stop message to soups-tools.\n", "")
    assert stopped(world) == [] and sleep.waits == []


def test_a_desktop_session_alive_after_its_handover_is_named_and_left_alone(world):
    folder = claw(world, None, handover=True)
    world.live([one(folder, None, kind="interactive")])
    code, out, err = world.conduct("stop", "soups-tools")
    assert (code, err) == (0, "") and stopped(world) == sent(world) == []
    assert out == ("Nobody is on duty for soups-tools: nothing to stop. A session is alive in its folder (\"soups · é\", idle), "
                   "which is not a background one: it was left alone.\n")


@pytest.mark.parametrize("how", [{}, {"pace": "relaxed"}, {"reported": DORMANT}])
def test_keep_leaves_it_open_and_waits_for_nothing(world, how):
    claw(world, **how)
    sleep = after(world)
    code, out, err = world.conduct("stop", "soups-tools", "--keep", "--no-ring", sleep=sleep)
    assert (code, err) == (0, "") and out == "Sent the Stop message to soups-tools.\n"
    assert ran(world) == [] and sleep.waits == []


def test_keep_of_a_project_already_handed_over_is_as_before(world):
    claw(world, None, handover=True)
    assert world.conduct("stop", "soups-tools", "--keep") == (0, "Nobody is on duty for soups-tools: nothing to stop.\n", "")
    assert stopped(world) == []


def test_nothing_is_ended_for_a_cowork_project_or_a_conductor(world):
    folder = ganglion(world)
    conductor = world.conductor("maestro")
    world.project("maestro-tools", "code", sister="maestro")
    world.listing([entry("recipes", "fresh"), entry("maestro", None, handover=True), entry("bernstein", "fresh")])
    world.live([one(folder), one(conductor, "ffff0000")])
    for argv in (("stop", "recipes"), ("stop", "maestro"), ("stop", "--all")):
        world.conduct(*argv, sleep=after(world))
    assert stopped(world) == []


# --- what goes wrong ---

def test_a_listing_that_cannot_be_read_leaves_it_open_and_says_so(world):
    claw(world)
    world.fail("claude:agents")
    sleep = after(world)
    code, out, err = world.conduct("stop", "soups-tools", "--no-ring", sleep=sleep)
    assert (code, err) == (0, "") and sent(world) == ["soups-tools"] and sleep.waits == []
    assert out.endswith("The listing of live sessions could not be read (claude agents --json failed (exit 1)): if "
                        "soups-tools's session is a background one, it was left open.\n")


def test_a_listing_lost_while_waiting_leaves_it_open(world):
    claw(world)

    def lost():
        handed(world)()
        world.fail("claude:agents")
    code, _out, err = world.conduct("stop", "soups-tools", "--wait", "20", sleep=after(world, lost))
    assert code == 5 and stopped(world) == []
    assert f"background session {ID} is still open: the listing could not be read (claude agents --json failed (exit 1))" in err


def test_claude_stop_failing_is_said_with_what_it_printed_and_has_its_own_exit_code(world):
    claw(world, None, handover=True)
    world.fail("claude:stop:3")
    code, out, err = world.conduct("stop", "soups-tools")
    assert code == 7 and "Ended" not in out
    assert err == (f"conduct: soups-tools's background session {ID} was not ended: claude stop failed (exit 3)\n"
                   f"  claude: stub failure\nTo end it:\n  claude stop {ID}\n")


def test_a_session_still_listed_afterwards_has_its_own_exit_code(world):
    folder = claw(world, None, handover=True)
    gone(world, one(folder))
    sleep = after(world)
    code, out, err = world.conduct("stop", "soups-tools", sleep=sleep)
    assert code == 7 and stopped(world) == [["stop", ID]] and "Ended" not in out and sleep.waits == [2] * 5
    assert err == (f"conduct: soups-tools's background session {ID} was still listed, or the listing could not be read, 10 seconds after claude stop: look with "
                   "conduct status\n")


def test_a_failed_ring_is_said_beside_an_ending_that_ran_out(world):
    claw(world, "stale")
    world.fail("claude:-p")
    code, _out, err = world.conduct("stop", "soups-tools", sleep=after(world))
    assert code == 5 and "was not rung" in err and "is still open" in err


def test_a_failed_ring_is_said_after_a_session_that_was_ended(world):
    claw(world, "stale")
    gone(world)
    world.fail("claude:-p")
    code, out, err = world.conduct("stop", "soups-tools", sleep=after(world, handed(world)))
    assert code == 6 and out.endswith(ENDED) and "was not rung" in err


# --- the dry run, and the other verbs ---

def test_the_dry_run_of_a_session_that_has_handed_over_says_it_would_end_it(world):
    claw(world, None, handover=True)
    before = tree(world.home)
    code, out, err = world.conduct("stop", "soups-tools", "--dry-run")
    assert (code, err) == (0, "") and stopped(world) == [] and tree(world.home) == before
    assert out == (f"soups-tools has handed over already: no Stop would be sent.\nWould end soups-tools's background session {ID}.\n"
                   "Dry run: nothing was sent or ended.\n")


def test_the_dry_run_of_a_running_session_says_it_would_end_it_later(world):
    claw(world)
    out = world.conduct("stop", "soups-tools", "--dry-run")[1]
    assert f"Would end soups-tools's background session {ID} once it has handed over.\n" in out and out.endswith("Dry run: nothing was sent.\n")
    assert stopped(world) == [] and sent(world) == []
    assert "Would end" not in world.conduct("stop", "soups-tools", "--dry-run", "--keep")[1]


def test_the_dry_run_of_a_busy_one_with_no_transcript_that_has_handed_over(world):
    folder = claw(world, None, handover=True)
    world.live([one(folder, status="busy")])
    out = world.conduct("stop", "soups-tools", "--dry-run")[1]
    assert (f"Would end soups-tools's background session {ID} once its turn is seen to be over (claude lists it as busy, and its transcript cannot tell whether "
            "its turn is over).\n") in out


def test_dream_then_stop_gives_the_line_that_ends_it_and_ends_nothing(world):
    claw(world)
    code, out, err = world.conduct("dream", "soups-tools", "--then", "stop")
    assert (code, err) == (0, "") and stopped(world) == []
    assert out.endswith("When soups-tools has handed over, end its background session with: conduct stop soups-tools\n")
    assert "end its background session" in world.conduct("dream", "soups-tools", "--then", "stop", "--dry-run")[1]
    for argv in (("dream", "soups-tools"), ("dormant", "soups-tools")):
        assert "end its background session" not in world.conduct(*argv)[1]


def test_dream_then_stop_of_a_desktop_session_says_nothing_of_it(world):
    folder = claw(world)
    world.live([one(folder, None, kind="interactive")])
    assert "end its background session" not in world.conduct("dream", "soups-tools", "--then", "stop")[1]


@pytest.mark.parametrize("verb", ["dormant", "wake", "dream", "finish", "reset"])
def test_only_stop_has_keep(world, verb):
    claw(world)
    assert world.conduct(verb, "soups-tools", "--keep")[0] == 2


def test_the_claude_run_is_the_one_the_setting_names(world):
    claw(world, None, handover=True)
    gone(world)
    tools = os.path.join(world.home, "my tools")
    os.makedirs(tools)
    os.rename(os.path.join(world.bin, "claude"), os.path.join(tools, "claude"))
    world.write_conf("CLAUDE=~/my tools/claude\n")
    assert world.conduct("stop", "soups-tools")[1].endswith(ENDED)


def test_all_says_nothing_of_a_project_that_has_handed_over_with_no_background_session(world):
    folders = {n: world.project(n, "code", sister="") for n in ("soups-tools", "stews-tools", "pies-tools")}
    world.listing([entry("soups-tools", "fresh"), entry("stews-tools", None, handover=True), entry("pies-tools", None, handover=True)])
    world.live([one(folders["soups-tools"]), one(folders["stews-tools"], None, kind="interactive")])
    world.processes(watching("soups-tools"))
    gone(world, one(folders["stews-tools"], None, kind="interactive"))

    def over():
        world.listing([entry(n, None, handover=True) for n in folders])
    dry = world.conduct("stop", "--all", "--dry-run")[1]
    code, out, err = world.conduct("stop", "--all", sleep=after(world, over))
    assert (code, err) == (0, "") and stopped(world) == [["stop", ID]] and sent(world) == ["soups-tools"]
    assert "has handed over already" not in out + dry and "stews-tools" not in out and "pies-tools" not in out


def test_a_session_on_duty_with_an_earlier_handover_still_waiting_has_not_handed_over(world):
    claw(world, "fresh", handover=True)
    code, _out, err = world.conduct("stop", "soups-tools", "--wait", "20", sleep=after(world))
    assert code == 5 and stopped(world) == [] and "it has not handed over" in err


def test_the_sessions_are_not_looked_at_again_until_the_handover_has_come(world):
    claw(world)
    world.conduct("stop", "soups-tools", sleep=after(world))
    assert len(ran(world, "agents")) == 2           # once for the doorbell's look (Request 116, part 3), once for the ending's: none for each wait


def test_a_listing_lost_just_after_claude_stop_is_not_taken_for_the_session_gone(world):
    claw(world, None, handover=True)
    write_tree(world.bin, {"live-stopped.json": "Please sign in."})
    code, out, err = world.conduct("stop", "soups-tools", sleep=after(world))
    assert code == 7 and stopped(world) == [["stop", ID]] and "Ended" not in out and "or the listing could not be read" in err


def test_a_wait_that_runs_out_is_the_exit_code_although_another_ending_failed(world):
    folders = [world.project(n, "code", sister="") for n in ("soups-tools", "stews-tools")]
    world.listing([entry("soups-tools", None, handover=True), entry("stews-tools", "fresh")])
    world.live([one(folders[0]), one(folders[1], "ffff0000", "other")])
    world.fail("claude:stop")
    code, _out, err = world.conduct("stop", "--all", sleep=after(world))
    assert code == 5 and "soups-tools's background session" in err and "was not ended" in err
    assert "stews-tools's background session ffff0000 is still open" in err
