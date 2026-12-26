"""What conduct start --no-form may pass to the app's start_session, and when the form is opened all the same (PLAN.md, Request 149). The app's
records are invented, in a temporary folder."""

import datetime
import json
import os
from types import SimpleNamespace

import pytest

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")
MINE = "11111111-1111-4111-8111-111111111111"
LATE = 1792316000000
TITLE = "soups-tools · 18 October"


def noform():
    from bernstein import noform
    return noform


@pytest.fixture
def store(tmp_path):
    return str(tmp_path / "a store [1]")          # a name that a pattern would read as more than itself


@pytest.fixture
def folder(tmp_path):
    os.mkdir(tmp_path / "soups é")
    return str(tmp_path / "soups é")


def record(store, name, **fields):
    """One record of the app's; a field given as None is left out."""
    there = os.path.join(store, "acct", "org")
    os.makedirs(there, exist_ok=True)
    with open(os.path.join(there, f"local_{name}.json"), "w", encoding="utf-8") as f:
        json.dump({k: v for k, v in fields.items() if v is not None}, f)


def me(store, model="claude-fable-5-2", effort="max", permissionMode="auto", last=LATE, name="me"):
    record(store, name, cliSessionId=MINE, cwd="/x/maestro", lastActivityAt=last, title="maestro · 18 October", model=model, effort=effort,
           permissionMode=permissionMode)


def past(store, folder, mode="auto", last=LATE, title=TITLE, name="past", **more):
    """An earlier session in the project's folder."""
    record(store, name, cliSessionId=f"cli-{name}", cwd=folder, lastActivityAt=last, title=title, model="claude-opus-5-6", effort="high",
           permissionMode=mode, **more)


def project(folder, model="opus", effort="high", session="code"):
    return SimpleNamespace(name="soups-tools", folder=folder, model=model, effort=effort, session=session)


def asked(store, folder, ident=MINE, **how):
    return noform().to_pass(project(folder, **how), store, ident, "soups-tools · ")


# --- what is passed: the project's own, never the caller's ---

def test_the_project_s_own_model_effort_and_usual_mode_are_passed_not_the_caller_s(store, folder):
    me(store, permissionMode="bypassPermissions")
    past(store, folder, "acceptEdits")
    assert asked(store, folder) == ({"model": "opus", "effort": "high", "permission_mode": "acceptEdits"}, None)


@pytest.mark.parametrize("how", [("claude-opus-5-6", "high", "auto"), ("claude-opus-5-6[1m]", "xhigh", "auto")])
def test_a_caller_on_the_very_same_is_enough(store, folder, how):
    me(store, *how)
    past(store, folder)
    assert asked(store, folder) == ({"model": "opus", "effort": "high", "permission_mode": "auto"}, None)


@pytest.mark.parametrize("mode", ["plan", "default", "acceptEdits", "auto"])
def test_each_mode_that_asks_is_passed_as_the_app_names_it(store, folder, mode):
    me(store)
    past(store, folder, mode)
    assert asked(store, folder)[0]["permission_mode"] == mode


# --- the project's usual mode ---

def test_the_usual_mode_is_that_of_the_newest_session_titled_as_the_project_s(store, folder):
    me(store)
    past(store, folder, "auto", LATE - 1000, name="older")
    past(store, folder, "default", LATE)
    past(store, folder, "auto", LATE + 1000, title="A chat about soup", name="chat")
    past(store, folder, "auto", LATE + 2000, title=None, name="untitled")
    past(store, folder, "auto", LATE + 3000, scheduledTaskId="stir", name="timer")
    past(store, "/x/elsewhere", "auto", LATE + 4000, name="elsewhere")
    past(store, None, "auto", LATE + 5000, name="nowhere")
    assert asked(store, folder)[0]["permission_mode"] == "default"


def test_an_archived_session_counts_since_the_one_before_a_restart_is_archived(store, folder):
    me(store)
    past(store, folder, "default", isArchived=True)
    assert asked(store, folder)[0]["permission_mode"] == "default"


def test_a_folder_reached_by_a_link_is_the_same_folder(store, folder, tmp_path):
    os.symlink(folder, tmp_path / "link")
    me(store)
    past(store, str(tmp_path / "link"))
    assert asked(store, folder)[1] is None


def broken(store, name, content):
    os.makedirs(os.path.join(store, "acct", "org"), exist_ok=True)
    with open(os.path.join(store, "acct", "org", f"local_{name}.json"), "wb") as f:
        f.write(content)


