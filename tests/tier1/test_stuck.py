"""What conduct watch finds stuck on a task's path, as pure functions (PLAN.md, "`conduct watch`", Settled 200): the end
of a session's transcript, the events of the sessions, the mail and the card, and what is said once. Every name, folder,
id and text is invented."""

import datetime
import json
import os

import pytest

UTC = datetime.timezone.utc
NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=UTC)
SID = "00000000-0000-4000-8000-000000000000"
WAITING = "waiting for the code"


def stuck():
    from bernstein import stuck as found
    return found


def write_transcript(root, rows, sid=SID):
    folder = os.path.join(root, "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, sid + ".jsonl"), "w", encoding="utf-8") as f:
        f.write("".join((row if isinstance(row, str) else json.dumps(row)) + "\n" for row in rows))
    return str(root)


def said(content, when="2026-10-18T09:12:00.000Z", side=False):
    return {"type": "assistant", "isSidechain": side, "timestamp": when, "message": {"content": content}}


def text(words):
    return {"type": "text", "text": words}


def tool(name):
    return {"type": "tool_use", "id": "toolu_1", "name": name, "input": {}}


def session(status, name="soups-tools · 18 October", sid=SID):
    return {"name": name, "status": status, "kind": "interactive", "pid": 4242, "started": None, "id": sid,
            "short": None}


# --- the end of a transcript ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_end_of_a_transcript_is_its_newest_reply_s_last_text_and_time(tmp_path):
    root = write_transcript(tmp_path, [{"type": "user", "message": {"content": "x"}},
                                       said([text("Earlier.")], "2026-10-18T09:00:00.000Z"),
                                       said([text("First."), text("Shall I build it?")])])
    assert stuck().reply_end(root, SID) == {"found": True, "text": "Shall I build it?", "tool": None,
                                            "when": "2026-10-18T09:12:00Z"}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reply_that_ends_in_a_tool_call_gives_the_tool_and_no_text(tmp_path):
    root = write_transcript(tmp_path, [said([text("A question for you."), tool("AskUserQuestion")])])
    assert stuck().reply_end(root, SID) == {"found": True, "text": None, "tool": "AskUserQuestion",
                                            "when": "2026-10-18T09:12:00Z"}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_sub_agent_s_reply_and_a_half_written_line_are_passed_over(tmp_path):
    root = write_transcript(tmp_path, [said([text("Mine?")]), said([text("A sub-agent's.")], side=True),
                                       '{"type": "assistant", "mess'])
    assert stuck().reply_end(root, SID)["text"] == "Mine?"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("sid", [None, "not-an-id", "11111111-1111-4111-8111-111111111111"])
def test_no_transcript_of_that_name_is_not_found(tmp_path, sid):
    root = write_transcript(tmp_path, [said([text("x")])])
    assert stuck().reply_end(root, sid) == {"found": False, "text": None, "tool": None, "when": None}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("rows", [[{"type": "user", "message": {"content": "x"}}],
                                  [said("not a list")], [{"type": "assistant", "timestamp": 7, "message": None}]])
def test_a_transcript_with_no_reply_of_the_shape_expected_is_found_with_nothing_known(tmp_path, rows):
    root = write_transcript(tmp_path, rows)
    assert stuck().reply_end(root, SID) == {"found": True, "text": None, "tool": None, "when": None}


# --- the sessions ---

def ends(**by_sid):
    return lambda sid: by_sid.get(sid, {"found": False, "text": None, "tool": None, "when": None})


def end(text=None, tool=None, when="2026-10-18T09:12:00Z", found=True):
    return {"found": found, "text": text, "tool": tool, "when": when}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("called, said_as", [("AskUserQuestion", "at a question"), ("ExitPlanMode", "to accept a plan"),
                                             ("Bash", "to approve a call of Bash"), (None, "")])
def test_a_waiting_session_is_an_event_saying_what_it_waits_at_since_its_newest_reply(called, said_as):
    events, missing = stuck().session_events("soups-tools", [session("waiting")],
                                             ends(**{SID: end(tool=called)}), NOW)
    tail = f" {said_as}" if said_as else ""
    assert events == [{"key": f"waiting|soups-tools|{SID}|2026-10-18T09:12:00Z", "project": "soups-tools",
                       "kind": "waiting", "needs": ["live"], "since": "2026-10-18T09:12:00Z",
                       "what": f'its session "soups-tools · 18 October" is waiting for Squirrel{tail}'}]
    assert missing == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_waiting_session_with_no_transcript_is_still_an_event_since_now():
    events, missing = stuck().session_events("soups-tools", [session("waiting", name=None)], ends(), NOW)
    assert [(e["key"], e["since"], e["what"]) for e in events] == [
        (f"waiting|soups-tools|{SID}|None", "2026-10-18T09:40:00Z", "a session with no name is waiting for Squirrel")]
    assert missing == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("words", ["Shall I build it?", "Which one?  \n", "¿Cuál? ¿Éste?"])
def test_an_idle_session_whose_last_reply_ends_in_a_question_mark_has_asked(words):
    events, _ = stuck().session_events("soups-tools", [session("idle")], ends(**{SID: end(words)}), NOW)
    assert events == [{"key": f"asked|soups-tools|{SID}|2026-10-18T09:12:00Z", "project": "soups-tools",
                       "kind": "asked", "needs": ["live"], "since": "2026-10-18T09:12:00Z",
                       "what": 'its session "soups-tools · 18 October" is idle, and its last reply ends with a question'}]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("words, called", [("It is done.", None), ("What? It is done.", None), (None, "Bash"),
                                           (None, None)])
def test_an_idle_session_that_did_not_end_on_a_question_is_no_event(words, called):
    events, missing = stuck().session_events("soups-tools", [session("idle")],
                                             ends(**{SID: end(words, called)}), NOW)
    assert (events, missing) == ([], [])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("status", ["busy", None, "something new"])
def test_a_busy_session_or_one_of_another_status_is_no_event_and_its_transcript_is_not_read(status):
    def never(sid):
        raise AssertionError("read")
    assert stuck().session_events("soups-tools", [session(status)], never, NOW) == ([], [])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_idle_session_whose_transcript_is_not_found_is_named_as_missing():
    events, missing = stuck().session_events("soups-tools", [session("idle")], ends(), NOW)
    assert (events, missing) == ([], [session("idle")])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_each_session_in_the_folder_is_looked_at():
    other = "11111111-1111-4111-8111-111111111111"
    events, _ = stuck().session_events("soups-tools", [session("waiting"), session("idle", name="second", sid=other)],
                                       ends(**{SID: end(tool="AskUserQuestion"), other: end("Ready?")}), NOW)
    assert [e["kind"] for e in events] == ["waiting", "asked"]


# --- the mail and the duty ---

def message(ident, who, subject, date="2026-10-18T09:30:00Z"):
    return {"id": ident, "from": who, "subject": subject, "date": date, "box": "new"}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_mail_from_a_named_project_is_an_event_and_from_any_other_is_not():
    events = stuck().mail_events(["soups-tools"], [message("m1", "soups-tools", 'Re: "Request 7"'),
                                                   message("m2", "stews-tools", "Re: Request 8")])
    assert events == [{"key": "mail|soups-tools|m1", "project": "soups-tools", "kind": "mail", "needs": ["mail"],
                       "since": "2026-10-18T09:30:00Z", "what": 'mail to bernstein: "Re: \\"Request 7\\""'}]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("listed", [{}, "x", [1], [{"id": "m1", "from": "soups-tools"}],
                                    [{"id": 1, "from": "soups-tools", "subject": "s", "date": "d"}]])
def test_mail_not_the_shape_expected_is_refused(listed):
    with pytest.raises(ValueError):
        stuck().mail_events(["soups-tools"], listed)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stale_duty_is_an_event_since_its_last_beat():
    assert stuck().stale_event("soups-tools", "2026-10-18T09:30:00Z") == {
        "key": "stale|soups-tools|2026-10-18T09:30:00Z", "project": "soups-tools", "kind": "stale",
        "needs": ["duty", "live"], "since": "2026-10-18T09:30:00Z",
        "what": "its duty is stale (last beat 2026-10-18T09:30:00Z) while a session is alive in its folder"}


# --- the card ---

EPOCH = NOW.timestamp()


def job(ident, who, name, added=None):
    return {"id": ident, "who": who, "name": name, "added": added, "state": "waiting"}


def queue(running=None, waiting=(), ended=(), reservation=None):
    return json.dumps({"running": running, "waiting": list(waiting), "ended": list(ended), "reservation": reservation})


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_queue_is_read_with_its_times_as_datetimes():
    found = stuck().read_queue(queue({"id": 3, "who": "stews-tools", "name": "r", "started": EPOCH - 60},
                                     [job(4, "soups-tools", "a", EPOCH - 900)], [{"id": 2, "ended": EPOCH - 1200}],
                                     {"who": "ana", "until": EPOCH + 600}))
    assert found == {"running": {"id": 3, "who": "stews-tools", "name": "r"},
                     "waiting": [{"id": 4, "who": "soups-tools", "name": "a",
                                  "added": datetime.datetime(2026, 10, 18, 9, 25, tzinfo=UTC)}],
                     "ended": [datetime.datetime(2026, 10, 18, 9, 20, tzinfo=UTC)],
                     "reservation": {"who": "ana", "until": datetime.datetime(2026, 10, 18, 9, 50, tzinfo=UTC)}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("printed", ["", "[]", '{"running": null}', '{"running": 3, "waiting": []}',
                                     '{"running": null, "waiting": [3]}'])
def test_a_queue_not_the_shape_expected_is_refused(printed):
    with pytest.raises(ValueError):
        stuck().read_queue(printed)


def read(printed):
    return stuck().read_queue(printed)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_named_project_s_job_waiting_past_the_setting_is_an_event_saying_what_it_waits_behind():
    found = read(queue({"id": 3, "who": "stews-tools", "name": "r", "started": EPOCH - 60},
                       [job(4, "soups-tools", "scene 3", EPOCH - 660), job(5, "soups-tools", "b", EPOCH - 540),
                        job(6, "film", "c", EPOCH - 3600)]))
    assert stuck().card_events(["soups-tools"], found, NOW, 10) == [
        {"key": "card-job|soups-tools|4", "project": "soups-tools", "kind": "card job", "needs": ["card"],
         "since": "2026-10-18T09:29:00Z", "what": 'card job 4 "scene 3" has waited 11 minutes, behind job 3 (stews-tools)'}]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_jobs_waiting_with_none_running_past_the_setting_is_the_card_stuck():
    found = read(queue(None, [job(4, "soups-tools", "a", EPOCH - 1500), job(5, "film", "b", EPOCH - 300)],
                       [{"id": 2, "ended": EPOCH - 900}]))
    events = stuck().card_events(["stews-tools"], found, NOW, 10)
    assert events == [{"key": "card-stuck|2026-10-18T09:25:00Z", "project": "card", "kind": "card stuck",
                       "needs": ["card"], "since": "2026-10-18T09:25:00Z",
                       "what": "nothing has run for 15 minutes while 2 jobs wait"}]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_stuck_card_says_who_has_it_reserved_and_one_job_is_one():
    found = read(queue(None, [job(4, "soups-tools", "a", EPOCH - 1500)], [],
                       {"who": "ana", "until": EPOCH + 600}))
    (event,) = [e for e in stuck().card_events([], found, NOW, 10) if e["kind"] == "card stuck"]
    assert event["what"] == ("nothing has run for 25 minutes while 1 job waits; reserved by ana until "
                             "2026-10-18T09:50:00Z")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_under_the_setting_or_with_a_job_running_or_none_waiting_the_card_is_no_event():
    s = stuck()
    young = read(queue(None, [job(4, "soups-tools", "a", EPOCH - 540)]))
    running = read(queue({"id": 3, "who": "x", "name": "r"}, [job(4, "film", "a", EPOCH - 3600)]))
    empty = read(queue(None, [], [{"id": 2, "ended": EPOCH - 9000}]))
    unknown = read(queue(None, [job(4, "soups-tools", "a", None)]))
    assert [s.card_events(["soups-tools"], q, NOW, 10) for q in (young, running, empty, unknown)] == [[], [], [], []]


# --- what is said once ---

def event(key, project="soups-tools", needs=("live",), since="2026-10-18T09:12:00Z"):
    return {"key": key, "project": project, "kind": "x", "needs": list(needs), "since": since, "what": key}


def kept(project="soups-tools", needs=("live",)):
    return {"project": project, "needs": list(needs)}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_only_what_was_not_said_before_is_new_oldest_first_and_the_state_holds_what_is_true_now():
    new, after = stuck().merge({"a": kept()}, [event("a"), event("c", since="2026-10-18T09:30:00Z"),
                                               event("b", since="2026-10-18T09:01:00Z"), event("b")],
                               ["soups-tools"], set())
    assert [e["key"] for e in new] == ["b", "c"]
    assert after == {"a": kept(), "b": kept(), "c": kept()}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_state_gone_is_dropped_so_that_it_is_said_again_when_it_comes_back():
    s = stuck()
    new, after = s.merge({"a": kept()}, [], ["soups-tools"], set())
    assert (new, after) == ([], {})
    new, _ = s.merge(after, [event("a")], ["soups-tools"], set())
    assert [e["key"] for e in new] == ["a"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_state_is_kept_while_a_source_it_needs_is_unread_or_its_project_is_not_watched():
    before = {"a": kept(), "s": kept(needs=("duty", "live")), "m": kept(needs=("mail",)), "o": kept("film")}
    new, after = stuck().merge(before, [], ["soups-tools"], {"duty"})
    assert (new, after) == ([], {"s": kept(needs=("duty", "live")), "o": kept("film")})


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_line_says_the_project_what_and_since():
    assert stuck().line(event("its duty is stale")) == "soups-tools: its duty is stale (since 2026-10-18T09:12:00Z)"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_state_file_round_trips_through_a_file_beside_it_and_a_missing_one_is_empty(tmp_path):
    s = stuck()
    path = str(tmp_path / "dot bernstein" / "watch-state.json")
    assert s.load(path) == ({}, None)
    s.save(path, {"a|b": kept()})
    assert s.load(path) == ({"a|b": kept()}, None)
    assert os.listdir(tmp_path / "dot bernstein") == ["watch-state.json"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("written", ["", "[]", '{"said": []}', '{"said": {"a": {"project": 1, "needs": []}}}',
                                     '{"said": {"a": {"project": "p", "needs": [3]}}}'])
def test_a_state_file_not_the_shape_expected_is_empty_with_the_reason(tmp_path, written):
    path = tmp_path / "watch-state.json"
    path.write_text(written)
    assert stuck().load(str(path)) == ({}, f"{path} is not the expected JSON")
