"""conduct tokens by session and helper agent (PLAN.md, Settled 247; Request 132): whose a reply is, what a helper was asked,
and which session an id names. Pure functions on tiny invented transcripts."""

import json

import pytest
from test_tokens import asked, at, reply, write

from bernstein import tokens

A, B = "aaaaaaaa-1111-4111-8111-111111111111", "bbbbbbbb-2222-4222-8222-222222222222"


def by_session(sessions, helpers=(), start=None, end=None):
    return tokens.by_session(tokens.gather(sessions, helpers), start, end)


def test_each_session_s_own_replies_and_each_helper_s_are_apart(tmp_path):
    one = write(tmp_path / f"{A}.jsonl", reply("m1", "2026-10-18T09:00:00Z", output=1), reply("m2", "2026-10-18T09:05:00Z", output=2))
    two = write(tmp_path / f"{B}.jsonl", reply("m3", "2026-10-18T09:01:00Z", output=4))
    h = write(tmp_path / A / "subagents" / "agent-h1.jsonl", reply("h1", "2026-10-18T09:02:00Z", output=8))
    first, second = by_session([one, two], [h])
    assert (first.ident, first.replies, first.tokens["output"], first.first, first.last) == (
        A, 2, 3, at("2026-10-18T09:00:00Z"), at("2026-10-18T09:05:00Z"))
    (helper,) = first.helpers
    assert (helper.ident, helper.replies, helper.tokens["output"], helper.workflow) == ("agent-h1", 1, 8, None)
    assert (second.ident, second.tokens["output"], second.helpers) == (B, 4, [])


def test_a_copied_reply_is_the_session_s_whose_transcript_began_first_whatever_the_files_are_called(tmp_path):
    """The late one was resumed from the early one, copied m1 and went on with m2; the totals' rule is the last file name."""
    for early, late in ((A, B), (B, A)):
        folder = tmp_path / early[:1]
        old = write(folder / f"{early}.jsonl", asked("2026-10-18T08:00:00Z"), reply("m1", "2026-10-18T09:00:00Z", output=1))
        new = write(folder / f"{late}.jsonl", asked("2026-10-18T08:30:00Z"), reply("m1", "2026-10-18T09:00:00Z", output=1),
                    reply("m2", "2026-10-18T09:10:00Z", output=2))
        listed = by_session(sorted([old, new]))
        assert [(s.ident, s.replies, s.tokens["output"]) for s in listed] == [(early, 1, 1), (late, 1, 2)]


def test_a_transcript_with_no_time_at_its_start_is_the_copy(tmp_path):
    timed = write(tmp_path / f"{B}.jsonl", asked("2026-10-18T08:00:00Z"), reply("m1", "2026-10-18T09:00:00Z", output=1))
    untimed = write(tmp_path / f"{A}.jsonl", json.dumps({"type": "summary"}), reply("m1", "2026-10-18T09:00:00Z", output=1))
    assert [s.ident for s in by_session([untimed, timed])] == [B]


def test_a_session_whose_only_replies_in_the_period_are_its_helper_s_is_listed_with_none_of_its_own(tmp_path):
    one = write(tmp_path / f"{A}.jsonl", reply("m1", "2026-10-18T07:00:00Z", output=1))
    h = write(tmp_path / A / "subagents" / "agent-h1.jsonl", reply("h1", "2026-10-18T09:02:00Z", output=8))
    (s,) = by_session([one], [h], start=at("2026-10-18T09:00:00Z"))
    assert (s.replies, s.first, s.last, s.by_model, len(s.helpers)) == (0, None, None, {}, 1)


def test_sessions_come_in_the_order_of_their_first_reply_in_the_period_a_helper_s_counting(tmp_path):
    one = write(tmp_path / f"{A}.jsonl", reply("m1", "2026-10-18T09:30:00Z"))
    two = write(tmp_path / f"{B}.jsonl", reply("m2", "2026-10-18T09:40:00Z"))
    h = write(tmp_path / B / "subagents" / "agent-h1.jsonl", reply("h1", "2026-10-18T09:20:00Z"))
    g = write(tmp_path / B / "subagents" / "agent-a0.jsonl", reply("h2", "2026-10-18T09:25:00Z"))
    listed = by_session([one, two], [g, h])
    assert [s.ident for s in listed] == [B, A]
    assert [x.ident for x in listed[0].helpers] == ["agent-h1", "agent-a0"]


@pytest.mark.parametrize("start, end, before, after, replies", [
    (None, None, False, False, 3),
    ("2026-10-18T09:00:00Z", None, True, False, 2),
    (None, "2026-10-18T09:30:00Z", False, True, 2),
    ("2026-10-18T09:00:00Z", "2026-10-18T09:30:00Z", True, True, 1),
    ("2026-10-18T08:00:00Z", "2026-10-18T09:30:01Z", False, False, 3),
])
def test_a_session_cut_by_the_period_counts_what_is_inside_and_says_which_side_it_was_cut(tmp_path, start, end, before, after, replies):
    path = write(tmp_path / f"{A}.jsonl", *(reply(f"m{i}", f"2026-10-18T{t}:00Z") for i, t in enumerate(("08:00", "09:00", "09:30"))))
    (s,) = by_session([path], start=start and at(start), end=end and at(end))
    assert (s.began_before, s.went_on_after, s.replies) == (before, after, replies)


