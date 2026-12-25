"""The start-up of a session, read from its transcript (PLAN.md, "Request 148"): its fixed load, the size at the request that answered its Start
(else at the first that ended its turn), and what it read on the way. Every transcript is invented."""

import pytest

from tests.talk import Talk, answer, closed, listing

LS = {"command": "ls -l", "description": "List the files"}
REPLY = {"command": "lobster-mail reply X -", "description": "Answer the Start"}


def read(talk, tmp_path, name="soups-tools", folder="/w/soups", home="/home/sq"):
    from bernstein import startups
    return startups.read(talk.write(str(tmp_path / "t" / "one.jsonl")), name, folder, home)


def started(whole=None):
    """A session that a Start opened: its hook lists it, and its first request made one call."""
    return Talk().hook("mail\n" + listing(), whole).said("go").asked("m1", 80_000, ("c1", "Bash", LS))


def test_the_start_up_is_the_size_at_the_request_that_answered_the_start_not_at_the_end_of_the_turn(tmp_path):
    talk = started().got("c1", "x" * 50).asked("m2", 90_000, ("c2", "Bash", LS)).got("c2", "y")
    talk.asked("m3", 100_000, ("c3", "Bash", REPLY)).got("c3", answer()).asked("m4", 200_000, ("c4", "Bash", LS)).got("c4", "z")
    found = read(talk.asked("m5", 300_000, ends=True), tmp_path)
    assert (found["fixed_load"], found["startup"], found["request"], found["rule"], found["why"]) == (80_000, 100_000, 3, "answered", None)
    assert found["began"] == "2026-10-18T09:00:00Z" and found["compacted"] is False


def test_with_no_start_it_is_the_first_request_that_ended_its_turn(tmp_path):
    talk = Talk().hook("no mail").said("go").asked("m1", 80_000, ("c1", "Bash", LS)).got("c1", "x").asked("m2", 85_000, ends=True)
    found = read(talk.said("more").asked("m3", 99_000, ends=True), tmp_path)
    assert (found["startup"], found["request"], found["rule"], found["why"]) == (85_000, 2, "first turn", None)


def test_a_start_not_yet_answered_gives_no_figure_even_when_a_turn_has_ended(tmp_path):
    found = read(started().got("c1", "x").asked("m2", 90_000, ends=True), tmp_path)
    assert (found["fixed_load"], found["startup"], found["request"], found["rule"], found["read"]) == (80_000, None, None, None, None)
    assert found["why"] == "it has not answered its Start yet"


def test_a_first_turn_not_yet_ended_gives_no_figure(tmp_path):
    found = read(Talk().said("go").asked("m1", 80_000, ("c1", "Bash", LS)).got("c1", "x"), tmp_path)
    assert (found["fixed_load"], found["startup"], found["read"]) == (80_000, None, None)
    assert found["why"] == "its first turn has not ended yet"


def test_a_session_that_has_made_no_request_has_neither_figure(tmp_path):
    found = read(Talk().hook("mail").said("go"), tmp_path)
    assert (found["fixed_load"], found["startup"], found["why"]) == (None, None, "it has made no request yet")


def test_a_start_answered_after_the_first_turn_ended_is_found_all_the_same(tmp_path):
    talk = started().got("c1", "x").asked("m2", 90_000, ends=True).said("yes").asked("m3", 95_000, ("c3", "Bash", REPLY)).got("c3", answer())
    assert read(talk, tmp_path)["startup"] == 95_000


def test_a_start_that_only_the_whole_of_the_hook_s_output_lists_is_seen(tmp_path):
    talk = Talk().hook("a preview", "long\n" + listing() + "\nmore").said("go").asked("m1", 80_000, ends=True)
    found = read(talk, tmp_path)
    assert found["why"] == "it has not answered its Start yet"
    assert found["hook"] == {"bytes": 9, "whole_bytes": len("long\n" + listing() + "\nmore")}


def test_a_start_seen_by_hand_in_the_first_turn_counts_where_there_is_no_hook(tmp_path):
    talk = Talk().said("go").asked("m1", 80_000, ("c1", "Bash", LS)).got("c1", "mail\n" + listing()).asked("m2", 90_000, ends=True)
    found = read(talk, tmp_path)
    assert (found["startup"], found["why"], found["hook"]) == (None, "it has not answered its Start yet", None)


def test_a_start_that_is_only_spoken_of_is_not_one_that_waits(tmp_path):
    talk = Talk().hook("I answered 2026-10-18-0700-bernstein-start-soups-tools at 07:02Z").asked("m1", 80_000, ends=True)
    assert read(talk, tmp_path)["rule"] == "first turn"


