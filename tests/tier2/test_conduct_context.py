"""conduct status and conduct watch get each session's context figure from lobster-tools' `session-check context`, as a
program, never from the transcript themselves (PLAN.md, "The context figure from `session-check context`", Settled 210).
session-check is the stand-in; every session, transcript id and figure is invented."""

import json
import os

import pytest
from test_conduct_status import COWORK, SID, a_pair, app_store, entry
from test_conduct_watch import SID as WATCH_SID
from test_conduct_watch import alive, context_line, nothing_in, soups, watch

CLI = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
LIVE = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
BACKGROUND = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
FIGURE = {"tokens": 135719, "window": 1000000, "percent": 14, "as_of": "2026-10-18T09:12:00Z", "warn": False}


def use(world, extra=""):
    """The settings name the stand-in as session-check."""
    world.write_conf(f"SESSION_CHECK={os.path.join(world.bin, 'session-check')}\n{extra}")


def asked(ident, window="1000000", warn="60"):
    return ["context", "--json", "--measures", "--transcript", ident, "--window", window, "--warn", warn]


def checks(world):
    return [c["args"] for c in world.calls() if c["prog"] == "session-check"]


def name_transcript(world, sid, cli):
    """The desktop app's record of a session names its transcript (the transcript itself need not be there)."""
    store = os.path.join(world.home, "Library", "Application Support", "Claude", "claude-code-sessions")
    path = os.path.join(store, "acct", "org", sid + ".json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    data["cliSessionId"] = cli
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)


def listed(folder, sid, kind="interactive", name="a session", status="idle", started=1792051200000):
    return {"pid": 4242, "cwd": folder, "kind": kind, "startedAt": started, "sessionId": sid, "name": name,
            "status": status}


def rows(world):
    code, out, err = world.conduct("status", "--json")
    return code, {r["mailbox"]: r for r in json.loads(out)["mailboxes"]}, err


