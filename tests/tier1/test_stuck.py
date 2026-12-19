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

def test_the_end_of_a_transcript_is_its_newest_reply_s_last_text_and_time(tmp_path):
    root = write_transcript(tmp_path, [{"type": "user", "message": {"content": "x"}},
                                       said([text("Earlier.")], "2026-10-18T09:00:00.000Z"),
                                       said([text("First."), text("Shall I build it?")])])
    assert stuck().reply_end(root, SID) == {"found": True, "text": "Shall I build it?", "tool": None,
                                            "when": "2026-10-18T09:12:00Z"}


def test_a_reply_that_ends_in_a_tool_call_gives_the_tool_and_no_text(tmp_path):
    root = write_transcript(tmp_path, [said([text("A question for you."), tool("AskUserQuestion")])])
    assert stuck().reply_end(root, SID) == {"found": True, "text": None, "tool": "AskUserQuestion",
                                            "when": "2026-10-18T09:12:00Z"}


def test_a_sub_agent_s_reply_and_a_half_written_line_are_passed_over(tmp_path):
    root = write_transcript(tmp_path, [said([text("Mine?")]), said([text("A sub-agent's.")], side=True),
                                       '{"type": "assistant", "mess'])
    assert stuck().reply_end(root, SID)["text"] == "Mine?"


@pytest.mark.parametrize("sid", [None, "not-an-id", "11111111-1111-4111-8111-111111111111"])
def test_no_transcript_of_that_name_is_not_found(tmp_path, sid):
    root = write_transcript(tmp_path, [said([text("x")])])
    assert stuck().reply_end(root, sid) == {"found": False, "text": None, "tool": None, "when": None}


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


def test_a_waiting_session_with_no_transcript_is_still_an_event_since_now():
    events, missing = stuck().session_events("soups-tools", [session("waiting", name=None)], ends(), NOW)
    assert [(e["key"], e["since"], e["what"]) for e in events] == [
        (f"waiting|soups-tools|{SID}|None", "2026-10-18T09:40:00Z", "a session with no name is waiting for Squirrel")]
    assert missing == []


@pytest.mark.parametrize("words", ["Shall I build it?", "Which one?  \n", "¿Cuál? ¿Éste?"])
def test_an_idle_session_whose_last_reply_ends_in_a_question_mark_has_asked(words):
    events, _ = stuck().session_events("soups-tools", [session("idle")], ends(**{SID: end(words)}), NOW)
    assert events == [{"key": f"asked|soups-tools|{SID}|2026-10-18T09:12:00Z", "project": "soups-tools",
                       "kind": "asked", "needs": ["live"], "since": "2026-10-18T09:12:00Z",
                       "what": 'its session "soups-tools · 18 October" is idle, and its last reply ends with a question'}]


@pytest.mark.parametrize("words, called", [("It is done.", None), ("What? It is done.", None), (None, "Bash"),
                                           (None, None)])
def test_an_idle_session_that_did_not_end_on_a_question_is_no_event(words, called):
    events, missing = stuck().session_events("soups-tools", [session("idle")],
                                             ends(**{SID: end(words, called)}), NOW)
    assert (events, missing) == ([], [])


@pytest.mark.parametrize("status", ["busy", None, "something new"])
def test_a_busy_session_or_one_of_another_status_is_no_event_and_its_transcript_is_not_read(status):
    def never(sid):
        raise AssertionError("read")
    assert stuck().session_events("soups-tools", [session(status)], never, NOW) == ([], [])


def test_an_idle_session_whose_transcript_is_not_found_is_named_as_missing():
    events, missing = stuck().session_events("soups-tools", [session("idle")], ends(), NOW)
    assert (events, missing) == ([], [session("idle")])


def test_each_session_in_the_folder_is_looked_at():
    other = "11111111-1111-4111-8111-111111111111"
    events, _ = stuck().session_events("soups-tools", [session("waiting"), session("idle", name="second", sid=other)],
                                       ends(**{SID: end(tool="AskUserQuestion"), other: end("Ready?")}), NOW)
    assert [e["kind"] for e in events] == ["waiting", "asked"]


# --- the mail and the duty ---

def message(ident, who, subject, date="2026-10-18T09:30:00Z"):
    return {"id": ident, "from": who, "subject": subject, "date": date, "box": "new"}


