"""What makes a session that uses no tokens still count as working (Request 100, PLAN.md "Idle or working in the background", slice 2): the
job's own description from the session's transcript, helper agents that are writing, a declared end that is still in time, and the verdict
that joins them with the jobs' movement. Transcripts, command lines and words are invented."""

import datetime
import json
import os

import pytest

from bernstein import working

NOW = datetime.datetime(2026, 10, 18, 9, 40, 0, tzinfo=datetime.timezone.utc)
SHELL = "/bin/zsh -c source /u/.claude/shell-snapshots/snapshot-zsh-1.sh 2>/dev/null || true && eval '{}' < /dev/null && pwd -P >| /tmp/claude-1-cwd"
ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"


def transcript(tmp_path, calls, ident=ID):
    """An invented transcript of a session: each call is (command, description or None, run_in_background); returns the folder to give."""
    folder = tmp_path / "projects" / "-invented-folder"
    folder.mkdir(parents=True, exist_ok=True)
    lines = []
    for n, (command, description, background) in enumerate(calls):
        inputs = {"command": command}
        if description is not None:
            inputs["description"] = description
        if background is not None:
            inputs["run_in_background"] = background
        lines.append({"type": "assistant", "timestamp": f"2026-10-18T09:{n:02d}:00.000Z",
                      "message": {"content": [{"type": "text", "text": "words that are never shown"},
                                              {"type": "tool_use", "id": f"t{n}", "name": "Bash", "input": inputs}]}})
    (folder / (ident + ".jsonl")).write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
    return str(tmp_path / "projects")


# --- the command a job's shell was given ---

def test_the_command_is_what_eval_was_given():
    assert working.command_of(SHELL.format("cd /x && make all")) == "cd /x && make all"


def test_a_single_quote_inside_the_command_is_read_back_whichever_way_the_shell_wrote_it():
    assert working.command_of(SHELL.format("echo \"it'\\''s\"")) == "echo \"it's\""
    assert working.command_of(SHELL.format("echo \"it'\"'\"'s\"")) == "echo \"it's\""


@pytest.mark.parametrize("line", ["/usr/bin/python3 /x/y.py", "/bin/zsh -c source /u/snapshot-1.sh && ls", "", "eval"])
def test_a_line_with_no_eval_of_a_quoted_command_gives_none(line):
    assert working.command_of(line) is None


# --- the job's own description, from the transcript beside the call that started it ---

def test_the_description_is_the_one_given_with_the_call_that_started_the_job(tmp_path):
    folder = transcript(tmp_path, [("cd /x && make all", "tonight's seven items", True)])
    assert working.description_of(folder, ID, SHELL.format("cd /x && make all")) == "tonight's seven items"


def test_the_newest_of_two_calls_with_the_same_command_is_the_one(tmp_path):
    folder = transcript(tmp_path, [("make", "the first time", True), ("make", "the second time", True)])
    assert working.description_of(folder, ID, SHELL.format("make")) == "the second time"


def test_a_call_that_did_not_run_in_the_background_is_not_the_job(tmp_path):
    folder = transcript(tmp_path, [("make", "in the foreground", False), ("make", "no flag", None)])
    assert working.description_of(folder, ID, SHELL.format("make")) is None


def test_a_call_with_no_description_gives_none(tmp_path):
    folder = transcript(tmp_path, [("make", None, True)])
    assert working.description_of(folder, ID, SHELL.format("make")) is None


def test_a_command_with_no_call_in_the_transcript_gives_none(tmp_path):
    folder = transcript(tmp_path, [("make", "something else", True)])
    assert working.description_of(folder, ID, SHELL.format("make clean")) is None


@pytest.mark.parametrize("folder_is, ident", [("/nowhere/at/all", ID), ("", ID), (None, ID), ("here", "not-an-id"), ("here", None)])
def test_a_transcript_that_cannot_be_found_gives_none(tmp_path, folder_is, ident):
    where = transcript(tmp_path, [("make", "words", True)]) if folder_is == "here" else folder_is
    assert working.description_of(where, ident, SHELL.format("make")) is None


