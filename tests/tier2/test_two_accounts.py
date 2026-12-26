"""The commands that look see the sessions of every Claude account that a project is on (Request 155, piece 3; PLAN.md): conduct status, waiting, watch and
check. claude and session-check are the stand-ins, which answer by the CLAUDE_CONFIG_DIR they are given; every account, project, session and transcript is
invented. No other test points anything at an account's folder: the real `claude agents` writes in the one it is given, and makes one that is not there."""

import json
import os

import pytest
from conftest import tree
from test_conduct_check import Factory
from test_conduct_context import MEASURES
from test_conduct_live import listed, transcript
from test_conduct_status import entry
from test_conduct_watch import ASKING
from test_conduct_watch import transcript as asks
from test_other_account import SIGNED, SOUPS, STEWS, claw
from test_set_conf import setconf

A, B, C = (f"{n}{n}{n}{n}{n}{n}{n}{n}-0000-4000-8000-000000000000" for n in "abc")


def two(world, stews="fresh", soups="fresh", signed_in=True, on=("second",)):
    """stews-tools on the account second, whose folder is set up, and soups-tools on the first; (their folders, the account's)."""
    world.write_conf(SIGNED + "".join(f"{key}={world.home}/.bernstein/{key.lower()}\n" for key in ("AT_WORK", "CHECK_STATE", "CHECK_LOG")))
    account = world.account(*on, signed_in=signed_in)
    folders = claw(world, STEWS, "second"), claw(world, SOUPS)
    world.listing([entry(STEWS, stews), entry(SOUPS, soups)])
    return folders, account


def alive(folder, sid=A, name="stews 1", **how):
    return listed(folder, name=name, sid=sid, **how)


def status(world):
    """({mailbox: its row}, everything status --json printed, what it said on standard error)."""
    code, out, err = world.conduct("status", "--json")
    assert code == 0
    top = json.loads(out)
    return {r["mailbox"]: r for r in top["mailboxes"]}, top, err


def asked(world, verb="agents"):
    """The account's folder, or None for the first, of each call of `claude VERB`, in order."""
    return [c.get("config") for c in world.calls() if c["prog"] == "claude" and c["args"][0] == verb]


# --- conduct status ---

def test_status_sees_the_session_of_a_project_on_the_second_account(world):
    (stews, soups), account = two(world)
    world.live([alive(soups, B, "soups 1")])
    world.live([alive(stews)], "second")
    rows, top, err = status(world)
    assert err == "" and asked(world) == [None, account]
    assert (rows[STEWS]["live"]["name"], rows[STEWS]["live"]["account"], rows[STEWS]["live_note"]) == ("stews 1", "second", None)
    assert rows[SOUPS]["live"]["name"] == "soups 1" and "account" not in rows[SOUPS]["live"] and "live_unread" not in rows[STEWS]
    assert top["accounts"] == [{"account": "second", "read": True, "why": None}] and top["live_elsewhere"] == []
    line = next(line for line in world.conduct("status")[1].splitlines() if line.startswith(STEWS))
    assert "  on the Claude account second  alive (\"stews 1\", idle, on the Claude account second)" in line


def test_an_account_that_no_project_is_on_is_not_asked(world):
    two(world)
    world.write_conf(SIGNED)
    with open(os.path.join(world.code, STEWS, "lobster.conf"), "w", encoding="utf-8") as f:
        f.write("KIND=code\nSELF=stews-tools\nMODEL=opus\nEFFORT=high\nACCOUNT=\n")
    rows, top, _ = status(world)
    assert asked(world) == [None] and "accounts" not in top and rows[STEWS]["refused"] is None


@pytest.mark.parametrize("signed, given", [(SIGNED, None), ("", "/elsewhere/.claude-second")])
def test_the_first_account_is_asked_without_the_variable_where_further_ones_are_set_up(world, monkeypatch, signed, given):
    """With none set up the variable a run was given stands: bernstein's trial by hand goes by it."""
    two(world)
    world.write_conf(signed)
    if not signed:
        claw(world, "pies-tools")
        os.remove(os.path.join(world.code, STEWS, "lobster.conf"))
    env = dict(world.env(), CLAUDE_CONFIG_DIR="/elsewhere/.claude-second")
    monkeypatch.setattr(world, "env", lambda: env)
    status(world)
    assert asked(world)[0] == given
    world.conduct("stop", SOUPS, "--dry-run")
    assert asked(world)[-1] == given


