"""conduct stop --all reaches the sessions of every Claude account in one run (Request 155, part 2, piece B; PLAN.md, its section): each is sent its Stop before
any is rung or waited for, and rung and ended on its own account. An account's trouble holds back nobody's Stop: mail needs no claude. claude is the stand-in,
which answers and is logged by the CLAUDE_CONFIG_DIR it is given; everything is invented."""

import json
import os

import pytest
from conftest import write_tree
from test_conduct_live_verbs import BEAT
from test_conduct_status import entry
from test_on_its_account import acts, away, lead
from test_other_account import SOUPS, STEWS, claw
from test_two_accounts import A, B, two

from bernstein import conduct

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


def test_the_dry_run_names_them_all_and_does_nothing(world):
    both(world)
    code, out, err = world.conduct("stop", "--all", "--dry-run")
    assert (code, err) == (0, "") and told(world) == [] and acts(world) == []
    assert f"Would send to {STEWS}, {SOUPS}, as bernstein" in out or f"Would send to {SOUPS}, {STEWS}, as bernstein" in out
    for name in (STEWS, SOUPS):
        assert f"Would ring {name}'s session (" in out and f"Would end {name}'s background session 0a1b2c3d" in out
    assert "PASSED" not in out.upper() and "WOULD NOT" not in out


def test_one_that_has_handed_over_is_ended_there(world):
    account = both(world)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS)])
    world.live([])
    code, out, err = world.conduct("stop", "--all")
    assert (code, err) == (0, "") and told(world) == [] and acts(world) == [("stop", account)]
    assert out == f"{STEWS} has handed over already: no Stop was sent.\nEnded {STEWS}'s background session 0a1b2c3d: the conversation is kept.\n"


def test_it_waits_for_the_handovers_of_both(world):
    both(world, duty="fresh")
    code, _, err = world.conduct("stop", "--all", "--keep", "--wait", "10")
    assert code == 5 and "after 10 seconds, still on duty: " in err and STEWS in err and SOUPS in err


def test_what_a_session_there_still_does_is_said_before_it_is_told(world):
    account = both(world)
    helper = os.path.join(account, "projects", "-invented", A, "subagents")
    write_tree(helper, {"agent-1.jsonl": "{}\n"})
    os.utime(os.path.join(helper, "agent-1.jsonl"), (1792316340, 1792316340))
    assert f"{STEWS.upper()} HAS 1 HELPER AGENT WRITING INSIDE ITS SESSION" in world.conduct("stop", "--all", "--dry-run")[1]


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


@pytest.mark.parametrize("how", ["signed out", "no JSON", "never set up", "not named", "no text", "no accounts"])
def test_whatever_is_wrong_with_an_account_whoever_is_on_duty_gets_the_stop(world, how):
    account = both(world, duty="fresh")
    trouble(world, how, account)
    code, out, err = world.conduct("stop", "--all", "--keep")
    assert code == 6 and sorted(told(world)) == [SOUPS, STEWS] and not [c for c in acts(world) if c[1]]
    assert "Traceback" not in err and "not known" in out
    assert "Passed over" not in out


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("how", ["never set up", "not named", "no text"])
def test_a_project_whose_account_is_not_known_or_not_set_up_is_named_last(world, how, dry):
    account = both(world, duty="fresh")
    trouble(world, how, account)
    last = world.conduct("stop", "--all", *dry)[1].splitlines()[-1]
    assert last == (f"{'WOULD NOT BE SEEN' if dry else 'NOT SEEN'}, on a Claude account that is not known, not set up or could not be listed: {STEWS} "
                    f"({'would be sent' if dry else 'sent'} a Stop): look at it by hand.")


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


def test_the_trouble_of_the_first_account_does_not_hide_the_second_s_sessions(world):
    account = both(world)
    world.live("Please sign in.")
    code, _, err = world.conduct("stop", "--all", sleep=handing_over(world, STEWS, SOUPS))
    assert code in (6, 7) and told(world) == [STEWS] and acts(world) == [("-p", account), ("stop", account)] and SOUPS in err