@pytest.mark.parametrize("other", [answer(minute="2026-10-18-0859"), answer("stews-tools"), answer("soups-tools-two")])
def test_an_earlier_session_s_answer_or_another_project_s_is_not_this_one_s(tmp_path, other):
    talk = started().got("c1", other).asked("m2", 90_000, ("c2", "Bash", REPLY)).got("c2", answer()).asked("m3", 95_000)
    assert (read(talk, tmp_path)["startup"], read(talk, tmp_path)["request"]) == (90_000, 2)


def test_a_long_name_is_known_though_lobster_mail_cuts_the_id(tmp_path):
    name = "soups-and-stews-and-pies-and-cakes-tools"
    listed = f"2026-10-18-0859-bernstein-{('start-' + name)[:40]}  bernstein  2026-10-18T08:59:30Z  Start: {name}"
    said = f"Replied 2026-10-18-0901-{name}-{('re-start-' + name)[:40]} to bernstein"
    talk = Talk().hook(listed).asked("m1", 80_000, ("c1", "Bash", REPLY)).got("c1", said)
    assert read(talk, tmp_path, name=name)["startup"] == 80_000


def test_each_request_is_counted_once_and_a_helper_s_and_a_made_up_reply_never(tmp_path):
    talk = started().asked("h1", 5_000, isSidechain=True).got("c1", "x").asked("m1", 80_000, ("c2", "Bash", LS)).got("c2", "y")
    talk.row("assistant", message={"id": "s1", "model": "<synthetic>", "content": [], "usage": {}, "stop_reason": "end_turn"})
    talk.asked("m2", 90_000, ("c3", "Bash", LS)).got("c3", "z").asked("m2", 90_000, ("c4", "Bash", REPLY)).got("c4", answer())
    found = read(talk, tmp_path)
    assert (found["startup"], found["request"]) == (90_000, 2)
    assert len(found["read"]) == 2


def test_the_reading_list_is_largest_first_with_a_file_s_lines(tmp_path):
    talk = started().got("c1", "é" * 40)
    talk.asked("m2", 90_000, ("r1", "Read", {"file_path": "/w/soups/PLAN.md"}), ("r2", "Read", {"file_path": "/home/sq/notes/a.md"}),
               ("r3", "Read", {"file_path": "/etc/hosts"}), ("t1", "mcp__app__sessions", {"limit": 40}), ("b1", "Bash", {"command": "cat " + "y" * 300}))
    talk.got("r1", "p" * 300_000, {"startLine": 101, "numLines": 200, "totalLines": 900}).got("r2", "q" * 30, {"startLine": 1, "numLines": 12, "totalLines": 12})
    talk.got("r3", "h" * 20).got("t1", [{"type": "text", "text": "s" * 50}, {"type": "text", "text": "s" * 10}]).got("b1", "b")
    found = read(talk.asked("m3", 100_000, ("c3", "Bash", REPLY)).got("c3", answer()), tmp_path)["read"]
    assert found == [
        {"kind": "file", "what": "PLAN.md", "bytes": 300_000, "lines": {"from": 101, "to": 300, "of": 900}, "command": None},
        {"kind": "command", "what": "List the files", "bytes": 80, "lines": None, "command": "ls -l"},
        {"kind": "tool", "what": "mcp__app__sessions", "bytes": 60, "lines": None, "command": None},
        {"kind": "file", "what": "~/notes/a.md", "bytes": 30, "lines": {"from": 1, "to": 12, "of": 12}, "command": None},
        {"kind": "file", "what": "/etc/hosts", "bytes": 20, "lines": None, "command": None},
        {"kind": "command", "what": "no description", "bytes": 1, "lines": None, "command": "cat " + "y" * 196 + "…"}]


def test_what_stood_in_the_first_request_or_came_after_the_answer_is_not_in_the_list(tmp_path):
    talk = started().got("c1", "x" * 5).asked("m2", 90_000, ("c2", "Bash", REPLY), ("c3", "Bash", LS)).got("c3", "w" * 70).got("c2", answer())
    assert [one["bytes"] for one in read(talk, tmp_path)["read"]] == [5]


def test_what_has_no_size_says_so_and_stands_last(tmp_path):
    talk = Talk().asked("m1", 80_000, ("p1", "Read", {"file_path": "/w/soups/a.png"}), ("t1", "ToolSearch", {"query": "x"}), ("c1", "Bash", LS))
    talk.got("p1", [{"type": "image", "source": {"data": "AAAA"}}]).got("t1", [{"type": "tool_reference", "tool_name": "X"}]).got("c1", "")
    found = read(talk.asked("m2", 90_000, ends=True), tmp_path)["read"]
    assert [(one["what"], one["bytes"]) for one in found] == [("List the files", 0), ("a.png", None), ("ToolSearch", None)]


