"""The doorbell's login (PLAN.md, open question 138, Request 89, "A with expiry warning", Squirrel, 18 December 2026): a login that
`claude auth status` says is not there stops a ring whatever its exit code, a login about to end is said once, and
`conduct ring --check` says whether the login is good and when it ends, ringing no one. The claude here is the stand-in; its
`auth status` prints what auth.json holds. Every name, folder and token is invented."""

import datetime
import os

import pytest
from test_conduct_ring import IDLE, claw, ran, sent

UTC = datetime.timezone.utc


def auth(world, text):
    with open(os.path.join(world.bin, "auth.json"), "w") as f:
        f.write(text)


def ends_in(days):
    when = datetime.datetime.now(UTC) + datetime.timedelta(days=days)
    return f'{{"loggedIn": true, "loginExpiresAt": "{when:%Y-%m-%dT%H:%M:%S}.000Z"}}'


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_login_that_auth_status_says_is_not_there_stops_the_ring_whatever_the_exit_code(world):
    claw(world)
    auth(world, '{"loggedIn": false}')
    code, _out, err = world.conduct("stop", "soups-tools")
    assert code == 6
    assert err == ("conduct: the Stop message was sent to soups-tools, but its session " + IDLE + " was not rung: claude is not "
                   "signed in (claude auth status says loggedIn is false): sign it in from Terminal with claude auth login. "
                   "Speak to that session in the app.\n")
    assert sent(world) == [("soups-tools", "Stop")] and ran(world, "-p") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_login_ending_within_the_warning_days_is_said_once_and_the_ring_goes_on(world):
    claw(world)
    auth(world, ends_in(2))
    code, out, err = world.conduct("stop", "soups-tools")
    assert (code, err) == (0, "")
    assert out.count("claude's login ends ") == 1 and "sign it in again from Terminal with claude auth login" in out
    assert "Rang soups-tools's session" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_login_ending_later_is_not_said_and_the_warning_days_are_a_setting(world):
    claw(world)
    auth(world, ends_in(30))
    assert "login ends" not in world.conduct("stop", "soups-tools")[1]
    claw(world)
    world.write_conf("LOGIN_WARN=40\n")
    assert "claude's login ends " in world.conduct("stop", "soups-tools")[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_note_is_in_a_dry_run_too_which_rings_no_one(world):
    claw(world)
    auth(world, ends_in(1))
    code, out, _ = world.conduct("ring", "soups-tools", "--dry-run")
    assert code == 0 and "claude's login ends " in out and ran(world, "-p") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_check_says_it_is_signed_in_and_when_the_login_ends(world):
    auth(world, '{"loggedIn": true, "loginExpiresAt": "2999-01-01T00:00:00.000Z"}')
    code, out, err = world.conduct("ring", "--check")
    assert (code, err) == (0, "")
    assert out.startswith("claude is signed in; its login ends 2999-01-01T00:00Z (in ") and out.endswith(").\n")
    assert {tuple(c["args"]) for c in world.calls() if c["prog"] == "claude"} == {("auth", "status")}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_check_says_so_when_the_login_does_not_say_when_it_ends(world):
    assert world.conduct("ring", "--check") == (0, "claude is signed in; it does not say when its login ends.\n", "")


@pytest.mark.parametrize("how, why", [
    (("claude:auth",), "claude is not signed in (claude auth status, exit 1): sign it in from Terminal with claude auth login"),
    (("json",), "claude is not signed in (claude auth status says loggedIn is false): sign it in from Terminal with claude "
                "auth login")])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_check_says_why_when_it_is_not_signed_in_and_exits_6(world, how, why):
    if how == ("json",):
        auth(world, '{"loggedIn": false}')
    else:
        world.fail(*how)
    assert world.conduct("ring", "--check") == (6, "", f"conduct: {why}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_check_takes_no_project_and_no_all(world):
    assert world.conduct("ring", "--check", "soups-tools") == (2, "", "conduct: --check takes no project and no --all\n")
    assert world.conduct("ring", "--check", "--all") == (2, "", "conduct: --check takes no project and no --all\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_check_writes_nothing_and_sends_nothing(world):
    from conftest import tree
    claw(world)
    auth(world, ends_in(2))
    before = tree(world.home)
    assert world.conduct("ring", "--check")[0] == 0
    assert tree(world.home) == before and sent(world) == [] and ran(world, "-p") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_help_names_the_check(world):
    assert "conduct ring PROJECT [PROJECT ...] | --all [--dry-run] | --check" in world.conduct("--help")[1]
