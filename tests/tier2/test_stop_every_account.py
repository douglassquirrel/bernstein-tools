"""conduct stop --all reaches the sessions of every Claude account in one run (Request 155, part 2, piece B; PLAN.md, its section): each is sent its Stop before
any is rung or waited for, and rung and ended on its own account. An account's trouble holds back nobody's Stop: mail needs no claude. claude is the stand-in,
which answers and is logged by the CLAUDE_CONFIG_DIR it is given; everything is invented."""

import json
import os

import pytest
from conftest import write_tree
from test_conduct_status import entry
from test_on_its_account import acts, away, lead
from test_other_account import SOUPS, STEWS, claw
from test_two_accounts import A, B, two

PIES = "pies-tools"
SECOND = "on-.claude-second-"


def told(world):
    """[to whom a Stop was sent], in order."""
    return [c["args"][c["args"].index("--to") + 1] for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "send"]


def handing_over(world, *names):
    """A sleep in whose first wait these projects hand over."""
    steps = [lambda: world.listing([entry(name, None, handover=True) for name in names])]
    return lambda _seconds: steps and steps.pop()()


def both(world, duty="stale", **how):
    """stews-tools on the account second and soups-tools on the first, a background session in each that is idle and watches no mail; the account's folder."""
    (stews, soups), account = two(world, stews=duty, soups=duty, **how)
    world.live([away(soups, B, "at work")])
    world.live([away(stews, A, "at work")], "second")                 # by the same name: on another account that is no other session
    write_tree(world.bin, {"live-stopped.json": "[]", SECOND + "live-stopped.json": "[]"})
    return account


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("given", [None, "/elsewhere/.claude-second"])
def test_every_session_is_told_first_and_then_rung_and_ended_on_its_own_account(world, monkeypatch, given):
    account = both(world)
    if given:
        env = dict(world.env(), CLAUDE_CONFIG_DIR=given)
        monkeypatch.setattr(world, "env", lambda: env)
    code, out, err = world.conduct("stop", "--all", sleep=handing_over(world, STEWS, SOUPS))
    assert (code, err) == (0, "") and sorted(told(world)) == [SOUPS, STEWS]
    assert sorted(acts(world), key=str) == [("-p", account), ("-p", None), ("stop", account), ("stop", None)]
    order = [(c["prog"], c["args"][0]) for c in world.calls() if c["args"][0] in ("send", "-p")]
    assert order == [("lobster-mail", "send")] * 2 + [("claude", "-p")] * 2
    for name in (STEWS, SOUPS):
        assert f'Rang {name}\'s session ("at work", idle, background): the line was delivered.\n' in out
        assert f"Ended {name}'s background session 0a1b2c3d: the conversation is kept.\n" in out
    assert "Passed over" not in out and "NOT " not in out and "Beware" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_names_them_all_and_does_nothing(world):
    both(world)
    code, out, err = world.conduct("stop", "--all", "--dry-run")
    assert (code, err) == (0, "") and told(world) == [] and acts(world) == []
    assert f"Would send to {STEWS}, {SOUPS}, as bernstein" in out or f"Would send to {SOUPS}, {STEWS}, as bernstein" in out
    for name in (STEWS, SOUPS):
        assert f"Would ring {name}'s session (" in out and f"Would end {name}'s background session 0a1b2c3d" in out
    assert "PASSED" not in out.upper() and "WOULD NOT" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_has_handed_over_is_ended_there(world):
    account = both(world)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS)])
    world.live([])
    code, out, err = world.conduct("stop", "--all")
    assert (code, err) == (0, "") and told(world) == [] and acts(world) == [("stop", account)]
    assert out == f"{STEWS} has handed over already: no Stop was sent.\nEnded {STEWS}'s background session 0a1b2c3d: the conversation is kept.\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_waits_for_the_handovers_of_both(world):
    both(world, duty="fresh")
    code, _, err = world.conduct("stop", "--all", "--keep", "--wait", "10")
    assert code == 5 and "after 10 seconds, still on duty: " in err and STEWS in err and SOUPS in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_a_session_there_still_does_is_said_before_it_is_told(world):
    account = both(world)
    helper = os.path.join(account, "projects", "-invented", A, "subagents")
    write_tree(helper, {"agent-1.jsonl": "{}\n"})
    os.utime(os.path.join(helper, "agent-1.jsonl"), (1792316340, 1792316340))
    assert f"{STEWS.upper()} HAS 1 HELPER AGENT WRITING INSIDE ITS SESSION" in world.conduct("stop", "--all", "--dry-run")[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_left_open_there_comes_with_the_line_for_its_account(world):
    account = both(world)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS)])
    world.live([away(os.path.join(world.code, STEWS), A, "at work", "busy")], "second")
    code, _, err = world.conduct("stop", "--all", "--wait", "10")
    assert code == 5 and f"To end it:\n  {lead(account)}claude stop 0a1b2c3d\n" in err


