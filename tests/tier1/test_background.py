"""The claude commands behind conduct start --background, when they cannot be run or give no answer (PLAN.md,
"`conduct start --background`", Settled 180). Nothing is run here: run is a stand-in."""

import datetime
import subprocess
from types import SimpleNamespace

import pytest

from bernstein import background

GONE = FileNotFoundError(2, "No such file or directory")
LATE = subprocess.TimeoutExpired(["claude"], 20)


def raising(why):
    def run(argv, **how):
        raise why
    return run


def answering(code=0, out="", err=""):
    return lambda argv, **how: SimpleNamespace(returncode=code, stdout=out, stderr=err)


@pytest.mark.parametrize("why, said", [
    (GONE, "claude could not be run (No such file or directory)"),
    (LATE, "claude auth status gave no answer in 20 seconds")])
def test_a_claude_that_cannot_be_asked_whether_it_is_signed_in_is_a_reason_not_to_start(why, said):
    assert background.not_signed_in("claude", {}, run=raising(why)) == said


def test_what_auth_status_prints_is_never_repeated():
    assert background.not_signed_in("claude", {}, run=answering(0, "an account's own facts")) is None
    assert "facts" not in background.not_signed_in("claude", {}, run=answering(1, "an account's own facts", "facts"))


def test_a_start_that_gives_no_answer_is_not_known_to_have_started_nothing():
    assert background.begin(["claude", "--bg"], "/", {}, run=raising(LATE), limit=60) == (
        None, "claude --bg gave no answer in 60 seconds", False)


def test_a_claude_that_cannot_be_run_is_known_to_have_started_nothing():
    assert background.begin(["claude", "--bg"], "/", {}, run=raising(GONE)) == (
        None, "claude --bg could not be run (No such file or directory)", True)


@pytest.mark.parametrize("run", [raising(GONE), raising(LATE)])
def test_no_link_where_claude_logs_cannot_be_read(run):
    assert background.link("claude", "0a1b2c3d", {}, run=run) is None


@pytest.mark.parametrize("text, ident", [
    ("backgrounded · 0a1b2c3d · a name\n", "0a1b2c3d"), ("note\nbackgrounded · ff00 · x\n", "ff00"),
    ("", None), ("backgrounded\n", None), ("a backgrounded · 0a1b · x\n", None)])
def test_the_id_is_read_from_the_line_claude_prints(text, ident):
    assert background.started_id(text) == ident


@pytest.mark.parametrize("text, link", [
    ("https://claude.ai/code/session_01AbC-d_e?x=1", "https://claude.ai/code/session_01AbC-d_e"),
    ("https://claude.ai/code/other", None), ("https://example.com/code/session_01", None), ("", None)])
def test_only_a_session_s_claude_ai_link_is_taken(text, link):
    assert background.link("claude", "0a1b2c3d", {}, run=answering(0, text)) == link


def test_a_link_beside_a_failure_of_claude_logs_is_not_taken():
    assert background.link("claude", "0a1b2c3d", {}, run=answering(1, "https://claude.ai/code/session_01")) is None


def test_ending_a_session_says_nothing_when_it_worked_and_why_when_it_did_not():
    assert background.end("claude", "0a1b2c3d", {}, run=answering(0, "stopped 0a1b2c3d\n")) is None
    assert background.end("claude", "x", {}, run=answering(1, "", "No job matching 'x'.\n")) == (
        "claude stop failed (exit 1)\n  No job matching 'x'.")
    assert background.end("claude", "x", {}, run=answering(1, "out\n")) == "claude stop failed (exit 1)\n  out"
    assert background.end("claude", "x", {}, run=answering(2)) == "claude stop failed (exit 2)"
    assert background.end("claude", "x", {}, run=raising(GONE)) == "claude could not be run (No such file or directory)"
    assert background.end("claude", "x", {}, run=raising(LATE)) == "claude stop gave no answer in 20 seconds"


@pytest.mark.parametrize("ident, usable", [("0a1b2c3d", True), ("a-b_9", False), ("a-b9", True), ("-a", False), ("", False),
                                           ("a b", False), (None, False), ("a\nb", False)])
def test_only_letters_digits_and_dashes_make_a_usable_id(ident, usable):
    assert background.usable(ident) is usable


# Request 89 (open question 138, "A with expiry warning", Squirrel, 18 December 2026): the login's own facts, read only for
# whether it is signed in and when it ends; and the words that warn of the end.
FACTS = '{"loggedIn": true, "loginExpiresAt": "2027-01-15T06:56:18.307Z"}'
ENDS = datetime.datetime(2027, 1, 15, 6, 56, 18, tzinfo=datetime.timezone.utc)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_login_that_auth_status_says_is_not_there_is_not_signed_in_even_when_it_exits_0():
    assert background.not_signed_in("claude", {}, run=answering(0, '{"loggedIn": false}')) == (
        "claude is not signed in (claude auth status says loggedIn is false): sign it in from Terminal with claude auth login")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_when_the_login_ends_is_read_from_auth_status_and_a_signed_in_login_has_no_reason():
    assert background.auth_status("claude", {}, run=answering(0, FACTS)) == (None, ENDS)
    assert background.not_signed_in("claude", {}, run=answering(0, FACTS)) is None


@pytest.mark.parametrize("out", ['{"loggedIn": true}', '{"loggedIn": true, "loginExpiresAt": "soon"}',
                                 '{"loggedIn": true, "loginExpiresAt": 5}', "[1, 2]", "not json at all", ""])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_login_end_that_cannot_be_read_is_none_and_the_login_is_taken_as_signed_in(out):
    assert background.auth_status("claude", {}, run=answering(0, out)) == (None, None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_claude_that_cannot_be_asked_has_no_end_either():
    assert background.auth_status("claude", {}, run=raising(GONE)) == (
        "claude could not be run (No such file or directory)", None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_note_names_the_end_and_the_fix_only_within_the_warning_days():
    day = datetime.timedelta(days=1)
    said = ("claude's login ends 2027-01-15T06:56Z (in 2 d 3 h): sign it in again from Terminal with claude auth login before "
            "then, or the doorbell will not ring.")
    assert background.login_note(ENDS, ENDS - 2 * day - datetime.timedelta(hours=3), 3) == said
    assert background.login_note(ENDS, ENDS - 3 * day, 3) is not None
    assert background.login_note(ENDS, ENDS - 3 * day - datetime.timedelta(minutes=1), 3) is None
    assert background.login_note(None, ENDS, 3) is None
    assert background.login_note(ENDS, ENDS + day, 3) == (
        "claude's login ended 2027-01-15T06:56Z: sign it in again from Terminal with claude auth login, or the doorbell "
        "will not ring.")
