"""A project on another Claude account than the first (ACCOUNT in its lobster.conf; Request 155, piece 2): until conduct can work on that account,
whatever would start, stop, restart, ring or move it refuses, says why and does nothing. All is invented; no account's folder is made or asked."""

import json
import os

import pytest
from conftest import tree
from test_conduct import opened, sent
from test_conduct_restart import session
from test_conduct_status import entry
from test_feeler_on_the_mac import mac_feeler
from test_set_conf import setconf

STEWS, SOUPS = "stews-tools", "soups-tools"
SIGNED = "ACCOUNTS=second=~/.claude-second\n"


def claw(world, name, account=None):
    folder = world.project(name, "code", sister="")
    if account is not None:
        with open(os.path.join(folder, "lobster.conf"), "a", encoding="utf-8") as f:
            f.write(f"ACCOUNT={account}\n")
    return folder


def both(world, duty="fresh"):
    """stews-tools on the account second and soups-tools on the first, each on duty with a session alive in its folder."""
    world.write_conf(SIGNED)
    folders = claw(world, STEWS, "second"), claw(world, SOUPS)
    world.listing([entry(STEWS, duty), entry(SOUPS, duty)])
    world.live([session(folder) for folder in folders])
    return folders


def refusal(verb):
    return (f"conduct: {STEWS} is on the Claude account second (ACCOUNT in its lobster.conf), where conduct {verb} does not work yet: nothing was "
            f"done. Speak to its session by hand, or put the project back on the first account with set-conf {STEWS} ACCOUNT=\n")


def acted(world):
    """Every call that would have done something, or looked at sessions."""
    return [c for c in world.calls() if c["prog"] in ("claude", "open") or (c["prog"] == "lobster-mail" and c["args"][:2] != ["duty", "status"])]


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("argv", [("start",), ("start", "--background"), ("start", "--no-form"), ("start", "--beside"), ("stop",), ("restart",),
                                  ("finish",), ("dormant",), ("wake",), ("dream",), ("reset",), ("cancel",), ("ring",)])
def test_every_verb_that_acts_on_a_session_refuses_it(world, argv, dry):
    folders = both(world)
    before = [tree(folder) for folder in folders]
    code, out, err = world.conduct(argv[0], STEWS, *argv[1:], *dry)
    assert (code, out, err) == (3, "", refusal(argv[0]))
    assert acted(world) == [] and [tree(folder) for folder in folders] == before


def test_ring_names_the_one_it_refuses_among_others_and_rings_nobody(world):
    both(world)
    code, out, err = world.conduct("ring", SOUPS, STEWS)
    assert (code, out, err) == (3, "", refusal("ring")) and acted(world) == []


@pytest.mark.parametrize("argv", [("stop", "--all"), ("dormant", "--all"), ("dream", "--all"), ("ring", "--all")])
def test_all_passes_it_over_and_says_so(world, argv):
    both(world)
    code, out, _ = world.conduct(*argv, "--dry-run")
    assert code == 0
    assert out.startswith(f"Passed over: {STEWS}: it is on the Claude account second, where conduct {argv[0]} does not work yet.\n")
    assert out.count(STEWS) == (2 if argv[0] == "stop" else 1)          # stop says it again at its end
    code, out, _ = world.conduct(*argv)
    assert all(STEWS not in c["args"] for c in sent(world)) and opened(world) == []


def test_wake_all_passes_it_over(world):
    both(world)
    asleep = {"status": "dormant", "set": "2026-10-18T09:00:00Z", "until": None}
    world.listing([entry(STEWS, "fresh", reported=asleep), entry(SOUPS, "fresh", reported=asleep)])
    code, out, _ = world.conduct("wake", "--all")
    assert code == 0 and f"Passed over: {STEWS}: it is on the Claude account second" in out
    assert [c["args"][c["args"].index("--to") + 1] for c in sent(world)] == [SOUPS]


def test_status_offers_neither_verb_and_names_its_account(world):
    both(world)
    rows = {r["mailbox"]: r for r in json.loads(world.conduct("status", "--json")[1])["mailboxes"]}
    no = {"ok": False, "why": "it is on the Claude account second, where conduct does not work yet"}
    assert rows[STEWS]["offers"] == {"stop": no, "restart": no} and rows[STEWS]["account"] == "second"
    assert rows[SOUPS]["offers"]["stop"]["ok"] is True and "account" not in rows[SOUPS]      # on the first account a row is what it was


