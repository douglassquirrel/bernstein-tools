"""conduct's verbs that act, on one project named that is on a second Claude account (Request 155, part 2, piece A; PLAN.md, its section): each works on the
project's own account, and none beside a session of the project on another. claude is the stand-in, which answers and is logged by the CLAUDE_CONFIG_DIR
it is given; every account, project, session and transcript is invented."""

import datetime
import json
import os
import re
import shlex

import pytest
from conftest import tree, write_tree
from test_conduct import opened, sent
from test_conduct_live import transcript
from test_conduct_status import entry
from test_feeler_on_the_mac import mac_feeler
from test_notice import waits_unread
from test_other_account import SOUPS, STEWS, claw
from test_set_conf import setconf
from test_two_accounts import A, B, alive, asked, two

from bernstein import background, live

ID = "0a1b2c3d"
LINK = "https://claude.ai/code/session_01Invented-Name_9"
HEAD = f"conduct: {STEWS} is on the Claude account second (ACCOUNT in its lobster.conf), and "
VERBS = [("start", "--background"), ("stop",), ("finish",), ("dormant",), ("wake",), ("dream",), ("reset",), ("cancel",), ("ring",)]
LOOKS = ("agents", "auth")


def lead(account):
    return f"CLAUDE_CONFIG_DIR={shlex.quote(account)} "


def away(folder, sid=A, name="stray 1", status="idle"):
    """A background session, as `claude agents` lists it, with the short id that claude stop takes."""
    return alive(folder, sid, name, kind="background", short=ID, status=status)


def acts(world):
    """[(what claude was asked to do, on which account's folder)] of every call that is more than a look."""
    return [(c["args"][0], c.get("config")) for c in world.calls() if c["prog"] == "claude" and c["args"][0] not in LOOKS]


def nothing_done(world):
    return acts(world) == [] and opened(world) == [] and all(
        c["args"][0] in ("duty", "list", "check") for c in world.calls() if c["prog"] == "lobster-mail")


def files(world):
    return {path: text for path, text in tree(world.home).items() if ".bernstein" not in path}


def ready(world, folder, account=None, model="claude-opus-5-6"):
    """What claude prints of a session that is started in this folder on this account, and its transcript there."""
    on = "" if account is None else "on-.claude-second-"
    write_tree(world.bin, {"bg.txt": f"backgrounded · {ID} · x\n", "logs.txt": f"Remote Control active\n{LINK}\n",
                           f"{on}live-after.json": json.dumps([away(folder, B, "new", "busy")])})
    transcript(world, B, model=model, root=account and os.path.join(account, "projects"))


# --- first of all: no session is opened beside one on another account ---

STARTS_OF_THE_FIRST = [("start",), ("start", "--background"), ("start", "--no-form"), ("restart",), ("reset",)]
LEFT = {"start": "nothing was sent or opened", "start --background": "nothing was sent or started", "start --no-form": "nothing was sent or opened",
        "restart": "nothing was sent", "reset": "nothing was closed, given up or sent"}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("argv", STARTS_OF_THE_FIRST)
