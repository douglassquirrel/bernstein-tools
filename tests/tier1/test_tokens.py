"""conduct tokens' pure part (PLAN.md, "`conduct tokens`", Settled 209): times, where a folder's transcripts are, each
reply counted once, prices. Every transcript here is tiny and invented."""

import datetime
import json
import os

import pytest

from bernstein import tokens

UTC = datetime.timezone.utc


def at(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def reply(mid, when, model="claude-opus-5-5", input=1, read=0, write=0, w1h=None, output=1, cwd="/w/soups", rid=None):
    usage = {"input_tokens": input, "cache_creation_input_tokens": write, "cache_read_input_tokens": read,
             "output_tokens": output}
    if w1h is not None:
        usage["cache_creation"] = {"ephemeral_5m_input_tokens": write - w1h, "ephemeral_1h_input_tokens": w1h}
    message = {"model": model, "usage": usage}
    if mid is not None:
        message["id"] = mid
    row = {"type": "assistant", "timestamp": when, "cwd": cwd, "message": message}
    if rid is not None:
        row["requestId"] = rid
    return json.dumps(row)


def asked(when, cwd="/w/soups"):
    return json.dumps({"type": "user", "timestamp": when, "cwd": cwd, "message": {"role": "user", "content": "go on"}})


def write(path, *lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in lines))
    return str(path)


# --- times ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text, when", [("2026-12-10T14:30Z", "2026-12-10T14:30:00Z"),
                                        ("2026-12-10T14:30:15Z", "2026-12-10T14:30:15Z"),
                                        ("2026-12-10", "2026-12-10T00:00:00Z")])
def test_a_time_is_a_utc_minute_or_second_or_a_date_at_midnight(text, when):
    assert tokens.parse_time(text) == at(when)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text", ["2026-12-10 14:30", "2026-12-10T14:30", "10/12/2026", "2026-13-01", "yesterday", "",
                                  "2026-12-10T14:30+01:00", "2026-12-10T25:00Z"])
def test_anything_else_is_not_a_time(text):
    with pytest.raises(ValueError):
        tokens.parse_time(text)


# --- where a folder's transcripts are ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_folder_is_named_as_claude_code_names_it_every_other_character_a_dash():
    assert tokens.folder_name("/Users/sq/projects/code/soups-tools.v2/a b·é") == "-Users-sq-projects-code-soups-tools-v2-a-b--"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_transcripts_of_a_folder_are_those_whose_first_cwd_is_it_or_inside_it_with_their_helpers(tmp_path):
    store = tmp_path / "store"
    folder = str(tmp_path / "code" / "soups")
    named = tokens.folder_name(folder)
    own = write(store / named / "a1.jsonl", asked("2026-10-18T09:00:00Z", cwd=folder))
    inner = write(store / (named + "-soups-tools") / "a2.jsonl", asked("2026-10-18T09:00:00Z", cwd=folder + "/soups-tools"))
    helper = write(store / named / "a1" / "subagents" / "agent-x.jsonl", reply("m9", "2026-10-18T09:01:00Z", cwd=folder))
    write(store / (named + "-tools") / "a3.jsonl", asked("2026-10-18T09:00:00Z", cwd=folder + "-tools"))      # soups-tools
    write(store / named / "a4.jsonl", json.dumps({"type": "summary"}), asked("2026-10-18T09:00:00Z", cwd="/elsewhere"))
    write(store / "-other" / "a5.jsonl", asked("2026-10-18T09:00:00Z", cwd=folder))
    write(store / named / "notes.txt", "not a transcript")
    sessions, helpers = tokens.transcripts_of(str(store), folder)
    assert sessions == sorted([own, inner])
    assert helpers == [helper]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_transcript_with_no_cwd_or_a_broken_first_line_is_looked_through_for_one(tmp_path):
    store = tmp_path / "store"
    folder = str(tmp_path / "soups")
    path = write(store / tokens.folder_name(folder) / "a1.jsonl", "{not json", json.dumps({"type": "summary"}),
                 asked("2026-10-18T09:00:00Z", cwd=folder))
    write(store / tokens.folder_name(folder) / "a2.jsonl", json.dumps({"type": "summary"}))
    assert tokens.transcripts_of(str(store), folder) == ([path], [])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_folder_of_transcripts_is_none_found_and_a_store_that_cannot_be_read_is_an_oserror(tmp_path):
    (tmp_path / "store").mkdir()
    assert tokens.transcripts_of(str(tmp_path / "store"), "/w/soups") == ([], [])
    with pytest.raises(OSError):
        tokens.transcripts_of(str(tmp_path / "no such store"), "/w/soups")


# --- counting ---

KINDS = ("input", "cache_read", "cache_write_5m", "cache_write_1h", "output")


