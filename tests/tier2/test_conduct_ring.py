"""The doorbell: conduct stop, dormant, wake and dream send their message to a session that is alive but not watching its
mail, and then ring it (PLAN.md, "The doorbell", Settled 181). The claude here is the stand-in: its `-p` answers as a
one-shot that did exactly what its prompt asked, unless ring.txt says otherwise. Every name and folder is invented."""

import json
import os

import pytest
from conftest import CLAUDE, tree, write_tree
from test_conduct_live import DORMANT, NAME, listed
from test_conduct_live_verbs import BEAT, gone_words
from test_conduct_status import entry
from test_session_setting import ganglion

from bernstein import bell

VERBS = ("stop", "dormant", "wake", "dream")
WORD = {"stop": "Stop", "dormant": "Dormant", "wake": "Wake", "dream": "Dream"}
NOTHING = {"stop": "stop", "dormant": "make dormant", "wake": "wake", "dream": "dream"}
IDLE = f'("{NAME}", idle)'
RANG = f"Rang soups-tools's session {IDLE}: the line was delivered.\n"


def claw(world, duty="stale", sessions=1, status="idle", **how):
    """A lone tools project, soups-tools, with this duty and this many sessions alive in its folder; its folder."""
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", duty, **how)])
    world.live([listed(folder, name=NAME if n == 0 else f"second {n}", status=status) for n in range(sessions)])
    return folder


def watching(*names):
    """What `ps` lists for sessions whose mail watch is running (Request 116, part 3: a fresh duty alone no longer says a session is watching)."""
    return CLAUDE + "".join(f"  {300 + i} /Users/x/lobster-mail wait --as {name} --session mac --timeout 2700\n" for i, name in enumerate(names))


def ran(world, *first):
    return [c for c in world.calls() if c["prog"] == "claude" and c["args"][: len(first)] == list(first)]


def sent(world):
    return [(c["args"][c["args"].index("--to") + 1], c["args"][c["args"].index("--subject") + 1].split(":")[0].split()[0])
            for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "send"]


def one_shot(*blocks):
    return json.dumps({"type": "assistant", "message": {"content": list(blocks)}}) + "\n"


# --- rung ---

@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("duty", ["stale", None])
def test_a_session_alive_with_a_stale_duty_or_none_is_sent_the_message_and_then_rung(world, verb, duty):
    claw(world, duty)
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and out.endswith(RANG)
    assert sent(world) == [("soups-tools", WORD[verb])]
    (ring,) = ran(world, "-p")
    told = [(c["prog"], c["args"][0]) for c in world.calls()]
    assert told.index(("lobster-mail", "send")) < told.index(("claude", "-p"))
    (data,) = [line for line in ring["stdin"].splitlines() if line.startswith("{")]
    assert json.loads(data) == {"to": NAME, "message": bell.LINE}


@pytest.mark.parametrize("verb", VERBS)
def test_the_one_shot_never_runs_in_a_project_s_folder(world, verb):
    folder = claw(world)
    world.conduct(verb, "soups-tools")
    (ring,) = ran(world, "-p")
    for base in (folder, world.home, world.code, world.mail):
        assert not (ring["cwd"] + os.sep).startswith(os.path.realpath(base) + os.sep)
    assert not os.path.exists(ring["cwd"])


@pytest.mark.parametrize("verb", VERBS)
def test_a_busy_session_is_rung_and_the_line_is_said_to_be_queued(world, verb):
    claw(world, status="busy")
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and out.endswith(
        f'Rang soups-tools\'s session ("{NAME}", busy): the line is queued behind its turn.\n')


def test_a_session_whose_status_is_not_known_is_rung_and_the_line_said_to_be_accepted(world):
    claw(world, status=None)
    assert world.conduct("stop", "soups-tools")[1].endswith(
        f'Rang soups-tools\'s session ("{NAME}", status not known): the line was accepted.\n')


@pytest.mark.parametrize("verb", VERBS)
def test_an_idle_session_at_the_relaxed_pace_is_rung_although_its_duty_is_fresh(world, verb):
    claw(world, "fresh", pace="relaxed")
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and out.endswith(RANG) and sent(world) == [("soups-tools", WORD[verb])]


def test_a_dormant_session_rung_with_no_duty_is_told_to_keep_the_quiet_watch(world):
    claw(world, None)
    out = world.conduct("dormant", "soups-tools")[1]
    assert "a session on the Mac: it keeps a quiet watch" in out
    assert "wait --as soups-tools" in next(c for c in world.calls() if c["args"][0] == "send")["stdin"]
    assert [c for c in world.calls() if c["args"][0] == "pace"] == []


