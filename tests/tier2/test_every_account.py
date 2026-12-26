"""What works on several projects at once does so on the Claude account of each (Request 155, part 2, the rest of piece B; stop --all has its own file): dormant,
wake, dream and ring --all, conduct rods, a notice's ring, conduct check's ring; and what conduct status offers and sees. claude is the stand-in, which
answers and is logged by the CLAUDE_CONFIG_DIR it is given; everything is invented."""

import json
import os

import pytest
from conftest import write_tree
from test_conduct_check import at
from test_conduct_status import entry
from test_feeler_on_the_mac import mac_feeler
from test_notice import notice, waits_unread
from test_on_its_account import acts, away, files, kept, lead, name_of, unread
from test_other_account import SIGNED, SOUPS, STEWS
from test_stop_every_account import both, told, trouble
from test_two_accounts import C, alive, asked, factory, status, two

assert factory          # a fixture

# --- the verbs with --all ---


@pytest.mark.parametrize("verb", ["dormant", "wake", "dream", "ring"])
def test_a_verb_with_all_reaches_each_project_on_its_own_account(world, verb):
    account = both(world)
    for name in (STEWS, SOUPS):
        waits_unread(world, name, "m1", "Read this.")
    code, out, err = world.conduct(verb, "--all")
    assert (code, err) == (0, "") and "Passed over" not in out and out.count("Rang ") == 2
    assert sorted(acts(world), key=str) == [("-p", account), ("-p", None)]
    assert sorted(told(world)) == ([] if verb == "ring" else [SOUPS, STEWS])


@pytest.mark.parametrize("verb", ["dormant", "wake", "dream"])
@pytest.mark.parametrize("how", ["signed out", "never set up", "not named", "no text"])
def test_whoever_is_on_duty_is_sent_the_message_whatever_is_wrong_with_the_account(world, how, verb):
    account = both(world, duty="fresh")
    trouble(world, how, account)
    code, out, _ = world.conduct(verb, "--all")
    assert code == 0 and sorted(told(world)) == [SOUPS, STEWS] and "Passed over" not in out


def test_ring_all_says_of_an_account_it_cannot_look_at_that_nobody_there_was_rung(world):
    account = both(world, duty="fresh")
    trouble(world, "never set up", account)
    for name in (STEWS, SOUPS):
        waits_unread(world, name, "m1", "Read this.")
    code, out, err = world.conduct("ring", "--all")
    assert code == 6 and acts(world) == [("-p", None)] and f"Rang {SOUPS}" in out
    assert f"whether a session is alive for {STEWS} is not known (" in err and "was ever signed in to" in err


def test_a_notice_rings_each_on_its_own_account(world, tmp_path):
    account = both(world, duty="fresh")
    (tmp_path / "body.md").write_text("News for {{PROJECT}}.\n", encoding="utf-8")
    code, out, err = notice(world, "--subject", "Notice: news", "--body", str(tmp_path / "body.md"), "--ring", STEWS, SOUPS)
    assert (code, err) == (0, "") and out.count("Rang ") == 2
    assert acts(world) == [("-p", account), ("-p", None)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_notice_rings_nobody_that_has_handed_over(world, tmp_path):
    both(world, duty="fresh")
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS, "fresh")])
    (tmp_path / "body.md").write_text("News for {{PROJECT}}.\n", encoding="utf-8")
    code, out, err = notice(world, "--subject", "Notice: news", "--body", str(tmp_path / "body.md"), "--ring", STEWS, SOUPS)
    assert (code, err) == (0, "") and acts(world) == [("-p", None)]
    assert f"Passed over: {STEWS}: it has handed over: the mail waits for its next session.\n" in out


def test_a_finish_goes_to_a_session_on_another_account_with_a_stale_duty_too(world):
    two(world)
    folder, _hook = mac_feeler(world)
    world.listing([entry("agents", "stale")])
    world.live([away(folder)], "second")
    code, out, _ = world.conduct("finish", "agents")
    assert code == 0 and out.startswith("Beware: ") and out.endswith("Sent the Finish message to agents.\n") and told(world) == ["agents"]
    world.listing([entry("agents", None, handover=True)])
    assert world.conduct("finish", "agents")[1].endswith("Nobody is on duty for agents: nothing to finish.\n")


