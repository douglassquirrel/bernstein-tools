"""tokens.timeline (PLAN.md, "`conduct usage`", "How the transcripts are read cheaply", Settled 214): every reply since a time,
once, as (time, model, figures), from transcripts that may be old; invented transcripts."""

import datetime
import json
import os

import pytest

from bernstein import tokens

UTC = datetime.timezone.utc


def when(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)


def reply(mid, at, model="claude-opus-5-5", output=10, **more):
    usage = {"input_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": output}
    usage.update(more)
    return json.dumps({"type": "assistant", "timestamp": at, "message": {"id": mid, "model": model, "usage": usage}})


def write(path, *lines, modified="2026-10-18T09:00Z"):
    path.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    stamp = when(modified).timestamp()
    os.utime(path, (stamp, stamp))
    return str(path)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_every_reply_since_the_time_is_given_in_time_order_with_its_model_and_its_figures(tmp_path):
    one = write(tmp_path / "one.jsonl", reply("b", "2026-10-18T09:10:00Z", output=5), reply("a", "2026-10-18T08:00:00Z"),
                reply("old", "2026-10-17T08:00:00Z"))
    got = tokens.timeline([one], [], when("2026-10-18T00:00Z"))
    assert [(w, m) for w, m, _ in got] == [(when("2026-10-18T08:00Z"), "claude-opus-5-5"),
                                           (when("2026-10-18T09:10Z"), "claude-opus-5-5")]
    assert got[0][2] == {"input": 1, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0, "output": 10}
    assert got[1][2]["output"] == 5


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reply_written_in_many_lines_or_copied_into_another_transcript_is_counted_once(tmp_path):
    one = write(tmp_path / "one.jsonl", reply("m", "2026-10-18T08:00:00Z"), reply("m", "2026-10-18T08:00:01Z"))
    two = write(tmp_path / "two.jsonl", reply("m", "2026-10-18T08:00:00Z"))
    helper = write(tmp_path / "agent.jsonl", reply("h", "2026-10-18T08:30:00Z", model="claude-haiku-5-5"))
    got = tokens.timeline([one, two], [helper], when("2026-10-18T00:00Z"))
    assert [(m, f["output"]) for _, m, f in got] == [("claude-opus-5-5", 10), ("claude-haiku-5-5", 10)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_transcript_last_changed_before_the_time_is_not_opened_at_all(tmp_path):
    stale = write(tmp_path / "stale.jsonl", reply("x", "2026-10-18T08:00:00Z"), modified="2026-10-17T09:00Z")
    fresh = write(tmp_path / "fresh.jsonl", reply("y", "2026-10-18T08:10:00Z"), modified="2026-10-18T08:20Z")
    got = tokens.timeline([stale, fresh], [], when("2026-10-18T00:00Z"))
    assert [f["output"] for _, _, f in got] == [10] and got[0][0] == when("2026-10-18T08:10Z")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_lines_that_are_not_replies_or_not_the_shape_expected_or_not_json_are_left_out(tmp_path):
    odd = json.dumps({"type": "assistant", "timestamp": "2026-10-18T08:00:00Z", "message": {"id": "z", "model": "m"}})
    path = write(tmp_path / "t.jsonl", "not json", json.dumps({"type": "user", "timestamp": "2026-10-18T08:00:00Z"}), odd,
                 reply("s", "2026-10-18T08:01:00Z", model="<synthetic>"), reply("ok", "2026-10-18T08:02:00Z"))
    assert [w for w, _, _ in tokens.timeline([path], [], when("2026-10-18T00:00Z"))] == [when("2026-10-18T08:02Z")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_transcript_that_is_not_there_gives_nothing_and_no_fault(tmp_path):
    assert tokens.timeline([str(tmp_path / "gone.jsonl")], [], when("2026-10-18T00:00Z")) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_kinds_of_cache_write_are_told_apart(tmp_path):
    path = write(tmp_path / "t.jsonl", reply("c", "2026-10-18T08:00:00Z", cache_creation_input_tokens=300,
                                             cache_creation={"ephemeral_5m_input_tokens": 200,
                                                             "ephemeral_1h_input_tokens": 100}))
    (_, _, figures), = tokens.timeline([path], [], when("2026-10-18T00:00Z"))
    assert (figures["cache_write_5m"], figures["cache_write_1h"]) == (200, 100)