def test_a_line_that_is_not_json_or_not_a_call_is_passed_over(tmp_path):
    folder = transcript(tmp_path, [("make", "found it", True)])
    path = tmp_path / "projects" / "-invented-folder" / (ID + ".jsonl")
    path.write_text("not json\n[1, 2]\n" + '{"message": 5}\n' + path.read_text(encoding="utf-8"), encoding="utf-8")
    assert working.description_of(folder, ID, SHELL.format("make")) == "found it"


def test_markup_in_a_description_is_kept_as_text_for_the_page_to_escape(tmp_path):
    folder = transcript(tmp_path, [("make", "<b>bold</b> & \"quoted\"", True)])
    assert working.description_of(folder, ID, SHELL.format("make")) == "<b>bold</b> & \"quoted\""


def test_a_description_is_one_line_and_cut_when_it_is_long(tmp_path):
    folder = transcript(tmp_path, [("make", "one\ntwo\tthree " + "x" * 300, True)])
    found = working.description_of(folder, ID, SHELL.format("make"))
    assert found.startswith("one two three xxx") and len(found) == working.WORDS + 1 and found.endswith("…")


# --- helper agents ---

def helpers(tmp_path, ages, extra=()):
    """The folder of a session's helper agents with a transcript each, last written that many seconds before NOW."""
    folder = transcript(tmp_path, [])
    beside = tmp_path / "projects" / "-invented-folder" / ID / "subagents"
    beside.mkdir(parents=True)
    for n, age in enumerate(ages):
        path = beside / f"agent-{n}.jsonl"
        path.write_text("{}\n", encoding="utf-8")
        stamp = NOW.timestamp() - age
        os.utime(path, (stamp, stamp))
    for name in extra:
        (beside / name).write_text("{}\n", encoding="utf-8")
    return folder


def test_helper_agents_whose_transcripts_were_written_lately_are_counted(tmp_path):
    folder = helpers(tmp_path, [10, 100, 4000])
    assert working.helpers_writing(folder, ID, NOW, 3) == 2


def test_a_transcript_written_exactly_at_the_limit_still_counts_and_one_second_past_does_not(tmp_path):
    folder = helpers(tmp_path, [180, 181])
    assert working.helpers_writing(folder, ID, NOW, 3) == 1


def test_only_transcripts_count_not_the_notes_beside_them(tmp_path):
    folder = helpers(tmp_path, [], extra=["agent-0.meta.json", "notes.txt"])
    assert working.helpers_writing(folder, ID, NOW, 3) == 0


def test_no_folder_of_helpers_is_none_writing(tmp_path):
    folder = transcript(tmp_path, [])
    assert working.helpers_writing(folder, ID, NOW, 3) == 0
    assert working.helpers_writing("/nowhere/at/all", ID, NOW, 3) == 0
    assert working.helpers_writing(folder, "not-an-id", NOW, 3) == 0


# --- a declared end ---

@pytest.mark.parametrize("reported, found", [
    ({"status": "running: tonight's batch", "until": "2026-10-18T11:00:00Z"},
     {"what": "tonight's batch", "until": "2026-10-18T11:00:00Z", "passed": False}),
    ({"status": "Running: a build", "until": "2026-10-18T09:40:00Z"}, {"what": "a build", "until": "2026-10-18T09:40:00Z", "passed": False}),
    ({"status": "running: a build", "until": "2026-10-18T09:39:59Z"}, {"what": "a build", "until": "2026-10-18T09:39:59Z", "passed": True}),
    ({"status": "running", "until": "2026-10-18T11:00:00Z"}, {"what": "", "until": "2026-10-18T11:00:00Z", "passed": False}),
])
def test_a_status_that_says_running_with_an_end_is_declared(reported, found):
    assert working.declared(reported, NOW) == found


@pytest.mark.parametrize("reported", [
    {"status": "running: a build"}, {"status": "running: a build", "until": None}, {"status": "running: a build", "until": "tomorrow"},
    {"status": "waiting for user", "until": "2026-10-18T11:00:00Z"}, {"until": "2026-10-18T11:00:00Z"}, None, "running", 5])
