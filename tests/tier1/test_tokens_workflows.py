"""conduct tokens counts a workflow's helper agents (PLAN.md, Settled 240): their transcripts lie in
<session>/subagents/workflows/<run>/, one folder a workflow, and are counted with the session and shown apart. Every
transcript here is tiny and invented."""

import json

from test_tokens import asked, at, reply, write

from bernstein import tokens

JOURNAL = (json.dumps({"type": "launched"}), json.dumps({"type": "started", "agentId": "w1", "key": "a", "label": "one"}),
           json.dumps({"type": "result", "agentId": "w1", "key": "a", "result": "done"}))


def session_with_workflows(tmp_path):
    """A session, an ordinary helper, and two workflows: one of two helpers on two models, one of one helper."""
    base = tmp_path / "s"
    session = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", output=1))
    helper = write(base / "subagents" / "agent-1.jsonl", reply("h1", "2026-10-18T09:00:30Z", output=5))
    first = base / "subagents" / "workflows" / "wf_a1"
    w1 = write(first / "agent-w1.jsonl", reply("w1", "2026-10-18T09:01:00Z", input=7, output=10),
               reply("w1b", "2026-10-18T09:01:30Z", input=1, read=3, output=100))
    w2 = write(first / "agent-w2.jsonl", reply("w2", "2026-10-18T09:02:00Z", model="claude-haiku-5-5", output=20))
    journal = write(first / "journal.jsonl", *JOURNAL)
    w3 = write(base / "subagents" / "workflows" / "wf_b2" / "agent-w3.jsonl", reply("w3", "2026-10-18T09:03:00Z", output=40))
    return session, helper, [w1, w2, w3], journal


def test_a_workflow_s_helpers_are_found_at_any_depth_under_the_session_s_workflows_folder(tmp_path):
    store = tmp_path / "store"
    folder = str(tmp_path / "code" / "soups")
    named = store / tokens.folder_name(folder)
    own = write(named / "a1.jsonl", asked("2026-10-18T09:00:00Z", cwd=folder))
    plain = write(named / "a1" / "subagents" / "agent-x.jsonl", reply("m9", "2026-10-18T09:01:00Z", cwd=folder))
    run = named / "a1" / "subagents" / "workflows" / "wf_a1"
    w1 = write(run / "agent-w1.jsonl", reply("w1", "2026-10-18T09:01:00Z"))
    journal = write(run / "journal.jsonl", *JOURNAL)
    deep = write(run / "more" / "agent-w2.jsonl", reply("w2", "2026-10-18T09:01:00Z"))
    loose = write(named / "a1" / "subagents" / "workflows" / "agent-w0.jsonl", reply("w0", "2026-10-18T09:01:00Z"))
    write(run / "agent-w1.meta.json", "{}")                                     # not a transcript
    write(named / "a1" / "subagents" / "other" / "agent-y.jsonl", reply("y", "2026-10-18T09:01:00Z"))   # not a workflow's
    write(store / "-other" / "b1" / "subagents" / "workflows" / "wf_z" / "agent-z.jsonl", reply("z", "2026-10-18T09:01:00Z"))
    sessions, helpers = tokens.transcripts_of(str(store), folder)
    assert sessions == [own]
    assert helpers == sorted([plain, w1, journal, deep, loose])


def test_workflow_helpers_count_in_with_the_session_and_are_counted_apart(tmp_path):
    session, helper, workflow, journal = session_with_workflows(tmp_path)
    c = tokens.count([session], [helper, journal, *workflow], None, None)
    assert (c.replies, c.sessions, c.helpers) == (6, 1, 4)                       # the journal is no helper
    assert c.tokens == {"input": 12, "cache_read": 3, "cache_write_5m": 0, "cache_write_1h": 0, "output": 176}
    w = c.workflows
    assert (w.runs, w.helpers, w.replies) == (2, 3, 4)
    assert w.tokens == {"input": 10, "cache_read": 3, "cache_write_5m": 0, "cache_write_1h": 0, "output": 170}
    assert {m: (v["replies"], v["tokens"]["output"]) for m, v in w.by_model.items()} == {
        "claude-opus-5-5": (3, 150), "claude-haiku-5-5": (1, 20)}
    assert (c.unread_lines, c.odd_replies) == (0, 0)