def test_a_login_that_ends_soon_is_said_of_each_account_once(world):
    import datetime
    account = both(world)
    tomorrow = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
    ends = json.dumps({"loggedIn": True, "loginExpiresAt": f"{tomorrow:%Y-%m-%dT%H:%M:%SZ}"})
    write_tree(world.bin, {"auth.json": ends, SECOND + "auth.json": ends})
    out = world.conduct("stop", "--all", "--keep")[1]
    assert out.count("sign it in again from Terminal with ") == 2 and out.count(f"with {lead(account)}claude auth login") == 1


def test_a_session_on_another_account_than_its_projects_is_told_whichever_the_two_are(world):
    account = both(world)
    world.live([away(os.path.join(world.code, STEWS), A, "stray")])
    world.live([], "second")
    code, out, _ = world.conduct("stop", "--all", "--keep")
    assert code == 6 and STEWS in told(world) and acts(world) == [] and account
    assert out.startswith("Beware: a session is alive in its folder") and "the project is on the Claude account second" in out
    assert out.splitlines()[-1] == f"NOT ENDED, a session on another Claude account than its project's: {STEWS}: see Beware above."


# --- nobody is missed, and nobody goes unnamed ---

def refusing(monkeypatch, *names):
    """lobster-mail refuses what is sent to these."""
    real = conduct.send

    def send(s, env, to, *rest, **how):
        if to in names:
            raise conduct.Stop(4, f"lobster-mail send to {to} failed (exit 1)\n  its mailbox is damaged")
        return real(s, env, to, *rest, **how)
    monkeypatch.setattr(conduct, "send", send)


@pytest.mark.parametrize("accounts", [True, False])
def test_a_send_that_fails_keeps_no_stop_from_the_others(world, monkeypatch, accounts):
    account = both(world)
    if not accounts:
        world.write_conf("")
        with open(os.path.join(world.code, STEWS, "lobster.conf"), "w", encoding="utf-8") as f:
            f.write("KIND=code\nSELF=stews-tools\nMODEL=opus\nEFFORT=high\n")
        world.live([away(os.path.join(world.code, STEWS), A, "one"), away(os.path.join(world.code, SOUPS), B, "two")])
    pies = claw(world, PIES)
    world.listing([entry(PIES, "fresh"), entry(STEWS, "stale"), entry(SOUPS, "stale")])
    refusing(monkeypatch, PIES)
    code, out, err = world.conduct("stop", "--all", "--keep")
    assert code == 4 and sorted(told(world)) == [SOUPS, STEWS] and out.count("Rang ") == 2 and account and pies
    assert f"conduct: {PIES} was sent no Stop: lobster-mail send to {PIES} failed (exit 1)" in err


def test_a_stop_of_one_project_whose_mailbox_refuses_it_ends_as_it_did(world, monkeypatch):
    both(world)
    refusing(monkeypatch, SOUPS)
    assert world.conduct("stop", SOUPS)[::2] == (4, f"conduct: lobster-mail send to {SOUPS} failed (exit 1)\n  its mailbox is damaged\n")


