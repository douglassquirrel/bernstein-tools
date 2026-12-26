"""Whether a session's turn is over, from the end of its transcript (bernstein's trial of 26 December 2026): claude's listing calls a background session busy
while a command of its own runs, long after its turn. The lines are invented, in the form that Claude Code writes."""

import json
import os
import time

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


def by_hand(text, **more):
    return {"type": "user", "message": {"role": "user", "content": text}, **more}


CUT_OFF = {"type": "user", "message": {"content": [{"type": "text", "text": "[Request interrupted by user]"}]}}
AT_TOOL = {"type": "user", "message": {"content": [{"type": "text", "text": "[Request interrupted by user for tool use]"}]}}
COST = [by_hand("<local-command-caveat>x</local-command-caveat>", isMeta=True), by_hand("<command-name>/cost</command-name>"),
        by_hand("<local-command-stdout>private words</local-command-stdout>")]
COMPACT = [COST[0], by_hand("<command-name>/compact</command-name>"), COST[2]]
SUMMARY = by_hand("private words", isCompactSummary=True)
NOTICE = by_hand("<task-notification>x</task-notification>", origin={"kind": "task-notification"})
REQUEST = {"type": "api-request", "words": "x"}
REMINDER = by_hand("<system-reminder>x</system-reminder>", isMeta=True)
TIMER = by_hand("private words", isMeta=True)           # a prompt that a timer gives
BEFORE = [ASKED, REQUEST, ENDED]
# The orders of lines at the end of a transcript (gardener's reading of 26 December 2026): the lines after BEFORE, whether the turn is over 30 seconds after the
# last was written, and 90 seconds after. The forms are those counted in the real transcripts of that day.
ORDERS = {
    "nothing more": ([], True, True),
    "a prompt with its request": ([ASKED, REQUEST], False, False),
    "a tool at work": ([ASKED, REQUEST, CALLED], False, False),
    "a message in the queue": ([IN], False, True),
    "a message given out": ([IN, OUT], False, False),
    "a notice": ([REMINDER, NOTICE], False, True),
    "two notices let lie": ([REMINDER, NOTICE, REMINDER, NOTICE], False, True),
    "a notice and its request": ([REMINDER, NOTICE, REQUEST], False, False),
    "a prompt, its request, a notice": ([ASKED, REQUEST, REMINDER, NOTICE], False, False),
    "a timer's prompt, its request, a notice": ([TIMER, REQUEST, REMINDER, NOTICE], False, False),
    "a timer's prompt, a notice": ([TIMER, REMINDER, NOTICE], False, False),
    "two reminders, a notice": ([REMINDER, REMINDER, NOTICE], False, False),
    "a notice, its request, a second notice": ([dict(NOTICE, isMeta=True), REQUEST, NOTICE], False, False),
    "interrupted": ([ASKED, REQUEST, CUT_OFF], True, True),
    "interrupted, a message in the queue": ([ASKED, REQUEST, CUT_OFF, IN], False, True),
    "the very words of an interruption, taken up": ([by_hand("[Request interrupted by user]"), REQUEST], False, False),
    "a prompt that begins with them": ([by_hand("[Request interrupted by user] why did you stop?")], False, False),
    "a command of claude's own": (COST, True, True),
    "such a command that makes a request": ([*COST, REQUEST], False, False),
    "a prompt that begins as its output does": ([by_hand("<local-command-stdout>x</local-command-stdout> what is this?")], False, False),
}


AS_YET = {"a timer's prompt, its request, a notice", "a timer's prompt, a notice", "two reminders, a notice", "a notice, its request, a second notice",
          "the very words of an interruption, taken up", "a prompt that begins with them", "such a command that makes a request",
          "a prompt that begins as its output does"}


@pytest.mark.parametrize("lines, soon, later", [pytest.param(*row, id=name, marks=[pytest.mark.xfail(strict=True, reason="waiting for the code")]
                                                             if name in AS_YET else []) for name, row in ORDERS.items()])