@pytest.mark.parametrize("made", ["no folder", "no file"])
def test_a_folder_that_is_not_set_up_is_never_asked_and_never_made(world, made):
    (_stews, soups), account = two(world)
    os.remove(os.path.join(account, ".claude.json"))
    if made == "no folder":
        os.remove(os.path.join(account, "projects", "README"))
        os.rmdir(os.path.join(account, "projects"))
        os.rmdir(account)
    before = tree(world.home)
    world.live([alive(soups, B, "soups 1")])
    rows, top, err = status(world)
    why = f"{account} is not the folder of an account that was ever signed in to (it has no .claude.json)"
    assert asked(world) == [None] and asked(world, "auth") == [] and {k: v for k, v in tree(world.home).items() if ".bernstein" not in k} == before
    assert (rows[STEWS]["live"], rows[STEWS]["live_note"], rows[STEWS]["live_unread"]) == (None, None, why)
    assert rows[SOUPS]["live"]["name"] == "soups 1" and "live_unread" not in rows[SOUPS]
    assert top["accounts"] == [{"account": "second", "read": False, "why": why}] and top["live_listing"] == {"read": True, "why": None}
    assert err == (f"conduct status: the listing of live sessions on the Claude account second could not be read ({why}): nothing is said of which of its "
                   "sessions are alive.\n")


def test_no_session_is_believed_only_of_an_account_that_is_signed_in(world):
    (_stews, soups), account = two(world, stews="stale")
    world.live([alive(soups, B, "soups 1")])
    rows, _top, err = status(world)
    assert (rows[STEWS]["live"], rows[STEWS]["live_note"], err) == (None, "no session alive: it ended without a handover", "")
    assert asked(world, "auth") == [account]
    two_out = world.account(signed_in=False)
    rows, top, err = status(world)
    claude = os.path.join(world.bin, "claude")
    why = (f"no session is listed there, and claude is not signed in (claude auth status, exit 1): sign it in from Terminal with "
           f"CLAUDE_CONFIG_DIR='{two_out}' claude auth login")
    assert rows[STEWS]["live_note"] is None and rows[STEWS]["live_unread"].replace(claude, "claude") == why
    assert top["accounts"][0]["read"] is True and "on the Claude account second" in err


def test_a_session_that_is_alive_is_believed_though_nobody_asks_whether_the_account_is_signed_in(world):
    (stews, soups), _account = two(world, signed_in=False)
    world.live([alive(soups, B, "soups 1")])
    world.live([alive(stews)], "second")
    rows, _top, err = status(world)
    assert rows[STEWS]["live"]["name"] == "stews 1" and err == "" and asked(world, "auth") == []


def test_what_cannot_be_read_of_one_account_blinds_its_own_projects_alone(world):
    (stews, soups), _account = two(world)
    world.live([alive(soups, B, "soups 1")])
    world.live("no JSON", "second")
    rows, _top, err = status(world)
    assert rows[SOUPS]["live"]["name"] == "soups 1" and rows[STEWS]["live"] is None and "did not print the expected JSON" in rows[STEWS]["live_unread"]
    assert "the listing of live sessions on the Claude account second could not be read (" in err
    world.live("no JSON")
    world.live([alive(stews)], "second")
    rows, top, err = status(world)
    assert rows[STEWS]["live"]["name"] == "stews 1" and "live_unread" not in rows[STEWS]
    assert rows[SOUPS]["live"] is None and rows[SOUPS]["live_note"] is None and "did not print the expected JSON" in rows[SOUPS]["live_unread"]
    assert top["live_listing"]["read"] is False and "conduct status: the listing of live sessions could not be read (" in err


def test_an_account_that_the_settings_do_not_name_is_not_known(world):
    two(world)
    world.write_conf("")
    rows, _top, err = status(world)
    why = f"ACCOUNTS in {world.conf} names no account second (it names none)"
    assert rows[STEWS]["live_unread"] == why and why in err and asked(world) == [None]


