"""The app's account of a turn, and whether the turn is one nobody needs to read (Request 107, PLAN.md question 159): given the folder of
transcripts, `conduct.app_sessions` adds to a session's `summary` `passed_over` (its newest reply answers a keep-warm prompt) and `real`
(the id of the newest real reply). Without the folder, or where the transcript cannot be found, the summary is exactly as it was. Invented."""

import os

import pytest
from test_conduct_sessions import A, session
from test_context_turn import CLI, WARM, folder, prompt, reply

from bernstein import conduct

pytestmark = pytest.mark.xfail(strict=True, reason="waiting for the code")

GOOD = {"status_category": "blocked", "status_detail": "tail cut off", "needs_action": "check session", "asks_user": False}


def found(tmp_path, lines, transcripts=True, **more):
    store, tools = str(tmp_path / "store"), str(tmp_path / "recipes-tools")
    os.makedirs(tools, exist_ok=True)
    session(store, A, tools, 1794401892175, cliSessionId=CLI, postTurnSummary=GOOD, postTurnSummaryFor="u-2", lastAssistantUuid="u-2",
            **more)
    root = folder(tmp_path, *lines)
    return conduct.app_sessions(store, root if transcripts else None)[os.path.realpath(tools)]["summary"]


def test_a_summary_about_a_keep_warm_turn_says_so_and_names_the_real_reply_before_it(tmp_path):
    summary = found(tmp_path, [prompt(), reply("u-1"), prompt(WARM), reply("u-2", "warm")])
    assert summary == {"category": "blocked", "detail": "tail cut off", "needs_action": "check session", "asks_user": False,
                       "newest": True, "passed_over": True, "real": "u-1"}


def test_a_summary_about_a_real_reply_says_it_is_not_passed_over_and_names_it(tmp_path):
    summary = found(tmp_path, [prompt(), reply("u-2")])
    assert (summary["passed_over"], summary["real"]) == (False, "u-2")


def test_without_the_folder_of_transcripts_the_summary_is_as_it_always_was(tmp_path):
    summary = found(tmp_path, [prompt(), reply("u-1"), prompt(WARM), reply("u-2", "warm")], transcripts=False)
    assert summary == {"category": "blocked", "detail": "tail cut off", "needs_action": "check session", "asks_user": False,
                       "newest": True}


def test_where_the_transcript_is_not_found_or_the_record_names_none_the_summary_is_as_it_was(tmp_path):
    store, tools = str(tmp_path / "store"), str(tmp_path / "recipes-tools")
    os.makedirs(tools, exist_ok=True)
    root = str(tmp_path / "nowhere")
    session(store, A, tools, 1794401892175, cliSessionId=CLI, postTurnSummary=GOOD, postTurnSummaryFor="u-2", lastAssistantUuid="u-2")
    assert "passed_over" not in conduct.app_sessions(store, root)[os.path.realpath(tools)]["summary"]
    session(store, A, tools, 1794401892175, postTurnSummary=GOOD, postTurnSummaryFor="u-2", lastAssistantUuid="u-2")
    assert "passed_over" not in conduct.app_sessions(store, folder(tmp_path, prompt(), reply("u-2")))[os.path.realpath(tools)]["summary"]


def test_a_session_with_no_summary_stays_none(tmp_path):
    store, tools = str(tmp_path / "store"), str(tmp_path / "recipes-tools")
    os.makedirs(tools, exist_ok=True)
    session(store, A, tools, 1794401892175, cliSessionId=CLI)
    assert conduct.app_sessions(store, folder(tmp_path, prompt(), reply("u-1")))[os.path.realpath(tools)]["summary"] is None