def test_a_session_on_the_second_account_holds_back_a_project_of_the_first(world, argv, dry):
    """The project has no ACCOUNT line, or no longer: nobody else would see the session that is at work in its folder."""
    (_stews, soups), account = two(world, soups="stale" if argv[0] in ("reset", "restart") else None)
    world.live([away(soups)], "second")
    before = files(world)
    code, out, err = world.conduct(argv[0], SOUPS, *argv[1:], *dry)
    assert (code, out) == (3, "") and nothing_done(world) and files(world) == before
    assert err == (f'conduct: a session is alive in its folder ("stray 1", idle, background, on the Claude account second): its session is on the Claude '
                   f"account second, and the project is on the first Claude account. conduct works on the project's own account alone, so end it first, "
                   f"then run this again (conduct stop {SOUPS} asks it by mail to hand over; once that is done, set-conf {SOUPS} ACCOUNT=second and then "
                   f"conduct stop {SOUPS} end it, or at once and without a handover: {lead(account)}claude stop {ID}); {LEFT[' '.join(argv)]}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("argv", [("start", "--background"), ("reset",)])
def test_a_session_on_the_first_account_holds_back_a_project_of_the_second(world, argv, dry):
    (stews, _soups), _account = two(world, stews="stale" if argv[0] == "reset" else None)
    world.live([away(stews)])
    before = files(world)
    code, out, err = world.conduct(argv[0], STEWS, *argv[1:], *dry)
    assert (code, out) == (3, "") and nothing_done(world) and files(world) == before
    assert err == ('conduct: a session is alive in its folder ("stray 1", idle, background): its session is on the first Claude account, and the project '
                   "is on the Claude account second. conduct works on the project's own account alone, so end it first, then run this again "
                   f"(conduct stop {STEWS} asks it by mail to hand over; once that is done, set-conf {STEWS} ACCOUNT= and then conduct stop {STEWS} end "
                   f"it, or at once and without a handover: claude stop {ID}); {LEFT[' '.join(argv)]}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_sessions_on_both_accounts_are_named_and_the_one_to_end_by_hand_is_the_other_account_s(world):
    (stews, _soups), _account = two(world, stews=None)
    world.live([alive(stews, B, "app 1")])
    world.live([away(stews)], "second")
    code, _, err = world.conduct("start", STEWS, "--background")
    assert code == 3 and nothing_done(world)
    assert "2 sessions are alive in its folder (" in err and "one of its sessions is on the first Claude account" in err
    assert f"so end it first, then run this again (conduct stop {STEWS} asks it by mail to hand over; once that is done, archive it in the app); " in err


# --- every claude of a run goes to the project's own account ---

@pytest.mark.parametrize("given", [None, "/elsewhere/.claude-second", "/elsewhere/.claude-third"])
@pytest.mark.parametrize("name", [STEWS, SOUPS])
def test_whatever_a_start_does_it_does_on_the_projects_own_account(world, monkeypatch, name, given):
    """Whichever account the session is on that runs it, as the variable says."""
    (stews, soups), account = two(world, stews=None, soups=None)
    if given:
        env = dict(world.env(), CLAUDE_CONFIG_DIR=given)
        monkeypatch.setattr(world, "env", lambda: env)
    own = account if name == STEWS else None
    ready(world, stews if own else soups, own)
    code, out, err = world.conduct("start", name, "--background")
    assert (code, err) == (0, "") and acts(world) == [("--bg", own), ("logs", own)]
    assert set(asked(world)) == {None, account} and asked(world, "auth")[-1] == own           # it looks at both
    after = [c.get("config") for c in world.calls() if c["prog"] == "claude"]
    assert set(after[after.index(own, len(after) - 3):]) == {own} and "The listing shows it alive in its folder" in out
    assert out.endswith("It runs on claude-opus-5-6.\n") or "claude-opus-5-6" in out.splitlines()[-1]


def a_stop(world, name, folder, account=None):
    """A Stop of one project, whose background session is idle and watches no mail, to its end; the account of each thing claude did."""
    world.live([away(folder, name="at work")], account and "second")
    write_tree(world.bin, {("on-.claude-second-" if account else "") + "live-stopped.json": "[]"})
    steps = [lambda: world.listing([entry(name, None, handover=True)])]
    code, out, err = world.conduct("stop", name, sleep=lambda _seconds: steps and steps.pop()())
    assert (code, err) == (0, "") and out == (
        f'Sent the Stop message to {name}.\nRang {name}\'s session ("at work", idle, background): the line was delivered.\n'
        f"Ended {name}'s background session {ID}: the conversation is kept.\n")
    return acts(world)


def test_whatever_a_stop_does_it_does_on_the_projects_own_account(world):
    (stews, _soups), account = two(world, stews="stale")
    assert a_stop(world, STEWS, stews, account) == [("-p", account), ("stop", account)]


@pytest.mark.parametrize("verb", ["dormant", "wake", "dream", "ring"])
def test_whatever_rings_rings_on_the_projects_own_account(world, verb):
    (stews, _soups), account = two(world, stews="stale")
    world.live([away(stews, name="at work")], "second")
    waits_unread(world, STEWS, "m1", "Read this.")
    code, out, err = world.conduct(verb, STEWS)
    assert (code, err) == (0, "") and acts(world) == [("-p", account)]
    assert f'Rang {STEWS}\'s session ("at work", idle, background): the line was' in out
    assert len(sent(world)) == (0 if verb == "ring" else 1)


# --- the verbs, there ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_there_says_what_it_did_with_lines_that_can_be_typed(world):
    (stews, _soups), account = two(world, stews=None)
    ready(world, stews, account)
    out = world.conduct("start", STEWS, "--background", "--dry-run")[1]
    assert f"Would run, in {stews}:\n  {lead(account)}claude --bg --name=" in out
    code, out, err = world.conduct("start", STEWS, "--background")
    assert (code, err) == (0, "") and [c["args"][c["args"].index("--to") + 1] for c in sent(world)] == [STEWS]
    assert f"Started a background session for {STEWS}, {ID}, in {stews}, on the Claude account second: " in out
    assert f"To see what it shows:\n  {lead(account)}claude logs {ID}\nTo end it:\n  {lead(account)}claude stop {ID}\n" in out
    assert out.endswith("It runs on claude-opus-5-6.\n")            # read in the transcripts of that account
    with open(os.path.join(world.home, ".bernstein", "background-links.json"), encoding="utf-8") as f:
        assert json.load(f)[ID]["link"] == LINK


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_start_there_with_no_id_says_where_to_look(world):
    (stews, _soups), account = two(world, stews=None)
    ready(world, stews, account)
    write_tree(world.bin, {"bg.txt": "something else\n"})
    assert f"{lead(account)}claude agents lists it.\n" in world.conduct("start", STEWS, "--background")[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_there_with_no_id_is_left_open_and_says_where_to_look(world):
    (stews, _soups), account = two(world, stews=None)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS)])
    world.live([alive(stews, kind="background")], "second")
    assert f"the listing gives no id for it. {lead(account)}claude agents shows it.\n" in world.conduct("stop", STEWS)[1]