def test_the_standing_check_says_that_it_cannot_see_it_where_its_account_was_never_signed_in_to(world):
    both(world)
    with open(world.conf, "a", encoding="utf-8") as f:
        f.write("".join(f"{key}={world.home}/{key.lower()}\n" for key in ("AT_WORK", "CHECK_STATE", "CHECK_LOG")))
    world.conduct("check", "--in", STEWS)
    code, out, _ = world.conduct("check", "--dry-run")
    assert code == 4 and "whether a session of its is alive is not known (" in out and "is not the folder of an account that was ever signed in to" in out
    assert not [c for c in world.calls() if c["prog"] == "claude" and "agents" not in c["args"]]


# --- the line itself ---

def test_set_conf_writes_the_line_and_takes_it_out_again(world):
    world.write_conf(SIGNED)
    folder = claw(world, STEWS)
    world.listing([entry(STEWS)])
    code, out, err = setconf(world, STEWS, "ACCOUNT=second")
    assert (code, err) == (0, "") and "now: ACCOUNT=second (added as the last line)" in out
    code, out, err = setconf(world, STEWS, "ACCOUNT=")
    assert (code, err) == (0, "") and "now: ACCOUNT=\n" in out
    assert world.conduct("start", STEWS, "--dry-run")[0] == 0
    assert tree(folder)["lobster.conf"].endswith(b"ACCOUNT=\n")


@pytest.mark.parametrize("conf, value, why", [
    ("", "second", "ACCOUNTS in {conf} names no account second (it names none)"),
    (SIGNED, "third", "ACCOUNTS in {conf} names no account third (it names second)"),
    (SIGNED, "Second", "{file} says ACCOUNT=Second: an account's name has only a-z, 0-9 and -"),
])
def test_set_conf_refuses_an_account_that_is_not_there(world, conf, value, why):
    world.write_conf(conf)
    folder = claw(world, STEWS)
    world.listing([entry(STEWS)])
    before = tree(folder)
    code, out, err = setconf(world, STEWS, f"ACCOUNT={value}")
    assert (code, out) == (3, "") and tree(folder) == before
    assert why.format(conf=world.conf, file=os.path.join(folder, "lobster.conf")) in err


def test_a_project_in_cowork_or_a_conductor_has_no_account_of_its_own(world):
    folder = world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.write_conf(SIGNED)
    with open(os.path.join(folder, "lobster.conf"), "a", encoding="utf-8") as f:
        f.write("ACCOUNT=second\n")
    world.listing([entry("recipes")])
    (row,) = json.loads(world.conduct("status", "--json")[1])["mailboxes"]
    assert row["refused"] == (f"{folder}/lobster.conf says ACCOUNT=second, but only a project that runs in Claude Code on the Mac, and is no "
                              "conductor, can be on another Claude account: take the line out")


# --- what moves a project ---

def test_rename_and_promote_refuse_it(world):
    world.write_conf(SIGNED)
    folder = claw(world, STEWS, "second")
    world.listing([entry(STEWS)])
    before = tree(folder)
    code, _, err = world.rename(STEWS, "broths-tools")
    assert code == 3 and tree(folder) == before
    assert err == (f"rename-lobster: {STEWS} is on the Claude account second (ACCOUNT in its lobster.conf), where rename-lobster does not work yet: put "
                   f"it back on the first account with set-conf {STEWS} ACCOUNT= first; nothing was changed\n")


def test_with_no_account_named_anywhere_nothing_is_said_of_accounts(world):
    folder = claw(world, SOUPS)
    world.listing([entry(SOUPS, "fresh")])
    world.live([session(folder)])
    for argv in (("stop", "--all", "--dry-run"), ("status",), ("ring", "--all", "--dry-run"), ("restart", SOUPS, "--dry-run")):
        code, out, err = world.conduct(*argv)
        assert code == 0 and "Claude account" not in out + err and "ACCOUNT" not in out + err, argv


def test_promote_refuses_a_feeler_on_another_account(world):
    world.write_conf(SIGNED)
    folder, _hook = mac_feeler(world, line="SESSION=code\nACCOUNT=second")
    before = tree(folder)
    code, _, err = world.promote("agents", "stews")
    assert code == 3 and tree(folder) == before
    assert "agents is on the Claude account second (ACCOUNT in its lobster.conf), where promote-lobster does not work yet" in err