def test_a_lobster_mail_that_hangs_is_given_up_after_a_time(world, monkeypatch):
    import subprocess
    both(world)
    real, limits = subprocess.run, []

    def run(argv, **how):
        if argv[1:2] == ["send"]:
            limits.append(how.get("timeout"))
            raise subprocess.TimeoutExpired(argv, how["timeout"])
        return real(argv, **how)
    monkeypatch.setattr(subprocess, "run", run)
    code, _, err = world.conduct("stop", "--all", "--keep")
    assert code == 4 and limits == [conduct.SEND_LIMIT] * 2
    assert f"{SOUPS} was sent no Stop: lobster-mail send to {SOUPS} gave no answer in {conduct.SEND_LIMIT} seconds: whether it arrived is not known" in err


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("verb", ["stop", "dormant", "wake", "dream", "ring"])
def test_a_name_in_two_places_keeps_nothing_from_the_others(world, verb, dry):
    both(world, duty="fresh")
    world.project("stews", "non-code")
    write_tree(os.path.join(world.code, "stews-code"), {"stews/x": "x", "lobster.conf": "KIND=code\nSELF=stews\n"})
    world.project("stews", "code", sister="")
    world.listing([entry("stews", "stale"), entry(SOUPS, "fresh")])
    code, out, err = world.conduct(verb, "--all", *dry, *(["--keep"] if verb == "stop" else []))
    assert "Traceback" not in err and code in (0, 6) and told(world) == ([] if dry or verb == "ring" else [SOUPS] if verb != "wake" else ["stews", SOUPS])
    if verb == "stop":
        assert "stews" in out.splitlines()[-1] and ("sent none" in out.splitlines()[-1])


@pytest.mark.parametrize("missing", ["START-HERE.txt", None])
def test_a_project_that_could_not_be_started_is_looked_for_all_the_same(world, missing):
    account = both(world)
    folder = os.path.join(world.code, STEWS)
    if missing:
        os.remove(os.path.join(folder, missing))
    else:
        with open(os.path.join(folder, "lobster.conf"), "w", encoding="utf-8") as f:
            f.write("KIND=code\nSELF=stews-tools\nACCOUNT=second\n")
    code, _, err = world.conduct("stop", "--all", "--keep")
    assert (code, err) == (0, "") and sorted(told(world)) == [SOUPS, STEWS] and ("-p", account) in acts(world)


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_a_stale_duty_where_nobody_is_to_be_rung_is_named_with_why_no_stop_was_sent(world, dry):
    """--no-ring, as podium's button for all has it."""
    both(world)
    world.live("Please sign in.", "second")
    code, out, _ = world.conduct("stop", "--all", "--no-ring", "--keep", *dry)
    assert code == (0 if dry else 6)
    assert (f"{STEWS}'s duty is stale (last beat {BEAT}) and whether a session is alive in its folder is not known (claude agents --json did not print the "
            "expected JSON): no Stop was sent.\n") in out


def test_the_last_line_says_of_each_whether_it_was_sent_one(world, monkeypatch):
    account = both(world)
    trouble(world, "never set up", account)
    claw(world, PIES, "second")
    world.listing([entry(PIES, "fresh"), entry(STEWS, "stale"), entry(SOUPS, "stale")])
    code, out, _ = world.conduct("stop", "--all", "--keep")
    assert code == 6 and out.splitlines()[-1] == ("NOT SEEN, on a Claude account that is not known, not set up or could not be listed: pies-tools (sent a Stop), "
                                                  "stews-tools (sent none): look at them by hand.")
    monkeypatch.setattr(conduct, "listing", lambda *_: (_ for _ in ()).throw(conduct.Stop(4, "no listing")))
    code, out, _ = world.conduct("stop", "--all")
    assert code == 4 and out.splitlines()[-1].count("(sent none)") == 2


def test_an_account_that_could_not_be_listed_leaves_the_stop_unfinished(world):
    both(world, duty="fresh")
    world.live("Please sign in.", "second")
    code, out, _ = world.conduct("stop", "--all", "--keep")
    assert code == 6 and out.splitlines()[-1].endswith(f"could not be listed: {STEWS} (sent a Stop): look at it by hand.")


def test_whoever_hands_over_before_its_ring_is_not_rung(world, monkeypatch):
    both(world)
    real = conduct.send

    def send(s, env, to, *rest, **how):
        real(s, env, to, *rest, **how)
        world.listing([entry(STEWS, "stale"), entry(SOUPS, None, handover=True)])
    monkeypatch.setattr(conduct, "send", send)
    code, out, err = world.conduct("stop", "--all", "--keep")
    assert (code, err) == (0, "") and f"Rang {STEWS}" in out and f"Rang {SOUPS}" not in out and f"{SOUPS} has handed over by now: it was not rung.\n" in out