def test_the_orders_of_the_last_lines(tmp_path, lines, soon, later):
    over(tmp_path, [*BEFORE, *lines])
    assert (quiet(tmp_path, 30), quiet(tmp_path, 90)) == (soon, later)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_notice_with_no_request_after_it_says_nothing_where_the_transcript_has_no_such_lines_at_all(tmp_path):
    """A version of claude that does not write them would have each turn that a notice begins taken for over."""
    over(tmp_path, [ASKED, ENDED, REMINDER, NOTICE])
    assert (quiet(tmp_path, 30), quiet(tmp_path, 90)) == (False, None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("lines, silent, waits", [([], False, 0), ([IN], True, 1), ([IN, IN], True, 2), ([NOTICE], True, 0), ([IN, OUT, NOTICE, IN], True, 1)])
def test_it_is_told_whether_only_the_silence_says_so_and_how_many_messages_wait(tmp_path, lines, silent, waits):
    over(tmp_path, [*BEFORE, *lines])
    quiet(tmp_path, 90)
    found = context.last_turn(str(tmp_path), ID)
    assert (found.over, found.silent, found.waits) == (True, silent, waits)


@pytest.mark.parametrize("lines", [
    [ASKED, CUT_OFF], [ASKED, CALLED, ANSWERED, AT_TOOL], [ASKED, CUT_OFF, TOOK],                       # interrupted by hand: nothing more comes
    [ASKED, ENDED, *COST], [ASKED, ENDED, *COST, *COST], [ASKED, CUT_OFF, *COST],                       # a command of claude's own is no turn
    [ASKED, ENDED, SUMMARY, *COMPACT]])                                                                 # compacted by hand
def test_a_turn_that_was_interrupted_and_what_a_command_of_claude_s_own_writes_leave_it_over(tmp_path, lines):
    assert over(tmp_path, lines) is True


@pytest.mark.parametrize("lines", [
    [ASKED, CUT_OFF, ASKED], [ASKED, CUT_OFF, IN], [ASKED, *COST], [ASKED, CALLED, ANSWERED, *COST], [ASKED, ENDED, COST[1]], [ASKED, ENDED, *COST, ASKED],
    [ASKED, ENDED, SUMMARY], [ASKED, ENDED, SUMMARY, *COST],                                            # compacted by itself, in a turn that goes on
    [ASKED, ENDED, by_hand("words with [Request interrupted by user] in them")]])
def test_but_not_where_a_turn_has_begun_or_goes_on(tmp_path, lines):
    assert over(tmp_path, lines) is False


def quiet(folder, seconds):
    """The transcript was last written so many seconds ago."""
    path = folder / "-invented" / f"{ID}.jsonl"
    when = time.time() - seconds
    os.utime(path, (when, when))
    return context.turn_over(str(folder), ID, block=64)


def test_a_notice_that_claude_never_takes_up_begins_no_turn(tmp_path):
    """After a helper's end a second entry may open that no request follows (seen on 26 December 2026)."""
    over(tmp_path, [ASKED, REQUEST, ENDED, IN, OUT, TOOK, REMINDER, NOTICE])
    assert (quiet(tmp_path, 30), quiet(tmp_path, 90)) == (False, True)


def test_a_message_that_is_never_given_out_begins_none_either(tmp_path):
    """The notice that a helper's own command has ended may stay in the queue once the helper is over (seen on 26 December 2026)."""
    over(tmp_path, [ASKED, IN, IN, OUT, ASKED, REQUEST, ENDED, OUT, TOOK, NOTICE, IN])
    assert (quiet(tmp_path, 30), quiet(tmp_path, 90)) == (False, True)


@pytest.mark.parametrize("lines", [[ASKED, ENDED, NOTICE, REQUEST], [ASKED, ENDED, ASKED], [ASKED, CALLED, NOTICE], [ASKED, CALLED, IN], [ASKED, ENDED, IN, OUT]])
def test_one_that_it_has_taken_up_does_and_so_does_any_other_entry_however_long_ago(tmp_path, lines):
    over(tmp_path, lines)
    assert quiet(tmp_path, 9000) is False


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
