"""Whether a session's turn is over, from the end of its transcript (bernstein's trial of 26 December 2026): claude's listing calls a background session busy
while a command of its own runs, long after its turn. The lines are invented, in the form that Claude Code writes."""

import json

import pytest

from bernstein import context

ID = "aaaaaaaa-0000-4000-8000-000000000000"
ASKED = {"type": "user", "message": {"role": "user", "content": "private words"}}
CALLED = {"type": "assistant", "message": {"stop_reason": "tool_use", "content": [{"type": "tool_use", "name": "Bash"}]}}
ANSWERED = {"type": "user", "message": {"role": "user", "content": [{"type": "tool_result", "content": "x"}]}}
ENDED = {"type": "assistant", "message": {"stop_reason": "end_turn", "content": [{"type": "text", "text": "private words"}]}}
CUT = {"type": "assistant", "message": {"stop_reason": "stop_sequence", "model": "<synthetic>", "content": [{"type": "text", "text": "an error"}]}}
TOOK = {"type": "system", "subtype": "turn_duration", "durationMs": 5}
OTHER = [{"type": "last-prompt", "lastPrompt": 'the words "user" and "assistant"'}, {"type": "queue-operation"}, "assistant"]


def over(folder, lines, end="\n"):
    (folder / "-invented").mkdir(exist_ok=True)
    (folder / "-invented" / f"{ID}.jsonl").write_text("\n".join(json.dumps(line) for line in lines) + end, encoding="utf-8")
    return context.turn_over(str(folder), ID, block=64)


@pytest.mark.parametrize("lines, said", [
    ([ASKED, ENDED], True), ([ASKED, CALLED, ANSWERED, ENDED, TOOK], True), ([ASKED, ENDED, TOOK, *OTHER], True), ([ASKED, CUT], True),
    ([ASKED, ENDED, dict(CALLED, isSidechain=True)], True),
    ([ASKED, ENDED, ASKED], False), ([ASKED, CALLED], False), ([ASKED, ENDED, ASKED, CALLED, ANSWERED], False), ([ASKED, {"type": "assistant"}], False),
    (OTHER, None), ([], None),
])
def test_a_turn_is_over_where_the_last_line_of_the_talk_is_a_reply_that_ends_it(tmp_path, lines, said):
    assert over(tmp_path, lines) is said


def queued(what):
    return {"type": "queue-operation", "operation": what, "content": "private words"}


IN, OUT, TAKEN = queued("enqueue"), queued("dequeue"), queued("remove")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("lines", [
    [ASKED, ENDED, IN], [ASKED, ENDED, TOOK, IN, OUT],                                  # a message waits, or is given out and its line is yet to come
    [ASKED, CALLED, IN, ANSWERED, ENDED], [ASKED, IN, IN, OUT, ASKED, ENDED], [IN]])    # one that came in the turn waits for its end
def test_a_turn_is_not_over_while_a_message_waits_in_the_queue(tmp_path, lines):
    """Claude Code writes an `enqueue` for each message that comes in a turn, and one `dequeue` or `remove` once it is given to the session."""
    assert over(tmp_path, lines) is False


@pytest.mark.parametrize("lines", [
    [IN, OUT, ASKED, ENDED], [ASKED, IN, TAKEN, CALLED, ANSWERED, ENDED], [ASKED, ENDED, IN, TAKEN], [IN, OUT, ASKED, ENDED, IN, OUT, ASKED, ENDED, TOOK],
    [IN, IN, OUT, ASKED, ENDED, OUT, ASKED, ENDED], [ASKED, ENDED, queued("another")], [ASKED, ENDED, queued(None)]])
def test_it_is_over_once_every_message_was_given_to_the_session(tmp_path, lines):
    assert over(tmp_path, lines) is True


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_queue_is_followed_back_only_so_far(tmp_path, monkeypatch):
    monkeypatch.setattr(context, "QUEUE_BACK", 500)
    far = [{"type": "progress", "words": "x" * 80}] * 10
    assert over(tmp_path, [IN, *far, ASKED, ENDED]) is True and over(tmp_path, [IN, ASKED, ENDED]) is False


def test_a_line_that_is_being_written_is_a_turn_that_goes_on(tmp_path):
    assert over(tmp_path, [ASKED, ENDED, ASKED], end="") is False
    assert over(tmp_path, [ASKED, ENDED], end='\n{"type": "user", "mess') is False
    assert over(tmp_path, [ASKED, ENDED], end='\n{"parentUuid": "x", "ty') is False       # cut short before it says whose it is


@pytest.mark.parametrize("ident", [None, "../x", "bbbbbbbb-0000-4000-8000-000000000000"])
def test_it_is_not_known_without_the_one_transcript(tmp_path, ident):
    over(tmp_path, [ASKED, ENDED])
    assert context.turn_over(str(tmp_path), ident) is None


def test_it_is_not_known_where_there_are_two_or_it_cannot_be_read(tmp_path):
    over(tmp_path, [ASKED, ENDED])
    path = tmp_path / "-invented" / f"{ID}.jsonl"
    path.chmod(0)
    assert context.turn_over(str(tmp_path), ID) is None
    path.chmod(0o600)
    (tmp_path / "-second").mkdir()
    (tmp_path / "-second" / f"{ID}.jsonl").write_text("{}\n", encoding="utf-8")
    assert context.turn_over(str(tmp_path), ID) is None
