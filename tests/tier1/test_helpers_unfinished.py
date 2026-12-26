"""Which helper agents of a session are still at work, by the end of their own transcripts and not by when they last wrote (gardener's reading of 26 December
2026: a helper that composes one long answer, or waits for the web, writes nothing for minutes, and conduct stop ended its session). Every line is invented, in
the form that Claude Code writes: a helper hands its answer over by a call of a tool, whose answer is its last line."""

import json
import os

import pytest

from bernstein import working

ID = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"


def said(*parts, reason="tool_use"):
    return {"type": "assistant", "isSidechain": True, "message": {"stop_reason": reason, "content": list(parts)}}


def call(name, ident="t1"):
    return said({"type": "tool_use", "id": ident, "name": name, "input": {}})


def answer(ident="t1", **more):
    return {"type": "user", "isSidechain": True, "message": {"content": [{"type": "tool_result", "tool_use_id": ident, "content": "private", **more}]}}


def told(text):
    return {"type": "user", "isSidechain": True, "message": {"content": [{"type": "text", "text": text}]}}


ASKED = {"type": "user", "isSidechain": True, "message": {"content": "private words"}}
REPLY = said({"type": "text", "text": "private words"}, reason="end_turn")
NOTE = {"type": "attachment", "words": 'the words "user" and "assistant"'}

OVER = {
    "a reply that ends its turn": [ASKED, REPLY],
    "its report handed over": [ASKED, call("Bash"), answer(), call("SubagentHandback", "t2"), answer("t2")],
    "a workflow's helper": [ASKED, call("StructuredOutput"), answer()],
    "handed over beside another call": [ASKED, call("SubagentHandback"), call("Read", "t2"), answer(), answer("t2")],
    "and the other way round": [ASKED, call("Read", "t2"), call("SubagentHandback"), answer("t2"), answer()],
    "stopped by its session": [ASKED, call("Bash"), answer(), told("[Request interrupted by user]")],
    "a note after its end": [ASKED, REPLY, NOTE],
}
AT_WORK = {
    "asked and not yet answered": [ASKED],
    "a call with no answer yet": [ASKED, call("WebFetch")],
    "an answer that it has not yet gone on from": [ASKED, call("Bash"), answer()],
    "its report called for and not yet taken": [ASKED, call("SubagentHandback")],
    "its report refused": [ASKED, call("StructuredOutput"), answer(is_error=True)],
    "asked again after its report": [ASKED, call("SubagentHandback"), answer(), ASKED],
    "asked again after its reply": [ASKED, REPLY, ASKED],
    "at work again after its report": [ASKED, call("SubagentHandback"), answer(), ASKED, call("Bash", "t2"), answer("t2")],
    "no line of talk": [NOTE],
    "nothing": [],
}


def lay(folder, helpers, under="subagents", end="\n"):
    beside = folder / "-invented" / ID / under
    beside.mkdir(parents=True, exist_ok=True)
    for name, lines in helpers.items():
        path = beside / f"agent-{name}.jsonl"
        path.write_text("\n".join(json.dumps(line) for line in lines) + end, encoding="utf-8")
        os.utime(path, (1, 1))                      # years ago: how old it is says nothing
    return str(folder)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("lines", OVER.values(), ids=OVER)
def test_one_whose_transcript_has_come_to_its_end_is_not_at_work(tmp_path, lines):
    assert working.helpers_unfinished(lay(tmp_path, {"1": lines}), ID) == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("lines", AT_WORK.values(), ids=AT_WORK)
def test_any_other_is_at_work_however_long_it_has_been_silent(tmp_path, lines):
    assert working.helpers_unfinished(lay(tmp_path, {"1": lines}), ID) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_line_half_written_is_a_helper_at_work(tmp_path):
    assert working.helpers_unfinished(lay(tmp_path, {"1": [ASKED, REPLY]}, end='\n{"type": "us'), ID) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_cannot_be_read_counts_as_at_work(tmp_path):
    folder = lay(tmp_path, {"1": [ASKED, REPLY]})
    (tmp_path / "-invented" / ID / "subagents" / "agent-1.jsonl").chmod(0)
    assert working.helpers_unfinished(folder, ID) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_each_is_counted_and_a_workflows_too(tmp_path):
    lay(tmp_path, {"1": [ASKED], "2": [ASKED, REPLY], "3": [ASKED, call("Bash")]})
    folder = lay(tmp_path, {"4": [ASKED], "5": [ASKED, call("StructuredOutput"), answer()]}, under="subagents/workflows/w1")
    assert working.helpers_unfinished(folder, ID) == 3


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("ident", [None, "not-an-id", "dddddddd-cccc-4ccc-8ccc-cccccccccccc"])
def test_a_session_with_no_helpers_has_none_at_work(tmp_path, ident):
    folder = lay(tmp_path, {"1": [ASKED]})
    assert working.helpers_unfinished(folder, ident) == 0 and working.helpers_unfinished("/nowhere/at/all", ID) == 0