def test_a_start_that_came_up_on_another_model_gives_the_line_for_that_account(world):
    (stews, _soups), account = two(world, stews=None)
    ready(world, stews, account, model="<synthetic>")
    code, _, err = world.conduct("start", STEWS, "--background")
    assert code == 10 and err.endswith(f"What it shows: {lead(account)}claude logs {ID}\n")


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("argv", [("start",), ("start", "--no-form"), ("start", "--beside")])
def test_no_session_of_the_second_account_is_opened_in_the_app(world, argv, dry):
    two(world, stews=None)
    code, out, err = world.conduct(argv[0], STEWS, *argv[1:], *dry)
    assert (code, out) == (3, "") and nothing_done(world)
    assert err == (HEAD + "a session opened in the app is on the first: nothing was done. Start it with:\n"
                          f"  conduct start {STEWS} --background\n")


@pytest.mark.parametrize("argv", [(), ("--dry-run",), ("--no-form",)])
def test_a_restart_there_gives_the_two_lines_that_do_it(world, argv):
    two(world)
    code, out, err = world.conduct("restart", STEWS, *argv)
    assert (code, out) == (3, "") and nothing_done(world)
    assert err == (HEAD + "conduct restart opens its next session in the app, which is on the first: nothing was done. Run these, the second only when "
                          f"the first ends well:\n  conduct stop {STEWS} --wait 600\n  conduct start {STEWS} --background\n")


def test_a_reset_there_goes_by_that_accounts_listing(world):
    (stews, _soups), _account = two(world)
    world.live([alive(stews)], "second")
    code, _, err = world.conduct("reset", STEWS)
    assert code == 3 and 'reset is for a session that is gone, and a session is alive in its folder ("stews 1", idle)' in err
    world.live([], "second")
    code, out, err = world.conduct("reset", STEWS)
    assert (code, err) == (0, "") and "no session is alive in its folder and no mail watch is running for it on this Mac" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_there_keeps_the_brief_it_was_given(world):
    two(world)
    err = world.conduct("restart", STEWS, "--brief", "/x/the brief.md")[2]
    assert err.endswith(f"  conduct start {STEWS} --background --brief '/x/the brief.md'\n")


def test_a_finish_there_is_sent(world):
    _folders, account = two(world)
    folder, _hook = mac_feeler(world, line="SESSION=code\nACCOUNT=second")
    world.listing([entry("agents", "fresh")])
    world.live([away(folder, name="at work")], "second")
    code, out, err = world.conduct("finish", "agents")
    assert (code, err, out) == (0, "", "Sent the Finish message to agents.\n")
    assert [c["args"][c["args"].index("--to") + 1] for c in sent(world)] == ["agents"] and account in asked(world, "auth")


def test_a_cancel_there_withdraws_the_stop(world):
    two(world)
    write_tree(world.bin, {f"list-done-{STEWS}.json": json.dumps([{
        "id": "m1", "from": "bernstein", "date": "2026-10-18T09:30:00Z", "subject": "Stop: hand over", "box": "done"}])})
    code, out, err = world.conduct("cancel", STEWS)
    assert (code, err) == (0, "") and "Sent the withdrawal of the Stop of 09:30Z (m1)" in out


def test_what_a_session_there_still_does_is_looked_for_in_that_accounts_transcripts(world):
    (stews, _soups), account = two(world)
    world.live([away(stews, name="at work")], "second")
    helper = os.path.join(account, "projects", "-invented", A, "subagents", "agent-1.jsonl")
    write_tree(os.path.dirname(helper), {"agent-1.jsonl": "{}\n"})
    at = 1792316400                     # a minute before the clock of these tests, 18 October 2026, 09:40Z
    os.utime(helper, (at - 60, at - 60))
    out = world.conduct("stop", STEWS, "--dry-run")[1]
    assert f"{STEWS.upper()} HAS 1 HELPER AGENT WRITING INSIDE ITS SESSION" in out


