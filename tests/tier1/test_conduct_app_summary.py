"""What conduct reads of the desktop app's own record of a session besides its link (Request 102, PLAN.md "`podium`'s fifth state, New for
you, and the app's own word on who is blocked"): when he last opened it (`lastFocusedAt`) and the app's short account of the turn that has
just ended (`postTurnSummary`, and whether it is about the newest reply). The record is the app's, undocumented, and may change without
notice: anything not as expected gives None for that fact and never an error. The words are invented."""

import os

import pytest
from test_conduct_sessions import A, session

from bernstein import conduct

OPENED = 1794401000000          # 2026-11-11T12:43:20Z
GOOD = {"status_category": "completed", "status_detail": "Answered the spoon question", "needs_action": "", "summarizes_uuid": "u-2"}


def found(tmp_path, **more):
    store, tools = str(tmp_path / "store"), str(tmp_path / "recipes-tools")
    os.makedirs(tools, exist_ok=True)
    session(store, A, tools, 1794401892175, **more)
    return conduct.app_sessions(store)[os.path.realpath(tools)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_when_he_last_opened_the_session_is_a_stamp_and_none_when_it_is_missing_or_not_a_time(tmp_path):
    assert found(tmp_path, lastFocusedAt=OPENED)["focused"] == "2026-11-11T12:43:20Z"
    assert found(tmp_path)["focused"] is None
    for odd in ("yesterday", True, None, 1.5, [1], {"at": 1}):
        assert found(tmp_path, lastFocusedAt=odd)["focused"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_app_s_account_of_the_last_turn_is_carried_with_whether_it_is_about_the_newest_reply(tmp_path):
    record = found(tmp_path, postTurnSummary=GOOD, postTurnSummaryFor="u-2", lastAssistantUuid="u-2")
    assert record["summary"] == {"category": "completed", "detail": "Answered the spoon question", "needs_action": "",
                                 "asks_user": False, "newest": True}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_summary_about_an_older_reply_is_not_the_newest(tmp_path):
    record = found(tmp_path, postTurnSummary=GOOD, postTurnSummaryFor="u-1", lastAssistantUuid="u-2")
    assert record["summary"]["newest"] is False
    for lacking in ({"postTurnSummaryFor": "u-2"}, {"lastAssistantUuid": "u-2"}, {"postTurnSummaryFor": 2, "lastAssistantUuid": 2}):
        assert found(tmp_path, postTurnSummary=GOOD, **lacking)["summary"]["newest"] is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_blocked_summary_that_asks_the_user_carries_what_is_wanted(tmp_path):
    blocked = dict(GOOD, status_category="blocked", status_detail="Two proposals put", needs_action="Say yes to each", asks_user=True)
    record = found(tmp_path, postTurnSummary=blocked, postTurnSummaryFor="u-2", lastAssistantUuid="u-2")
    assert record["summary"] == {"category": "blocked", "detail": "Two proposals put", "needs_action": "Say yes to each",
                                 "asks_user": True, "newest": True}


@pytest.mark.parametrize("asks", ["yes", 1, None, "true", []])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_asks_user_is_true_only_when_it_is_the_value_true(tmp_path, asks):
    record = found(tmp_path, postTurnSummary=dict(GOOD, asks_user=asks), postTurnSummaryFor="u-2", lastAssistantUuid="u-2")
    assert record["summary"]["asks_user"] is False


@pytest.mark.parametrize("summary", ["private words", 7, None, [], {}, {"status_category": "completed"},
                                     dict(GOOD, status_category=3), dict(GOOD, status_detail=None), dict(GOOD, needs_action=[]),
                                     dict(GOOD, status_category="")])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_summary_that_is_not_the_shape_is_none_and_the_session_is_still_found(tmp_path, summary):
    assert found(tmp_path, postTurnSummary=summary)["summary"] is None
    assert found(tmp_path, postTurnSummary=summary)["id"] == A


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_with_no_summary_has_none(tmp_path):
    assert found(tmp_path)["summary"] is None


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_unknown_category_is_carried_as_it_is_for_the_page_to_ignore(tmp_path):
    record = found(tmp_path, postTurnSummary=dict(GOOD, status_category="something_new"), postTurnSummaryFor="u-2", lastAssistantUuid="u-2")
    assert record["summary"]["category"] == "something_new"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_words_are_one_line_and_not_longer_than_a_sentence_or_two(tmp_path):
    long = "word " * 200
    record = found(tmp_path, postTurnSummary=dict(GOOD, status_detail="two\nlines\there  ", needs_action=long), postTurnSummaryFor="u-2",
                   lastAssistantUuid="u-2")
    assert record["summary"]["detail"] == "two lines here"
    assert len(record["summary"]["needs_action"]) <= 300 and "\n" not in record["summary"]["needs_action"]
    assert record["summary"]["needs_action"].endswith("…")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_other_things_in_the_record_are_still_not_passed_on(tmp_path):
    record = found(tmp_path, postTurnSummary=GOOD, postTurnSummaryFor="u-2", lastAssistantUuid="u-2", title="a private title",
                   lastTurnReport="private", gitAnchors=["x"])
    assert set(record) == {"id", "link", "app", "last_activity", "focused", "summary"}
    assert "private" not in repr(record).replace("private words", "")