def test_a_workflow_s_helper_is_under_its_session_with_its_workflow(tmp_path):
    one = write(tmp_path / f"{A}.jsonl", reply("m1", "2026-10-18T09:00:00Z"))
    run = tmp_path / A / "subagents" / "workflows" / "wf_a1"
    w = write(run / "agent-w1.jsonl", reply("w1", "2026-10-18T09:01:00Z"))
    journal = write(run / "journal.jsonl", json.dumps({"type": "launched"}))
    (s,) = by_session([one], [w, journal])
    assert [(h.ident, h.workflow) for h in s.helpers] == [("agent-w1", "wf_a1")]


@pytest.mark.parametrize("meta, words", [
    ('{"description": "Draw the storyboard", "prompt": "SECRET"}', "Draw the storyboard"),
    ('{"description": "  two\\nlines\\tand \\u001b[31mcolour "}', "two lines and [31mcolour"),
    ('{"description": "' + "x" * 300 + '"}', "x" * 199 + "…"),
    ('{"description": "   "}', None), ('{"description": 7}', None), ('{"prompt": "SECRET"}', None), ('["description"]', None),
    ("not JSON", None), (None, None),
])
def test_what_a_helper_was_asked_is_its_description_on_one_line_and_nothing_else(tmp_path, meta, words):
    path = write(tmp_path / "agent-h1.jsonl", reply("h1", "2026-10-18T09:00:00Z"))
    if meta is not None:
        (tmp_path / "agent-h1.meta.json").write_text(meta, encoding="utf-8")
    assert tokens.asked_of(path) == words


@pytest.mark.parametrize("given, idents", [
    (A, [A]), (A.upper(), [A]), ("aaaaaaaa", [A]), ("bbbbbbbb-2222", [B]), ("cccccccc", []), (A + "0", []), ("aaaaaaaa*", []), ("11111111", []),
])
def test_an_id_names_a_session_whole_or_by_its_beginning(given, idents):
    assert tokens.sessions_named(given, [f"/x/{A}.jsonl", f"/x/{B}.jsonl"]) == idents


def test_a_whole_id_is_that_session_even_where_another_s_begins_so():
    assert tokens.sessions_named("aaaaaaaa", ["/x/aaaaaaaa.jsonl", "/x/aaaaaaaab.jsonl"]) == ["aaaaaaaa"]
    assert tokens.sessions_named("aaaaaaaa", ["/x/aaaaaaaab.jsonl", "/x/aaaaaaaac.jsonl"]) == ["aaaaaaaab", "aaaaaaaac"]


def test_only_one_session_s_replies_and_its_helpers_are_kept_and_the_lines_not_read_are_its_own(tmp_path):
    one = write(tmp_path / f"{A}.jsonl", asked("2026-10-18T08:00:00Z"), reply("m1", "2026-10-18T09:00:00Z", output=1), "cut {")
    two = write(tmp_path / f"{B}.jsonl", asked("2026-10-18T08:30:00Z"), reply("m1", "2026-10-18T09:00:00Z", output=1),
                reply("m2", "2026-10-18T09:01:00Z", output=2), "cut {", "cut {")
    h = write(tmp_path / A / "subagents" / "agent-h1.jsonl", reply("h1", "2026-10-18T09:02:00Z", output=8))
    c = tokens.add_up(tokens.only(tokens.gather([one, two], [h]), A), None, None)
    assert (c.replies, c.sessions, c.helpers, c.tokens["output"], c.unread_lines) == (2, 1, 1, 9, 1)
    c = tokens.add_up(tokens.only(tokens.gather([one, two], [h]), B), None, None)
    assert (c.replies, c.sessions, c.helpers, c.tokens["output"], c.unread_lines) == (1, 1, 0, 2, 2)


def test_one_id_with_a_transcript_in_two_folders_loses_no_figures_and_is_named_once(tmp_path):
    here = write(tmp_path / "soups" / f"{A}.jsonl", reply("m1", "2026-10-18T09:00:00Z", output=1))
    there = write(tmp_path / "soups-sub" / f"{A}.jsonl", reply("m2", "2026-10-18T09:01:00Z", output=2))
    h = write(tmp_path / "soups-sub" / A / "subagents" / "agent-h1.jsonl", reply("h1", "2026-10-18T09:02:00Z", output=4))
    listed = by_session([here, there], [h])
    assert [(s.ident, s.tokens["output"], len(s.helpers)) for s in listed] == [(A, 1, 0), (A, 2, 1)]
    assert tokens.sessions_named(A, [here, there]) == [A]
