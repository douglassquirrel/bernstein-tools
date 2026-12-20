"""conduct status --json and the app's account of a keep-warm turn (Request 107, PLAN.md question 159): a session asked him a question and the
app wrote its account of that reply; then a keep-warm turn answered "warm" and the app wrote an account of that instead. The status says what
the session asked for as long as the keep-warm turns stand over the question, and passes over the account about the "warm". The account kept
is in the file of the last look at the jobs (the setting LOOKS), nowhere else. The app's store, the transcript and every word are invented."""

import json
import os

from test_conduct_status import SID, a_pair, app_store, entry
from test_status_now import WARM

CLI = "00000000-0000-4000-8000-000000000000"
ASKED = {"status_category": "blocked", "status_detail": "Two proposals put", "needs_action": "Say yes to each", "asks_user": True}
TAIL = {"status_category": "blocked", "status_detail": "tail cut off at warm", "needs_action": "check session", "asks_user": False}


def lines(*turns):
    """The transcript: ("said"|"warm", None) or ("reply", (uuid, text))."""
    out = []
    for n, (kind, what) in enumerate(turns):
        when = f"2026-10-18T09:{n:02d}:00.000Z"
        if kind in ("said", "warm"):
            out.append({"type": "user", "isSidechain": False, "timestamp": when,
                        "message": {"role": "user", "content": WARM if kind == "warm" else "invented words"}})
        else:
            out.append({"type": "assistant", "isSidechain": False, "uuid": what[0], "timestamp": when,
                        "message": {"model": "invented-model", "content": [{"type": "text", "text": what[1]}]}})
    return "".join(json.dumps(line) + "\n" for line in out)


def setup(world, transcript, summary, about, last="u-2"):
    """The app's record of the session with that account (about that reply), and the transcript."""
    _nc, tools, _video = a_pair(world)
    store = app_store(world, [(SID, tools, 1794401892175, False)])
    path = os.path.join(store, "acct", "org", SID + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"sessionId": SID, "cliSessionId": CLI, "cwd": tools, "isArchived": False, "lastActivityAt": 1794401892175,
                   "postTurnSummary": summary, "postTurnSummaryFor": about, "lastAssistantUuid": last}, f)
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, CLI + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(transcript)
    world.listing([entry("recipes", "fresh"), entry("recipes-tools"), entry("video-tools")])


def summary_of(world):
    code, out, err = world.conduct("status", "--json")
    rows = {r["mailbox"]: r for r in json.loads(out)["mailboxes"]}
    assert (code, err) == (0, "")
    return rows["recipes-tools"]["session"]["summary"], out


def test_the_account_about_the_question_is_shown_and_kept(world):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?"))), ASKED, about="u-1", last="u-1")
    found, _out = summary_of(world)
    assert (found["detail"], found["needs_action"], found["asks_user"], found["passed_over"]) == ("Two proposals put", "Say yes to each",
                                                                                                    True, False)
    with open(world.looks, encoding="utf-8") as f:
        assert json.load(f)["accounts"][SID]["for"] == "u-1"


def test_after_a_keep_warm_turn_the_account_about_the_question_is_still_what_is_shown(world):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?"))), ASKED, about="u-1", last="u-1")
    summary_of(world)
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?")), ("warm", None), ("reply", ("u-2", "warm"))), TAIL, about="u-2")
    found, out = summary_of(world)
    assert (found["detail"], found["needs_action"], found["asks_user"], found["newest"], found["remembered"]) == (
        "Two proposals put", "Say yes to each", True, True, True)
    assert "tail cut off" not in out and "check session" not in out


def test_with_none_kept_the_account_about_the_keep_warm_turn_is_not_passed_on(world):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?")), ("warm", None), ("reply", ("u-2", "warm"))), TAIL, about="u-2")
    found, out = summary_of(world)
    assert found is None and "tail cut off" not in out


def test_the_account_is_passed_on_by_the_looks_file_only_and_a_look_at_the_jobs_leaves_it(world):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?"))), ASKED, about="u-1", last="u-1")
    summary_of(world)
    with open(world.looks, encoding="utf-8") as f:
        kept = json.load(f)
    assert list(kept) == ["accounts"] and list(kept["accounts"][SID]) == ["for", "category", "detail", "needs_action", "asks_user"]


def test_a_session_whose_record_is_gone_is_forgotten(world):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?"))), ASKED, about="u-1", last="u-1")
    summary_of(world)
    store = os.path.join(world.home, "Library", "Application Support", "Claude", "claude-code-sessions", "acct", "org", SID + ".json")
    os.remove(store)
    world.conduct("status", "--json")
    with open(world.looks, encoding="utf-8") as f:
        assert json.load(f)["accounts"] == {}


def test_a_status_without_json_writes_nothing(world):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?"))), ASKED, about="u-1", last="u-1")
    world.conduct("status")
    assert not os.path.exists(world.looks)


def test_accounts_that_cannot_be_kept_are_said_on_stderr_and_the_status_is_still_given(world):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?"))), ASKED, about="u-1", last="u-1")
    blocker = os.path.join(world.home, "a file")
    with open(blocker, "w", encoding="utf-8") as f:
        f.write("x")
    world.write_conf(f"LOOKS={blocker}/looks.json\n")
    code, out, err = world.conduct("status", "--json")
    assert code == 0 and "conduct status: the accounts of the app's turns could not be kept in " in err
    assert json.loads(out)["mailboxes"][1]["session"]["summary"]["detail"] == "Two proposals put"
