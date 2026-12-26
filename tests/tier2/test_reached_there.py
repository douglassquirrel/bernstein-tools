"""How a session of a further Claude account is reached, in conduct's words (Request 155, part 2; gardener's review, 26 December 2026): the app shows the
sessions of the first account alone, so none of another is said to be in it, and claude's own line for a folder that is not trusted is given for the account
that the start was on. claude is the stand-in; every account, project and session is invented."""

import os
import shlex

import pytest
from conftest import write_tree
from test_conduct_ring import one_shot
from test_conduct_status import entry
from test_notice import waits_unread
from test_on_its_account import away, lead, ready
from test_other_account import SOUPS, STEWS
from test_two_accounts import A, B, alive, two

from bernstein import background

CLAUDE_AI = "on claude.ai (signed in to the Claude account second)"
OPENED = "where it was opened"
KINDS = [(away, CLAUDE_AI), (alive, OPENED)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb, then", [("stop", "stop it"), ("dormant", "make it dormant")])
@pytest.mark.parametrize("kind, where", KINDS)
def test_a_session_that_is_to_be_spoken_to_is_not_said_to_be_in_the_app(world, kind, where, verb, then):
    (stews, _soups), _account = two(world, stews="stale")
    world.live([kind(stews)], "second")
    code, out, err = world.conduct(verb, STEWS, "--no-ring")
    assert (code, err) == (0, "") and out.endswith(f"none was sent. Speak to that session {where} first, then {then}.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("kinds, where", [((away, away), CLAUDE_AI), ((alive, alive), "where they were opened"),
                                          ((away, alive), f"where they were opened, or {CLAUDE_AI}")])
@pytest.mark.parametrize("duty", ["stale", None])
def test_nor_are_several(world, duty, kinds, where):
    (stews, _soups), _account = two(world, stews=duty)
    world.live([kind(stews, sid) for kind, sid in zip(kinds, (A, B))], "second")
    code, out, err = world.conduct("stop", STEWS)
    assert (code, err) == (0, "") and out.endswith(f"was sent. Speak to them {where} first.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("wrongly", [False, True])
@pytest.mark.parametrize("argv", [("stop", "--keep"), ("ring",)])
@pytest.mark.parametrize("kind, where", KINDS)
def test_a_ring_that_failed_says_where_the_session_is(world, kind, where, argv, wrongly):
    (stews, _soups), _account = two(world, stews="stale")
    world.live([kind(stews, name="at work")], "second")
    waits_unread(world, STEWS, "m1", "Read this.")
    if wrongly:
        write_tree(world.bin, {"ring.txt": one_shot({"type": "tool_use", "id": "a", "name": "SendMessage",
                                                     "input": {"to": "at work", "message": "Stop at once"}})})
    else:
        world.fail("claude:-p")
    code, _, err = world.conduct(argv[0], STEWS, *argv[1:])
    assert code == 6 and err.endswith(f"{'Look at' if wrongly else 'Speak to'} that session {where}.\n") and (" wrongly: " in err) == wrongly


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_the_listing_cannot_be_read_both_ways_are_said(world):
    two(world)
    world.listing([entry(STEWS, "fresh", pace="relaxed")])
    world.live("Please sign in.", "second")
    code, _, err = world.conduct("stop", STEWS)
    assert code == 6 and err.endswith(f"so nothing was rung. Speak to that session {OPENED}, or {CLAUDE_AI}.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_the_account_is_not_known_the_app_is_not_said_either(world):
    two(world)
    with open(os.path.join(world.code, STEWS, "lobster.conf"), "wb") as f:
        f.write(b"KIND=code\nACCOUNT=\xff\n")
    world.listing([entry(STEWS, "fresh", pace="relaxed")])
    code, _, err = world.conduct("stop", "--all")
    assert code == 6 and err.endswith(f"so nothing was rung. Speak to that session {OPENED}.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_background_session_left_open_beside_another_says_where_to_look(world):
    (stews, _soups), _account = two(world, stews=None)
    world.listing([entry(STEWS, None, handover=True)])
    world.live([away(stews, A), away(stews, B)], "second")
    code, out, err = world.conduct("stop", STEWS)
    assert (code, err) == (0, "") and f" Look at them {CLAUDE_AI}.\n" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("kind, where, end", [(away, CLAUDE_AI, f"end it first, with conduct stop {STEWS}"), (alive, OPENED, f"close it {OPENED} first")])
def test_a_reset_says_where_the_session_is_and_how_it_ends(world, kind, where, end):
    (stews, _soups), _account = two(world, stews="stale")
    world.live([kind(stews)], "second")
    code, out, err = world.conduct("reset", STEWS)
    assert (code, err) == (0, "") and f"Reset is for a session that is gone: speak to that session {where} before you reset it.\n" in out
    assert out.endswith(f"{STEWS} is reset. conduct start {STEWS} is refused while that session is alive: {end}.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_whose_link_did_not_come_says_where_the_session_is(world):
    (stews, _soups), account = two(world, stews=None)
    ready(world, stews, account)
    write_tree(world.bin, {"logs.txt": "nothing yet\n"})
    out = world.conduct("start", STEWS, "--background")[1]
    assert f"look again with the line below, or find the session by its name {CLAUDE_AI}.\n" in out


# --- a folder that nobody has trusted on that account ---

NOT_TRUSTED = "claude --bg failed (exit 1)\n  Workspace not trusted. Run `claude` in F once and accept the trust prompt, then retry"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_line_that_trusts_a_folder_is_for_the_account_of_the_start(world, monkeypatch):
    """claude's own, typed as it stands, would trust the folder on the first account (bernstein's trial, 26 December 2026)."""
    (stews, _soups), account = two(world, stews=None)
    monkeypatch.setattr(background, "begin", lambda *_: (None, NOT_TRUSTED, True))
    code, _, err = world.conduct("start", STEWS, "--background")
    assert code == 6 and (f"{NOT_TRUSTED}\n  Typed as it stands, that trusts the folder on the first Claude account. For the Claude account second, from "
                          f"Terminal:\n    cd {shlex.quote(stews)} && {lead(account)}claude\n  It was asked for the model ") in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_the_variable_given_by_hand_and_no_accounts_the_line_is_for_that_one(world, monkeypatch):
    (_stews, soups), _account = two(world, soups=None)
    world.write_conf("")
    env = dict(world.env(), CLAUDE_CONFIG_DIR="/else where/.claude-second")
    monkeypatch.setattr(world, "env", lambda: env)
    monkeypatch.setattr(background, "begin", lambda *_: (None, NOT_TRUSTED, True))
    err = world.conduct("start", SOUPS, "--background")[2]
    assert (f"For the account of this start, from Terminal:\n    cd {shlex.quote(soups)} && CLAUDE_CONFIG_DIR='/else where/.claude-second' claude\n") in err


@pytest.mark.parametrize("name, why, surely", [(STEWS, "claude --bg failed (exit 1)\n  claude: something else", True),
                                               (STEWS, "claude --bg gave no answer in 60 seconds", False), (SOUPS, NOT_TRUSTED, True)])
def test_no_other_failure_and_no_start_on_the_first_account_gives_such_a_line(world, monkeypatch, name, why, surely):
    two(world, stews=None, soups=None)
    monkeypatch.setattr(background, "begin", lambda *_: (None, why, surely))
    code, _, err = world.conduct("start", name, "--background")
    assert code == 6 and why in err and "Typed as it stands" not in err