def test_a_notice_reaches_it_by_mail_and_its_session_is_not_rung(world):
    from bernstein import conduct
    both(world)
    ringer = conduct.Ringer(conduct.settings_of(world.env()), world.env(), waiting=False)
    assert ringer.judge(STEWS) == (None, "it is on the Claude account second, where conduct ring does not work yet")


def test_the_standing_check_says_nothing_of_it_where_nobody_put_it_on_the_list(world):
    both(world)
    with open(world.conf, "a", encoding="utf-8") as f:
        f.write("".join(f"{key}={world.home}/{key.lower()}\n" for key in ("AT_WORK", "CHECK_STATE", "CHECK_LOG")))
    _, out, _ = world.conduct("check", "--dry-run")
    assert STEWS not in out


# --- gardener's four points on piece 2 ---

NO_TEXT = b"KIND=code\nSELF=stews-tools\nACCOUNT=\xff\n"


def unreadable(world, conf=SIGNED, duty="stale"):
    """stews-tools with a lobster.conf that is no text, and soups-tools on the first account: on duty, and nobody alive in the listing."""
    world.write_conf(conf)
    folders = claw(world, STEWS), claw(world, SOUPS)
    with open(os.path.join(folders[0], "lobster.conf"), "wb") as f:
        f.write(NO_TEXT)
    world.listing([entry(STEWS, duty), entry(SOUPS, "fresh")])
    world.live([session(folders[1])])
    return folders


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("verb", ["reset", "stop", "cancel", "ring"])
def test_an_account_that_cannot_be_read_is_not_taken_for_the_first(world, verb, dry):
    folders = unreadable(world)
    before = [tree(folder) for folder in folders]
    code, out, err = world.conduct(verb, STEWS, *dry)
    assert (code, out) == (3, "") and acted(world) == [] and [tree(folder) for folder in folders] == before
    assert err == (f"conduct: which Claude account {STEWS} is on is not known ({folders[0]}/lobster.conf is not plain UTF-8 text), and conduct {verb} "
                   "works on the first account alone: nothing was done. Put that right first\n")


def test_all_passes_over_one_whose_account_cannot_be_read_and_says_so(world):
    folder = unreadable(world, duty="fresh")[0]
    code, out, _ = world.conduct("dormant", "--all")
    assert code == 0 and [c["args"][c["args"].index("--to") + 1] for c in sent(world)] == [SOUPS]
    assert out.startswith(f"Passed over: {STEWS}: which Claude account it is on is not known ({folder}/lobster.conf is not plain UTF-8 text).\n")


def test_a_project_in_two_places_has_no_account_that_is_known(world):
    folder = unreadable(world, duty="fresh")[0]
    other = world.project("stews", "non-code"), world.project("stews", "code", sister="")
    world.listing([entry("stews", "stale")])
    code, out, err = world.conduct("reset", "stews")
    assert (code, out) == (3, "") and acted(world) == [] and folder not in err
    assert f"which Claude account stews is on is not known (stews is in two places, {other[0]} and {other[1]}" in err


def test_a_notice_does_not_ring_one_whose_account_cannot_be_read(world):
    from bernstein import conduct
    folder = unreadable(world)[0]
    ringer = conduct.Ringer(conduct.settings_of(world.env()), world.env(), waiting=False)
    assert ringer.judge(STEWS) == (None, f"which Claude account it is on is not known ({folder}/lobster.conf is not plain UTF-8 text)")


def test_with_one_account_a_file_that_cannot_be_read_stops_reset_no_more_than_before(world):
    unreadable(world, conf="")
    code, out, err = world.conduct("reset", STEWS, "--dry-run")
    assert (code, err) == (0, "") and "Would give up the duty of" in out and "account" not in out


@pytest.mark.parametrize("dry, head", [((), "NOT STOPPED"), (("--dry-run",), "WOULD NOT BE STOPPED")])
def test_stop_all_ends_with_whom_it_did_not_stop(world, dry, head):
    folders = both(world)
    world.live([session(folder, name=os.path.basename(folder)) for folder in folders])     # each with a name of its own: a name two have is not rung
    code, out, _ = world.conduct("stop", "--all", *dry)
    assert code == 0 and out.splitlines()[-1] == f"{head}, on another Claude account: {STEWS}: stop it by hand."


