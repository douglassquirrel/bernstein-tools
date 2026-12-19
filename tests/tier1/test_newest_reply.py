"""Reading the newest reply of a transcript (`newest_reply`, `stamp`): what `reply_of` and `conduct watch` read the model,
the effort, the time and the end of a reply from. These guard the reading itself, which stays (PLAN.md, "The context figure
from `session-check context`", Settled 210) when the reading of the context figure goes to lobster-tools. Written before
that code goes, as characterisation of code that already works; every transcript is invented."""

import json
import os
import pathlib

import pytest

from bernstein import context

PRIVATE = "private words that must never leave the transcript"


def reply(marker, when="2026-10-18T09:30:07.123Z", side=False, **more):
    line = {"type": "assistant", "isSidechain": side, "timestamp": when, "marker": marker,
            "message": {"model": "invented-model", "content": [{"type": "text", "text": PRIVATE}]}}
    line.update(more)
    return line


def said():
    return {"type": "user", "isSidechain": False, "timestamp": "2026-10-18T09:29:00.000Z",
            "message": {"role": "user", "content": "hello " + PRIVATE}}


def write(tmp_path, lines, end="\n", name="t.jsonl"):
    path = str(tmp_path / name)
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in lines)
                + (end if lines else ""))
    return path


def newest(path, **more):
    row = context.newest_reply(path, **more)
    return None if row is None else row["marker"]


def test_the_newest_reply_is_the_last_reply_and_lines_after_it_that_are_not_replies_do_not_hide_it(tmp_path):
    path = write(tmp_path, [said(), reply("old", "2026-10-18T09:00:00.000Z"), said(), reply("new"), said(),
                            {"type": "custom-title", "title": PRIVATE}, {"type": "last-prompt"}, ["a list"], 7,
                            "not json at all {", ""])
    assert newest(path) == "new"


def test_a_sub_agent_s_reply_is_passed_over(tmp_path):
    assert newest(write(tmp_path, [reply("own"), reply("agent's", side=True)])) == "own"


def test_a_last_line_the_app_is_half_way_through_writing_is_passed_over(tmp_path):
    half = json.dumps(reply("half"))[:60]
    assert newest(write(tmp_path, [reply("whole"), half], end="")) == "whole"


def test_a_last_line_with_no_line_end_is_read_when_it_is_whole(tmp_path):
    assert newest(write(tmp_path, [reply("first"), reply("second")], end="")) == "second"


def test_a_line_that_is_not_utf_8_is_passed_over(tmp_path):
    path = write(tmp_path, [reply("fine")])
    with open(path, "ab") as f:
        f.write(b'{"type": "assistant", "bad": "\xff\xfe"}\n')
    assert newest(path) == "fine"


@pytest.mark.parametrize("lines", [
    [],
    [said()],
    [said(), {"type": "custom-title", "title": "assistant"}],
    ["not json", "assistant but not json"],
    [reply("agent", side=True)],
])
def test_a_transcript_with_no_reply_yet_has_no_newest_reply(tmp_path, lines):
    assert newest(write(tmp_path, lines)) is None


@pytest.mark.parametrize("block", [1, 7, 64, 1000, 4096])
def test_a_transcript_longer_than_one_block_is_read_from_its_end_backwards(tmp_path, block):
    long_line = {"type": "api-request-blob", "blob": "x" * 5000 + " assistant é"}
    lines = [reply(f"r{n}", f"2026-10-18T09:00:{n:02d}.000Z") for n in range(40)]
    path = write(tmp_path, lines + [reply("last"), long_line, said(), {"type": "user", "text": "é" * 300}])
    assert newest(path, block=block) == "last"


def test_only_the_end_of_a_long_transcript_is_read(tmp_path, monkeypatch):
    path = write(tmp_path, [reply(f"r{n}") for n in range(200)] + [reply("last")])
    size, read = os.path.getsize(path), []
    real = open

    class Reader:
        def __init__(self, f):
            self.f = f

        def read(self, n=-1):
            read.append(n)
            return self.f.read(n)

        def __getattr__(self, name):
            return getattr(self.f, name)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.f.close()

    def counting(file, mode="r", *args, **more):
        f = real(file, mode, *args, **more)
        if str(file) == path:
            assert mode == "rb"                                 # opened for reading, never for writing
            return Reader(f)
        return f

    monkeypatch.setattr("builtins.open", counting)
    assert newest(path, block=2048) == "last"
    assert read and all(0 < n <= 2048 for n in read) and sum(read) < size / 10


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_a_transcript_that_cannot_be_opened_is_an_oserror_for_the_caller_to_meet(tmp_path):
    path = write(tmp_path, [reply("x")])
    os.chmod(path, 0)
    try:
        with pytest.raises(OSError):
            context.newest_reply(path)
    finally:
        os.chmod(path, 0o600)