def test_messages_a_folder_s_own_rules_and_a_later_hook_are_in_the_list_without_their_words(tmp_path):
    talk = Talk().hook("one").hook("three").asked("m1", 80_000, ("c1", "Read", {"file_path": "/w/soups/sub/a"})).got("c1", "a")
    talk.attached("nested_memory", path="/w/soups/sub/CLAUDE.md", content={"content": "r" * 40, "path": "/w/soups/sub/CLAUDE.md"})
    talk.attached("queued_command", prompt="private words", commandMode="prompt").attached("queued_command", prompt=[{"type": "text", "text": "abcd"}])
    talk.hook("h" * 9, event="PostToolUse").said("private").row("user", message={"content": [{"type": "text", "text": "six by"}]})
    talk.attached("deferred_tools_delta", addedLines=["l" * 500])
    found = read(talk.asked("m2", 90_000, ends=True), tmp_path)
    assert found["hook"] == {"bytes": 8, "whole_bytes": 8}
    assert [(one["kind"], one["what"], one["bytes"]) for one in found["read"]] == [
        ("file", "sub/CLAUDE.md", 40), ("message", "a message that came in", 13), ("hook", "PostToolUse", 9), ("message", "a message that came in", 7),
        ("message", "a message that came in", 6), ("message", "a message that came in", 4), ("file", "sub/a", 1)]


def test_a_compaction_before_the_end_of_the_start_up_is_said(tmp_path):
    talk = started().got("c1", "x").row("system", subtype="compact_boundary").asked("m2", 30_000, ("c2", "Bash", REPLY)).got("c2", answer())
    found = read(talk, tmp_path)
    assert (found["startup"], found["compacted"]) == (30_000, True)
    after = started().got("c1", answer()).asked("m2", 90_000).row("system", subtype="compact_boundary")
    assert read(after, tmp_path)["compacted"] is False


def test_lines_and_figures_not_of_the_shape_expected_are_never_an_error_nor_a_wrong_figure(tmp_path):
    talk = Talk().asked("m1", 80_000, ("c1", "Bash", LS))
    talk.rows[-1]["message"]["usage"] = {"input_tokens": "many"}
    talk.rows += [["a list"], {"type": "attachment", "attachment": "x"}, {"type": "user", "message": None}, {"type": "assistant"},
                  {"type": "user", "message": {"content": [7, {"type": "tool_result", "content": 7}, {"type": "tool_result", "tool_use_id": "no such", "content": "abc"}]}}]
    path = talk.asked("m2", 90_000, ends=True).write(str(tmp_path / "t" / "one.jsonl"))
    with open(path, encoding="utf-8") as f:
        text = f.read()
    with open(path, "w", encoding="utf-8") as f:
        f.write("{ half a li\n\n" + text)
    from bernstein import startups
    found = startups.read(path, "soups-tools", "/w/soups", "/home/sq")
    assert (found["fixed_load"], found["startup"]) == (None, 90_000)
    assert [(one["what"], one["bytes"]) for one in found["read"]] == [("a tool's result", 3), ("a tool's result", None)]


@pytest.mark.parametrize("seen", [closed(), closed().splitlines()[1]])
def test_a_start_closed_with_no_answer_seen_ends_the_start_up(tmp_path, seen):
    talk = started().got("c1", "x").asked("m2", 90_000, ("c2", "Bash", REPLY)).got("c2", seen).asked("m3", 95_000, ends=True)
    found = read(talk, tmp_path)
    assert (found["startup"], found["request"], found["rule"], found["why"]) == (90_000, 2, "closed", None)


def test_an_answer_and_a_closing_in_one_result_are_an_answer(tmp_path):
    talk = started().got("c1", closed() + answer()).asked("m2", 90_000, ends=True)
    assert (read(talk, tmp_path)["request"], read(talk, tmp_path)["rule"]) == (1, "answered")


@pytest.mark.parametrize("other", [closed(minute="2026-10-17-0859"), closed("stews-tools"), closed("soups-tools-two"), listing()])
def test_an_older_start_or_another_project_s_closed_ends_nothing(tmp_path, other):
    found = read(started().got("c1", other).asked("m2", 90_000, ends=True), tmp_path)
    assert (found["startup"], found["why"]) == (None, "it has not answered its Start yet")


def test_an_older_start_listed_later_does_not_take_the_place_of_the_newest(tmp_path):
    talk = started().got("c1", listing(minute="2026-10-17-0859")).asked("m2", 90_000, ("c2", "Bash", REPLY)).got("c2", closed())
    assert read(talk, tmp_path)["rule"] == "closed"