def test_mail_from_a_named_project_is_an_event_and_from_any_other_is_not():
    events = stuck().mail_events(["soups-tools"], [message("m1", "soups-tools", 'Re: "Request 7"'),
                                                   message("m2", "stews-tools", "Re: Request 8")])
    assert events == [{"key": "mail|soups-tools|m1", "project": "soups-tools", "kind": "mail", "needs": ["mail"],
                       "since": "2026-10-18T09:30:00Z", "what": 'mail to bernstein: "Re: \\"Request 7\\""'}]


@pytest.mark.parametrize("listed", [{}, "x", [1], [{"id": "m1", "from": "soups-tools"}],
                                    [{"id": 1, "from": "soups-tools", "subject": "s", "date": "d"}]])
def test_mail_not_the_shape_expected_is_refused(listed):
    with pytest.raises(ValueError):
        stuck().mail_events(["soups-tools"], listed)


def test_a_stale_duty_is_a_not_watching_event_since_its_last_beat():
    assert stuck().stale_event("soups-tools", "2026-10-18T09:30:00Z") == {
        "key": "stale|soups-tools|2026-10-18T09:30:00Z", "project": "soups-tools", "kind": "not-watching",
        "needs": ["duty", "live"], "since": "2026-10-18T09:30:00Z",
        "what": "its session is alive but not watching mail (its duty is stale, last beat 2026-10-18T09:30:00Z)"}


# --- the card (Request 64, Settled 201: only waits that are obstacles) ---

EPOCH = NOW.timestamp()
LONG, SHORT = 3600, 600          # seconds, against CARD_SHORT 30 minutes


def job(ident, who, name, added=None, size=SHORT, held=None, **more):
    found = {"id": ident, "who": who, "name": name, "added": added, "state": "waiting", "size": size, "limit": size,
             "stoppable": False}
    if held is not False:
        found["held"] = held
    found.update(more)
    return found


def runs(ident=3, who="stews-tools", size=LONG, stoppable=True, **more):
    return dict({"id": ident, "who": who, "name": "r", "started": EPOCH - 60, "size": size, "limit": size,
                 "stoppable": stoppable, "state": "running"}, **more)


def queue(running=None, waiting=(), ended=(), reservation=None, window=None):
    found = {"running": running, "waiting": list(waiting), "ended": list(ended), "reservation": reservation}
    if window is not None:
        found["long_window"] = {"hours": "00:00Z to 06:30Z", "open": window, "next_edge": EPOCH + 600, "set_by": None}
    return json.dumps(found)


def test_the_queue_is_read_with_sizes_whether_each_can_be_stopped_or_is_held_and_the_window():
    found = stuck().read_queue(queue(runs(), [job(4, "soups-tools", "a", EPOCH - 900, held="held for the window")],
                                     [{"id": 2, "ended": EPOCH - 1200}], {"who": "ana", "until": EPOCH + 600}, True))
    assert found == {"running": {"id": 3, "who": "stews-tools", "name": "r", "size": LONG, "stoppable": True,
                                 "short": None, "limit": LONG,
                                 "started": datetime.datetime(2026, 10, 18, 9, 39, tzinfo=UTC)},
                     "waiting": [{"id": 4, "who": "soups-tools", "name": "a", "size": SHORT, "short": None,
                                  "added": datetime.datetime(2026, 10, 18, 9, 25, tzinfo=UTC),
                                  "held": "held for the window"}],
                     "ended": [datetime.datetime(2026, 10, 18, 9, 20, tzinfo=UTC)],
                     "reservation": {"who": "ana", "until": datetime.datetime(2026, 10, 18, 9, 50, tzinfo=UTC)},
                     "window_open": True, "short_seconds": None}


# --- short from the card itself (Request 69, Settled 204) ---

def with_short(printed, top):
    found = json.loads(printed)
    found["short"] = top
    return json.dumps(found)


def test_the_card_s_short_is_read_at_the_top_and_on_each_job_and_anything_but_true_or_false_is_not_known():
    found = read(with_short(queue(runs(short=False), [job(4, "soups-tools", "a", EPOCH, short=True),
                                                       job(5, "soups-tools", "b", EPOCH, short="yes")]), 600))
    assert (found["short_seconds"], found["running"]["short"]) == (600, False)
    assert [j["short"] for j in found["waiting"]] == [True, None]
    assert read(with_short(queue(None, []), "600"))["short_seconds"] is None