def test_the_transcript_is_only_read_never_changed_and_nothing_is_made(tmp_path):
    path = write(tmp_path, [said(), reply("a"), said(), reply("b"), "half a li"], end="")
    before = os.stat(path), pathlib.Path(path).read_bytes(), sorted(os.listdir(tmp_path))
    assert newest(path) == "b"
    assert (os.stat(path), pathlib.Path(path).read_bytes(), sorted(os.listdir(tmp_path))) == before


@pytest.mark.parametrize("when, stamped", [
    ("2026-10-18T09:30:07.123Z", "2026-10-18T09:30:07Z"),
    ("2026-10-18T09:30:07Z", "2026-10-18T09:30:07Z"),
    ("2026-10-18T09:30:07.9Z", "2026-10-18T09:30:07Z"),
    (None, None), (7, None), (1794401892175, None), ("yesterday", None), ("2026-10-18 09:30:07", None),
    ("2026-13-45T09:30:07.123Z", None), ("", None), (["a"], None),
])
def test_a_transcript_s_time_is_lobster_mail_s_stamp_to_the_second_or_not_known(when, stamped):
    assert context.stamp(when) == stamped


# --- keep-warm turns (Request 94): a timer's "Keep-warm check" prompt and the reply to it are looked past ---

WARM = "Keep-warm check (set at an invented notice). Look back over this conversation; use no tool to decide."


def warm(text=WARM, parts=False):
    content = [{"type": "text", "text": text}] if parts else text
    return {"type": "user", "isSidechain": False, "isMeta": True, "promptSource": "system",
            "timestamp": "2026-10-18T09:37:00.000Z", "message": {"role": "user", "content": content}}


def tool_back():
    return {"type": "user", "isSidechain": False, "timestamp": "2026-10-18T09:30:05.000Z",
            "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("block", [1, 64, 4096])
def test_the_reply_to_a_keep_warm_prompt_is_not_the_newest_reply(tmp_path, block):
    path = write(tmp_path, [said(), reply("real", "2026-10-18T09:30:00.000Z"), warm(),
                            reply("warm", "2026-10-18T09:37:02.000Z")])
    assert newest(path, block=block) == "real"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_any_number_of_keep_warm_turns_are_looked_past(tmp_path):
    turns = [x for n in range(5) for x in (warm(), reply(f"warm{n}"))]
    assert newest(write(tmp_path, [said(), reply("real")] + turns)) == "real"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_keep_warm_turn_that_calls_a_tool_is_looked_past_whole(tmp_path):
    turn = [warm(), reply("warm one"), tool_back(), reply("warm two")]
    assert newest(write(tmp_path, [said(), reply("real")] + turn)) == "real"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_keep_warm_prompt_given_as_a_list_of_text_parts_is_looked_past_too(tmp_path):
    assert newest(write(tmp_path, [said(), reply("real"), warm(parts=True), reply("warm")])) == "real"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_transcript_of_nothing_but_keep_warm_turns_has_no_newest_reply(tmp_path):
    assert newest(write(tmp_path, [warm(), reply("warm"), warm(), reply("warm again")])) is None


def test_a_real_prompt_after_keep_warm_turns_makes_the_reply_to_it_the_newest(tmp_path):
    path = write(tmp_path, [said(), reply("real"), warm(), reply("warm"), said(), reply("answer")])
    assert newest(path) == "answer"


def test_a_reply_after_a_tool_result_is_the_newest_reply_of_its_turn(tmp_path):
    assert newest(write(tmp_path, [said(), reply("first"), tool_back(), reply("second")])) == "second"


@pytest.mark.parametrize("words", ["Please explain the Keep-warm check", "keep-warm check", " Keep-warm check x"])
def test_only_a_prompt_that_starts_with_the_words_is_a_keep_warm_prompt(tmp_path, words):
    prompt = said()
    prompt["message"]["content"] = words
    assert newest(write(tmp_path, [prompt, reply("answer")])) == "answer"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reply_whose_turn_began_farther_back_than_the_reach_is_taken_as_real(tmp_path):
    big = [reply(f"step{n}") for n in range(30)]
    path = write(tmp_path, [warm()] + big)
    assert newest(path, reach=1000) == "step29"
    assert newest(path) is None