def test_a_session_left_open_there_comes_with_the_line_for_that_account(world):
    (stews, _soups), account = two(world, stews=None)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS)])
    world.live([away(stews, name="at work", status="busy")], "second")
    code, _, err = world.conduct("stop", STEWS, "--wait", "10")
    assert code == 5 and err.endswith(f"it is busy. To end it:\n  {lead(account)}claude stop {ID}\n")


def test_nobody_is_not_believed_of_an_account_that_was_signed_out_meanwhile(world, monkeypatch):
    """claude stop ran, and the listing is empty: of a signed-out account that says nothing."""
    (stews, _soups), _account = two(world, stews=None)
    world.listing([entry(STEWS, None, handover=True), entry(SOUPS)])
    world.live([away(stews, name="at work")], "second")
    write_tree(world.bin, {"on-.claude-second-live-stopped.json": "[]"})
    ending = background.end

    def end(*args):
        write_tree(world.bin, {"on-.claude-second-auth-exit": "1"})
        return ending(*args)
    monkeypatch.setattr(background, "end", end)
    code, out, err = world.conduct("stop", STEWS)
    assert code == 7 and "Ended" not in out and "was still listed, or the listing could not be read" in err


def test_the_note_that_a_login_ends_gives_the_line_for_that_account(world):
    (stews, _soups), account = two(world, stews="stale")
    world.live([away(stews, name="at work")], "second")
    tomorrow = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)            # that verb goes by the clock on the wall
    write_tree(world.bin, {"on-.claude-second-auth.json": json.dumps({"loggedIn": True, "loginExpiresAt": f"{tomorrow:%Y-%m-%dT%H:%M:%SZ}"})})
    out = world.conduct("stop", STEWS, "--wait", "1")[1]
    assert f"sign it in again from Terminal with {lead(account)}claude auth login before then" in out


# --- an account that cannot be worked on ---

CANNOT = [(how, argv) for how in ("not named", "no folder", "signed out", "closed") for argv in VERBS
          if how in ("not named", "no folder") or argv[0] in ("start", "reset")]


@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("how, argv", CANNOT)
def test_a_project_whose_account_cannot_be_worked_on_is_refused(world, how, argv, dry):
    (stews, _soups), account = two(world, signed_in=how != "signed out")
    world.live([alive(stews)])
    if how == "not named":
        world.write_conf("ACCOUNTS=third=~/.claude-third\n")
    if how == "no folder":
        os.rename(account, account + "-gone")
    before = files(world)
    if how == "closed":
        os.chmod(account, 0)
    try:
        code, out, err = world.conduct(argv[0], STEWS, *argv[1:], *dry)
    finally:
        if how == "closed":
            os.chmod(account, 0o755)
    assert out == "" and nothing_done(world) and files(world) == before and set(asked(world)) == set()
    assert (code, err) == {
        "not named": (3, HEAD + f"ACCOUNTS in {world.conf} names no account second (it names third): nothing was done\n"),
        "no folder": (3, HEAD + f"{account} is not the folder of an account that was ever signed in to (it has no .claude.json): nothing was done\n"),
        "closed": (4, HEAD + f"{account}/.claude.json cannot be looked at (Permission denied): nothing was done\n"),
        "signed out": (4, HEAD + "claude is not signed in (claude auth status, exit 1): sign it in from Terminal with "
                                 f"{lead(account)}claude auth login; nothing was done\n"),
    }[how]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("duty", ["fresh", "stale"])