@pytest.mark.parametrize("on_first, on_second, note", [
    ([alive("STEWS")], [], "its session is on the first Claude account, and the project is on the Claude account second"),
    ([alive("STEWS")], [alive("STEWS", B, "stews 2")],
     "2 sessions alive in its folder; one of its sessions is on the first Claude account, and the project is on the Claude account second"),
    ([], [alive("STEWS"), alive("SOUPS", B, "soups 1")], "its session is on the Claude account second, and the project is on the first Claude account"),
])
def test_a_session_on_the_wrong_account_is_seen_and_said(world, on_first, on_second, note):
    (stews, soups), _account = two(world)
    place = {"STEWS": stews, "SOUPS": soups}
    world.live([dict(one, cwd=place[one["cwd"]]) for one in on_first])
    world.live([dict(one, cwd=place[one["cwd"]]) for one in on_second], "second")
    rows, _top, _err = status(world)
    row = rows[SOUPS if not on_first else STEWS]
    assert row["live_note"] == note and row["live"]["count"] == len(on_first) + len(on_second) - (0 if on_first else 1)
    assert row["offers"]["stop"]["ok"] is False and "Claude account second" in row["offers"]["restart"]["why"]


def test_a_session_of_the_second_account_in_no_project_s_folder_is_listed_with_its_account(world, tmp_path):
    two(world)
    world.live([alive(str(tmp_path))], "second")
    (one,) = status(world)[1]["live_elsewhere"]
    assert (one["name"], one["account"]) == ("stews 1", "second")


def test_the_reply_and_the_context_come_from_the_account_s_own_folder(world):
    (stews, soups), account = two(world)
    world.live([alive(soups, B, "soups 1")])
    world.live([alive(stews)], "second")
    transcript(world, B, model="the-first-s-model")
    transcript(world, A, model="the-second-s-model", root=os.path.join(account, "projects"))
    world.figure(A, percent=31, account="second")
    world.figure(B, percent=12)
    rows, _top, _err = status(world)
    assert [(rows[n]["live"]["model"], rows[n]["context"]["percent"]) for n in (STEWS, SOUPS)] == [("the-second-s-model", 31), ("the-first-s-model", 12)]
    assert sorted((c["args"][c["args"].index("--transcript") + 1], c.get("config")) for c in world.calls() if c["prog"] == "session-check") == [
        (A, account), (B, None)]
    status(world)                                       # kept for the next look, as those of the first account are
    assert len([c for c in world.calls() if c["prog"] == "session-check"]) == 2


def test_a_session_that_has_gone_is_looked_up_in_the_account_that_holds_its_transcript(world):
    (stews, _soups), account = two(world, stews=None)
    transcript(world, A, root=os.path.join(account, "projects"))
    path = world.app_record("11111111-1111-4111-8111-111111111111", sessionId="local_11111111-1111-4111-8111-111111111111", cwd=stews,
                            lastActivityAt=1792051200000, isArchived=False, title="stews")
    with open(path, encoding="utf-8") as f:
        record = json.load(f)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(dict(record, cliSessionId=A), f)
    world.figure(A, percent=44, account="second")
    assert status(world)[0][STEWS]["context"]["percent"] == 44


# --- conduct waiting and conduct watch ---

def test_waiting_lists_a_session_of_the_second_account_that_is_over_its_budget(world):
    (stews, _soups), _account = two(world)
    with open(world.conf, "a", encoding="utf-8") as f:
        f.write("REQUEST_BUDGET=150000\n")
    world.live([alive(stews)], "second")
    world.figure(A, tokens=308_744, measures=dict(MEASURES, startup=60_000, latest=308_744, growth=7), account="second")
    code, out, err = world.conduct("waiting", "--json")
    assert (code, err) == (0, "") and [one["session"] for one in json.loads(out)["over_budget"]] == ["stews 1"]
    world.live("no JSON", "second")
    code, out, err = world.conduct("waiting", "--json")
    assert code == 0 and json.loads(out)["over_budget"] == []
    assert "conduct waiting: the listing of live sessions on the Claude account second could not be read (" in err and err.count("\n") == 1