def test_a_job_the_card_calls_short_is_short_whatever_its_size_and_one_it_calls_long_is_long():
    big = job(4, "soups-tools", "big", EPOCH - 3600, size=LONG, short=True)
    small = job(5, "soups-tools", "small", EPOCH - 3600, size=180, short=False)
    kinds = [e["key"] for e in events(read(with_short(queue(runs(short=False), [big, small]), 600)))]
    assert kinds == ["card-job|soups-tools|4"]


def test_a_running_job_the_card_calls_short_is_not_in_the_way():
    found = read(with_short(queue(runs(short=True), [job(4, "soups-tools", "a", EPOCH - 3600, short=True)]), 600))
    assert events(found) == []


@pytest.mark.parametrize("top, card_short, said", [(600, 30, []), (1800, 5, ["card-job|soups-tools|4"])])
def test_without_a_job_s_own_short_the_card_s_short_at_the_top_is_the_line_not_card_short(top, card_short, said):
    fifteen = job(4, "soups-tools", "a", EPOCH - 3600, size=900)
    found = read(with_short(queue(runs(size=7200), [fifteen]), top))
    assert [e["key"] for e in stuck().card_events(["soups-tools"], found, NOW, 10, card_short)] == said


def test_a_size_is_the_limit_where_there_is_none_and_not_known_where_neither_is_a_number():
    old = {"id": 4, "who": "soups-tools", "name": "a", "added": EPOCH, "limit": 900}
    neither = {"id": 5, "who": "soups-tools", "name": "b", "added": EPOCH, "size": "big", "limit": None}
    found = stuck().read_queue(queue(None, [old, neither]))
    assert [(j["size"], j["held"]) for j in found["waiting"]] == [(900, None), (None, None)]
    assert found["window_open"] is False


@pytest.mark.parametrize("printed", ["", "[]", '{"running": null}', '{"running": 3, "waiting": []}',
                                     '{"running": null, "waiting": [3]}'])
def test_a_queue_not_the_shape_expected_is_refused(printed):
    with pytest.raises(ValueError):
        stuck().read_queue(printed)


def read(printed):
    return stuck().read_queue(printed)


def events(found, projects=("soups-tools",)):
    return stuck().card_events(list(projects), found, NOW, 10, 30)


def test_a_short_job_waiting_past_the_setting_behind_a_long_one_that_can_be_stopped_is_said():
    found = read(queue(runs(), [job(4, "soups-tools", "scene 3", EPOCH - 660), job(5, "soups-tools", "b", EPOCH - 540)]))
    assert events(found) == [
        {"key": "card-job|soups-tools|4", "project": "soups-tools", "kind": "card job", "needs": ["card"],
         "since": "2026-10-18T09:29:00Z",
         "what": 'card job 4 "scene 3" (short) has waited 11 minutes behind job 3 (stews-tools), a long job that can be '
                 "stopped and has not given way"}]


@pytest.mark.parametrize("running, waiting, window", [
    (runs(), job(4, "soups-tools", "long", EPOCH - 3600, size=LONG), None),             # a long job behind a long one
    (runs(size=SHORT), job(4, "soups-tools", "long", EPOCH - 3600, size=LONG), None),   # a long job behind a short one
    (runs(size=SHORT), job(4, "soups-tools", "a", EPOCH - 3600), None),                 # a short job behind a short one
    (runs(stoppable=False), job(4, "soups-tools", "a", EPOCH - 3600), None),            # behind one that cannot be stopped
    (runs(), job(4, "soups-tools", "a", EPOCH - 3600), True),                           # the window open
    (runs(), job(4, "film", "a", EPOCH - 3600), False),                                 # another project's
    (runs(), job(4, "soups-tools", "a", None), False),                                  # added when, not known
    (runs(), job(4, "soups-tools", "a", EPOCH - 3600, size=None, limit=None), None),    # its size not known
    (runs(size=None, limit=None), job(4, "soups-tools", "a", EPOCH - 3600), None),      # the running one's not known
])
def test_any_other_wait_is_no_event_however_long(running, waiting, window):
    assert events(read(queue(running, [waiting], window=window))) == []


def test_card_short_is_the_line_between_short_and_long_in_minutes():
    found = read(queue(runs(size=1200), [job(4, "soups-tools", "a", EPOCH - 3600, size=900)]))
    assert [e["kind"] for e in stuck().card_events(["soups-tools"], found, NOW, 10, 15)] == ["card job"]
    assert stuck().card_events(["soups-tools"], found, NOW, 10, 20) == []      # both short at 20
    assert stuck().card_events(["soups-tools"], found, NOW, 10, 14) == []      # both long at 14