@pytest.mark.parametrize("verb", ["stop", "dormant", "wake", "dream"])
@pytest.mark.parametrize("how", ["signed out", "closed"])
def test_a_message_is_sent_though_the_account_is_signed_out_or_cannot_be_looked_at(world, how, verb, duty):
    """Mail needs no claude: a Stop is never held back for an account's trouble."""
    _folders, account = two(world, stews=duty, signed_in=how != "signed out")
    if how == "closed":
        os.chmod(account, 0)
    try:
        code, out, err = world.conduct(verb, STEWS)
    finally:
        os.chmod(account, 0o755)
    why = ("claude is not signed in (claude auth status, exit 1): sign it in from Terminal with "
           f"{lead(account)}claude auth login") if how == "signed out" else f"{account}/.claude.json cannot be looked at (Permission denied)"
    assert out.startswith(f"Beware: {STEWS} is on the Claude account second (ACCOUNT in its lobster.conf), and {why}. Mail reaches its session all the "
                          f"same, but it may be neither rung nor ended until that is put right. {lead(account)}claude agents lists the sessions there.\n")
    assert [c["args"][c["args"].index("--to") + 1] for c in sent(world)] == [STEWS] and acts(world) == []
    assert "no session is alive" not in out + err and code == (0 if duty == "fresh" else 6)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_cancel_goes_on_though_the_account_is_signed_out(world):
    two(world, signed_in=False)
    write_tree(world.bin, {f"list-done-{STEWS}.json": json.dumps([{
        "id": "m1", "from": "bernstein", "date": "2026-10-18T09:30:00Z", "subject": "Stop: hand over", "box": "done"}])})
    assert "Sent the withdrawal of the Stop of 09:30Z (m1)" in world.conduct("cancel", STEWS)[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_ring_says_that_the_account_is_signed_out(world):
    two(world, signed_in=False)
    waits_unread(world, STEWS, "m1", "Read this.")
    code, out, err = world.conduct("ring", STEWS)
    assert code == 6 and acts(world) == [] and out.startswith("Beware: ") and "no session is listed there, and claude is not signed in" in err


@pytest.mark.parametrize("argv", VERBS)
def test_a_project_whose_account_cannot_be_read_is_refused_and_no_verb_is_said_to_work_on_the_first_alone(world, argv):
    (stews, _soups), _account = two(world)
    with open(os.path.join(stews, "lobster.conf"), "wb") as f:
        f.write(b"KIND=code\nSELF=stews-tools\nACCOUNT=\xff\n")
    code, out, err = world.conduct(argv[0], STEWS, *argv[1:])
    assert (code, out) == (3, "") and nothing_done(world)
    assert err == (f"conduct: which Claude account {STEWS} is on is not known ({stews}/lobster.conf is not plain UTF-8 text): nothing was done. Put that "
                   "right first\n")


# --- another account that cannot be read ---

def name_of(folder):
    return re.sub(r"[^A-Za-z0-9]", "-", os.path.realpath(folder))


def kept(folder, account):
    """The lobster.conf that set-conf kept when it changed the account."""
    write_tree(folder, {"_to_delete/before-conf-change-2026-10-17-0900/lobster.conf": f"KIND=code\nSELF=x\n{account}"})


def unread(world, how, account):
    if how == "no JSON":
        world.live("Please sign in.", "second")
        return "claude agents --json did not print the expected JSON"
    if how == "signed out":
        write_tree(world.bin, {"on-.claude-second-auth-exit": "1"})
        return "no session is listed there, and claude is not signed in"
    os.remove(os.path.join(account, ".claude.json"))
    return f"{account} is not the folder of an account that was ever signed in to"


@pytest.mark.parametrize("how", ["no JSON", "signed out", "never set up"])
@pytest.mark.parametrize("argv", [("start",), ("start", "--background"), ("start", "--no-form")])
def test_the_trouble_of_one_account_does_not_hold_back_a_project_that_never_worked_there(world, argv, how):
    (_stews, soups), account = two(world, soups=None)
    ready(world, soups)
    why = unread(world, how, account)
    code, out, err = world.conduct(argv[0], SOUPS, *argv[1:])
    assert (code, err) == (0, "") and len(sent(world)) == 1
    assert f"Not looked at: whether a session of the Claude account second is alive in its folder ({why}" in out


def test_a_restart_goes_on_too_and_says_it_once(world):
    (_stews, soups), account = two(world)
    world.live([alive(soups, B, "soups 1")])
    unread(world, "no JSON", account)
    code, out, err = world.conduct("restart", SOUPS, "--dry-run")
    assert (code, err) == (0, "") and out.count("Not looked at: whether a session of the Claude account second is alive in its folder (") == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
@pytest.mark.parametrize("worked", ["transcripts", "line"])
@pytest.mark.parametrize("argv, left", [(("start", "--background"), "nothing was sent or started"), (("start",), "nothing was sent or opened"),
                                        (("restart",), "nothing was sent"), (("reset",), "nothing was closed, given up or sent")])
def test_one_that_has_worked_there_is_not_started_while_that_account_cannot_be_read(world, argv, left, worked, dry):
    (_stews, soups), account = two(world, soups="stale" if argv[0] in ("reset", "restart") else None)
    unread(world, "no JSON", account)
    if worked == "transcripts":
        write_tree(account, {f"projects/{name_of(soups)}/x.jsonl": "{}\n"})
    else:
        kept(soups, "ACCOUNT=second\n")
    before = files(world)
    code, out, err = world.conduct(argv[0], SOUPS, *argv[1:], *dry)
    assert (code, out) == (4, "") and nothing_done(world) and files(world) == before
    rests = "it has a folder of transcripts there" if worked == "transcripts" else "a lobster.conf kept in its _to_delete/ names it"
    assert err == (f"conduct: whether a session of the Claude account second is alive in the folder of {SOUPS} is not known (claude agents --json did not "
                   f"print the expected JSON), and {SOUPS} may have worked on that account before ({rests}): put that right first, or take the account out "
                   f"of ACCOUNTS if nobody is to work there any more; {left}\n")


@pytest.mark.parametrize("sign", ["transcripts", "line", "closed", "none"])
def test_a_project_of_the_second_account_goes_by_whether_it_worked_on_the_first(world, sign):
    (stews, _soups), account = two(world, stews=None)
    ready(world, stews, account)
    world.live("Please sign in.")
    store = os.path.join(world.home, ".claude", "projects")
    if sign == "transcripts":
        write_tree(store, {f"{name_of(stews)}/x.jsonl": "{}\n"})
    if sign == "line":
        kept(stews, "")
    if sign == "closed":
        write_tree(store, {"README": "x"})
        os.chmod(store, 0)
    try:
        code, out, err = world.conduct("start", STEWS, "--background")
    finally:
        if os.path.isdir(store):
            os.chmod(store, 0o755)
    if sign == "none":
        assert (code, err) == (0, "") and "Not looked at: whether a session of the first Claude account is alive in its folder (" in out
    else:
        assert code == 4 and nothing_done(world) and "whether a session of the first Claude account is alive in the folder of" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv", [("start",), ("start", "--background"), ("reset",)])
def test_a_kept_line_says_nothing_of_an_account_that_nobody_ever_signed_in_to(world, argv):
    (_stews, soups), account = two(world, soups="stale" if argv[0] == "reset" else None)
    ready(world, soups)
    unread(world, "never set up", account)
    kept(soups, "ACCOUNT=second\n")
    code, out, err = world.conduct(argv[0], SOUPS, *argv[1:])
    assert (code, err) == (0, "") and "Not looked at: whether a session of the Claude account second is alive in its folder (" in out


def test_a_folder_of_transcripts_counts_whatever_the_rest_of_the_account_is_like(world):
    (_stews, soups), account = two(world, soups=None)
    unread(world, "never set up", account)
    write_tree(account, {f"projects/{name_of(soups)}/x.jsonl": "{}\n"})
    assert world.conduct("start", SOUPS, "--background")[0] == 4 and nothing_done(world)


def test_a_line_that_was_kept_and_cannot_be_read_counts_as_one(world):
    (_stews, soups), account = two(world, soups=None)
    unread(world, "no JSON", account)
    write_tree(soups, {"_to_delete/before-conf-change-2026-10-17-0900/lobster.conf": "x"})
    os.chmod(os.path.join(soups, "_to_delete/before-conf-change-2026-10-17-0900/lobster.conf"), 0)
    assert world.conduct("start", SOUPS, "--background", "--dry-run")[0] == 4


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_folder_that_cannot_be_looked_into_does_not_hold_back_one_with_no_such_line(world):
    (_stews, soups), account = two(world, soups=None)
    kept(soups, "MODEL=opus\n")
    os.chmod(account, 0)
    try:
        code, out, _ = world.conduct("start", SOUPS, "--dry-run")
    finally:
        os.chmod(account, 0o755)
    assert code == 0 and "Not looked at: whether a session of the Claude account second is alive in its folder (" in out
    assert "(Permission denied)). Whether the project ever worked there is not known either.\n" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("name, how", [(STEWS, "no JSON"), (SOUPS, "no JSON"), (SOUPS, "signed out")])
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_a_reset_is_refused_where_the_projects_own_account_is_not_known(world, name, how, dry):
    folders, _account = two(world, stews="stale", soups="stale")
    if how == "no JSON":
        world.live("Please sign in.", "second" if name == STEWS else None)
    else:
        world.fail("claude:auth:1")
    before = files(world)
    code, out, err = world.conduct("reset", name, *dry)
    assert (code, out) == (4, "") and nothing_done(world) and files(world) == before and folders
    assert "one may be at work there" in err and err.endswith("; nothing was closed, given up or sent\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_a_reset_looks_too_where_the_project_would_not_start(world, dry):
    """Its folder is all that is needed to see who is alive in it."""
    (_stews, soups), _account = two(world, soups="stale")
    os.remove(os.path.join(soups, "START-HERE.txt"))
    world.live([away(soups)], "second")
    code, out, err = world.conduct("reset", SOUPS, *dry)
    assert (code, out) == (3, "") and nothing_done(world) and "a session is alive in its folder" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_cowork_project_and_a_mailbox_with_no_project_are_not_looked_for(world):
    two(world)
    world.project("recipes", "non-code")
    world.listing([entry("recipes", "stale"), entry("gone", "stale")])
    for name in ("recipes", "gone"):
        assert world.conduct("reset", name, "--dry-run")[0] == 0
    assert asked(world) == [None]                      # reset's own look, for the one that may have a session on the Mac


# --- a restart that has sent its Stop ---

def failing(monkeypatch, times):
    """The listing of the second account gives no answer the next `times` times that it is asked for."""
    real, left = live.read, [times]

    def read(command, env, *rest, **how):
        if env.get("CLAUDE_CONFIG_DIR") and left[0] > 0:
            left[0] -= 1
            return None, "claude agents --json gave no answer in 5 seconds"
        return real(command, env, *rest, **how)
    monkeypatch.setattr(live, "read", read)
    return left


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_look_that_fails_ends_no_restart(world, monkeypatch):
    (_stews, soups), account = two(world, soups=None)
    write_tree(account, {f"projects/{name_of(soups)}/x.jsonl": "{}\n"})
    failing(monkeypatch, 2)
    assert world.conduct("start", SOUPS)[0] == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_that_cannot_look_after_its_stop_says_how_things_stand(world, monkeypatch):
    (_stews, soups), account = two(world)
    world.live([alive(soups, B, "soups 1")])
    write_tree(account, {f"projects/{name_of(soups)}/x.jsonl": "{}\n"})

    def handed(_seconds):
        world.listing([entry(STEWS), entry(SOUPS, None, handover=True)])
        world.live([])
        failing(monkeypatch, 99)
    code, _, err = world.conduct("restart", SOUPS, sleep=handed)
    assert code == 5 and opened(world) == [] and "nothing was sent" not in err
    assert err.startswith("conduct: it has handed over and nothing was opened: whether a session of the Claude account second is alive in the folder of "
                          f"{SOUPS} is not known (claude agents --json gave no answer in 5 seconds), and {SOUPS} may have worked on that account before")
    assert f"nobody is on duty for {SOUPS} until the next one is opened: once that is put right, run conduct restart {SOUPS}" in err


# --- what moves a project ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("how", ["alive", "not known"])
@pytest.mark.parametrize("command", ["rename", "promote"])
def test_what_moves_a_project_looks_at_every_account(world, command, how):
    (_stews, soups), account = two(world, soups=None)
    folder = soups if command == "rename" else mac_feeler(world)[0]
    world.listing([entry(SOUPS), entry("agents")])
    if how == "alive":
        world.live([away(folder)], "second")
    else:
        unread(world, "no JSON", account)
        write_tree(account, {f"projects/{name_of(folder)}/x.jsonl": "{}\n"})
    before = files(world)
    code, _, err = world.rename(SOUPS, "broths-tools") if command == "rename" else world.promote("agents", "lentils")
    assert code == (3 if how == "alive" else 4) and files(world) == before
    assert "on the Claude account second" in err or "a session of the Claude account second" in err


# --- the verbs that only send say what they cannot reach ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb", ["stop", "dormant", "wake", "dream", "ring"])
def test_a_verb_says_that_a_session_on_another_account_is_beyond_it(world, verb):
    (_stews, soups), account = two(world, soups="stale")
    world.live([away(soups)], "second")
    out = world.conduct(verb, SOUPS, "--dry-run")[1]
    beware, _, rest = out.partition("\n")
    assert beware == ('Beware: a session is alive in its folder ("stray 1", idle, background, on the Claude account second): its session is on the Claude '
                      f"account second, and the project is on the first Claude account. Mail reaches it, but conduct {verb} can neither ring nor end it"
                      + (f". Once it has handed over, set-conf {SOUPS} ACCOUNT=second and then conduct stop {SOUPS} end it, or at once and without a "
                         f"handover: {lead(account)}claude stop {ID}." if verb == "stop" else "."))
    assert "no session is alive" not in rest


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb, duty", [("stop", "stale"), ("stop", "no duty"), ("dormant", "stale"), ("dormant", "no duty"), ("wake", "no duty"),
                                        ("dream", "stale"), ("dream", "no duty")])            # a Wake went to a stale duty before