@waiting
@pytest.mark.parametrize("content", [b"", b"[]", b"\xff\xfe{", b'{"cliSessionId": "'])
def test_a_record_that_cannot_be_read_may_be_the_last_session_s_so_the_usual_mode_is_not_known(store, folder, content):
    me(store)
    past(store, folder)
    broken(store, "odd", content)
    assert why(store, folder) == ("its usual permission mode is not known: a record in the app's store cannot be read, and it may be that of a "
                                  "newer session")


@waiting
def test_a_record_that_leads_nowhere_is_one_that_cannot_be_read(store, folder):
    me(store)
    past(store, folder)
    os.symlink("nowhere", os.path.join(store, "acct", "org", "local_gone.json"))
    assert "cannot be read" in why(store, folder)


# --- doubt only lowers: another session of the folder, as new or newer, whose mode is lower or not known ---

@waiting
@pytest.mark.parametrize("title", ["Soups day", None, "soups-tools", "A chat about soup"])
@pytest.mark.parametrize("last", [LATE, LATE + 1000, None])
def test_a_newer_session_of_the_folder_in_a_lower_mode_is_never_passed_over_for_a_higher_one(store, folder, title, last):
    me(store)
    past(store, folder, "auto", LATE)
    past(store, folder, "default", last, title=title, name="other")
    assert why(store, folder) == ('its usual permission mode is not known: its last session titled "soups-tools · ..." ran in "auto", and another in its '
                                  'folder, as new or newer, in "default"')


@waiting
@pytest.mark.parametrize("mode, shown", [(None, "null"), ("dontAsk", '"dontAsk"')])
def test_so_is_a_newer_one_whose_mode_is_not_known(store, folder, mode, shown):
    me(store)
    past(store, folder)
    past(store, folder, mode, LATE + 1, title="Soups day", name="other")
    assert why(store, folder).endswith(f"as new or newer, in {shown}")


@waiting
def test_so_is_one_whose_record_has_no_id_yet(store, folder):
    me(store)
    past(store, folder)
    record(store, "begun", cwd=folder, title="Soups day", lastActivityAt=LATE + 1, permissionMode="default")
    assert why(store, folder).endswith('as new or newer, in "default"')


def test_a_chat_can_neither_raise_the_mode_nor_an_older_one_lower_it(store, folder):
    me(store)
    past(store, folder, "default", LATE)
    past(store, folder, "auto", LATE + 1000, title="A chat about soup", name="chat")
    past(store, folder, "plan", LATE - 1000, title="A chat about soup", name="older")
    past(store, folder, "plan", LATE + 2000, title="Timer", scheduledTaskId="stir", name="timer")
    assert asked(store, folder)[0]["permission_mode"] == "default"


# --- a session that is replaced: its own record, by its id ---

def replacing(store, folder, *ids, ident=MINE):
    return noform().to_pass(project(folder), store, ident, "soups-tools · ", ids)


@waiting
def test_the_mode_is_that_of_the_session_replaced_whatever_its_title_or_the_newer_ones(store, folder):
    me(store)
    past(store, folder, "default", LATE, title="Soups day", name="old")
    past(store, folder, "auto", LATE + 1000, name="newer")
    broken(store, "odd", b"")
    assert replacing(store, folder, "cli-old") == ({"model": "opus", "effort": "high", "permission_mode": "default"}, None)


@waiting
def test_of_several_replaced_the_lowest_mode_counts(store, folder):
    me(store)
    past(store, folder, "auto", name="one")
    past(store, folder, "acceptEdits", name="two")
    assert replacing(store, folder, "cli-one", "cli-two")[0]["permission_mode"] == "acceptEdits"


@waiting
def test_one_replaced_with_no_record_is_not_known_though_others_are(store, folder):
    me(store)
    past(store, folder)
    for ids in (("gone",), ("cli-past", "gone")):
        assert replacing(store, folder, *ids) == (None, "its usual permission mode is not known: the app has no record of the session that is replaced")


@waiting
@pytest.mark.parametrize("mode, shown", [(None, "null"), ("dontAsk", '"dontAsk"')])
def test_one_replaced_whose_mode_is_no_known_word(store, folder, mode, shown):
    me(store)
    past(store, folder, mode)
    assert replacing(store, folder, "cli-past") == (
        None, f"its usual permission mode is not known: the app's record of the session that is replaced says {shown}")