def kinds(*numbers):
    return dict(zip(KINDS, numbers))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reply_written_as_several_lines_is_counted_once_from_its_last_line(tmp_path):
    path = write(tmp_path / "s.jsonl",
                 reply("m1", "2026-10-18T09:00:00Z", input=3, read=100, write=20, output=1),
                 reply("m1", "2026-10-18T09:00:01Z", input=3, read=100, write=20, output=1),
                 reply("m1", "2026-10-18T09:00:02Z", input=3, read=100, write=20, output=7))
    c = tokens.count([path], [], None, None)
    assert (c.replies, c.sessions, c.helpers) == (1, 1, 0)
    assert c.tokens == kinds(3, 100, 20, 0, 7)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reply_copied_into_a_second_transcript_is_counted_once(tmp_path):
    one = write(tmp_path / "a.jsonl", reply("m1", "2026-10-18T09:00:00Z", input=5))
    two = write(tmp_path / "b.jsonl", reply("m1", "2026-10-18T09:00:00Z", input=5),
                reply("m2", "2026-10-18T09:05:00Z", input=7))
    c = tokens.count([one, two], [], None, None)
    assert (c.replies, c.tokens["input"]) == (2, 12)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_without_a_message_id_a_reply_is_counted_by_its_request_id_and_without_either_line_by_line(tmp_path):
    path = write(tmp_path / "s.jsonl",
                 reply(None, "2026-10-18T09:00:00Z", input=2, rid="r1"),
                 reply(None, "2026-10-18T09:00:01Z", input=2, rid="r1"),
                 reply(None, "2026-10-18T09:01:00Z", input=4),
                 reply(None, "2026-10-18T09:02:00Z", input=4))
    c = tokens.count([path], [], None, None)
    assert (c.replies, c.tokens["input"]) == (3, 10)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_period_takes_replies_from_its_start_up_to_but_not_at_its_end(tmp_path):
    path = write(tmp_path / "s.jsonl",
                 reply("m1", "2026-10-18T08:59:59.999Z", input=1),
                 reply("m2", "2026-10-18T09:00:00.000Z", input=10),
                 reply("m3", "2026-10-18T09:59:59Z", input=100),
                 reply("m4", "2026-10-18T10:00:00Z", input=1000))
    start, end = at("2026-10-18T09:00:00Z"), at("2026-10-18T10:00:00Z")
    assert tokens.count([path], [], start, end).tokens["input"] == 110
    assert tokens.count([path], [], start, None).tokens["input"] == 1110
    assert tokens.count([path], [], None, end).tokens["input"] == 111
    c = tokens.count([path], [], at("2026-10-19T00:00:00Z"), None)
    assert (c.replies, c.sessions, c.earliest) == (0, 0, at("2026-10-18T08:59:59Z"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_cache_writes_are_split_five_minute_and_one_hour_and_a_write_with_no_split_is_five_minute(tmp_path):
    path = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", write=30, w1h=20),
                 reply("m2", "2026-10-18T09:01:00Z", write=4))
    assert tokens.count([path], [], None, None).tokens == kinds(2, 0, 14, 20, 2)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_figures_are_kept_by_model_and_a_synthetic_reply_is_left_out(tmp_path):
    path = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", model="claude-opus-5-5", output=10),
                 reply("m2", "2026-10-18T09:01:00Z", model="claude-haiku-5-5", output=20),
                 reply("m3", "2026-10-18T09:02:00Z", model="<synthetic>", output=99))
    c = tokens.count([path], [], None, None)
    assert c.replies == 2 and c.tokens["output"] == 30
    assert {m: (v["replies"], v["tokens"]["output"]) for m, v in c.by_model.items()} == {
        "claude-opus-5-5": (1, 10), "claude-haiku-5-5": (1, 20)}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_helper_agents_count_in_and_are_counted_apart_from_sessions(tmp_path):
    session = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", output=1))
    quiet = write(tmp_path / "t.jsonl", asked("2026-10-18T09:00:00Z"))
    helper = write(tmp_path / "s" / "subagents" / "agent-1.jsonl", reply("h1", "2026-10-18T09:00:30Z", output=5))
    c = tokens.count([session, quiet], [helper], None, None)
    assert (c.replies, c.sessions, c.helpers, c.tokens["output"]) == (2, 1, 1, 6)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_broken_lines_and_replies_not_the_shape_expected_are_counted_apart_never_added_in(tmp_path):
    bad = [json.dumps({"type": "assistant", "timestamp": "2026-10-18T09:00:00Z", "message": {"id": "b1", "model": "x"}}),
           json.dumps({"type": "assistant", "timestamp": "2026-10-18T09:00:00Z",
                       "message": {"id": "b2", "model": "x", "usage": {"input_tokens": "3"}}}),
           json.dumps({"type": "assistant", "timestamp": "2026-10-18T09:00:00Z",
                       "message": {"id": "b3", "model": "x", "usage": {"input_tokens": -1, "output_tokens": 1,
                                                                       "cache_read_input_tokens": 0,
                                                                       "cache_creation_input_tokens": 0}}}),
           json.dumps({"type": "assistant", "timestamp": "not a time", "message": {"id": "b4"}}),
           json.dumps({"type": "assistant", "message": "text"}),
           json.dumps(["a", "list"])]
    path = write(tmp_path / "s.jsonl", reply("m1", "2026-10-18T09:00:00Z", input=4), "{half a line", *bad)
    c = tokens.count([path], [], None, None)
    assert (c.replies, c.tokens["input"], c.unread_lines, c.odd_replies) == (1, 4, 1, 5)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_nothing_at_all_counts_nothing(tmp_path):
    c = tokens.count([], [], None, None)
    assert (c.replies, c.sessions, c.helpers, c.tokens, c.by_model, c.earliest) == (0, 0, 0, kinds(0, 0, 0, 0, 0), {},
                                                                                     None)