def test_no_end_in_time_is_no_declaration(reported):
    assert working.declared(reported, NOW) is None


# --- the verdict ---

def job(pid=200, moving=False, still=None, stilled=False, seconds=5040):
    return {"pid": pid, "moving": moving, "cpu": 0, "bytes": 0, "still_minutes": still, "stilled": stilled, "seconds": seconds}


def verdict(jobs=(), whats=None, helpers=0, declared=None, waits=(), places=()):
    return working.verdict(list(jobs), whats or {}, helpers, declared, list(waits), list(places))


def test_nothing_under_the_session_is_not_working():
    assert verdict() == {"background": False, "kinds": [], "label": None, "seconds": None, "still_minutes": None, "stilled": False,
                         "declared": None, "helpers": 0, "workflow_helpers": 0}


def test_a_job_that_is_moving_is_working_and_says_its_description_and_how_long_it_has_run():
    found = verdict([job(moving=True)], {200: "tonight's seven items"})
    assert found["background"] is True and found["kinds"] == ["job"]
    assert (found["label"], found["seconds"], found["still_minutes"], found["stilled"]) == ("tonight's seven items", 5040, None, False)


def test_a_job_not_yet_known_to_be_still_is_working_in_doubt():
    assert verdict([job(moving=None)])["background"] is True


def test_a_job_never_seen_to_move_is_not_working():
    assert verdict([job(moving=False, still=None)])["background"] is False


def test_a_job_that_moved_and_stopped_still_counts_and_says_for_how_long_and_whether_that_is_long():
    found = verdict([job(moving=False, still=3), job(pid=300, moving=False, still=12, stilled=True)], {200: "a", 300: "b"})
    assert found["background"] is True and (found["still_minutes"], found["stilled"]) == (3, False)
    found = verdict([job(moving=False, still=12, stilled=True)], {200: "a"})
    assert (found["still_minutes"], found["stilled"], found["label"]) == (12, True, "a")


def test_one_job_moving_among_the_still_ones_says_nothing_of_stillness():
    found = verdict([job(moving=False, still=12, stilled=True), job(pid=300, moving=True)], {200: "old", 300: "new"})
    assert (found["still_minutes"], found["stilled"], found["label"]) == (None, False, "new")


def test_a_job_with_no_description_has_no_label():
    assert verdict([job(moving=True)])["label"] is None


def test_helper_agents_writing_are_working_and_the_count_is_said():
    found = verdict(helpers=2)
    assert (found["background"], found["kinds"], found["helpers"], found["label"]) == (True, ["helpers"], 2, None)


def test_a_declared_end_in_time_is_working_and_its_words_are_the_label_where_there_is_no_job():
    said = {"what": "the nightly run", "until": "2026-10-18T11:00:00Z", "passed": False}
    found = verdict(declared=said)
    assert (found["background"], found["kinds"], found["label"], found["declared"]) == (True, ["declared"], "the nightly run", said)


def test_a_declared_end_that_has_passed_is_not_working_but_is_still_said():
    said = {"what": "the nightly run", "until": "2026-10-18T09:00:00Z", "passed": True}
    found = verdict(declared=said)
    assert (found["background"], found["kinds"], found["declared"]) == (False, [], said)


def test_a_job_s_description_comes_before_a_declaration_s_words_and_the_kinds_are_in_order():
    said = {"what": "the nightly run", "until": "2026-10-18T11:00:00Z", "passed": False}
    found = verdict([job(moving=True)], {200: "the job"}, helpers=1, declared=said, waits=[{"x": 1}], places=[{"job": "j", "place": 0}])
    assert found["kinds"] == ["job", "helpers", "declared", "server", "card"] and found["label"] == "the job"


def test_a_wait_on_the_server_or_a_place_in_the_card_s_queue_is_working():
    assert verdict(waits=[{"x": 1}])["kinds"] == ["server"]
    assert verdict(places=[{"job": "j", "place": 2}])["kinds"] == ["card"]
    assert working.verdict([], {}, 0, None, None, None)["background"] is False


def test_stillness_is_said_only_when_a_job_is_all_there_is():
    assert verdict([job(moving=False, still=12, stilled=True)], helpers=1)["still_minutes"] is None