def test_jobs_waiting_with_none_running_past_the_setting_is_the_card_stuck():
    found = read(queue(None, [job(4, "soups-tools", "a", EPOCH - 1500), job(5, "film", "b", EPOCH - 300, size=LONG)],
                       [{"id": 2, "ended": EPOCH - 900}]))
    assert stuck().card_events(["stews-tools"], found, NOW, 10, 30) == [
        {"key": "card-stuck|2026-10-18T09:25:00Z", "project": "card", "kind": "card stuck", "needs": ["card"],
         "since": "2026-10-18T09:25:00Z", "what": "nothing has run for 15 minutes while 2 jobs wait"}]


def test_jobs_held_for_the_window_are_not_counted_as_stuck():
    held = job(4, "model-bench", "a", EPOCH - 9000, size=LONG, held="held for the long-jobs window")
    assert events(read(queue(None, [held], window=False))) == []
    free = job(5, "film", "b", EPOCH - 1500)
    (event,) = events(read(queue(None, [held, free], window=False)))
    assert (event["since"], event["what"]) == ("2026-10-18T09:15:00Z", "nothing has run for 25 minutes while 1 job waits")


def test_a_stuck_card_says_who_has_it_reserved_and_one_job_is_one():
    found = read(queue(None, [job(4, "soups-tools", "a", EPOCH - 1500)], [],
                       {"who": "ana", "until": EPOCH + 600}))
    (event,) = [e for e in stuck().card_events([], found, NOW, 10, 30) if e["kind"] == "card stuck"]
    assert event["what"] == ("nothing has run for 25 minutes while 1 job waits; reserved by ana until "
                             "2026-10-18T09:50:00Z")


def test_under_the_setting_or_with_none_waiting_the_card_is_not_stuck():
    young = read(queue(None, [job(4, "soups-tools", "a", EPOCH - 540)]))
    empty = read(queue(None, [], [{"id": 2, "ended": EPOCH - 9000}]))
    unknown = read(queue(None, [job(4, "soups-tools", "a", None)]))
    assert [events(q) for q in (young, empty, unknown)] == [[], [], []]


# --- what is said once ---

def event(key, project="soups-tools", needs=("live",), since="2026-10-18T09:12:00Z"):
    return {"key": key, "project": project, "kind": "x", "needs": list(needs), "since": since, "what": key}


def kept(project="soups-tools", needs=("live",)):
    return {"project": project, "needs": list(needs)}


def test_only_what_was_not_said_before_is_new_oldest_first_and_the_state_holds_what_is_true_now():
    new, after = stuck().merge({"a": kept()}, [event("a"), event("c", since="2026-10-18T09:30:00Z"),
                                               event("b", since="2026-10-18T09:01:00Z"), event("b")],
                               ["soups-tools"], set())
    assert [e["key"] for e in new] == ["b", "c"]
    assert after == {"a": kept(), "b": kept(), "c": kept()}


def test_a_state_gone_is_dropped_so_that_it_is_said_again_when_it_comes_back():
    s = stuck()
    new, after = s.merge({"a": kept()}, [], ["soups-tools"], set())
    assert (new, after) == ([], {})
    new, _ = s.merge(after, [event("a")], ["soups-tools"], set())
    assert [e["key"] for e in new] == ["a"]


def test_a_state_is_kept_while_a_source_it_needs_is_unread_or_its_project_is_not_watched():
    before = {"a": kept(), "s": kept(needs=("duty", "live")), "m": kept(needs=("mail",)), "o": kept("film")}
    new, after = stuck().merge(before, [], ["soups-tools"], {"duty"})
    assert (new, after) == ([], {"s": kept(needs=("duty", "live")), "o": kept("film")})


def test_the_line_says_the_project_what_and_since():
    assert stuck().line(event("its duty is stale")) == "soups-tools: its duty is stale (since 2026-10-18T09:12:00Z)"


def test_the_state_file_round_trips_through_a_file_beside_it_and_a_missing_one_is_empty(tmp_path):
    s = stuck()
    path = str(tmp_path / "dot bernstein" / "watch-state.json")
    assert s.load(path) == ({}, None)
    s.save(path, {"a|b": kept()})
    assert s.load(path) == ({"a|b": kept()}, None)
    assert os.listdir(tmp_path / "dot bernstein") == ["watch-state.json"]