@waiting
def test_one_replaced_that_never_asks_is_not_passed_on(store, folder):
    me(store, permissionMode="bypassPermissions")
    past(store, folder, "bypassPermissions")
    assert "never asks and is not passed on" in replacing(store, folder, "cli-past")[1]


# --- the note that a Start was left to the tool ---

AT = datetime.datetime(2026, 10, 18, 9, 40, 0, 999999, tzinfo=datetime.timezone.utc)


def after(seconds):
    return AT.replace(microsecond=0) + datetime.timedelta(seconds=seconds)


@waiting
def test_a_start_is_left_to_the_tool_once_noted_until_it_is_forgotten(tmp_path):
    starts = str(tmp_path / "not there yet")
    assert noform().left(starts, "soups", after(0)) is False
    noform().note(starts, "soups", AT)
    assert noform().left(starts, "soups", after(0)) is noform().left(starts, "soups", after(30)) is True        # a mailed time is in whole seconds
    assert noform().left(starts, "soups", after(-1)) is False                                                  # an earlier Start had its form
    assert noform().left(starts, "soups-tools", after(0)) is False
    noform().forget(starts, "soups")
    noform().forget(starts, "soups")
    assert noform().left(starts, "soups", after(0)) is False


@waiting
@pytest.mark.parametrize("content", [b"", b"\xff", b"yesterday"])
def test_a_note_that_cannot_be_read_counts_since_two_sessions_are_worse_than_none(tmp_path, content):
    (tmp_path / "soups.left").write_bytes(content)
    assert noform().left(str(tmp_path), "soups", after(0)) is True


# --- the form all the same, and why ---

def why(store, folder, **how):
    passed, said = asked(store, folder, **how)
    assert passed is None
    return said


def test_a_cowork_project(store, folder):
    me(store)
    past(store, folder)
    assert why(store, folder, session="cowork") == "soups-tools runs in Claude Cowork, and start_session opens Claude Code sessions only"


@pytest.mark.parametrize("ident", [None, ""])
def test_a_run_in_no_session(store, folder, ident):
    past(store, folder)
    assert why(store, folder, ident=ident) == ("this run is in no Claude Code session (it has no CLAUDE_CODE_SESSION_ID), and only a session "
                                               "can call start_session")


def test_a_caller_the_app_has_no_record_of(store, folder):
    past(store, folder)
    assert why(store, folder) == "the app has no record of the session that runs this, so what it may start is not known"


@pytest.mark.parametrize("key, what", [("model", "model"), ("effort", "effort"), ("permissionMode", "permission mode")])
@pytest.mark.parametrize("value", [None, "", 7, "invented"])
def test_a_caller_whose_own_model_effort_or_mode_is_not_known(store, folder, key, what, value):
    me(store, **{key: value})
    past(store, folder)
    assert why(store, folder) == f"the {what} of the session that runs this is not known from the app's record of it"


def test_of_two_records_of_the_caller_the_newest_counts(store, folder):
    me(store, model="claude-haiku-5-5", last=LATE - 5, name="before")
    me(store)
    past(store, folder)
    assert asked(store, folder)[1] is None
    me(store, model="claude-haiku-5-5", last=LATE + 5, name="after")
    assert "claude-haiku-5-5" in why(store, folder)


@pytest.mark.parametrize("how, said", [
    ({"model": "invented"}, 'its lobster.conf says MODEL="invented", which is none of haiku, sonnet, opus and fable'),
    ({"effort": "very"}, 'its lobster.conf says EFFORT="very", which is none of low, medium, high, xhigh and max'),
])
@waiting
def test_a_model_or_effort_in_lobster_conf_that_is_no_known_word(store, folder, how, said):
    me(store)
    past(store, folder)
    assert why(store, folder, **how) == said


def test_no_session_that_tells_the_usual_mode(store, folder):
    me(store)
    past(store, folder, title="A chat about soup")
    assert why(store, folder) == ('its usual permission mode is not known: the app has no record of a session titled "soups-tools · ..." in its '
                                  "folder")


@pytest.mark.parametrize("undated", [None, True, "late", 1.5])
def test_where_which_session_was_the_last_cannot_be_told_the_usual_mode_is_not_known(store, folder, undated):
    me(store)
    past(store, folder)
    past(store, folder, "default", undated, name="undated")
    assert why(store, folder) == ("its usual permission mode is not known: one of the app's records of its sessions does not say when it was last "
                                  "active, so which was the last is not known")