@pytest.mark.parametrize("how", ["alive", "not known"])
def test_the_message_is_sent_where_a_session_is_or_may_be_on_another_account(world, how, verb, duty):
    """A stale duty and nobody alive on the project's own account is no sign that the session has ended."""
    (_stews, soups), account = two(world, soups=None if duty == "no duty" else duty)
    if how == "alive":
        world.live([away(soups)], "second")
    else:
        unread(world, "no JSON", account)
        kept(soups, "ACCOUNT=second\n")
    code, out, err = world.conduct(verb, SOUPS)
    assert (code, err) == (0, "") and acts(world) == [] and "no session is alive" not in out
    assert [c["args"][c["args"].index("--to") + 1] for c in sent(world)] == [SOUPS]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_ring_never_says_that_nobody_is_there(world):
    (_stews, soups), _account = two(world, soups="stale")
    world.live([away(soups)], "second")
    waits_unread(world, SOUPS, "m1", "Read this.")
    code, out, _ = world.conduct("ring", SOUPS)
    assert code == 0 and out.splitlines()[1] == (f"Passed over: {SOUPS}: its session is, or may be, on another Claude account, as said above: it reads the "
                                                 "mail when it next takes a turn.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("dry", [(), ("--dry-run",)])
def test_stop_all_reaches_a_session_on_another_account_by_mail_and_names_it_at_the_end(world, dry):
    (_stews, soups), _account = two(world, soups="stale")
    world.live([away(soups)], "second")
    code, out, err = world.conduct("stop", "--all", *dry)
    assert (code, err) == (0, "") and "Beware: a session is alive in its folder" in out and "no session is alive" not in out
    assert [c["args"][c["args"].index("--to") + 1] for c in sent(world)] == ([] if dry else [SOUPS])
    assert out.splitlines()[-1] == (f"{'WOULD NOT BE ENDED' if dry else 'NOT ENDED'}, a session on another Claude account than its project's: {SOUPS}: see "
                                    "Beware above.")


def test_a_stop_says_that_an_account_the_project_worked_on_was_not_seen(world):
    (_stews, soups), account = two(world, soups="stale")
    unread(world, "no JSON", account)
    assert "Not looked at" not in world.conduct("stop", SOUPS, "--dry-run")[1]
    kept(soups, "ACCOUNT=second\n")
    assert world.conduct("stop", SOUPS, "--dry-run")[1].startswith(
        "Not looked at: whether a session of the Claude account second is alive in its folder (claude agents --json did not print")


def test_a_project_that_was_started_there_by_hand_gets_its_line_and_goes_on(world):
    """The five steps of the README, in their order."""
    (stews, _soups), account = two(world, soups="fresh")
    soups = os.path.join(world.code, SOUPS)
    world.live([away(soups, name="by hand")], "second")
    code, out, _ = world.conduct("stop", SOUPS)
    assert code == 0 and out.startswith("Beware: ") and f"Sent the Stop message to {SOUPS}.\n" in out and acts(world) == []
    world.listing([entry(STEWS), entry(SOUPS, None, handover=True)])
    assert setconf(world, SOUPS, "ACCOUNT=second")[0] == 0
    write_tree(world.bin, {"on-.claude-second-live-stopped.json": "[]"})
    code, out, _ = world.conduct("stop", SOUPS)
    assert code == 0 and out.endswith(f"Ended {SOUPS}'s background session {ID}: the conversation is kept.\n") and "Beware" not in out
    ready(world, soups, account)
    code, _, err = world.conduct("start", SOUPS, "--background")
    assert (code, err) == (0, "") and acts(world) == [("stop", account), ("--bg", account), ("logs", account)] and stews


# --- several at once ---

def test_ring_rings_those_of_one_account_at_a_time(world):
    two(world)
    code, out, err = world.conduct("ring", SOUPS, STEWS)
    assert (code, out) == (3, "") and nothing_done(world)
    assert err == (f"conduct: {SOUPS} is on the first Claude account and {STEWS} on the Claude account second: conduct ring rings those of one account at a "
                   "time, so run it once for each account; nothing was done\n")


def test_ring_rings_two_of_the_second_account(world):
    (stews, _soups), account = two(world)
    pies = claw(world, "pies-tools", "second")
    world.listing([entry(STEWS, "fresh"), entry("pies-tools", "fresh")])
    world.live([away(stews, A, "one"), away(pies, B, "two")], "second")
    for name in (STEWS, "pies-tools"):
        waits_unread(world, name, "m1", "Read this.")
    code, out, err = world.conduct("ring", STEWS, "pies-tools")
    assert (code, err) == (0, "") and acts(world) == [("-p", account)] * 2 and out.count("Rang ") == 2


def test_with_the_variable_given_by_hand_and_no_accounts_the_lines_name_the_folder(world, monkeypatch):
    """How a session was started there before: the line that ends it has to name the account too."""
    _folders, account = two(world, soups=None)
    world.write_conf("")
    env = dict(world.env(), CLAUDE_CONFIG_DIR=account)
    monkeypatch.setattr(world, "env", lambda: env)
    ready(world, os.path.join(world.code, SOUPS), account)
    out = world.conduct("start", SOUPS, "--background")[1]
    assert f"To end it:\n  {lead(account)}claude stop {ID}\n" in out