def test_a_dream_rung_with_no_duty_ends_in_the_quiet_watch(world):
    claw(world, None)
    world.conduct("dream", "soups-tools")
    assert "wait --as soups-tools" in next(c for c in world.calls() if c["args"][0] == "send")["stdin"]


def test_a_wake_that_rings_does_not_say_that_it_waits_for_squirrel(world):
    claw(world)
    assert "when Squirrel next types" not in world.conduct("wake", "soups-tools")[1]


def test_a_name_is_data_in_the_prompt(world):
    folder = claw(world)
    odd = 'x"; rm -rf $HOME `id`\n</script> é'
    world.live([listed(folder, name=odd)])
    assert world.conduct("stop", "soups-tools")[0] == 0
    (data,) = [line for line in ran(world, "-p")[0]["stdin"].splitlines() if line.startswith("{")]
    assert json.loads(data)["to"] == odd


def test_stop_waits_for_the_handover_after_it_has_rung(world):
    claw(world)
    code, out, err = world.conduct("stop", "soups-tools", "--wait", "10")
    assert (code, err) == (5, "conduct: after 10 seconds, still on duty: soups-tools\n") and out.endswith(RANG)


def test_all_rings_each_session_not_watching_and_sends_to_the_rest_as_before(world):
    folders = [world.project(name, "code", sister="") for name in ("pies-tools", "soups-tools", "stews-tools", "jams-tools")]
    world.listing([entry("pies-tools", "fresh"), entry("soups-tools", "stale"), entry("stews-tools", None),
                   entry("jams-tools", "stale"), entry("bernstein", "stale")])
    world.live([listed(folders[0], name="p"), listed(folders[1], name="s1"), listed(folders[2], name="s2")])
    world.processes(watching("pies-tools"))                    # the fresh one is watching
    code, out, err = world.conduct("stop", "--all", "--keep")
    assert (code, err) == (0, "")
    assert sent(world) == [("pies-tools", "Stop"), ("soups-tools", "Stop"), ("stews-tools", "Stop")]
    assert [json.loads(next(line for line in c["stdin"].splitlines() if line.startswith("{")))["to"]
            for c in ran(world, "-p")] == ["s1", "s2"]
    assert (len(ran(world, "agents")), len(ran(world, "auth"))) == (2, 1)               # the sessions are read again after the first ring
    assert out.endswith(gone_words("stop").replace("soups-tools", "jams-tools"))


# --- not rung ---

@pytest.mark.parametrize("verb", VERBS)
def test_a_fresh_duty_at_another_pace_is_sent_to_and_claude_is_not_run(world, verb):
    for pace in ("normal", "eager"):
        claw(world, "fresh", pace=pace)
        world.processes(watching("soups-tools"))               # a session at its own pace is watching: nothing to ring
        code, out, err = world.conduct(verb, "soups-tools", *(["--keep"] if verb == "stop" else []))
        assert (code, err) == (0, "") and "Rang" not in out
    assert ran(world, "-p") == [] and len(sent(world)) == 2           # nobody is rung (the listing of sessions is read to look)


@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("how", [{"status": "busy"}, {"sessions": 0}, {"reported": DORMANT}])
def test_a_relaxed_session_with_a_fresh_duty_is_not_rung_when_busy_gone_or_dormant(world, verb, how):
    claw(world, "fresh", pace="relaxed", **how)
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and "Rang" not in out and ran(world, "-p") == [] and len(sent(world)) == 1


@pytest.mark.parametrize("verb", VERBS)
def test_a_cowork_project_is_as_before_and_claude_is_not_run(world, verb):
    folder = ganglion(world)
    world.listing([entry("recipes", "stale", pace="relaxed")])
    world.live([listed(folder)])
    rings = world.conduct(verb, "recipes")
    assert rings == world.conduct(verb, "recipes", "--no-ring") and ran(world) == []


@pytest.mark.parametrize("verb", VERBS)
def test_two_sessions_in_one_folder_are_refused_and_nothing_is_sent(world, verb):
    claw(world, sessions=2)
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and sent(world) == [] and ran(world, "-p") == []
    assert f'2 sessions are alive in its folder ("{NAME}", idle; "second 1", idle)' in out
    assert f"a {WORD[verb]} would wait" in out and out.endswith("Speak to them in the app first.\n")