def test_a_stop_that_may_wait_for_the_next_session_says_so_and_how_to_take_it_back(world):
    (_stews, soups), account = two(world, soups="stale")
    unread(world, "no JSON", account)
    kept(soups, "ACCOUNT=second\n")
    waits = (f"Whether anybody is there to read it is not known, as said above: if nobody is, it waits for the next session, and conduct cancel {SOUPS} takes "
             "it back within the hour.\n")
    assert world.conduct("stop", SOUPS)[1].endswith(f"Sent the Stop message to {SOUPS}.\n{waits}")
    assert waits not in world.conduct("stop", SOUPS, "--dry-run")[1] and waits not in world.conduct("wake", SOUPS)[1]
    world.live([alive(soups)])
    assert waits not in world.conduct("stop", SOUPS, "--keep")[1]                 # its own session is there
    world.listing([entry(SOUPS, None, handover=True)])
    assert waits not in world.conduct("stop", SOUPS, "--keep")[1]


def test_an_account_that_nobody_signed_in_to_comes_with_the_line_that_does(world):
    _folders, account = two(world)
    os.remove(os.path.join(account, ".claude.json"))
    err = world.conduct("reset", STEWS)[2]
    assert err.endswith(f"(it has no .claude.json): nothing was done. To sign it in, from Terminal: {lead(account)}claude auth login\n")


@pytest.mark.parametrize("name", [STEWS, SOUPS])
def test_a_notice_never_says_that_nobody_is_there_where_a_session_is_on_another_account(world, tmp_path, name):
    folders, _account = two(world)
    world.live([away(folders[name == SOUPS])], None if name == STEWS else "second")
    (tmp_path / "body.md").write_text("News for {{PROJECT}}.\n", encoding="utf-8")
    code, out, err = notice(world, "--subject", "Notice: news", "--body", str(tmp_path / "body.md"), "--ring", name)
    assert (code, err) == (0, "") and "no session is alive" not in out and acts(world) == []
    assert f"Passed over: {name}: its session is, or may be, on another Claude account, as said above" in out and "Beware: " in out


# --- the rods ---

def test_the_rods_set_every_projects_pace(factory):
    factory.look(0)
    for argv, pace in (("in", "relaxed"), ("out", "normal")):
        code, out, err = factory.world.conduct("rods", argv, now=at(1))
        assert (code, err) == (0, "") and f"Set the pace of {STEWS} to {pace}.\n" in out and f"Set the pace of {SOUPS} to {pace}.\n" in out
        assert "Passed over" not in out
        for name in (STEWS, SOUPS):
            factory.boxes[name]["pace"] = pace
        factory.lay()


# --- the standing check ---

def test_check_rings_a_session_asleep_on_its_own_account(factory):
    account = os.path.join(factory.world.home, ".claude-second")
    factory.look(0)
    factory.has(STEWS, "idle", watch=False)
    for minutes in range(5, 25, 5):
        factory.look(minutes)
    assert acts(factory.world) == [("-p", account)]
    assert "rings nobody" not in str(factory.did())


def test_check_does_not_ring_there_once_the_account_is_signed_out(factory):
    factory.look(0)
    factory.has(STEWS, "idle", watch=False)
    write_tree(factory.world.bin, {"on-.claude-second-auth-exit": "1"})
    for minutes in range(5, 25, 5):
        factory.look(minutes)
    assert acts(factory.world) == [] and "claude is not signed in" in str(factory.did())


def test_check_sees_a_session_on_another_account_that_no_project_is_on(factory):
    """A project whose session was started there by hand, before it has its line: it is not gone."""
    factory.look(0)
    conf = os.path.join(factory.pids[STEWS][1], "lobster.conf")
    with open(conf, encoding="utf-8") as f:
        text = f.read()
    with open(conf, "w", encoding="utf-8") as f:
        f.write(text.replace("ACCOUNT=second\n", ""))
    for minutes in range(5, 40, 5):
        code, out, _ = factory.look(minutes)
    assert factory.did() == [] and "GONE" not in out and code == 0