@pytest.mark.parametrize("verb", ["stop", "dormant", "wake", "dream"])
def test_a_folder_that_may_be_a_conductor_s_is_told_nothing_and_is_named(world, verb):
    both(world, duty="fresh")
    maestro = os.path.join(world.code, "maestro")
    os.makedirs(maestro)
    with open(os.path.join(maestro, "lobster.conf"), "wb") as f:
        f.write(b"KIND=conductor\nX=\xff\n")
    world.listing([entry("maestro", "fresh"), entry(SOUPS, "fresh")])
    out = world.conduct(verb, "--all")[1]
    assert told(world) == [SOUPS]
    assert "Passed over: maestro: its lobster.conf cannot be read and it has no START-HERE.txt, so it may be a conductor.\n" in out


def test_no_listing_is_asked_for_one_that_has_handed_over_before_the_stops_are_sent(world):
    both(world)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS, "fresh")])
    world.conduct("stop", "--all", "--keep")
    first = [(c["prog"], c["args"][0]) for c in world.calls()]
    world.conduct("stop", "--all")
    again = [(c["prog"], c["args"][0]) for c in world.calls()][len(first):]
    assert again.index(("lobster-mail", "send")) <= first.index(("lobster-mail", "send"))


# --- a session that nothing on the Mac can see ---

UNSEEN = (f"letters's duty is stale (last beat {BEAT}) and whether a session is alive in its folder is not known (it runs in Claude Cowork, which cannot be "
          "seen from the Mac): no Stop was sent.\n")


@pytest.mark.parametrize("flags", [(), ("--no-ring",)])
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("accounts", [True, False])
def test_a_cowork_session_with_a_stale_duty_is_named_and_leaves_the_stop_unfinished(world, accounts, dry, flags):
    """It may be at work, and is sent none: a Stop for everybody that ends with 0 has reached everybody (gardener, 26 December 2026)."""
    both(world, duty="fresh")
    if not accounts:
        world.write_conf("")
        claw(world, STEWS)
    world.project("letters", "non-code")
    world.listing([entry("letters", "stale"), entry(STEWS, "fresh"), entry(SOUPS, "fresh")])
    code, out, err = world.conduct("stop", "--all", "--keep", *flags, *dry)
    assert (code, err) == (0 if dry else 6, "") and sorted(told(world)) == ([] if dry else [SOUPS, STEWS])
    assert out.count(UNSEEN) == 1 and out.count("letters") == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_mailbox_with_no_project_and_a_stale_duty_is_named_and_leaves_the_exit_code(world):
    world.listing([entry("letters", "stale")])
    said = UNSEEN.replace("it runs in Claude Cowork, which cannot be seen from the Mac", "no project of that name was found")
    assert world.conduct("stop", "--all") == (0, said + "Nobody is on duty anywhere but bernstein: nothing to stop.\n", "")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_name_in_two_places_is_named_too_with_one_account(world):
    world.project("stews", "non-code")
    write_tree(os.path.join(world.code, "stews-code"), {"stews/x": "x", "lobster.conf": "KIND=code\nSELF=stews\n"})
    world.project("stews", "code", sister="")
    world.listing([entry("stews", "stale")])
    code, out, err = world.conduct("stop", "--all")
    assert (code, err) == (0, "") and out.startswith(f"stews's duty is stale (last beat {BEAT}) and whether a session is alive in its folder is not known (its "
                                                     "project cannot be read: ")


def test_a_cowork_session_alone_on_duty_is_not_called_nobody(world):
    world.project("letters", "non-code")
    world.listing([entry("letters", "stale")])
    assert world.conduct("stop", "--all") == (6, UNSEEN, "")
