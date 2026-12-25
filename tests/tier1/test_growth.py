"""How fast a session grows (Request 150): the tokens it gained for each of its last replies, counted from the end of its start-up or from a compaction,
and what it read in that stretch. Every transcript is invented."""

import datetime

import pytest

from tests.talk import start_up


def at(n):
    return f"{datetime.datetime(2026, 10, 18, 9, 5) + datetime.timedelta(minutes=n):%Y-%m-%dT%H:%M:%S}.000Z"


def goes_on(talk, replies, each, size=112_500, first=1, reads=100):
    """The session goes on for so many replies, each of which finds the conversation `each` tokens larger and reads something of its own."""
    for n in range(first, first + replies):
        size += each
        talk.asked(f"w{n}", size, (f"k{n}", "Bash", {"command": "x", "description": f"Work {n}"}), timestamp=at(n)).got(f"k{n}", "y" * (reads + n))
    return talk


def begun(startup=112_500):
    """A session that has answered its Start at its second request; its third line of requests is left out."""
    talk = start_up("/w/soups", "soups-tools", startup=startup, results=3)
    if startup is not None:
        talk.rows.pop()
    return talk


def read(talk, tmp_path, stretch=50):
    from bernstein import growth
    return growth.read(talk.write(str(tmp_path / "t" / "one.jsonl")), "soups-tools", "/w/soups", "/home/sq", stretch)


def test_the_growth_for_each_of_the_last_replies_and_what_was_read_in_them(tmp_path):
    talk = goes_on(goes_on(begun(), 30, 100), 50, 6_000, size=115_500, first=31)
    found = read(talk, tmp_path)
    assert (found["replies"], found["rate"], found["from"], found["to"], found["why"]) == (50, 6_000, 115_500, 415_500, None)
    assert found["newest"] == at(80)[:19] + "Z"
    assert len(found["read"]) == 50 and found["read"][0] == {"kind": "command", "what": "Work 79", "bytes": 179, "lines": None, "command": "x"}
    assert found["read_bytes"] == sum(100 + n for n in range(30, 80))


def test_the_stretch_may_begin_at_the_reply_that_ended_the_start_up_and_not_before(tmp_path):
    assert read(goes_on(begun(), 50, 1_000), tmp_path)["from"] == 112_500
    found = read(goes_on(begun(), 49, 90_000), tmp_path)
    assert (found["rate"], found["replies"], found["read"], found["why"]) == (None, 49, None, "49 replies since its start-up, of 50")


def test_after_a_compaction_the_figure_begins_again(tmp_path):
    talk = goes_on(begun(), 60, 5_000).row("system", subtype="compact_boundary")
    goes_on(talk, 20, 1_000, size=30_000, first=61)
    found = read(talk, tmp_path)
    assert (found["rate"], found["replies"], found["why"]) == (None, 19, "19 replies since its conversation was compacted, of 50")
    goes_on(talk, 31, 1_000, size=50_000, first=81)
    assert (read(talk, tmp_path)["rate"], read(talk, tmp_path)["from"]) == (1_000, 31_000)


def test_a_session_whose_start_up_is_not_known_has_no_figure(tmp_path):
    found = read(goes_on(begun(startup=None), 60, 9_000), tmp_path)
    assert (found["rate"], found["replies"], found["why"]) == (None, None, "the end of its start-up is not known: it has not answered its Start yet")


def test_a_helper_s_replies_a_made_up_one_and_the_repeated_lines_of_a_reply_are_not_replies(tmp_path):
    talk = goes_on(begun(), 50, 1_000)
    for n in range(3):
        talk.asked(f"h{n}", 900_000, isSidechain=True, timestamp=at(51)).asked("w50", 162_500, timestamp=at(50))
        talk.row("assistant", message={"id": f"s{n}", "model": "<synthetic>", "content": [], "usage": {}}, timestamp=at(52))
    found = read(talk, tmp_path)
    assert (found["replies"], found["rate"], found["to"]) == (50, 1_000, 162_500)


def test_a_reply_with_no_size_at_either_end_gives_no_figure(tmp_path):
    talk = goes_on(begun(), 50, 1_000)
    talk.rows[-2]["message"]["usage"] = None
    found = read(talk, tmp_path)
    assert (found["rate"], found["why"]) == (None, "the transcript does not give the size of a reply")


def test_a_shrinking_conversation_is_a_growth_below_nothing(tmp_path):
    assert read(goes_on(begun(), 50, -100), tmp_path)["rate"] == -100


def test_a_line_that_is_not_json_or_not_of_the_shape_is_passed_over(tmp_path):
    from bernstein import growth
    path = goes_on(begun(), 50, 1_000).write(str(tmp_path / "t" / "one.jsonl"))
    with open(path, "a", encoding="utf-8") as f:
        f.write('["a list"]\n{"type": "assistant", "message": 7}\n{"type": "assistant", "message": {"id": 7}}\n{"type": "assis')
    assert growth.read(path, "soups-tools", "/w/soups", "/home/sq", 50)["rate"] == 1_000


@pytest.mark.parametrize("rate_from, to, line, over", [(0, 300_000, 6_000, False), (0, 300_001, 6_000, True), (0, 900_000, 0, False), (5, 5, 100, False)])
def test_a_growth_is_over_above_its_line_never_at_it_nor_with_none(rate_from, to, line, over):
    from bernstein import growth
    assert growth.over({"rate": 1, "from": rate_from, "to": to, "replies": 50}, line) is over
    assert growth.over({"rate": None}, line) is False


def test_the_reply_that_ended_the_start_up_bounds_the_stretch_though_its_lines_are_seconds_apart(tmp_path):
    talk = begun()
    answered = [n for n, row in enumerate(talk.rows) if (row.get("message") or {}).get("id") == "m2"]
    later = [dict(talk.rows[answered[0]], timestamp=f"2026-10-18T09:00:0{second}.000Z") for second in range(1, 4)]
    talk.rows[answered[0] + 1:answered[0] + 1] = later
    found = read(goes_on(talk, 49, 1_000), tmp_path)
    assert (found["rate"], found["why"]) == (None, "49 replies since its start-up, of 50")
    found = read(goes_on(talk, 1, 1_000, size=161_500, first=50), tmp_path)
    assert (found["rate"], found["from"], len(found["read"])) == (1_000, 112_500, 50)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_only_a_session_that_is_alive_is_said_to_grow_fast():
    from bernstein import conduct
    fast = {"s1": {"since": "2026-10-18T09:40:00Z", "rate": 7}}
    assert conduct.growing_now(fast, "s1", {"id": "s1"}) == fast["s1"]
    assert conduct.growing_now(fast, "s1", None) is None and conduct.growing_now(fast, "s2", {"id": "s2"}) is None
