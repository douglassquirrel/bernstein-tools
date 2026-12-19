import json
import os

import pytest

from bernstein import context

SID = "local_11111111-1111-4111-8111-111111111111"
CLI = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
OTHER = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
PRIVATE = "private words that must never leave the transcript"


def reply(figures=(10, 2000, 30000), when="2026-10-18T09:30:07.123Z", side=False, **more):
    """One reply as a transcript holds it (invented): the fields that are read, and words that must not be."""
    usage = dict(zip(("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"), figures))
    usage.update(output_tokens=77, service_tier="standard")
    line = {"type": "assistant", "isSidechain": side, "timestamp": when, "uuid": "u-1",
            "message": {"model": "invented-model", "content": [{"type": "text", "text": PRIVATE}], "usage": usage}}
    line.update(more)
    return line


def said(text="hello"):
    return {"type": "user", "isSidechain": False, "timestamp": "2026-10-18T09:29:00.000Z",
            "message": {"role": "user", "content": text + " " + PRIVATE}}


def world(tmp_path, lines, cli=CLI, sid=SID, store="store", transcripts="projects", folder="-p-recipes-tools",
          end="\n"):
    """An invented store with one session's entry, and its transcript: (store, transcripts, the transcript)."""
    store, transcripts = str(tmp_path / store), str(tmp_path / transcripts)
    os.makedirs(os.path.join(store, "acct", "org"))
    with open(os.path.join(store, "acct", "org", sid + ".json"), "w", encoding="utf-8") as f:
        json.dump({"sessionId": sid, "cliSessionId": cli, "cwd": "/p/recipes-tools", "title": PRIVATE}, f)
    os.makedirs(os.path.join(transcripts, folder))
    path = os.path.join(transcripts, folder, CLI + ".jsonl")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False) for x in lines)
                + (end if lines else ""))
    return store, transcripts, path


# --- the model, effort and time of a live session's newest reply (Request 28) ---

NOT_KNOWN = {"model": None, "effort": None, "last_reply": None}


def test_the_newest_reply_of_a_transcript_named_by_its_id_gives_the_model_the_effort_and_its_time(tmp_path):
    _store, transcripts, _path = world(tmp_path, [
        reply(when="2026-10-18T09:00:00.000Z", effort="low"), said(),
        reply(when="2026-10-18T09:30:07.123Z", effort="xhigh", perTurnEffort="max", requestedModel="another"),
        said("after"), {"type": "last-prompt"}])
    assert context.reply_of(transcripts, CLI) == {"model": "invented-model", "effort": "xhigh",
                                                  "last_reply": "2026-10-18T09:30:07Z"}


def test_a_sub_agent_s_reply_is_not_the_session_s(tmp_path):
    _store, transcripts, _path = world(tmp_path, [
        reply(when="2026-10-18T09:00:00.000Z", effort="high"),
        reply(when="2026-10-18T09:50:00.000Z", side=True, effort="low")])
    assert context.reply_of(transcripts, CLI)["last_reply"] == "2026-10-18T09:00:00Z"
    assert context.reply_of(transcripts, CLI)["effort"] == "high"


@pytest.mark.parametrize("change, key", [
    ({"effort": 7}, "effort"), ({"effort": None}, "effort"), ({"effort": ["high"]}, "effort"),
    ({"timestamp": "yesterday"}, "last_reply"), ({"timestamp": 1792315200}, "last_reply"),
    ({"message": {"model": 5}}, "model"), ({"message": {}}, "model"), ({"message": "words"}, "model"),
])
def test_a_fact_the_reply_does_not_hold_as_expected_is_not_known_and_the_others_still_are(tmp_path, change, key):
    line = reply(effort="high")
    line.update(change)
    _store, transcripts, _path = world(tmp_path, [line])
    found = context.reply_of(transcripts, CLI)
    assert found[key] is None
    assert [k for k, v in found.items() if v is None] == [key]


def test_a_reply_with_no_effort_at_all_as_an_older_claude_wrote_it_gives_the_rest(tmp_path):
    _store, transcripts, _path = world(tmp_path, [reply()])
    assert context.reply_of(transcripts, CLI) == {"model": "invented-model", "effort": None,
                                                  "last_reply": "2026-10-18T09:30:07Z"}


@pytest.mark.parametrize("ident", [None, 7, "", "*", "../" + CLI, CLI + "/..", SID, CLI.upper(), "a" * 36,
                                   CLI[:-1] + "?", "[a]aaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"])
def test_an_id_that_is_not_a_transcript_s_name_finds_nothing(tmp_path, ident):
    _store, transcripts, _path = world(tmp_path, [reply(effort="high")])
    assert context.reply_of(transcripts, ident) == NOT_KNOWN


def test_no_transcript_two_transcripts_one_with_no_reply_and_one_that_cannot_be_opened_are_not_known(tmp_path):
    _store, transcripts, _path = world(tmp_path, [said()])
    assert context.reply_of(transcripts, CLI) == NOT_KNOWN                 # no reply yet
    assert context.reply_of(transcripts, OTHER) == NOT_KNOWN               # no transcript
    assert context.reply_of(str(tmp_path / "nowhere"), CLI) == NOT_KNOWN
    os.makedirs(os.path.join(transcripts, "-another-folder"))
    with open(os.path.join(transcripts, "-another-folder", CLI + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps(reply(effort="high")) + "\n")
    assert context.reply_of(transcripts, CLI) == NOT_KNOWN                 # there twice
    os.makedirs(os.path.join(transcripts, "-a-third", OTHER + ".jsonl"))
    assert context.reply_of(transcripts, OTHER) == NOT_KNOWN               # a folder of that name


def test_no_word_of_the_conversation_is_in_what_is_read_and_the_transcript_is_not_changed(tmp_path):
    _store, transcripts, path = world(tmp_path, [said(), reply(effort="high"), said("more")])
    with open(path, "rb") as f:
        before = f.read()
    assert PRIVATE not in json.dumps(context.reply_of(transcripts, CLI))
    with open(path, "rb") as f:
        assert f.read() == before



# --- keep-warm turns (Request 94): the last reply is the last one that was not an answer to a timer's keep-warm check ---

def keep_warm():
    return {"type": "user", "isSidechain": False, "isMeta": True, "promptSource": "system",
            "timestamp": "2026-10-18T09:37:00.000Z",
            "message": {"role": "user", "content": "Keep-warm check (set at an invented notice). Look back."}}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_last_reply_of_a_session_is_the_last_one_that_was_not_a_keep_warm_answer(tmp_path):
    _store, transcripts, _path = world(tmp_path, [
        said(), reply(when="2026-10-18T09:30:07.123Z", effort="xhigh"),
        keep_warm(), reply(when="2026-10-18T09:37:09.000Z", effort="low"),
        keep_warm(), reply(when="2026-10-18T10:07:09.000Z", effort="low")])
    assert context.reply_of(transcripts, CLI) == {"model": "invented-model", "effort": "xhigh",
                                                  "last_reply": "2026-10-18T09:30:07Z"}
