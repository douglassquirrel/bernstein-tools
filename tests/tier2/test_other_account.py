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
    assert out.count(STEWS) == 1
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


def test_the_standing_check_leaves_it_alone_and_says_that_it_does(world):
    both(world)
    with open(world.conf, "a", encoding="utf-8") as f:
        f.write("".join(f"{key}={world.home}/{key.lower()}\n" for key in ("AT_WORK", "CHECK_STATE", "CHECK_LOG")))
    world.conduct("check", "--in", STEWS)
    code, out, _ = world.conduct("check", "--dry-run")
    assert code == 4 and "it is on the Claude account second, where conduct check does not work yet" in out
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