# --- prices ---

PRICES = """# invented prices, dollars per million tokens
DATE=2026-12-01

claude-opus-5-5 input=5 output=25 cache_read=0.5 cache_write_5m=6.25 cache_write_1h=10
claude-haiku-5-5  input=1 output=5 cache_read=0.1 cache_write_5m=1.25 cache_write_1h=2
"""


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_prices_are_read_with_their_date():
    p = tokens.read_prices(PRICES)
    assert p.date == "2026-12-01"
    assert p.models["claude-haiku-5-5"] == {"input": 1.0, "output": 5.0, "cache_read": 0.1, "cache_write_5m": 1.25,
                                            "cache_write_1h": 2.0}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("text, why", [
    ("claude-x input=1 output=1 cache_read=1 cache_write_5m=1 cache_write_1h=1\n", "no DATE= line"),
    ("DATE=1 December\n", "line 1: DATE must be YYYY-MM-DD"),
    ("DATE=2026-12-01\nclaude-x input=1 output=1\n", ("line 2: claude-x needs input, output, cache_read, cache_write_5m and "
                                                    "cache_write_1h")),
    ("DATE=2026-12-01\nclaude-x input=1 output=one cache_read=1 cache_write_5m=1 cache_write_1h=1\n",
     "line 2: output=one is not a price in dollars per million tokens"),
    ("DATE=2026-12-01\nclaude-x input=-1 output=1 cache_read=1 cache_write_5m=1 cache_write_1h=1\n",
     "line 2: input=-1 is not a price in dollars per million tokens"),
    ("DATE=2026-12-01\nclaude-x input=1 output=1 cache_read=1 cache_write_5m=1 cache_write_1h=1 tip=1\n",
     "line 2: tip is not a kind of token (input, output, cache_read, cache_write_5m, cache_write_1h)"),
    ("DATE=2026-12-01\nclaude-x\n", "line 2: claude-x needs input, output, cache_read, cache_write_5m and cache_write_1h"),
    ("DATE=2026-12-01\nclaude-x input 1\n", "line 2: input is not KIND=PRICE"),
    ("DATE=2026-12-01\nclaude-x input=nan output=1 cache_read=1 cache_write_5m=1 cache_write_1h=1\n",
     "line 2: input=nan is not a price in dollars per million tokens"),
    (("DATE=2026-12-01\nclaude-x input=1 output=1 cache_read=1 cache_write_5m=1 cache_write_1h=1\n"
     "claude-x input=1 output=1 cache_read=1 cache_write_5m=1 cache_write_1h=1\n"), "line 3: claude-x is priced twice"),
])
def test_a_prices_file_that_is_wrong_is_refused_naming_the_line(text, why):
    with pytest.raises(tokens.PricesRefused) as refused:
        tokens.read_prices(text)
    assert str(refused.value) == why


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_dollars_are_the_tokens_of_each_model_at_its_prices_and_a_model_with_none_is_named_and_left_out(tmp_path):
    path = write(tmp_path / "s.jsonl",
                 reply("m1", "2026-10-18T09:00:00Z", model="claude-opus-5-5", input=1_000_000, read=2_000_000,
                       write=3_000_000, w1h=1_000_000, output=400_000),
                 reply("m2", "2026-10-18T09:01:00Z", model="claude-haiku-5-5", input=500_000, output=0),
                 reply("m3", "2026-10-18T09:02:00Z", model="claude-new-6", input=7))
    c = tokens.count([path], [], None, None)
    dollars, unpriced = tokens.dollars(c.by_model, tokens.read_prices(PRICES))
    # opus: 5 + 2*0.5 + 2*6.25 + 1*10 + 0.4*25 = 38.5; haiku: 0.5*1 = 0.5
    assert dollars == pytest.approx(39.0)
    assert unpriced == ["claude-new-6"]
    assert tokens.dollars({}, tokens.read_prices(PRICES)) == (0.0, [])