@pytest.mark.parametrize("written", ["", "[]", '{"said": []}', '{"said": {"a": {"project": 1, "needs": []}}}',
                                     '{"said": {"a": {"project": "p", "needs": [3]}}}'])
def test_a_state_file_not_the_shape_expected_is_empty_with_the_reason(tmp_path, written):
    path = tmp_path / "watch-state.json"
    path.write_text(written)
    assert stuck().load(str(path)) == ({}, f"{path} is not the expected JSON")


def test_a_transcript_that_cannot_be_opened_is_not_found(tmp_path):
    os.makedirs(tmp_path / "-invented-folder" / (SID + ".jsonl"))
    assert stuck().reply_end(str(tmp_path), SID) == {"found": False, "text": None, "tool": None, "when": None}


def test_a_reply_that_ends_in_another_kind_of_part_gives_neither_text_nor_tool_but_its_time(tmp_path):
    root = write_transcript(tmp_path, [said([text("Is it?"), {"type": "thinking", "thinking": "x"}])])
    assert stuck().reply_end(root, SID) == {"found": True, "text": None, "tool": None, "when": "2026-10-18T09:12:00Z"}


@pytest.mark.parametrize("value", [True, "1792051200", 1e20, None])
def test_a_card_time_that_is_not_a_time_is_none(value):
    assert stuck().from_epoch(value) is None


# --- the context window (Request 66, Settled 202) ---

def figures(**by_sid):
    return lambda sid: by_sid.get(sid)


@pytest.mark.parametrize("percent, level", [(59, None), (60, 60), (61, 60), (72, 70), (85, 80), (99, 90), (100, 90)])
def test_the_event_is_at_the_highest_level_reached_of_the_warning_then_each_ten_more(percent, level):
    found = stuck().context_events("soups-tools", [session("busy")],
                                   figures(**{SID: {"percent": percent, "when": "2026-10-18T09:12:00Z"}}), 60)
    if level is None:
        assert found == []
    else:
        assert found == [{"key": f"context|soups-tools|{SID}|{level}", "project": "soups-tools", "kind": "context",
                          "needs": ["live"], "since": "2026-10-18T09:12:00Z", "percent": percent,
                          "what": f'its session "soups-tools · 18 October" is at {percent}% of its context window'}]


def test_the_levels_start_at_the_warning_setting():
    def level(percent):
        (found,) = stuck().context_events("soups-tools", [session("idle")], figures(**{SID: {
            "percent": percent, "when": "2026-10-18T09:12:00Z"}}), 50)
        return found["key"].rsplit("|", 1)[1]
    assert [level(p) for p in (50, 59, 60, 95)] == ["50", "50", "60", "90"]
    assert stuck().context_events("soups-tools", [session("idle")], figures(**{SID: {
        "percent": 49, "when": "2026-10-18T09:12:00Z"}}), 50) == []


def test_a_session_with_no_figure_has_no_event_and_each_session_has_its_own():
    other = "11111111-1111-4111-8111-111111111111"
    found = stuck().context_events("soups-tools", [session("busy"), session("busy", name="next", sid=other)],
                                   figures(**{other: {"percent": 64, "when": "2026-10-18T09:30:00Z"}}), 60)
    assert [e["key"] for e in found] == [f"context|soups-tools|{other}|60"]


# --- mail unread in a watched project's mailbox (Request 71, Settled 205) ---

def mailed(ident, minutes_ago, who="film-director", subject="Request 30: render scene 4"):
    when = NOW - datetime.timedelta(minutes=minutes_ago)
    return {"id": ident, "from": who, "subject": subject, "date": f"{when:%Y-%m-%dT%H:%M:%SZ}", "box": "new"}


def test_mail_unread_past_the_limit_at_the_normal_pace_is_an_event_and_under_it_is_not():
    found = stuck().unread_events("film-director-tools", [mailed("m1", 11), mailed("m2", 9), mailed("m3", 10)],
                                  "normal", 10, NOW)
    assert found == [{"key": "unread|film-director-tools|m1", "project": "film-director-tools", "kind": "unread",
                      "needs": ["duty", "mailbox:film-director-tools"], "since": "2026-10-18T09:29:00Z",
                      "what": 'mail waits unread for 11 minutes: "Request 30: render scene 4" from film-director'}]