# --- reading a transcript from its end ---

def test_lines_come_last_first_whatever_the_size_of_the_block_they_are_read_in(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_bytes(b"one\ntwo\nthree three three\n\nfour")
    for block in (1, 3, 7, 1000):
        assert list(working.backwards(str(path), block=block)) == [b"four", b"", b"three three three", b"two", b"one"]


def test_reading_goes_no_further_back_than_the_limit_and_never_gives_half_a_line(tmp_path):
    path = tmp_path / "t.jsonl"
    path.write_bytes(b"old old old\nnew one\nnew two\n")
    assert list(working.backwards(str(path), block=4, limit=12)) == [b"", b"new two"]


def test_a_job_whose_call_is_older_than_the_limit_has_no_description(tmp_path, monkeypatch):
    folder = transcript(tmp_path, [("make", "far back", True)] + [("ls", "filler " + "x" * 200, False)] * 20)
    monkeypatch.setattr(working, "LOOK_BACK", 2000)
    assert working.description_of(folder, ID, SHELL.format("make")) is None


# --- which sessions have helper agents writing, whoever they are ---

def test_the_sessions_with_helper_agents_writing_are_found_by_the_folder_the_helpers_are_in_with_how_many(tmp_path):
    folder = helpers(tmp_path, [10, 20, 4000])
    other = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
    beside = tmp_path / "projects" / "-another-folder" / other / "subagents"
    beside.mkdir(parents=True)
    (beside / "agent-0.jsonl").write_text("{}\n", encoding="utf-8")
    os.utime(beside / "agent-0.jsonl", (NOW.timestamp() - 5, NOW.timestamp() - 5))
    (tmp_path / "projects" / "-another-folder" / "not-an-id" / "subagents").mkdir(parents=True)
    (tmp_path / "projects" / "-another-folder" / "not-an-id" / "subagents" / "agent-0.jsonl").write_text("{}\n", encoding="utf-8")
    assert working.sessions_with_helpers(folder, NOW, 3) == {ID: 2, other: 1}


def test_no_helpers_anywhere_or_no_folder_gives_nothing(tmp_path):
    assert working.sessions_with_helpers(transcript(tmp_path, []), NOW, 3) == {}
    assert working.sessions_with_helpers("/nowhere/at/all", NOW, 3) == {}
    assert working.sessions_with_helpers("", NOW, 3) == {}


# --- what goes wrong is no job's words, never an error ---

def test_a_quote_that_is_never_closed_gives_no_command():
    assert working.command_of("/bin/zsh -c source /u/snapshot-1.sh && eval 'make all") is None


def test_a_line_that_looks_like_a_call_but_is_not_json_is_passed_over(tmp_path):
    folder = transcript(tmp_path, [("make", "found it", True)])
    path = tmp_path / "projects" / "-invented-folder" / (ID + ".jsonl")
    path.write_text(path.read_text(encoding="utf-8") + '{"run_in_background": broken\n', encoding="utf-8")
    assert working.description_of(folder, ID, SHELL.format("make")) == "found it"


def test_a_transcript_that_cannot_be_read_gives_none(tmp_path):
    folder = transcript(tmp_path, [("make", "words", True)])
    path = tmp_path / "projects" / "-invented-folder" / (ID + ".jsonl")
    path.chmod(0)
    try:
        assert working.description_of(folder, ID, SHELL.format("make")) is None
    finally:
        path.chmod(0o600)


def test_a_helper_transcript_that_vanishes_while_looking_is_not_counted(tmp_path, monkeypatch):
    folder = helpers(tmp_path, [10])

    def gone(path):
        raise FileNotFoundError(path)
    monkeypatch.setattr(os.path, "getmtime", gone)
    assert working.helpers_writing(folder, ID, NOW, 3) == 0 and working.sessions_with_helpers(folder, NOW, 3) == {}


def test_a_declared_stamp_that_has_the_form_but_is_no_time_is_no_declaration():
    assert working.declared({"status": "running: x", "until": "2026-13-45T25:61:61Z"}, NOW) is None