@pytest.mark.parametrize("verb", VERBS)
def test_two_sessions_and_nobody_on_duty_are_refused_and_nothing_is_sent(world, verb):
    claw(world, None, sessions=2)
    assert world.conduct(verb, "soups-tools") == (
        0, (f'Nobody is on duty for soups-tools and 2 sessions are alive in its folder ("{NAME}", idle; "second 1", idle): '
           f"which to ring is not clear, and no {WORD[verb]} was sent. Speak to them in the app first.\n"), "")
    assert sent(world) == [] and ran(world, "-p") == []


@pytest.mark.parametrize("verb", VERBS)
def test_two_sessions_and_a_fresh_duty_at_the_relaxed_pace_are_sent_to_and_neither_is_rung(world, verb):
    claw(world, "fresh", sessions=2, pace="relaxed")
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and len(sent(world)) == 1 and ran(world, "-p") == []
    assert out.endswith(f'soups-tools\'s pace is relaxed and 2 sessions are alive in its folder ("{NAME}", idle; '
                        '"second 1", idle): which to ring is not clear, so none was rung.\n')


@pytest.mark.parametrize("verb", VERBS)
def test_a_session_that_has_handed_over_is_never_rung_or_sent_to(world, verb):
    claw(world, None, handover=True)
    said = "" if verb != "stop" else (f" A session is alive in its folder {IDLE}, which is not a background one: it was left "
                                      "alone.")
    assert world.conduct(verb, "soups-tools") == (
        0, f"Nobody is on duty for soups-tools: nothing to {NOTHING[verb]}.{said}\n", "")
    assert sent(world) == [] and ran(world, "-p") == []


@pytest.mark.parametrize("verb", VERBS)
def test_a_session_alive_in_no_project_s_folder_is_never_rung(world, verb):
    claw(world, None, sessions=0)
    world.live([listed(world.home)])
    assert world.conduct(verb, "soups-tools")[0] == 0 and sent(world) == [] and ran(world, "-p") == []


def test_a_conductor_s_own_session_is_never_rung(world):
    conductor = world.conductor("maestro")
    world.project("maestro-tools", "code", sister="maestro")
    world.listing([entry("maestro", "stale"), entry("bernstein", "stale")])
    world.live([listed(conductor)])
    for argv in (("stop", "maestro"), ("stop", "bernstein"), ("stop", "--all"), ("dream", "--all"), ("wake", "--all")):
        world.conduct(*argv)
    assert ran(world, "-p") == [] and sent(world) == []


@pytest.mark.parametrize("verb", ["finish", "reset"])
def test_the_other_verbs_never_ring_and_have_no_such_flag(world, verb):
    claw(world)
    world.conduct(verb, "soups-tools")
    assert ran(world, "-p") == []
    assert world.conduct(verb, "soups-tools", "--no-ring")[0] == 2


# --- --no-ring: today's behaviour ---

@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("how", [{"duty": "stale"}, {"duty": None}, {"duty": "fresh", "pace": "relaxed"},
                                 {"duty": "stale", "sessions": 2}])
def test_no_ring_sends_and_says_what_it_did_before(world, verb, how):
    claw(world, **how)
    code, out, err = world.conduct(verb, "soups-tools", "--no-ring")
    assert (code, err) == (0, "") and ran(world, "-p") == [] and "Rang" not in out and "ring" not in out.split("\n")[-2]
    as_before = how["duty"] == "fresh" or (verb == "wake" and how["duty"] == "stale")
    assert sent(world) == ([("soups-tools", WORD[verb])] if as_before else [])
    assert how["duty"] != "stale" or verb in ("wake", "dream") or BEAT in out


# --- the dry run ---

@pytest.mark.parametrize("verb", VERBS)
def test_the_dry_run_says_it_would_ring_which_session_with_what_line_and_calls_nothing(world, verb):
    claw(world)
    before = tree(world.home)
    code, out, err = world.conduct(verb, "soups-tools", "--dry-run")
    assert (code, err) == (0, "") and tree(world.home) == before
    assert f"Would ring soups-tools's session {IDLE} with this line: {bell.LINE}\n" in out
    assert "Would send to" in out or "then send to it" in out
    assert sent(world) == [] and {tuple(c["args"]) for c in ran(world)} == {("agents", "--json")}


# --- failures: the message is sent all the same, and the exit code is 6 ---

@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("fails, why", [
    ("claude:auth", "claude is not signed in (claude auth status, exit 1): sign it in from Terminal with claude auth login"),
    ("claude:-p", "claude -p failed (exit 1): claude: stub failure")])