@pytest.mark.parametrize("pace, minutes, said", [("eager", 6, True), ("eager", 4, False), ("relaxed", 60, False),
                                                 (None, 11, True), ("something new", 11, True)])
def test_the_limit_is_half_at_eager_none_at_relaxed_and_the_normal_one_otherwise(pace, minutes, said):
    found = stuck().unread_events("soups-tools", [mailed("m1", minutes)], pace, 10, NOW)
    assert bool(found) is said


def test_a_message_whose_date_cannot_be_read_is_passed_over_and_words_are_kept_as_they_are():
    odd = dict(mailed("m2", 30, who="bernstein", subject='Stop: "hand over" ¿now?'))
    found = stuck().unread_events("soups-tools", [dict(mailed("m1", 30), date="yesterday"), odd], "normal", 10, NOW)
    assert [e["what"] for e in found] == ['mail waits unread for 30 minutes: "Stop: \\"hand over\\" ¿now?" from bernstein']


@pytest.mark.parametrize("listed", [{}, [1], [{"id": "m1"}]])
def test_new_mail_not_the_shape_expected_is_refused_for_unread_too(listed):
    with pytest.raises(ValueError):
        stuck().unread_events("soups-tools", listed, "normal", 10, NOW)


# --- --problems: a question that has waited, and a job over its limit (Request 76, Settled 207) ---

@pytest.mark.parametrize("status, end_of, said_as", [
    ("waiting", end(tool="AskUserQuestion", when="2026-10-18T08:39:00Z"), "has waited 61 minutes for Squirrel at a question"),
    ("waiting", end(tool="ExitPlanMode", when="2026-10-18T08:39:00Z"), "has waited 61 minutes for Squirrel to accept a plan"),
    ("waiting", end(tool="Bash", when="2026-10-18T08:39:00Z"),
     "has waited 61 minutes for Squirrel to approve a call of Bash"),
    ("idle", end("Shall I?", when="2026-10-18T08:39:00Z"), "has waited 61 minutes on the question its last reply ends with"),
])
def test_a_question_older_than_the_limit_is_an_event_saying_how_long(status, end_of, said_as):
    found = stuck().question_events("soups-tools", [session(status)], ends(**{SID: end_of}), NOW, 60)
    assert found == [{"key": f"question-waiting|soups-tools|{SID}|2026-10-18T08:39:00Z", "project": "soups-tools",
                      "kind": "question-waiting", "needs": ["live"], "since": "2026-10-18T08:39:00Z",
                      "what": f'its session "soups-tools · 18 October" {said_as}'}]


@pytest.mark.parametrize("status, end_of", [
    ("waiting", end(tool="AskUserQuestion", when="2026-10-18T08:41:00Z")),     # 59 minutes
    ("waiting", end(tool="AskUserQuestion", when=None)),                       # how long, not known
    ("idle", end("It is done.", when="2026-10-18T08:00:00Z")),                 # no question
    ("busy", end("Shall I?", when="2026-10-18T08:00:00Z")),
    ("idle", end("Shall I?", when="2026-10-18T08:00:00Z", found=False)),
])
def test_a_younger_question_or_none_is_no_event(status, end_of):
    assert stuck().question_events("soups-tools", [session(status)], ends(**{SID: end_of}), NOW, 60) == []


def test_question_wait_is_the_limit():
    young = end(tool="AskUserQuestion", when="2026-10-18T09:09:00Z")           # 31 minutes
    assert len(stuck().question_events("soups-tools", [session("waiting")], ends(**{SID: young}), NOW, 30)) == 1
    assert stuck().question_events("soups-tools", [session("waiting")], ends(**{SID: young}), NOW, 60) == []


def test_a_running_job_past_its_limit_is_an_event_only_when_asked_for():
    over = read(queue(runs(started=EPOCH - 4000, limit=3600, size=3600)))
    s = stuck()
    assert s.card_events([], over, NOW, 10, 30) == []
    assert s.card_events([], over, NOW, 10, 30, over_limit=True) == [
        {"key": "card-over|3", "project": "card", "kind": "card job over its limit", "needs": ["card"],
         "since": "2026-10-18T09:33:20Z", "what": 'job 3 "r" (stews-tools) is still running 6 minutes past its limit'}]