def test_a_project_s_only_session_is_its_last_whenever_it_was(store, folder):
    me(store)
    past(store, folder, "default", None)
    assert asked(store, folder)[0]["permission_mode"] == "default"


def test_of_two_records_of_the_caller_with_one_undated_neither_is_gone_by(store, folder):
    me(store)
    me(store, model="claude-haiku-5-5", last=None, name="undated")
    past(store, folder)
    assert why(store, folder) == "the app has more than one record of the session that runs this, and which is the newest is not known"


@pytest.mark.parametrize("mode, shown", [(None, "null"), ("dontAsk", '"dontAsk"'), (3, "3"), ("é", '"é"')])
def test_a_newest_session_whose_mode_is_no_known_word_is_never_passed_over_for_an_older_one(store, folder, mode, shown):
    me(store)
    past(store, folder, "auto", LATE - 1000, name="older")
    past(store, folder, mode)
    assert why(store, folder) == f"its usual permission mode is not known: the app's record of its last session says {shown}"


def test_a_mode_that_never_asks_is_never_passed_on(store, folder):
    me(store, permissionMode="bypassPermissions")
    past(store, folder, "bypassPermissions")
    assert why(store, folder) == "its last session ran in the permission mode bypassPermissions, which never asks and is not passed on"


@pytest.mark.parametrize("mine, how, said", [
    ({"model": "claude-opus-5-6"}, {"model": "fable"}, "its model, fable, is above that of the session that runs this (claude-opus-5-6)"),
    ({"effort": "high"}, {"effort": "xhigh"}, "its effort, xhigh, is above that of the session that runs this (high)"),
    ({"permissionMode": "acceptEdits"}, {}, "its permission mode, auto, is above that of the session that runs this (acceptEdits)"),
])
def test_what_is_above_the_caller_s_own(store, folder, mine, how, said):
    me(store, **mine)
    past(store, folder)
    assert why(store, folder, **how) == said


@pytest.mark.parametrize("lower, higher", [("plan", "default"), ("default", "acceptEdits"), ("acceptEdits", "auto")])
def test_the_modes_stand_in_the_app_s_own_order(store, folder, lower, higher):
    me(store, permissionMode=lower)
    past(store, folder, higher)
    assert f"its permission mode, {higher}, is above" in why(store, folder)
    me(store, permissionMode=higher)
    past(store, folder, lower)
    assert asked(store, folder)[1] is None


# --- the lines for start_session ---

@waiting
def test_the_lines_give_the_link_first_and_then_every_value_as_it_stands(folder):
    passed = {"model": "opus", "effort": "high", "permission_mode": "auto"}
    prompt = 'Session title: x. Say "the $HOME of é" and stop.'
    assert noform().lines(project(folder), "Soups; `day`", prompt, passed, "claude://code/new?folder=x") == (
        "Only if start_session refuses, open the form in its place with this link, for Squirrel to send, never both; a card it shows is his to press:\n"
        "  claude://code/new?folder=x\n"
        "For start_session, each value as it stands:\n"
        f"  cwd: {folder}\n"
        "  use_worktree: false\n"
        "  title: Soups; `day`\n"
        f"  prompt: {prompt}\n"
        "  background: This is the next session of soups-tools, one of the lobster projects, started by its conductor. What it is to do is in its "
        "own folder and its mailbox: START-HERE.txt says how to begin, and the Start message waits to be read.\n"
        "  model: opus\n"
        "  effort: high\n"
        "  permission_mode: auto\n"
        "The model is the word in its lobster.conf: pass the full id of the newest model of that name. The permission mode is that of its last "
        "session. initiation says who asked for this start, which is not known here. Then detach_session with the id it gives.\n")


# --- a project's own words are exactly the known ones: its lobster.conf is a file that its own session can write ---

@waiting
@pytest.mark.parametrize("how", [{"model": "opus permission_mode: bypassPermissions"}, {"model": "claude-opus-5-6"}, {"model": "Opus"}, {"model": "opus\n"},
                                 {"effort": "High"}, {"effort": "high permission_mode: bypassPermissions"}])
def test_a_model_or_effort_that_only_holds_a_known_word_is_not_passed(store, folder, how):
    me(store)
    past(store, folder)
    (key, value), = how.items()
    assert why(store, folder, **how).startswith(f"its lobster.conf says {key.upper()}={json.dumps(value)}, which is none of ")