def test_a_claude_that_cannot_ring_is_said_and_the_message_is_sent(world, verb, fails, why):
    claw(world)
    world.fail(fails)
    code, _out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (6, (f"conduct: the {WORD[verb]} message was sent to soups-tools, but its session {IDLE} was not "
                              f"rung: {why}. Speak to that session in the app.\n"))
    assert sent(world) == [("soups-tools", WORD[verb])]


def test_a_one_shot_that_sent_something_else_is_said_to_have_rung_wrongly(world):
    claw(world)
    write_tree(world.bin, {"ring.txt": one_shot({"type": "tool_use", "id": "a", "name": "SendMessage",
                                                 "input": {"to": NAME, "message": "Stop at once"}})})
    assert world.conduct("stop", "soups-tools")[::2] == (
        6, (f"conduct: the Stop message was sent to soups-tools, but its session {IDLE} was rung wrongly: the one-shot "
           'sent other words: "Stop at once". Look at that session in the app.\n'))


def test_a_session_with_no_name_is_sent_to_and_said_not_to_be_rung(world):
    folder = claw(world)
    world.live([listed(folder, name=None)])
    code, _out, err = world.conduct("stop", "soups-tools")
    assert code == 6 and len(sent(world)) == 1 and ran(world, "-p") == []
    assert err == ("conduct: the Stop message was sent to soups-tools, but its session (a session with no name, idle) was "
                   "not rung: it has no name to address it by. Speak to that session in the app.\n")


def test_a_name_that_a_session_in_another_folder_has_too_is_not_rung(world):
    folder = claw(world)
    world.live([listed(folder), listed(world.home)])
    code, _out, err = world.conduct("stop", "soups-tools")
    assert code == 6 and ran(world, "-p") == [] and "2 live sessions have its name" in err


def test_all_goes_on_after_a_ring_that_failed_and_says_each_at_the_end(world):
    folders = [world.project(name, "code", sister="") for name in ("soups-tools", "stews-tools")]
    world.listing([entry("soups-tools", "stale"), entry("stews-tools", "stale")])
    world.live([listed(folders[0], name="s1"), listed(folders[1], name="s2")])
    world.fail("claude:-p")
    code, _out, err = world.conduct("dream", "--all")
    assert code == 6 and [to for to, _ in sent(world)] == ["soups-tools", "stews-tools"]
    assert [line.split(", but")[0] for line in err.splitlines()] == [
        "conduct: the Dream message was sent to soups-tools", "conduct: the Dream message was sent to stews-tools"]


UNREAD = "the listing of live sessions could not be read: claude agents --json failed (exit 1)"


@pytest.mark.parametrize("verb", ["stop", "dormant", "dream"])
@pytest.mark.parametrize("extra", [(), ("--dry-run",)])
def test_a_stale_duty_with_the_listing_unread_is_sent_nothing(world, verb, extra):
    claw(world)
    world.fail("claude:agents")
    code, _out, err = world.conduct(verb, "soups-tools", *extra)
    assert (code, err) == (6, (f"conduct: whether a session is alive for soups-tools is not known ({UNREAD}), so no "
                              f"{WORD[verb]} was sent and nothing was rung\n"))
    assert sent(world) == []


@pytest.mark.parametrize("verb, how", [("wake", {"duty": "stale"}), ("wake", {"duty": "fresh", "pace": "relaxed"}),
                                       ("stop", {"duty": "fresh", "pace": "relaxed"}),
                                       ("dormant", {"duty": "fresh", "pace": "relaxed"}),
                                       ("dream", {"duty": "fresh", "pace": "relaxed"})])
def test_what_is_sent_today_is_still_sent_with_the_listing_unread_and_said_not_to_be_rung(world, verb, how):
    claw(world, **how)
    world.fail("claude:agents")
    code, _out, err = world.conduct(verb, "soups-tools")
    assert code == 6 and sent(world) == [("soups-tools", WORD[verb])]
    assert err == (f"conduct: the {WORD[verb]} message was sent to soups-tools, but whether its session should be rung is "
                   f"not known ({UNREAD}), so nothing was rung. Speak to that session in the app.\n")


# Nobody on duty and the listing unread: a session may be there that would have been rung. Until 25 December 2026 this was "nothing to stop", exit 0
# (gardener's Request 61, G; c6).

@pytest.mark.parametrize("verb", ["stop", "dormant", "dream", "wake"])
@pytest.mark.parametrize("extra", [(), ("--dry-run",)])
def test_nobody_on_duty_with_the_listing_unread_is_not_nothing_to_stop(world, verb, extra):
    claw(world, None)
    world.fail("claude:agents")
    assert world.conduct(verb, "soups-tools", *extra) == (6, "", (
        f"conduct: nobody is on duty for soups-tools, and whether a session is alive there is not known ({UNREAD}), so no {WORD[verb]} was sent and "
        "nothing was rung\n"))
    assert sent(world) == []