@pytest.mark.parametrize("started, limit", [(EPOCH - 3630, 3600), (None, 3600), (EPOCH - 9000, None)])
def test_a_job_under_a_minute_past_its_limit_or_with_no_start_or_limit_is_not_over_it(started, limit):
    found = read(queue(runs(started=started, limit=limit, size=3600)))
    assert stuck().card_events([], found, NOW, 10, 30, over_limit=True) == []


# --- the token budgets (Request 90, D): budget_events ---

BUDGETED = {"tokens": 120000, "window": 1000000, "percent": 12, "as_of": "2026-10-18T09:12:00Z", "warn": False,
            "requests": 141, "startup": 95000, "latest": 120000, "growth": 25000, "read": 3000000}


def measures(**change):
    return lambda sid: dict(BUDGETED, **change)


def test_a_session_over_its_start_up_budget_is_one_event_with_the_figure_and_the_budget_in_capitals():
    sessions = [{"id": "s1", "name": "soups"}]
    assert stuck().budget_events("soups-tools", sessions, measures(), 90000, 250000) == [{
        "key": "budget|soups-tools|s1|startup", "project": "soups-tools", "kind": "budget",
        "what": 'its session "soups": START-UP OVER BUDGET: 95,000 of 90,000 tokens',
        "since": "2026-10-18T09:12:00Z", "needs": ["live"]}]


def test_a_session_over_by_20_percent_is_one_event_of_its_own_level_that_says_so():
    sessions = [{"id": "s1", "name": "soups"}]
    (found,) = stuck().budget_events("soups-tools", sessions, measures(startup=108000), 90000, 250000)
    assert found["key"] == "budget|soups-tools|s1|startup20"
    assert found["what"] == 'its session "soups": START-UP OVER BUDGET: 108,000 of 90,000 tokens, OVER BY 20%'


def test_a_request_over_its_budget_is_an_event_after_the_start_up_one():
    sessions = [{"id": "s1", "name": None}]
    found = stuck().budget_events("soups-tools", sessions, measures(latest=300000), 90000, 250000)
    assert [(f["key"], f["what"]) for f in found] == [
        ("budget|soups-tools|s1|startup", "a session with no name: START-UP OVER BUDGET: 95,000 of 90,000 tokens"),
        ("budget|soups-tools|s1|request", "a session with no name: REQUEST OVER BUDGET: 300,000 of 250,000 tokens")]


def test_nothing_is_said_of_a_session_within_its_budgets_exactly_at_them_or_whose_measures_are_not_known():
    sessions = [{"id": "s1", "name": "soups"}]
    assert stuck().budget_events("p", sessions, measures(startup=90000, latest=250000), 90000, 250000) == []
    assert stuck().budget_events("p", sessions, measures(startup=None, growth=None, latest=1000), 90000, 250000) == []
    assert stuck().budget_events("p", sessions, lambda sid: None, 90000, 250000) == []
    bare = {key: BUDGETED[key] for key in ("tokens", "window", "percent", "as_of", "warn")}
    assert stuck().budget_events("p", sessions, lambda sid: bare, 90000, 250000) == []


def test_each_session_is_looked_at_on_its_own():
    sessions = [{"id": "s1", "name": "a"}, {"id": "s2", "name": "b"}]
    figures = {"s1": dict(BUDGETED, startup=60000), "s2": BUDGETED}
    found = stuck().budget_events("p", sessions, figures.get, 90000, 250000)
    assert [f["key"] for f in found] == ["budget|p|s2|startup"]


# --- keep-warm turns (Request 94): a question asked before them is still the last reply, and still asked when it was ---

def warm_prompt():
    return {"type": "user", "isSidechain": False, "isMeta": True, "promptSource": "system",
            "message": {"role": "user", "content": "Keep-warm check (set at an invented notice). Look back."}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_question_is_still_the_end_after_keep_warm_turns_and_its_time_is_the_question_s(tmp_path):
    root = write_transcript(tmp_path, [{"type": "user", "message": {"content": "x"}},
                                       said([text("Shall I build it?")], "2026-10-18T09:12:00.000Z"),
                                       warm_prompt(), said([text("warm")], "2026-10-18T09:37:00.000Z"),
                                       warm_prompt(), said([text("warm")], "2026-10-18T10:07:00.000Z")])
    assert stuck().reply_end(root, SID) == {"found": True, "text": "Shall I build it?", "tool": None,
                                            "when": "2026-10-18T09:12:00Z"}