def test_stop_all_says_it_last_with_nobody_to_stop_and_where_the_stop_fails(world):
    folders = both(world)
    world.listing([entry(STEWS, "fresh"), entry(SOUPS)])
    world.live([])
    code, out, _ = world.conduct("stop", "--all")
    assert code == 0 and out.splitlines()[-2:] == ["Nobody is on duty anywhere but bernstein: nothing to stop.",
                                                   f"NOT STOPPED, on another Claude account: {STEWS}: stop it by hand."]
    world.listing([entry(STEWS, "fresh"), entry(SOUPS, "fresh")])
    world.live([session(folder) for folder in folders])
    code, out, _ = world.conduct("stop", "--all", "--wait", "10")
    assert code == 5 and out.splitlines()[-1] == f"NOT STOPPED, on another Claude account: {STEWS}: stop it by hand."


def test_stop_all_names_several_and_those_not_known_apart(world):
    unreadable(world, duty="fresh")
    for name in ("broths-tools", "pies-tools"):
        claw(world, name, "second")
    assert world.conduct("stop", "--all")[1].splitlines()[-2:] == [
        "NOT STOPPED, on another Claude account: broths-tools, pies-tools: stop them by hand.",
        f"NOT STOPPED, on a Claude account that is not known: {STEWS}: stop it by hand."]


def test_no_other_all_says_so_at_its_end(world):
    both(world)
    for verb in ("dormant", "dream", "ring"):
        assert "NOT STOPPED" not in world.conduct(verb, "--all")[1], verb


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_set_conf_does_not_move_a_project_away_from_under_a_session_of_the_first_account(world, dry):
    world.write_conf(SIGNED)
    folder = claw(world, STEWS)
    world.listing([entry(STEWS)])
    world.live([session(folder, name="stews-tools · 18 October")])
    before = tree(folder)
    code, out, err = setconf(world, STEWS, "ACCOUNT=second", *dry)
    assert (code, out) == (3, "") and tree(folder) == before
    assert err == (f'set-conf: a session is alive in its folder ("stews-tools · 18 October", idle), and conduct could not end it once {STEWS} is on '
                   f"another account: end it first (archive it in the app; conduct stop {STEWS} for one in the background), then run this again; nothing "
                   "was changed\n")


def test_set_conf_does_not_take_a_listing_it_cannot_read_for_nobody(world):
    world.write_conf(SIGNED)
    folder = claw(world, STEWS)
    world.listing([entry(STEWS)])
    world.live("no JSON")
    before = tree(folder)
    code, out, err = setconf(world, STEWS, "ACCOUNT=second")
    assert (code, out) == (4, "") and tree(folder) == before
    assert err.startswith("set-conf: whether a session of the first Claude account is alive in its folder is not known (") and "did not print" in err


def test_set_conf_asks_claude_nothing_for_any_other_setting(world):
    world.write_conf(SIGNED)
    claw(world, STEWS)
    world.listing([entry(STEWS)])
    assert setconf(world, STEWS, "MODEL=opus", "--dry-run")[0] == 0
    assert [c for c in world.calls() if c["prog"] == "claude"] == []


def test_a_file_that_cannot_be_opened_leaves_the_account_not_known_and_no_file_is_the_first(world):
    folder = unreadable(world)[0]
    conf = os.path.join(folder, "lobster.conf")
    os.chmod(conf, 0)
    assert f"is not known ({conf} cannot be read (Permission denied))" in world.conduct("reset", STEWS)[2]
    os.remove(conf)
    assert world.conduct("reset", STEWS, "--dry-run")[0] == 0


@pytest.mark.parametrize("conf, given", [("", "/elsewhere/.claude-second"), (SIGNED, None)])
def test_which_account_a_start_goes_to_when_it_is_run_with_the_variable_and_the_project_has_no_line(world, monkeypatch, conf, given):
    """How bernstein starts a project there by hand until conduct can: only while ACCOUNTS is not set does every claude of the start get the variable."""
    from test_start_background import claw as ready
    ready(world)
    world.write_conf(conf)
    env = dict(world.env(), CLAUDE_CONFIG_DIR="/elsewhere/.claude-second")
    monkeypatch.setattr(world, "env", lambda: env)
    if given:           # the stand-in answers for the account by the folder's name
        for name in ("live-after.json",):
            os.rename(os.path.join(world.bin, name), os.path.join(world.bin, "on-.claude-second-" + name))
    world.conduct("start", SOUPS, "--background")
    calls = [c for c in world.calls() if c["prog"] == "claude"]
    assert {c["args"][0] for c in calls} >= {"agents", "auth", "--bg"} and {c.get("config") for c in calls} == {given}