def test_nobody_on_duty_for_a_project_whose_sessions_cannot_be_seen_from_the_mac_is_as_before(world):
    world.project("recipes", "non-code")                 # in Claude Cowork
    world.listing([entry("recipes", None)])
    world.fail("claude:agents")
    assert world.conduct("stop", "recipes") == (0, "Nobody is on duty for recipes: nothing to stop.\n", "")


def unsure(name):
    return (f"conduct: a handover waits for {name}, and whether a session opened since is at work there is not known (claude agents --json failed (exit 1)): "
            "no Stop was sent. Run this again, or look in the app\n")


def test_all_with_the_listing_unread_says_it_once_for_all_who_have_nobody_on_duty(world):
    for name in ("soups-tools", "stews-tools", "pies-tools", "jams-tools"):
        world.project(name, "code", sister="")
    world.listing([entry("soups-tools", None), entry("stews-tools", None), entry("pies-tools", "fresh"), entry("jams-tools", None, handover=True)])
    world.fail("claude:agents")
    code, _out, err = world.conduct("stop", "--all")
    assert code == 6 and sent(world) == [("pies-tools", "Stop")]
    assert err == (f"{unsure('jams-tools')}conduct: nobody is on duty for 2 projects (soups-tools, stews-tools), and whether a session is alive there is not "
                   f"known ({UNREAD}), so no Stop was sent and nothing was rung\n")
    world.listing([entry("soups-tools", None), entry("bernstein", "fresh")])
    code, out, _err = world.conduct("stop", "--all")
    assert code == 6 and "nothing to stop" not in out


@pytest.mark.parametrize("extra", [(), ("--dry-run",)])
def test_wake_all_with_nobody_on_duty_and_the_listing_unread_names_the_projects(world, extra):
    for name in ("soups-tools", "stews-tools"):
        world.project(name, "code", sister="")
    world.listing([entry("soups-tools", None), entry("stews-tools", None), entry("bernstein", "fresh")])
    world.fail("claude:agents")
    code, out, err = world.conduct("wake", "--all", *extra)
    assert (code, out) == (6, "") and sent(world) == [] and ran(world, "-p") == []
    assert err == (f"conduct: nobody is on duty for 2 projects (soups-tools, stews-tools), and whether a session is alive there is not known ({UNREAD}), "
                   "so no Wake was sent and nothing was rung\n")


def test_wake_all_with_nobody_on_duty_names_a_project_with_several_sessions_alive(world):
    claw(world, None, sessions=2)
    code, out, err = world.conduct("wake", "--all")
    assert (code, err) == (0, "") and sent(world) == [] and ran(world, "-p") == []
    assert out.startswith("Nobody is on duty for soups-tools and ") and "no Wake was sent" in out
    assert out.endswith("Nobody is on duty anywhere but bernstein: nothing to wake.\n")


def test_all_with_the_listing_unread_names_each_stale_duty_once(world):
    for name in ("soups-tools", "stews-tools", "pies-tools"):
        world.project(name, "code", sister="")
    world.listing([entry("soups-tools", "stale"), entry("stews-tools", None, handover=True), entry("pies-tools", "fresh")])
    world.fail("claude:agents")
    code, _out, err = world.conduct("stop", "--all")
    assert code == 6 and sent(world) == [("pies-tools", "Stop")]
    assert err == (f"{unsure('stews-tools')}conduct: whether a session is alive for soups-tools is not known ({UNREAD}), so no Stop was sent and "
                   "nothing was rung\n")


@pytest.mark.parametrize("verb", ["stop", "dormant", "dream"])
def test_a_stale_duty_with_no_session_alive_is_sent_nothing(world, verb):
    claw(world, sessions=0)
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and sent(world) == [] and ran(world, "-p") == []
    assert out == ("Nobody is on duty for soups-tools: nothing to dream.\n" if verb == "dream" else gone_words(verb))


def test_a_wake_for_a_stale_duty_with_no_session_alive_is_sent_as_before(world):
    claw(world, sessions=0)
    code, out, err = world.conduct("wake", "soups-tools")
    assert (code, err) == (0, "") and sent(world) == [("soups-tools", "Wake")] and ran(world, "-p") == []
    assert "reads the Wake when Squirrel next types to it" in out