# --- conduct status ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_desktop_session_not_alive_gets_the_figure_session_check_gives_for_the_transcript_its_record_names(world):
    _nc, tools, _video = a_pair(world)
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, tokens=135719)
    world.listing([entry("recipes-tools")])
    use(world)
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "")
    assert by_mailbox["recipes-tools"]["context"] == FIGURE
    assert checks(world) == [asked(CLI)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_alive_in_the_folder_is_asked_about_by_its_live_id_before_the_app_s_record(world):
    _nc, tools, _video = a_pair(world)
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, percent=14)
    world.figure(LIVE, percent=61, warn=True)
    world.live([listed(tools, LIVE)])
    world.listing([entry("recipes-tools", "fresh")])
    use(world)
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "")
    assert (by_mailbox["recipes-tools"]["context"]["percent"], by_mailbox["recipes-tools"]["context"]["warn"]) == (61, True)
    assert checks(world) == [asked(LIVE)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_background_session_with_no_app_record_gets_a_figure_too(world):
    _nc, tools, _video = a_pair(world)
    world.figure(BACKGROUND, tokens=297588)
    world.live([listed(tools, BACKGROUND, kind="background", name="recipes-tools · 15 December")])
    world.listing([entry("recipes-tools", "fresh")])
    use(world)
    code, by_mailbox, err = rows(world)
    row = by_mailbox["recipes-tools"]
    assert (code, err) == (0, "") and row["session"] is None
    assert row["context"] == {"tokens": 297588, "window": 1000000, "percent": 30, "as_of": "2026-10-18T09:12:00Z",
                              "warn": False}
    assert checks(world) == [asked(BACKGROUND)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_listing_of_live_sessions_cannot_be_read_so_the_app_s_record_is_what_names_the_transcript(world):
    _nc, tools, _video = a_pair(world)
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, percent=14)
    world.fail("claude")
    world.listing([entry("recipes-tools")])
    use(world)
    code, by_mailbox, _err = rows(world)
    assert code == 0 and by_mailbox["recipes-tools"]["context"]["percent"] == 14
    assert checks(world) == [asked(CLI)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_windows_size_and_the_warning_level_come_from_the_settings_and_are_given_as_arguments(world):
    _nc, tools, _video = a_pair(world)
    world.figure(LIVE, tokens=119000, window=200000, warn=True)
    world.live([listed(tools, LIVE)])
    world.listing([entry("recipes-tools", "fresh")])
    use(world, "CONTEXT_WINDOW=200000\nCONTEXT_WARN=61\n")
    code, by_mailbox, _err = rows(world)
    assert code == 0 and by_mailbox["recipes-tools"]["context"]["window"] == 200000
    assert checks(world) == [asked(LIVE, "200000", "61")]


def test_exit_3_is_not_known_with_nothing_said_and_the_other_sessions_still_have_theirs(world):
    _nc, tools, video = a_pair(world)
    world.figure(LIVE, percent=20)
    world.live([listed(tools, LIVE), listed(video, BACKGROUND, kind="background")])    # BACKGROUND has no answer: exit 3
    world.listing([entry("recipes-tools", "fresh"), entry("video-tools", "fresh")])
    use(world)
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "")
    assert by_mailbox["recipes-tools"]["context"]["percent"] == 20 and by_mailbox["video-tools"]["context"] is None
    assert sorted(a[3] for a in checks(world)) == sorted([LIVE, BACKGROUND])


@pytest.mark.parametrize("how, why", [
    ("missing", "{path} was not found"),
    ("exit 2", "{path} context failed (exit 2)"),
    ("not json", "{path} context did not print the expected JSON"),
    ("wrong shape", "{path} context did not print the expected JSON"),
])
def test_a_program_that_is_missing_or_fails_or_answers_oddly_is_not_known_and_said_once_for_the_run(world, how, why):
    _nc, tools, video = a_pair(world)
    world.live([listed(tools, LIVE), listed(video, BACKGROUND, kind="background")])
    world.listing([entry("recipes-tools", "fresh"), entry("video-tools", "fresh")])
    use(world)
    path = os.path.join(world.bin, "session-check")
    for ident in (LIVE, BACKGROUND):
        world.figure(ident, percent=20)
    if how == "missing":
        os.remove(path)
    elif how == "exit 2":
        world.fail("session-check::2")
    elif how == "not json":
        world.figure(LIVE, text="not json", code=0)
        world.figure(BACKGROUND, text="still not json", code=0)
    else:
        world.figure(LIVE, text=json.dumps(dict(FIGURE, percent="14")), code=0)
        world.figure(BACKGROUND, text=json.dumps(dict(FIGURE, percent="14")), code=0)
    code, by_mailbox, err = rows(world)
    assert code == 0
    assert by_mailbox["recipes-tools"]["context"] is None and by_mailbox["video-tools"]["context"] is None
    assert err == f"conduct status: the context figures are not known ({why.format(path=path)})\n"


def test_a_cowork_session_and_a_project_with_nothing_alive_are_not_asked_about(world):
    nc, _tools, _video = a_pair(world)
    desk = os.path.join(world.home, "Library", "Application Support", "Claude", "local-agent-mode-sessions")
    os.makedirs(os.path.join(desk, "acct", "org"))
    with open(os.path.join(desk, "acct", "org", "remote-session-spaces.json"), "w", encoding="utf-8") as f:
        json.dump({"entries": [{"sessionId": COWORK, "folders": [nc]}]}, f)
    world.listing([entry("recipes", "fresh"), entry("recipes-tools"), entry("video-tools")])
    use(world)
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "")
    assert [by_mailbox[name]["context"] for name in by_mailbox] == [None, None, None]
    assert by_mailbox["recipes"]["session"]["app"] == "cowork" and checks(world) == []


def test_the_text_form_of_status_asks_nothing_for_it_says_nothing_of_the_figure(world):
    _nc, tools, _video = a_pair(world)
    world.figure(LIVE, percent=70, warn=True)
    world.live([listed(tools, LIVE)])
    world.listing([entry("recipes-tools", "fresh")])
    use(world)
    assert world.conduct("status")[0] == 0 and checks(world) == []


def test_an_id_that_is_not_a_transcript_s_name_is_never_given_to_the_program(world):
    _nc, tools, _video = a_pair(world)
    world.live([listed(tools, "bad id; touch /tmp/x")])
    world.listing([entry("recipes-tools", "fresh")])
    use(world)
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "") and by_mailbox["recipes-tools"]["context"] is None and checks(world) == []