def test_watch_says_the_question_of_a_session_on_the_second_account(world):
    (stews, _soups), account = two(world)
    world.new_mail(STEWS, [])
    world.live([alive(stews, status="waiting")], "second")
    asks(world, ASKING, sid=A)
    os.makedirs(os.path.join(account, "projects", "-invented-folder"))
    os.rename(os.path.join(world.home, ".claude", "projects", "-invented-folder", A + ".jsonl"),
              os.path.join(account, "projects", "-invented-folder", A + ".jsonl"))
    code, out, err = world.conduct("watch", STEWS, "--timeout", "60")
    assert (code, err) == (0, "") and out.startswith(f'{STEWS}: its session "stews 1" is waiting for Squirrel at a question')


def test_watch_says_once_that_an_account_cannot_be_read_and_forgets_nothing_it_said(world):
    (stews, _soups), _account = two(world)
    for name in (STEWS, SOUPS):
        world.new_mail(name, [])
    world.live([alive(stews, status="waiting")], "second")
    assert world.conduct("watch", STEWS, SOUPS, "--timeout", "60")[0] == 0
    world.live("no JSON", "second")
    code, out, err = world.conduct("watch", STEWS, SOUPS, "--timeout", "120")
    assert (code, out) == (5, "") and err.count("the listing of live sessions on the Claude account second cannot be read (") == 1
    world.live([alive(stews, status="waiting")], "second")
    assert world.conduct("watch", STEWS, SOUPS, "--timeout", "60")[:2] == (5, "")           # said already, before it could not be read


# --- conduct check ---

@pytest.fixture
def factory(world):
    """A Factory whose stews-tools is on the account second: what has() gives it is listed there."""
    class TwoAccounts(Factory):
        def lay(self):
            super().lay()
            world.live([one for name, there in self.sessions.items() for one in there if name != STEWS])
            world.live(self.sessions.get(STEWS, []), "second")
    world.write_conf(SIGNED)
    world.account()
    made = TwoAccounts(world)
    made.has(STEWS, "idle").has(SOUPS, "idle")
    with open(os.path.join(made.pids[STEWS][1], "lobster.conf"), "a", encoding="utf-8") as f:
        f.write("ACCOUNT=second\n")
    return made


def test_check_sees_a_project_on_the_second_account_awake_and_puts_it_on_the_list(factory):
    code, out, err = factory.look(0)
    assert (code, err, factory.did()) == (0, "", [])
    assert f"{STEWS}: awake (idle, its mail watch running)\n" in out and f"{SOUPS}: awake (idle, its mail watch running)\n" in out
    assert factory.state()["projects"][STEWS]["on"] is True


def test_check_tells_bernstein_of_a_session_asleep_on_the_second_account_and_never_rings_it(factory):
    factory.look(0)
    factory.has(STEWS, "idle", watch=False)
    for minutes in range(5, 40, 5):
        factory.look(minutes)
    (told,) = factory.did()
    assert told[:4] == ("send", "podium", "bernstein", f"Factory check: {STEWS} is asleep")
    assert "it was not rung: it is on the Claude account second, where conduct check rings nobody yet" in told[4]


def test_check_does_not_ring_a_session_that_is_on_another_account_than_its_project(factory):
    factory.look(0)
    factory.has(SOUPS, watch=False)
    factory.has(STEWS, "idle")
    lay = factory.lay

    def astray():
        lay()
        factory.world.live(factory.sessions[STEWS] + [alive(factory.pids[SOUPS][1], C, "soups 1", pid=4777)], "second")
    factory.lay = astray
    for minutes in range(5, 40, 5):
        factory.look(minutes)
    assert [one[0] for one in factory.did()] == ["send"] and "on the Claude account second, where conduct check rings nobody yet" in factory.did()[0][4]


def test_check_tells_bernstein_that_a_session_on_the_second_account_has_gone(factory):
    factory.look(0)
    factory.has(STEWS)
    for minutes in range(5, 40, 5):
        factory.look(minutes)
    (told,) = factory.did()
    assert told[3] == f"Factory check: {STEWS} is gone"


