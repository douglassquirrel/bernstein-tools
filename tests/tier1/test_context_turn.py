"""Whether a session's newest reply is the answer to a keep-warm prompt (Request 107, PLAN.md question 159): `context.turn_of` reads a
session's transcript from the end and says whether its last reply belongs to a turn nobody needs to read (`passed_over`, by the rule
`newest_reply` already uses) and which reply is the newest real one (`real`, its `uuid`). Every transcript here is invented."""

import json
import os

import pytest

from bernstein import context

CLI = "11111111-1111-4111-8111-111111111111"
WARM = "Keep-warm check (set at an invented notice). Look back over this conversation; use no tool to decide."
PRIVATE = "private words that must never leave the transcript"



def reply(uuid, text="Shall I build it?", side=False):
    return {"type": "assistant", "isSidechain": side, "uuid": uuid, "timestamp": "2026-10-18T09:30:07.123Z",
            "message": {"model": "invented-model", "content": [{"type": "text", "text": text}]}}


def prompt(text=PRIVATE):
    return {"type": "user", "isSidechain": False, "timestamp": "2026-10-18T09:29:00.000Z",
            "message": {"role": "user", "content": text}}


def folder(tmp_path, *lines, end="\n"):
    """The folder of transcripts (one project folder inside it) with one transcript of those lines."""
    inner = tmp_path / "transcripts" / "-invented-folder"
    inner.mkdir(parents=True, exist_ok=True)
    (inner / (CLI + ".jsonl")).write_text("\n".join(x if isinstance(x, str) else json.dumps(x) for x in lines) + (end if lines else ""),
                                          encoding="utf-8")
    return str(tmp_path / "transcripts")


def turn(tmp_path, *lines, **more):
    return context.turn_of(folder(tmp_path, *lines, **more), CLI)


def test_a_question_then_one_keep_warm_turn_is_passed_over_and_the_question_is_the_real_reply(tmp_path):
    assert turn(tmp_path, prompt(), reply("u-1"), prompt(WARM), reply("u-2", "warm")) == {"passed_over": True, "real": "u-1"}


def test_a_question_then_four_keep_warm_turns_is_still_the_question(tmp_path):
    lines = [prompt(), reply("u-1")]
    for n in range(4):
        lines += [prompt(WARM), reply(f"w-{n}", "warm")]
    assert turn(tmp_path, *lines) == {"passed_over": True, "real": "u-1"}


def test_a_real_reply_after_a_keep_warm_turn_is_the_real_one_and_nothing_is_passed_over(tmp_path):
    lines = [prompt(), reply("u-1"), prompt(WARM), reply("u-2", "warm"), prompt(), reply("u-3", "Built it.")]
    assert turn(tmp_path, *lines) == {"passed_over": False, "real": "u-3"}


def test_a_real_reply_that_says_warm_among_other_words_is_real(tmp_path):
    assert turn(tmp_path, prompt(), reply("u-1", "The tea is warm, and the soup too.")) == {"passed_over": False, "real": "u-1"}


def test_a_keep_warm_turn_is_the_whole_of_the_transcript_so_there_is_no_real_reply(tmp_path):
    assert turn(tmp_path, prompt(WARM), reply("w-1", "warm")) == {"passed_over": True, "real": None}


def test_a_sub_agent_s_reply_after_the_last_reply_is_not_the_last_reply(tmp_path):
    lines = [prompt(), reply("u-1"), reply("agent", "other", side=True)]
    assert turn(tmp_path, *lines) == {"passed_over": False, "real": "u-1"}


def test_a_half_written_last_line_is_not_read_so_the_reply_before_it_is_the_last(tmp_path):
    half = json.dumps(reply("u-3", "warm"))[:50]
    assert turn(tmp_path, prompt(), reply("u-1"), prompt(WARM), half, end="") == {"passed_over": False, "real": "u-1"}


def test_a_transcript_that_cannot_be_found_or_is_not_one_gives_none(tmp_path):
    assert context.turn_of(str(tmp_path / "nowhere"), CLI) is None
    assert context.turn_of(folder(tmp_path, prompt(), reply("u-1")), "not-an-id") is None
    assert context.turn_of(folder(tmp_path, prompt(), reply("u-1")), None) is None


def test_two_transcripts_of_the_same_name_give_none(tmp_path):
    root = folder(tmp_path, prompt(), reply("u-1"))
    other = tmp_path / "transcripts" / "-another-folder"
    other.mkdir()
    (other / (CLI + ".jsonl")).write_text("{}\n", encoding="utf-8")
    assert context.turn_of(root, CLI) is None


def test_a_reply_with_no_uuid_has_no_real_id_but_is_still_told_apart(tmp_path):
    bare = reply("x")
    del bare["uuid"]
    assert turn(tmp_path, prompt(), bare) == {"passed_over": False, "real": None}


@pytest.mark.parametrize("which", ["unreadable"])
def test_a_transcript_that_cannot_be_read_gives_none(tmp_path, which):
    root = folder(tmp_path, prompt(), reply("u-1"))
    os.chmod(os.path.join(root, "-invented-folder", CLI + ".jsonl"), 0)
    try:
        assert context.turn_of(root, CLI) is None
    finally:
        os.chmod(os.path.join(root, "-invented-folder", CLI + ".jsonl"), 0o644)


def test_a_transcript_with_no_reply_yet_has_nothing_passed_over_and_no_real_reply(tmp_path):
    assert turn(tmp_path, prompt()) == {"passed_over": False, "real": None}
