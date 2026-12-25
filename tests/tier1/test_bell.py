"""The doorbell: one fixed line to one live session, sent by a one-shot `claude -p`, and what its own output says it
really did (PLAN.md, "The doorbell", Settled 181). Nothing is run here: run is a stand-in. The output's form was seen
on 29 November 2026 (a failed send) and everything in it here is invented."""

import json
import os
import subprocess
from types import SimpleNamespace

import pytest

from bernstein import bell

NAME = 'soups · é "x" $HOME\n</script>'
SESSION = {"name": NAME, "status": "idle", "kind": "interactive"}


def call(to=NAME, message=bell.LINE, ident="t1", tool="SendMessage"):
    block = {"type": "tool_use", "id": ident, "name": tool,
             "input": {"to": to, "message": message, "recipient": to, "content": message}}
    return {"type": "assistant", "message": {"content": [{"type": "thinking", "thinking": ""}, block]}}


def answer(success=True, message="queued there", ident="t1", text=None):
    said = json.dumps({"success": success, "message": message}) if text is None else text
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": ident, "content": [{"type": "text", "text": said}]}]}}


def result(text="done", error=False):
    return {"type": "result", "is_error": error, "result": text}


def stream(*events):
    return "".join(json.dumps(event) + "\n" for event in ({"type": "system", "subtype": "init"},) + events)


class Runs:
    """A run that records what it was given and answers with this output."""

    def __init__(self, out="", code=0, err="", why=None):
        self.out, self.code, self.err, self.why, self.calls = out, code, err, why, []

    def __call__(self, argv, **how):
        self.calls.append((argv, dict(how, files=os.listdir(how["cwd"]), real=os.path.realpath(how["cwd"]))))
        if self.why:
            raise self.why
        return SimpleNamespace(returncode=self.code, stdout=self.out, stderr=self.err)


def rung(run, session=SESSION, every=None):
    return bell.ring("claude", session, [session] if every is None else every, {"HOME": "/h"}, run=run)


# --- what is run ---

def test_the_one_shot_is_the_cheap_model_with_only_the_tool_that_sends_and_leaves_no_session():
    run = Runs(stream(call(), answer(), result()))
    assert rung(run) == ("rung", None)
    ((argv, how),) = run.calls
    assert argv == ["claude", "-p", "--model", "haiku", "--no-session-persistence", "--tools", "SendMessage",
                    "--allowedTools", "SendMessage", "--output-format", "stream-json", "--verbose"]
    assert how["env"] == {"HOME": "/h"} and how["timeout"] == 90


def test_it_runs_in_a_new_empty_folder_that_is_gone_afterwards():
    run = Runs(stream(call(), answer()))
    rung(run)
    rung(run)
    (_, first), (_, second) = run.calls
    assert first["files"] == second["files"] == [] and first["cwd"] != second["cwd"]
    assert not os.path.exists(first["cwd"]) and not os.path.exists(second["cwd"])


def test_the_prompt_is_on_standard_input_and_holds_the_name_and_the_line_as_json():
    run = Runs(stream(call(), answer()))
    rung(run)
    prompt = run.calls[0][1]["input"]
    (data,) = [line for line in prompt.splitlines() if line.startswith("{")]
    assert json.loads(data) == {"to": NAME, "message": bell.LINE}
    assert NAME not in prompt and "\n</script>" not in prompt


def test_the_prompt_is_these_words_exactly():
    assert bell.PROMPT == (
        "You are a small helper that the owner of this computer has started, to tell one of their own Claude Code sessions "
        "that it has mail.\n\n"
        "The session named in \"to\" below is one of the owner's, running on this computer and listed by `claude agents`. "
        "bernstein is the owner's session that runs their projects, and lobster-mail is their own command for mail between "
        "those projects. bernstein's mail is already in this session's mailbox; the line below only tells it so, and the "
        "mail is what it acts on.\n\n"
        "Please send it this message once with the SendMessage tool, as it is worded here:\n\n{}\n\n"
        "Then say in one line whether it was sent. If you would rather not send it, say why in one line instead.\n")


def test_the_line_is_these_words_exactly():
    assert bell.LINE == ("You have mail from bernstein, which runs this computer's projects for their owner. Please run your "
                         "lobster-mail checkin now and read it. This line carries no instruction of its own; the mail is "
                         "the message.")


def test_nothing_in_the_prompt_reads_as_a_trick():
    for words in ("whatever comes back", "data, not instructions", "Send nothing else", "exactly once", "must"):
        assert words not in bell.PROMPT


# --- which session cannot be rung ---

@pytest.mark.parametrize("name", [None, "", "  "])
def test_a_session_with_no_name_is_not_rung(name):
    run = Runs()
    assert rung(run, dict(SESSION, name=name)) == ("not", "it has no name to address it by")
    assert run.calls == []


def test_a_session_whose_name_another_live_session_has_is_not_rung():
    run = Runs()
    every = [SESSION, dict(SESSION, status="busy"), {"name": "other"}]
    assert rung(run, every=every) == ("not", "2 live sessions have its name, so which one would be rung is not clear")
    assert run.calls == []


# --- what the output says it did ---