# --- an account's trouble ---

def trouble(world, how, account):
    if how == "signed out":
        world.live([], "second")
        write_tree(world.bin, {SECOND + "auth-exit": "1"})
    if how == "no JSON":
        world.live("Please sign in.", "second")
    if how == "never set up":
        os.remove(os.path.join(account, ".claude.json"))
    if how == "not named":
        world.write_conf("ACCOUNTS=third=~/.claude-third\n")
    if how == "no text":
        with open(os.path.join(world.code, STEWS, "lobster.conf"), "wb") as f:
            f.write(b"KIND=code\nACCOUNT=\xff\n")
    if how == "no accounts":
        world.write_conf("")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("how", ["signed out", "no JSON", "never set up", "not named", "no text", "no accounts"])
def test_whatever_is_wrong_with_an_account_whoever_is_on_duty_gets_the_stop(world, how):
    account = both(world, duty="fresh")
    trouble(world, how, account)
    code, out, err = world.conduct("stop", "--all")
    assert code in (0, 6) and sorted(told(world)) == [SOUPS, STEWS] and not [c for c in acts(world) if c[1]] and "Traceback" not in err
    assert "Passed over" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("how", ["never set up", "not named", "no text"])
def test_a_project_whose_account_is_not_known_or_not_set_up_is_named_last(world, how, dry):
    account = both(world, duty="fresh")
    trouble(world, how, account)
    last = world.conduct("stop", "--all", *dry)[1].splitlines()[-1]
    assert last == (f"{'WOULD NOT BE SEEN' if dry else 'NOT SEEN'}, on a Claude account that is not known or not set up: {STEWS}: a Stop "
                    f"{'would go' if dry else 'went'} to it if it is on duty; look at it by hand.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stale_duty_on_an_account_that_is_not_seen_is_a_failure_that_says_which_account(world):
    both(world)
    world.live([], "second")
    write_tree(world.bin, {SECOND + "auth-exit": "1"})
    pies = claw(world, PIES, "second")
    world.listing([entry(STEWS, "stale"), entry(SOUPS, "stale"), entry(PIES)])
    code, _, err = world.conduct("stop", "--all", "--keep")
    assert code == 6 and told(world) == [SOUPS] and pies
    assert f"whether a session is alive for {STEWS} is not known (the listing of live sessions could not be read: no session is listed there, and " in err
    assert f"nobody is on duty for {PIES}, and whether a session is alive there is not known (the listing of live sessions could not be read: no session" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_trouble_of_the_first_account_does_not_hide_the_second_s_sessions(world):
    account = both(world)
    world.live("Please sign in.")
    code, _, err = world.conduct("stop", "--all", sleep=handing_over(world, STEWS, SOUPS))
    assert code in (6, 7) and told(world) == [STEWS] and acts(world) == [("-p", account), ("stop", account)] and SOUPS in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_login_that_ends_soon_is_said_of_each_account_once(world):
    import datetime
    account = both(world)
    tomorrow = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
    ends = json.dumps({"loggedIn": True, "loginExpiresAt": f"{tomorrow:%Y-%m-%dT%H:%M:%SZ}"})
    write_tree(world.bin, {"auth.json": ends, SECOND + "auth.json": ends})
    out = world.conduct("stop", "--all", "--keep")[1]
    assert out.count("sign it in again from Terminal with ") == 2 and out.count(f"with {lead(account)}claude auth login") == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_on_another_account_than_its_projects_is_told_whichever_the_two_are(world):
    account = both(world)
    world.live([away(os.path.join(world.code, STEWS), A, "stray")])
    world.live([], "second")
    code, out, _ = world.conduct("stop", "--all", "--keep")
    assert code == 0 and STEWS in told(world) and acts(world) == [] and account
    assert out.startswith("Beware: a session is alive in its folder") and "the project is on the Claude account second" in out
    assert out.splitlines()[-1] == f"NOT ENDED, a session on another Claude account than its project's: {STEWS}: see Beware above."