def test_the_request_that_ends_the_start_up_may_have_no_size(tmp_path):
    talk = Talk().asked("m1", 80_000, ends=True)
    talk.rows[-1]["message"]["usage"] = None
    found = read(talk, tmp_path)
    assert (found["startup"], found["request"], found["why"]) == (None, None, "the transcript does not give the size of that request")


def test_when_a_transcript_began(tmp_path):
    from bernstein import startups
    path = Talk().row("user").write(str(tmp_path / "t" / "one.jsonl"))
    with open(path, encoding="utf-8") as f:
        text = f.read()
    for before, began in (('[]\n{"type": "mode"}\n{"timestamp": "soon"}\n' + text, "2026-10-18T09:00:00Z"), ('{"type": "mode"}\n', None)):
        with open(path, "w", encoding="utf-8") as f:
            f.write(before)
        assert startups.began(path) == began
    assert startups.began(str(tmp_path / "none.jsonl")) is None


def test_the_hook_s_own_words_never_end_the_start_up(tmp_path):
    talk = Talk().hook("the last session said: " + answer(minute="2026-10-18-0900") + "\n" + listing()).asked("m1", 80_000, ends=True)
    assert read(talk, tmp_path)["why"] == "it has not answered its Start yet"


def test_a_call_whose_id_is_not_text_is_no_error(tmp_path):
    talk = Talk().asked("m1", 80_000, (["odd"], "Bash", LS)).got({"odd": 1}, "abc").asked("m2", 90_000, ends=True)
    assert [one["bytes"] for one in read(talk, tmp_path)["read"]] == [3]


ACKED = "From: bernstein\nId: 2026-10-18-0859-bernstein-start-soups-tools\n\nStart."


@pytest.mark.parametrize("seen", [ACKED, "the end of a list that was cut"])
def test_an_answer_ends_the_start_up_though_no_list_showed_the_start(tmp_path, seen):
    talk = Talk().hook("mail").asked("m1", 80_000, ("c1", "Bash", LS)).got("c1", seen).asked("m2", 90_000, ("c2", "Bash", REPLY)).got("c2", answer())
    for n in range(3, 53):
        talk.asked(f"m{n}", 90_000 + n, ("c3", "Bash", LS)).got("c3", "x")
    found = read(talk.asked("m53", 300_000, ends=True), tmp_path)
    assert (found["startup"], found["request"], found["rule"]) == (90_000, 2, "answered")


def test_a_start_seen_only_by_ack_and_not_answered_is_a_start_all_the_same(tmp_path):
    talk = Talk().hook("mail").asked("m1", 80_000, ("c1", "Bash", LS)).got("c1", ACKED).asked("m2", 90_000, ends=True)
    assert read(talk, tmp_path)["why"] == "it has not answered its Start yet"


@pytest.mark.parametrize("command, said", [
    ("cat <<E > a\nprivate words\nE", "cat <<E > a"), (" \n", None), ("\n  ls  -l\n", "ls -l"), (7, None)])
def test_only_the_first_line_of_a_command_is_given(tmp_path, command, said):
    talk = Talk().asked("m1", 80_000, ("c1", "Bash", {"command": command})).got("c1", "x").asked("m2", 90_000, ends=True)
    assert [one["command"] for one in read(talk, tmp_path)["read"]] == [said]


def test_where_the_transcript_gives_no_time_an_answer_s_age_is_not_known_nor_the_start_up(tmp_path):
    talk = started().got("c1", answer()).asked("m2", 90_000, ends=True)
    for row in talk.rows:
        del row["timestamp"]
    found = read(talk, tmp_path)
    assert (found["began"], found["startup"], found["request"], found["rule"]) == (None, None, None, None)
    assert found["why"] == "its transcript gives no time, so whether an answer to a Start is its own cannot be told"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_transcript_is_read_no_further_than_so_far_and_that_is_said(tmp_path, monkeypatch):
    from bernstein import startups
    assert startups.FAR == 16 << 20
    talk = started().got("c1", "x" * 3000).asked("m2", 90_000, ("c2", "Bash", REPLY)).got("c2", answer())
    monkeypatch.setattr(startups, "FAR", 2000)
    found = read(talk, tmp_path)
    assert (found["fixed_load"], found["startup"]) == (80_000, None)
    assert found["why"] == "it was not over in the first part of its transcript, further than any start-up goes"
    monkeypatch.setattr(startups, "FAR", 20_000)
    assert read(talk, tmp_path)["startup"] == 90_000