def test_check_that_cannot_see_the_second_account_says_so_of_its_projects_alone(factory):
    factory.look(0)
    lay = factory.lay

    def blind():
        lay()
        factory.world.live("no JSON", "second")
    factory.lay = blind
    code, out, _err = factory.look(5)
    assert code == 4 and f"{SOUPS}: awake" in out and f"{STEWS}: awake" not in out
    assert f"{STEWS}: " in out and "whether a session of its is alive is not known (" in out and "did not print the expected JSON" in out
    assert factory.state()["projects"][STEWS]["on"] is True


# --- set-conf, on the way back ---

@pytest.mark.parametrize("to", ["", "third"])
def test_set_conf_does_not_take_a_project_from_the_second_account_under_its_session(world, to):
    (stews, _soups), _account = two(world, stews=None)
    world.write_conf("ACCOUNTS=second=~/.claude-second:third=~/.claude-third\n")
    world.live([alive(stews)], "second")
    before = tree(stews)
    code, out, err = setconf(world, STEWS, f"ACCOUNT={to}")
    assert (code, out) == (3, "") and tree(stews) == before
    assert err.startswith('set-conf: a session is alive in its folder ("stews 1", idle, on the Claude account second), and conduct could not end it once '
                          f"{STEWS} is on another account: end it first (")


def test_set_conf_does_not_take_the_second_account_for_empty_where_it_cannot_be_read(world):
    (stews, _soups), _account = two(world, stews=None, signed_in=False)
    before = tree(stews)
    code, out, err = setconf(world, STEWS, "ACCOUNT=")
    assert (code, out) == (4, "") and tree(stews) == before and "is not known (no session is listed there, and " in err


def test_set_conf_puts_a_project_back_from_an_account_that_was_never_signed_in_to(world):
    (_stews, _soups), account = two(world, stews=None)
    os.remove(os.path.join(account, ".claude.json"))
    assert setconf(world, STEWS, "ACCOUNT=")[0] == 0 and asked(world) == []


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_set_conf_puts_a_project_back_to_the_account_that_its_session_is_on(world, dry):
    (stews, _soups), _account = two(world, stews=None)
    world.live([alive(stews)])
    code, out, err = setconf(world, STEWS, "ACCOUNT=", *dry)
    assert (code, err) == (0, "") and "ACCOUNT=\n" in out


@pytest.mark.parametrize("written", ["third", "Second"])
def test_set_conf_mends_a_line_that_names_no_account(world, written):
    (stews, _soups), _account = two(world, stews=None)
    conf = os.path.join(stews, "lobster.conf")
    with open(conf, encoding="utf-8") as f:
        text = f.read()
    with open(conf, "w", encoding="utf-8") as f:
        f.write(text.replace("ACCOUNT=second", f"ACCOUNT={written}"))
    assert setconf(world, STEWS, "ACCOUNT=")[0] == 0


def test_a_session_with_no_id_is_taken_for_nobody_s_transcript(world):
    (stews, soups), _account = two(world)
    world.live([dict(alive(soups, B, "soups 1"), sessionId=None)])
    world.live([dict(alive(stews), sessionId=None)], "second")
    rows, _top, err = status(world)
    assert (rows[STEWS]["live"]["id"], rows[STEWS]["live"]["account"], rows[SOUPS]["live"]["name"], err) == (None, "second", "soups 1", "")


def test_the_text_of_status_says_where_it_is_not_known_whether_a_session_is_alive(world):
    two(world)
    world.live("no JSON", "second")
    line = next(line for line in world.conduct("status")[1].splitlines() if line.startswith(STEWS))
    assert "  on the Claude account second  whether a session of its is alive is not known" in line and "no session alive" not in line


def test_whether_an_account_is_signed_in_is_asked_once_for_all_its_projects(world):
    (_stews, soups), account = two(world, signed_in=False)
    world.live([alive(soups, B, "soups 1")])
    claw(world, "pies-tools", "second")
    world.listing([entry(name, "fresh") for name in (STEWS, SOUPS, "pies-tools")])
    rows, _top, err = status(world)
    assert rows[STEWS]["live_unread"] == rows["pies-tools"]["live_unread"] != "" and asked(world, "auth") == [account] and err.count("\n") == 1