def test_with_no_workflow_the_part_counted_apart_is_all_zero(tmp_path):
    session = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", output=1))
    helper = write(tmp_path / "s" / "subagents" / "agent-1.jsonl", reply("h1", "2026-10-18T09:00:30Z", output=5))
    w = tokens.count([session], [helper], None, None).workflows
    assert (w.runs, w.helpers, w.replies, w.tokens, w.by_model) == (0, 0, 0, tokens.nothing(), {})


def test_only_a_workflow_with_a_reply_in_the_period_is_counted(tmp_path):
    session, helper, workflow, journal = session_with_workflows(tmp_path)
    c = tokens.count([session], [helper, journal, *workflow], at("2026-10-18T09:02:30Z"), None)
    assert (c.replies, c.helpers, c.workflows.runs, c.workflows.helpers, c.workflows.tokens["output"]) == (1, 1, 1, 1, 40)
    c = tokens.count([session], [helper, journal, *workflow], None, at("2026-10-18T09:01:15Z"))
    assert (c.replies, c.helpers, c.workflows.runs, c.workflows.helpers, c.workflows.tokens["output"]) == (3, 2, 1, 1, 10)


def test_a_reply_a_workflow_helper_and_its_session_both_hold_is_counted_once(tmp_path):
    session = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", output=1),
                    reply("w1", "2026-10-18T09:01:00Z", output=10))
    w1 = write(tmp_path / "s" / "subagents" / "workflows" / "wf_a1" / "agent-w1.jsonl",
               reply("w1", "2026-10-18T09:01:00Z", output=10))
    c = tokens.count([session], [w1], None, None)
    assert (c.replies, c.tokens["output"], c.workflows.replies, c.workflows.helpers) == (2, 11, 1, 1)


def test_a_workflow_helper_s_record_cut_short_is_said_and_the_rest_is_counted(tmp_path):
    session = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", output=1))
    run = tmp_path / "s" / "subagents" / "workflows" / "wf_a1"
    whole = write(run / "agent-w1.jsonl", reply("w1", "2026-10-18T09:01:00Z", output=10))
    cut = write(run / "agent-w2.jsonl", reply("w2", "2026-10-18T09:02:00Z", output=20),
                reply("w3", "2026-10-18T09:03:00Z", output=40)[:-25])
    gone = str(run / "agent-w9.jsonl")                                           # listed, then removed before it is read
    c = tokens.count([session], [whole, cut, gone], None, None)
    assert (c.replies, c.unread_lines, c.workflows.helpers, c.workflows.tokens["output"]) == (3, 2, 2, 30)


def test_the_replies_a_usage_reading_is_priced_from_include_a_workflow_s_helpers(tmp_path):
    store = tmp_path / "store"
    folder = str(tmp_path / "code" / "soups")
    named = store / tokens.folder_name(folder)
    write(named / "a1.jsonl", asked("2026-10-18T09:00:00Z", cwd=folder), reply("m1", "2026-10-18T09:00:10Z", cwd=folder))
    write(named / "a1" / "subagents" / "workflows" / "wf_a1" / "agent-w1.jsonl",
          reply("w1", "2026-10-18T09:01:00Z", model="claude-haiku-5-5", output=20))
    sessions, helpers = tokens.transcripts_of(str(store), folder)
    assert [(when, model, figures["output"]) for when, model, figures in
            tokens.timeline(sessions, helpers, at("2026-10-18T09:00:00Z"))] == [
        (at("2026-10-18T09:00:10Z"), "claude-opus-5-5", 1), (at("2026-10-18T09:01:00Z"), "claude-haiku-5-5", 20)]


def test_workflows_of_one_name_under_two_sessions_are_two_workflows(tmp_path):
    one = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z"))
    two = write(tmp_path / "t.jsonl", reply("m2", "2026-10-18T09:00:00Z"))
    w1 = write(tmp_path / "s" / "subagents" / "workflows" / "wf_a1" / "agent-w1.jsonl", reply("w1", "2026-10-18T09:01:00Z"))
    w2 = write(tmp_path / "t" / "subagents" / "workflows" / "wf_a1" / "agent-w1.jsonl", reply("w2", "2026-10-18T09:01:00Z"))
    w = tokens.count([one, two], [w1, w2], None, None).workflows
    assert (w.runs, w.helpers, w.replies) == (2, 2, 2)
