"""The mends of a fresh reader's review of the look at every Claude account (Request 155, piece 3; 26 December 2026). All is invented."""

import json
import os
import shlex

import pytest
from conftest import tree
from test_conduct_context import MEASURES
from test_conduct_live import transcript
from test_conduct_status import entry
from test_other_account import SOUPS, STEWS, claw
from test_set_conf import setconf
from test_two_accounts import A, B, alive, asked, factory, status, two

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")
assert factory          # a fixture


def sign_in(account):
    return f"sign it in from Terminal with CLAUDE_CONFIG_DIR={shlex.quote(account)} claude auth login"


# --- 1: the line to type ---

@waiting
def test_the_line_that_signs_an_account_in_names_its_folder_and_is_whole(world):
    _folders, account = two(world, signed_in=False)
    why = status(world)[0][STEWS]["live_unread"]
    assert why.endswith(": " + sign_in(account)) and "'" in shlex.quote(account)            # the invented home folder has a space in its name


def test_the_line_for_the_first_account_is_as_it_was(world):
    claw(world, SOUPS)
    world.listing([entry(SOUPS)])
    world.fail("claude:auth:1")
    code, _, err = world.conduct("start", SOUPS, "--background")
    assert code == 4 and "sign it in from Terminal with claude auth login; nothing was sent" in err


# --- 3: a Start that waits for a project that has been moved ---

@waiting
def test_no_form_is_offered_for_a_project_on_the_second_account(world):
    (stews, soups), _account = two(world, stews=None, soups=None)
    for name in (STEWS, SOUPS):
        world.new_mail(name, [(f"id-{name}", "bernstein", "2026-10-18T09:00:00Z", f"Start: {name}")])
    world.listing([dict(entry(name), new=1) for name in (STEWS, SOUPS)])
    rows = status(world)[0]
    assert rows[STEWS]["start_waiting"] is None and rows[SOUPS]["start_waiting"]["link"].startswith("claude://") and stews != soups


# --- 4: a folder that cannot be looked into ---

@waiting
def test_a_folder_that_cannot_be_looked_into_is_not_one_that_was_never_set_up(world):
    (stews, _soups), account = two(world, stews=None)
    before = tree(stews)
    os.chmod(account, 0)
    try:
        code, out, err = setconf(world, STEWS, "ACCOUNT=")
        rows = status(world)[0]
    finally:
        os.chmod(account, 0o755)
    assert (code, out) == (4, "") and tree(stews) == before and f"{account}/.claude.json cannot be looked at (Permission denied)" in err
    assert f"{account}/.claude.json cannot be looked at (Permission denied)" in rows[STEWS]["live_unread"] and asked(world) == [None]


@waiting
@pytest.mark.parametrize("conf, why", [(None, "it has no .claude.json"), ("ACCOUNTS=third=~/.claude-third\n", "names no account second")])
def test_set_conf_says_that_an_account_was_not_looked_at(world, conf, why):
    _folders, account = two(world, stews=None)
    if conf is None:
        os.remove(os.path.join(account, ".claude.json"))
    else:
        world.write_conf(conf)
    for argv in (("--dry-run",), ()):
        code, out, err = setconf(world, STEWS, "ACCOUNT=", *argv)
        assert (code, err) == (0, "")
        line = out.splitlines()[0]
        assert line.startswith("Not looked at: whether a session of the Claude account second is alive in its folder (") and why in line


# --- 6: the way on for a background session there ---

@waiting
def test_set_conf_gives_the_line_that_ends_a_background_session_of_the_second_account(world):
    (stews, _soups), account = two(world, stews=None)
    world.live([alive(stews, kind="background", short="0a1b2c3d")], "second")
    code, _, err = setconf(world, STEWS, "ACCOUNT=")
    assert code == 3 and f"end it first (CLAUDE_CONFIG_DIR={shlex.quote(account)} claude stop 0a1b2c3d), then run this again" in err
    world.live([alive(stews), alive(stews, B, "stews 2", kind="background", short="--all")], "second")
    err = setconf(world, STEWS, "ACCOUNT=")[2]
    assert "end them first (archive them in the app, signed in to that account), then run this again" in err


# --- 7: a listing that fails alone ---