def test_session_check_is_found_where_the_setting_says_and_runs_as_it_is_without_a_shell(world, tmp_path):
    _nc, tools, _video = a_pair(world)
    world.figure(LIVE, percent=33)
    world.live([listed(tools, LIVE)])
    world.listing([entry("recipes-tools", "fresh")])
    elsewhere = tmp_path / "a folder with $HOME and a space" / "session-check"
    os.makedirs(elsewhere.parent)
    os.symlink(os.path.join(world.bin, "session-check"), elsewhere)
    world.write_conf(f"SESSION_CHECK={elsewhere}\n")
    code, by_mailbox, _err = rows(world)
    assert code == 0 and by_mailbox["recipes-tools"]["context"]["percent"] == 33


# --- conduct watch ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_watch_says_a_live_session_s_context_window_from_what_session_check_gives(world):
    folder = soups(world)
    alive(world, folder, "busy")
    use(world)
    world.figure(WATCH_SID, percent=59)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5
    world.figure(WATCH_SID, percent=61, warn=True)
    assert watch(world, "soups-tools", "--timeout", "10")[:2] == (0, context_line(61))
    assert checks(world)[-1] == asked(WATCH_SID)


def test_watch_takes_the_time_of_the_event_from_the_figure_and_gives_it_in_json(world):
    folder = soups(world)
    alive(world, folder, "busy")
    use(world)
    world.figure(WATCH_SID, percent=91, warn=True, as_of="2026-10-18T09:25:00Z")
    code, out, _ = watch(world, "soups-tools", "--json")
    assert code == 0 and json.loads(out)["events"] == [{
        "project": "soups-tools", "kind": "context", "since": "2026-10-18T09:25:00Z", "percent": 91,
        "what": 'its session "soups-tools · 18 October" is at 91% of its context window'}]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_watch_asks_with_the_settings_window_and_warning_level(world):
    folder = soups(world)
    alive(world, folder, "busy")
    use(world, "CONTEXT_WARN=50\nCONTEXT_WINDOW=500000\n")
    world.figure(WATCH_SID, tokens=260000, window=500000, warn=True)
    assert watch(world, "soups-tools")[:2] == (0, context_line(52))
    assert checks(world) == [asked(WATCH_SID, "500000", "50")]


def test_watch_with_no_session_check_goes_on_and_says_so_once_however_many_times_it_looks(world):
    folder = soups(world)
    alive(world, folder, "busy")
    use(world)
    path = os.path.join(world.bin, "session-check")
    os.remove(path)
    code, out, err = watch(world, "soups-tools", "--timeout", "30")
    assert (code, out) == (5, "")
    assert err == (f"conduct watch: the context figures are not known ({path} was not found)\n"
                   + nothing_in(30))


def test_watch_asks_about_a_session_only_while_it_is_alive_in_a_watched_folder(world):
    soups(world)
    use(world)
    world.figure(WATCH_SID, percent=90, warn=True)
    assert watch(world, "soups-tools", "--timeout", "10")[0] == 5 and checks(world) == []


MEASURES = {"requests": 141, "startup": 143727, "latest": 308744, "growth": 165017, "read": 30706507}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_status_json_gives_the_five_measures_with_the_figure_for_each_session(world):
    """Request 90, C: lobster-tools' `--measures` figures are passed on in the context object, whole."""
    _nc, tools, _video = a_pair(world)
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, tokens=135719, measures=MEASURES)
    world.listing([entry("recipes-tools")])
    use(world)
    code, by_mailbox, err = rows(world)
    assert (code, err) == (0, "")
    assert by_mailbox["recipes-tools"]["context"] == dict(FIGURE, **MEASURES)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_measure_session_check_gives_in_the_wrong_shape_makes_the_figure_not_known_and_is_said_once(world):
    _nc, tools, _video = a_pair(world)
    app_store(world, [(SID, tools, 1794401892175, False)])
    name_transcript(world, SID, CLI)
    world.figure(CLI, tokens=135719, measures=dict(MEASURES, requests="141"))
    world.listing([entry("recipes-tools")])
    use(world)
    code, by_mailbox, err = rows(world)
    assert code == 0 and by_mailbox["recipes-tools"]["context"] is None
    assert err.count("the context figures are not known") == 1 and "did not print the expected JSON" in err