@pytest.mark.parametrize("how", ["signed out", "no JSON"])
def test_check_calls_nobody_gone_while_the_account_it_may_be_on_is_not_seen(factory, how):
    """The first day: ACCOUNTS is set, a project at work there has no line yet, and that account signs out."""
    factory.look(0)
    folder = factory.pids[STEWS][1]
    conf = os.path.join(folder, "lobster.conf")
    with open(conf, encoding="utf-8") as f:
        text = f.read()
    with open(conf, "w", encoding="utf-8") as f:
        f.write(text.replace("ACCOUNT=second\n", ""))
    write_tree(os.path.join(factory.world.home, ".claude-second"), {f"projects/{name_of(folder)}/x.jsonl": "{}\n"})
    lay = factory.lay

    def out_of_sight():
        lay()
        factory.world.live([] if how == "signed out" else "Please sign in.", "second")
        write_tree(factory.world.bin, {"on-.claude-second-auth-exit": "1" if how == "signed out" else "0"})
    factory.lay = out_of_sight
    for minutes in range(5, 40, 5):
        _code, out, _ = factory.look(minutes)
    assert "is gone" not in str(factory.did()) and "GONE" not in out and "a session of its may be alive on the Claude account second" in out
    row = status(factory.world)[0][STEWS]
    assert row["live_note"] is None and "a session of its may be alive on the Claude account second (" in row["live_unread"]


# --- conduct status ---

@pytest.mark.parametrize("how", ["never set up", "not named"])
def test_status_offers_nothing_on_an_account_where_nothing_can_be_done(world, how):
    _folders, account = two(world)
    trouble(world, how, account)
    row = status(world)[0][STEWS]
    assert row["offers"]["stop"]["ok"] is row["offers"]["restart"]["ok"] is False and row["account_unusable"] == row["offers"]["stop"]["why"]
    assert ("names no account second" if how == "not named" else "was ever signed in to") in row["account_unusable"]
    assert "account_unusable" not in status(world)[0][SOUPS]



def test_status_offers_a_stop_there_and_says_why_no_restart(world):
    (stews, _soups), _account = two(world)
    world.live([alive(stews)], "second")
    offers = status(world)[0][STEWS]["offers"]
    assert offers == {"stop": {"ok": True, "why": None}, "restart": {"ok": False, "why": (
        "it is on the Claude account second, and a session opened in the app is on the first: conduct stop, and then conduct start --background, in Terminal")}}


@pytest.mark.parametrize("name", [STEWS, SOUPS])
def test_status_offers_nothing_where_a_session_is_on_another_account_than_its_project(world, name):
    folders, _account = two(world)
    world.live([alive(folders[name == SOUPS], C, "stray")], None if name == STEWS else "second")
    no = {"ok": False, "why": "a session of its is on another Claude account than the project, where conduct can neither ring nor end it"}
    row = status(world)[0][name]
    assert row["offers"] == {"stop": no, "restart": no} and row["astray"] is True
    assert "astray" not in status(world)[0][STEWS if name == SOUPS else SOUPS]


def test_status_asks_every_account_that_is_set_up_though_no_project_is_on_it(world):
    (stews, _soups), account = two(world)
    with open(os.path.join(stews, "lobster.conf"), "w", encoding="utf-8") as f:
        f.write("KIND=code\nSELF=stews-tools\nMODEL=opus\nEFFORT=high\n")
    world.live([away(stews)], "second")
    rows, top, err = status(world)
    assert asked(world) == [None, account] and err == "" and top["accounts"] == [{"account": "second", "read": True, "why": None}]
    assert rows[STEWS]["live"]["account"] == "second" and "the project is on the first Claude account" in rows[STEWS]["live_note"]


def test_status_says_nothing_of_an_account_that_is_named_and_not_set_up_and_that_no_project_is_on(world):
    _folders, account = two(world)
    world.write_conf(SIGNED)
    os.remove(os.path.join(account, ".claude.json"))
    with open(os.path.join(world.code, STEWS, "lobster.conf"), "w", encoding="utf-8") as f:
        f.write("KIND=code\nSELF=stews-tools\nMODEL=opus\nEFFORT=high\n")
    before = files(world)
    _rows, top, err = status(world)
    assert err == "" and "accounts" not in top and asked(world) == [None] and files(world) == before and json.dumps(top)