@waiting
@pytest.mark.parametrize("unread", [None, "second"])
def test_a_listing_that_fails_alone_has_no_figure_reckoned_again(world, unread):
    (stews, soups), account = two(world)
    sessions = {None: [alive(soups, B, "soups 1", pid=1)], "second": [alive(stews, A, pid=2)]}
    for on, listed in sessions.items():
        world.live(listed, on)
    record = {"isArchived": False, "lastActivityAt": 1792051200000}
    for ident, folder, name, root in ((A, stews, STEWS, os.path.join(account, "projects")), (B, soups, SOUPS, None)):
        transcript(world, ident, root=root)
        world.figure(ident, percent=10, measures=MEASURES, account="second" if root else None)
        path = world.app_record(f"{ident[:8]}-1111-4111-8111-111111111111", cwd=folder, title=f"{name} · 18 October", **record)
        with open(path, encoding="utf-8") as f:
            made = json.load(f)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dict(made, cliSessionId=ident, sessionId=os.path.basename(path)[:-len(".json")]), f)

    def checks():
        return len([c for c in world.calls() if c["prog"] == "session-check"])
    status(world)
    assert checks() == 2
    world.live("no JSON", unread)
    rows = status(world)[0]
    assert checks() == 2 and [rows[name]["context"]["percent"] for name in (STEWS, SOUPS)] == [10, 10]
    world.live(sessions[unread], unread)
    status(world)
    assert checks() == 2


# --- the improvements ---

@waiting
def test_the_first_account_that_lists_nobody_is_believed_only_where_it_is_signed_in(world):
    two(world)
    world.live([alive(os.path.join(world.code, STEWS))], "second")
    world.fail("claude:auth:1")
    rows, _top, err = status(world)
    assert rows[SOUPS]["live_note"] is None and "is not signed in" in rows[SOUPS]["live_unread"]
    assert "sign it in from Terminal with claude auth login" in rows[SOUPS]["live_unread"] and "CLAUDE_CONFIG_DIR" not in rows[SOUPS]["live_unread"]
    assert "conduct status: the listing of live sessions on the first Claude account could not be read (" in err


def test_with_no_further_account_in_use_nobody_asks_whether_the_first_is_signed_in(world):
    claw(world, SOUPS)
    world.listing([entry(SOUPS, "fresh")])
    world.fail("claude:auth:1")
    assert status(world)[0][SOUPS]["live_note"].startswith("no session alive") and asked(world, "auth") == []


@waiting
def test_check_says_that_the_first_account_is_signed_out(factory):
    factory.look(0)
    lay = factory.lay

    def nobody():
        lay()
        factory.world.live([])
        factory.world.fail("claude:auth:1")
    factory.lay = nobody
    code, out, _err = factory.look(5)
    assert code == 4 and f"{SOUPS}: " in out and "whether a session of its is alive is not known (no session is listed there, and " in out
    assert f"{STEWS}: awake" in out


@waiting
def test_check_forgets_nothing_it_judged_while_an_account_is_not_seen(factory):
    """What was judged more than a week ago is kept for a session that is alive: an account that cannot be read says nothing of who is."""
    with open(factory.world.conf, "a", encoding="utf-8") as f:
        f.write("STARTUP_BUDGET=150000\n")
    factory.look(0)
    state = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    with open(state, encoding="utf-8") as f:
        kept = json.load(f)
    kept["starts"][factory.ident(STEWS)] = "2026-10-01T09:00:00Z"
    with open(state, "w", encoding="utf-8") as f:
        json.dump(kept, f)
    lay = factory.lay

    def blind():
        lay()
        factory.world.live("no JSON", "second")
    factory.lay = blind
    factory.look(5)
    assert factory.ident(STEWS) in factory.state("check-state.json")["starts"]


@waiting
def test_an_account_line_written_while_status_runs_is_no_traceback(world):
    from bernstein import claude_accounts, conduct, sight
    two(world)
    s = conduct.settings_of(world.env())
    there, why = sight.Sight(s, world.env(), set()).of(os.path.join(world.code, STEWS), "second")
    assert there == [] and why == "the Claude account second was not asked: its line in lobster.conf is newer than this look" and claude_accounts


@waiting
def test_an_account_s_sign_in_is_given_no_longer_than_its_listing(world, monkeypatch):
    from bernstein import background, conduct, live, sight
    two(world)
    given = []
    monkeypatch.setattr(background, "not_signed_in", lambda *_args, limit, **_how: given.append(limit))
    sight.Sight(conduct.settings_of(world.env()), world.env(), {"second"}).of(os.path.join(world.code, STEWS), "second")
    assert given == [live.LIMIT]
