"""A workflow's helper agents count as work, as ordinary helpers do (Request 125, PLAN.md "A workflow's helpers count as work"): every
`*.jsonl` at any depth under `<session>/subagents/workflows/` but a workflow's own `journal.jsonl`, written within the minutes given, and
said apart from the ordinary ones. Folders, names and times are invented; the records hold no words."""

import os

from test_working import ID, NOW, transcript, verdict

from bernstein import working

OTHER = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"


def record(tmp_path, ident, relative, age):
    """An invented record under a session's `subagents/`, last written that many seconds before NOW."""
    path = tmp_path / "projects" / "-invented-folder" / ident / "subagents" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}\n", encoding="utf-8")
    os.utime(path, (NOW.timestamp() - age,) * 2)


def store(tmp_path):
    return transcript(tmp_path, [])


def test_a_workflow_helper_written_lately_is_counted_with_the_others_and_apart(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "agent-a.jsonl", 10)
    record(tmp_path, ID, "workflows/wf_1/agent-b.jsonl", 20)
    assert working.helpers_writing(folder, ID, NOW, 3) == 2
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (2, 1)


def test_a_workflow_helper_alone_makes_the_count(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "workflows/wf_1/agent-b.jsonl", 20)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (1, 1)


def test_a_workflow_helper_gone_quiet_is_not_counted_by_the_same_limit(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "workflows/wf_1/agent-b.jsonl", 180)
    record(tmp_path, ID, "workflows/wf_1/agent-c.jsonl", 181)
    record(tmp_path, ID, "workflows/wf_2/agent-d.jsonl", 3600)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (1, 1)


def test_a_workflow_s_journal_is_no_helper_however_fresh(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "workflows/wf_1/journal.jsonl", 5)
    record(tmp_path, ID, "workflows/wf_1/agent-b.meta.json", 5)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (0, 0)


def test_a_record_at_any_depth_under_workflows_counts(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "workflows/agent-top.jsonl", 5)
    record(tmp_path, ID, "workflows/wf_1/deeper/still/agent-x.jsonl", 5)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (2, 2)


def test_a_record_in_another_folder_under_subagents_is_no_helper(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "elsewhere/agent-b.jsonl", 5)
    record(tmp_path, ID, "elsewhere/deeper/agent-c.jsonl", 5)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (0, 0)
    assert working.sessions_with_helpers(folder, NOW, 3, apart=True) == {}


def test_ordinary_helpers_only_give_what_they_gave_with_none_in_a_workflow(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "agent-a.jsonl", 10)
    record(tmp_path, ID, "agent-b.jsonl", 4000)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (1, 0)


def test_no_such_session_or_store_is_none_apart_too(tmp_path):
    folder = store(tmp_path)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (0, 0)
    assert working.helpers_writing("/nowhere/at/all", ID, NOW, 3, apart=True) == (0, 0)
    assert working.helpers_writing(folder, "not-an-id", NOW, 3, apart=True) == (0, 0)


def test_another_session_s_workflow_is_not_this_one_s(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, OTHER, "workflows/wf_1/agent-b.jsonl", 5)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (0, 0)


# --- every session, as the capitals look ---

def test_the_sessions_with_helpers_are_found_with_their_workflow_helpers_apart(tmp_path):
    folder = store(tmp_path)
    record(tmp_path, ID, "agent-a.jsonl", 10)
    record(tmp_path, ID, "workflows/wf_1/agent-b.jsonl", 10)
    record(tmp_path, ID, "workflows/wf_1/journal.jsonl", 10)
    record(tmp_path, OTHER, "workflows/wf_9/agent-c.jsonl", 10)
    record(tmp_path, OTHER, "workflows/wf_9/agent-d.jsonl", 4000)
    record(tmp_path, "not-an-id", "workflows/wf_9/agent-e.jsonl", 10)
    assert working.sessions_with_helpers(folder, NOW, 3) == {ID: 2, OTHER: 1}
    assert working.sessions_with_helpers(folder, NOW, 3, apart=True) == {ID: (2, 1), OTHER: (1, 1)}


def test_no_helpers_anywhere_is_nothing_apart_too(tmp_path):
    assert working.sessions_with_helpers(store(tmp_path), NOW, 3, apart=True) == {}
    assert working.sessions_with_helpers("", NOW, 3, apart=True) == {}


def test_a_workflow_record_that_vanishes_while_looking_is_not_counted(tmp_path, monkeypatch):
    folder = store(tmp_path)
    record(tmp_path, ID, "workflows/wf_1/agent-b.jsonl", 10)

    def gone(path):
        raise FileNotFoundError(path)
    monkeypatch.setattr(os.path, "getmtime", gone)
    assert working.helpers_writing(folder, ID, NOW, 3, apart=True) == (0, 0)
    assert working.sessions_with_helpers(folder, NOW, 3, apart=True) == {}


# --- the verdict ---

def test_the_verdict_says_how_many_helpers_are_a_workflow_s_and_keeps_one_kind_for_both():
    found = working.verdict([], {}, 3, None, [], [], workflow_helpers=2)
    assert (found["background"], found["kinds"], found["helpers"], found["workflow_helpers"]) == (True, ["helpers"], 3, 2)


def test_with_none_in_a_workflow_the_count_is_nought():
    assert verdict(helpers=2)["workflow_helpers"] == 0
    assert verdict()["workflow_helpers"] == 0
