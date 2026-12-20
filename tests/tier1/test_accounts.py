"""Remembering the app's account of a real reply while a keep-warm turn stands over it (Request 107, PLAN.md question 159): `accounts.settle`
looks at each session's `summary` as `conduct.app_sessions` gives it. An account about a real reply is kept (in the file the last look at the
jobs is kept in, under "accounts"); an account about a keep-warm turn is not used, and the account kept for the real reply before it takes its
place, if there is one. Every figure and word is invented."""

import json
import os

import pytest

from bernstein import accounts, moving

SID = "local_11111111-1111-4111-8111-111111111111"
OTHER = "local_22222222-2222-4222-8222-222222222222"


def summary(real="u-1", passed_over=False, detail="Two proposals put", category="blocked", needs="Say yes to each", asks=True):
    return {"category": category, "detail": detail, "needs_action": needs, "asks_user": asks, "newest": True,
            "passed_over": passed_over, "real": real}


def one(sid=SID, found="none"):
    return {"id": sid, "link": "claude://claude.ai/epitaxy/" + sid, "summary": summary() if found == "none" else found}


def kept(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture
def path(tmp_path):
    return str(tmp_path / "home" / ".bernstein" / "looks.json")


def test_an_account_about_a_real_reply_is_kept_and_left_as_it_is(path):
    session = one()
    assert accounts.settle(path, [session]) is None
    assert session["summary"] == summary()
    assert kept(path)["accounts"] == {SID: {"for": "u-1", "category": "blocked", "detail": "Two proposals put",
                                            "needs_action": "Say yes to each", "asks_user": True}}


def test_an_account_about_a_keep_warm_turn_is_replaced_by_the_one_kept_for_the_real_reply_before_it(path):
    accounts.settle(path, [one()])
    warm = one(found=summary(passed_over=True, detail="tail cut off", category="blocked", needs="check session", asks=False))
    assert accounts.settle(path, [warm]) is None
    assert warm["summary"] == {"category": "blocked", "detail": "Two proposals put", "needs_action": "Say yes to each",
                               "asks_user": True, "newest": True, "passed_over": False, "real": "u-1", "remembered": True}
    assert kept(path)["accounts"][SID]["for"] == "u-1"


def test_the_account_is_still_there_after_four_more_looks(path):
    accounts.settle(path, [one()])
    for _ in range(4):
        warm = one(found=summary(passed_over=True, detail="tail cut off", asks=False))
        accounts.settle(path, [warm])
        assert warm["summary"]["detail"] == "Two proposals put"


def test_an_account_about_a_keep_warm_turn_with_nothing_kept_is_not_used_at_all(path):
    warm = one(found=summary(passed_over=True, detail="tail cut off", asks=False))
    assert accounts.settle(path, [warm]) is None
    assert warm["summary"] is None
    assert not os.path.exists(path)


def test_a_new_real_reply_after_a_keep_warm_turn_makes_the_account_kept_stale(path):
    accounts.settle(path, [one()])
    newer = one(found=summary(real="u-3", passed_over=True, detail="tail cut off", asks=False))     # u-3 answered; its account not yet written
    assert accounts.settle(path, [newer]) is None
    assert newer["summary"] is None
    assert kept(path)["accounts"] == {}


def test_a_new_account_replaces_the_one_kept(path):
    accounts.settle(path, [one()])
    accounts.settle(path, [one(found=summary(real="u-3", detail="Built it", category="completed", needs="", asks=False))])
    assert kept(path)["accounts"] == {SID: {"for": "u-3", "category": "completed", "detail": "Built it", "needs_action": "",
                                            "asks_user": False}}


def test_an_account_about_a_real_reply_that_says_warm_among_other_words_is_just_an_account(path):
    session = one(found=summary(real="u-1", detail="Explained why the tea is warm"))
    accounts.settle(path, [session])
    assert session["summary"]["detail"] == "Explained why the tea is warm" and "remembered" not in session["summary"]


def test_a_session_that_has_gone_is_forgotten_and_the_others_are_kept(path):
    accounts.settle(path, [one(), one(OTHER, summary(real="u-9", detail="Other words"))])
    accounts.settle(path, [one(OTHER, summary(real="u-9", detail="Other words"))])
    assert list(kept(path)["accounts"]) == [OTHER]
    accounts.settle(path, [None])
    assert kept(path)["accounts"] == {}


@pytest.mark.parametrize("found", [None, {"category": "blocked", "detail": "d", "needs_action": "n", "asks_user": True, "newest": True},
                                   dict(summary(), newest=False)])
def test_a_summary_that_is_none_not_about_the_newest_reply_or_not_read_against_a_transcript_changes_nothing(path, found):
    session = one(found=found)
    before = json.dumps(session)
    accounts.settle(path, [session])
    assert json.dumps(session) == before


def test_what_is_kept_is_kept_when_a_look_cannot_read_the_transcript(path):
    accounts.settle(path, [one()])
    unread = one(found={"category": "blocked", "detail": "tail cut off", "needs_action": "x", "asks_user": False, "newest": True})
    accounts.settle(path, [unread])
    assert kept(path)["accounts"][SID]["for"] == "u-1"


@pytest.mark.parametrize("text", ["", "not json {", "[1, 2]", '"words"', '{"accounts": 5}', '{"accounts": [1]}',
                                  '{"accounts": {"x": 5, "' + SID + '": {"for": 1}}}'])
def test_a_file_that_is_damaged_or_not_the_shape_is_nothing_kept(path, text):
    os.makedirs(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    warm = one(found=summary(passed_over=True, detail="tail cut off", asks=False))
    assert accounts.settle(path, [warm]) is None
    assert warm["summary"] is None


@pytest.mark.parametrize("text", ['{"accounts": 5}', '{"accounts": [1]}', '{"accounts": {"x": 5, "' + SID + '": {"for": 1}}}'])
def test_accounts_that_are_not_the_shape_are_written_over_with_what_is_kept(path, text):
    os.makedirs(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    accounts.settle(path, [one()])
    assert list(kept(path)["accounts"]) == [SID]


def test_with_nothing_to_keep_and_no_accounts_in_the_file_nothing_is_written(path):
    warm = one(found=summary(passed_over=True, detail="tail cut off", asks=False))
    assert accounts.settle(path, [warm]) is None and warm["summary"] is None
    assert not os.path.exists(path)
    os.makedirs(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write("not json {")
    accounts.settle(path, [warm])
    with open(path, encoding="utf-8") as f:
        assert f.read() == "not json {"


def test_nothing_is_written_when_nothing_changed(path):
    accounts.settle(path, [one()])
    os.utime(path, (1, 1))
    accounts.settle(path, [one()])
    assert os.stat(path).st_mtime == 1


def test_what_the_last_look_at_the_jobs_kept_in_the_same_file_is_kept(path):
    os.makedirs(os.path.dirname(path))
    look = {"at": "2026-10-18T09:30:00Z", "procs": {"5": {"cmd": "x", "cpu": 1.0, "net": 2}}, "moved": {}, "verdicts": {}}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(look, f)
    accounts.settle(path, [one()])
    assert {key: kept(path)[key] for key in look} == look
    assert moving.load(path)["at"] == "2026-10-18T09:30:00Z"


def test_saving_a_look_at_the_jobs_keeps_the_accounts(path):
    accounts.settle(path, [one()])
    look = {"at": "2026-10-18T09:30:00Z", "procs": {}, "moved": {}, "verdicts": {}}
    assert moving.save(path, look) is None
    assert kept(path)["accounts"][SID]["for"] == "u-1" and kept(path)["at"] == "2026-10-18T09:30:00Z"


def test_a_file_that_cannot_be_written_is_a_problem_in_words_and_never_an_error(tmp_path):
    blocked = tmp_path / "file"
    blocked.write_text("x")
    problem = accounts.settle(str(blocked / "looks.json"), [one()])
    assert isinstance(problem, str) and "could not be kept" in problem


def test_an_entry_with_only_what_it_is_about_is_no_account_and_is_not_used(path):
    os.makedirs(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"accounts": {SID: {"for": "u-1"}}}, f)
    warm = one(found=summary(passed_over=True, detail="tail cut off", asks=False))
    assert accounts.settle(path, [warm]) is None
    assert warm["summary"] is None
    assert kept(path)["accounts"] == {}