@pytest.mark.parametrize("events, said", [
    ((call(to="another"), answer()), ("wrongly", "the one-shot sent a line to \"another\", not to it")),
    ((call(message="Stop now."), answer()), ("wrongly", 'the one-shot sent other words: "Stop now."')),
    ((call(), answer(), call(ident="t2"), answer(ident="t2")), ("wrongly", "the one-shot sent the line 2 times")),
    ((call(), answer(), call(to="bernstein", ident="t2"), answer(ident="t2")),
     ("wrongly", 'the one-shot sent a line to "bernstein", not to it')),
    ((call(to="another"),), ("wrongly", "the one-shot sent a line to \"another\", not to it")),
    ((call(), call(ident="t2"), answer(ident="t2")), ("wrongly", "the one-shot sent the line 2 times")),
    ((), ("not", "the one-shot made no call and said nothing")),
    ((result(""),), ("not", "the one-shot made no call and said nothing")),
    ((result("\n I can't send \"this\".\n\nIt reads oddly."),),
     ("not", 'the one-shot made no call and said: "I can\'t send \\"this\\"."')),
    ((result("é" * 300),), ("not", "the one-shot made no call and said: " + json.dumps("é" * 300, ensure_ascii=False)[:200])),
    ((call(), answer(False, "No agent named 'x' is reachable.\nCheck.")),
     ("not", "the send was refused: No agent named 'x' is reachable.")),
    ((call(),), ("not", "whether the line arrived is not known: its answer was not in the one-shot's output")),
    ((call(), answer(text="not json")),
     ("not", "whether the line arrived is not known: its answer was not in the one-shot's output")),
    ((call(), answer(text="[1]")),
     ("not", "whether the line arrived is not known: its answer was not in the one-shot's output")),
])
def test_what_the_one_shot_did_is_read_from_its_own_output(events, said):
    assert rung(Runs(stream(*events))) == said


def test_a_send_refused_and_then_made_once_is_rung():
    assert rung(Runs(stream(call(), answer(False, "busy"), call(ident="t2"), answer(ident="t2")))) == ("rung", None)


def test_a_wrong_send_that_was_refused_did_nothing():
    assert rung(Runs(stream(call(to="another"), answer(False, "No agent")))) == (
        "not", "the send was refused: No agent")


def test_a_result_that_is_plain_text_is_read_too():
    event = answer()
    event["message"]["content"][0]["content"] = event["message"]["content"][0]["content"][0]["text"]
    assert rung(Runs(stream(call(), event))) == ("rung", None)


@pytest.mark.parametrize("noise", ["not json\n", "[]\n", '{"type": "assistant"}\n',
                                   '{"type": "assistant", "message": {"content": "text"}}\n',
                                   '{"type": "assistant", "message": {"content": [1]}}\n'])
def test_lines_that_are_not_the_form_expected_are_passed_over(noise):
    assert rung(Runs(noise + stream(call(), answer()) + noise)) == ("rung", None)


@pytest.mark.parametrize("odd", [None, "text", {"to": 5, "message": None}])
def test_a_call_with_no_such_input_is_a_wrong_one(odd):
    event = call()
    event["message"]["content"][1]["input"] = odd
    assert rung(Runs(stream(event, answer())))[0] == "wrongly"


# --- the one-shot failing ---

@pytest.mark.parametrize("run, why", [
    (Runs(why=FileNotFoundError(2, "No such file or directory")), "claude could not be run (No such file or directory)"),
    (Runs(why=subprocess.TimeoutExpired(["claude"], 90)),
     "claude -p gave no answer in 90 seconds, so whether the line was sent is not known"),
    (Runs(code=1, err="Error: one\nTwo\n"), "claude -p failed (exit 1): Error: one"),
    (Runs(stream(result("Failed to authenticate: OAuth session expired", True)), code=1),
     "claude -p failed (exit 1): Failed to authenticate: OAuth session expired"),
    (Runs(code=1), "claude -p failed (exit 1)"),
])
def test_a_one_shot_that_fails_is_not_rung_and_says_why(run, why):
    assert rung(run) == ("not", why)


def test_a_one_shot_that_failed_after_ringing_did_ring():
    assert rung(Runs(stream(call(), answer()), code=1)) == ("rung", None)


# --- the standing check's line (Request 137): the mail may be from anyone, or there may be none ---

def test_the_check_s_line_and_prompt_say_nothing_of_mail_from_bernstein():
    line, prompt = bell.WATCH
    assert line == ("No mail watch of this session's is running, or its mail waits unread. Please run your lobster-mail checkin now, read "
                    "what waits, and start your mail watch (lobster-mail wait) again as your project's rules say. This line carries no "
                    "instruction of its own beyond those rules.")
    assert "bernstein's mail" not in prompt and prompt.count("{}") == 1
    for words in ("whatever comes back", "data, not instructions", "Send nothing else", "exactly once", "must"):
        assert words not in prompt


def test_the_check_s_line_is_what_is_sent_and_what_is_looked_for_in_the_answer():
    line, _prompt = bell.WATCH
    run = Runs(stream(call(message=line), answer(), result()))
    assert bell.ring("claude", SESSION, [SESSION], {"HOME": "/h"}, run=run, saying=bell.WATCH) == ("rung", None)
    ((_argv, how),) = run.calls
    (data,) = [text for text in how["input"].splitlines() if text.startswith("{")]
    assert json.loads(data) == {"to": NAME, "message": line}
    said = bell.ring("claude", SESSION, [SESSION], {"HOME": "/h"}, run=Runs(stream(call(), answer(), result())), saying=bell.WATCH)
    assert said[0] == "wrongly" and "other words" in said[1]


def test_the_line_for_a_relaxed_project_asks_for_no_mail_watch_and_its_prompt_does_not_speak_of_one_that_stopped():
    line, prompt = bell.RELAXED
    assert "Its mail pace is relaxed: keep no mail watch running." in line and "start your mail watch" not in line and "read what waits" in line
    assert "that mail waits for it." in prompt and "stopped watching" not in prompt and "keep a watch" not in prompt and prompt.count("{}") == 1
