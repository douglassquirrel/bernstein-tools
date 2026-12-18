"""The template's size budget (Request 90, A): the lines of common/budget, which cap a file has in a way, and
the estimate of tokens. Pure functions; the command's own behaviour is in tests/tier2/test_check_template_budget.py."""

import pytest

from bernstein import budget

WAYS = ["code", "code,public", "feeler"]


def test_a_line_names_a_file_and_a_cap_and_a_way_may_come_first():
    lines, faults = budget.parse("LOBSTER-RULES.md 30000\ncode,public START-HERE.txt 5000\n", WAYS)
    assert faults == []
    assert [(line.way, line.file, line.cap, line.number) for line in lines] == [
        (None, "LOBSTER-RULES.md", 30000, 1), ("code,public", "START-HERE.txt", 5000, 2)]


def test_comments_blank_lines_and_extra_spaces_are_ignored_and_numbers_count_every_line():
    lines, faults = budget.parse("# the caps\n\n  LOBSTER-RULES.md     30000    # target 16000\n   # more\n", WAYS)
    assert faults == []
    assert [(line.way, line.file, line.cap, line.number) for line in lines] == [(None, "LOBSTER-RULES.md", 30000, 3)]


@pytest.mark.parametrize("text, fault", [
    ("LOBSTER-RULES.md",
     'common/budget line 1: "LOBSTER-RULES.md" is not FILE MAX_BYTES or WAY FILE MAX_BYTES'),
    ("a b c d", 'common/budget line 1: "a b c d" is not FILE MAX_BYTES or WAY FILE MAX_BYTES'),
    ("LOBSTER-RULES.md abc", 'common/budget line 1: "LOBSTER-RULES.md abc": MAX_BYTES must be a whole number above 0'),
    ("LOBSTER-RULES.md 0", 'common/budget line 1: "LOBSTER-RULES.md 0": MAX_BYTES must be a whole number above 0'),
    ("LOBSTER-RULES.md -5", 'common/budget line 1: "LOBSTER-RULES.md -5": MAX_BYTES must be a whole number above 0'),
    ("LOBSTER-RULES.md 3.5", 'common/budget line 1: "LOBSTER-RULES.md 3.5": MAX_BYTES must be a whole number above 0'),
    ("LOBSTER-RULES.md ²", 'common/budget line 1: "LOBSTER-RULES.md ²": MAX_BYTES must be a whole number above 0'),
    ("LOBSTER-RULES.md ٣", 'common/budget line 1: "LOBSTER-RULES.md ٣": MAX_BYTES must be a whole number above 0'),
    ("nonesuch LOBSTER-RULES.md 100",
     'common/budget line 1: "nonesuch LOBSTER-RULES.md 100": there is no way called nonesuch'),
])
def test_a_line_it_cannot_read_is_a_fault_naming_the_line_and_gives_no_line(text, fault):
    lines, faults = budget.parse(text + "\n", WAYS)
    assert (lines, faults) == ([], [fault])


def test_the_same_file_twice_for_the_same_way_is_a_fault_naming_both_lines():
    lines, faults = budget.parse("A 10\ncode A 20\nA 30\ncode A 40\ncode,public A 50\n", WAYS)
    assert faults == [
        'common/budget line 3: "A 30": A is already given for every way on line 1',
        'common/budget line 4: "code A 40": A is already given for the way code on line 2']
    assert [(line.way, line.file, line.cap) for line in lines] == [(None, "A", 10), ("code", "A", 20),
                                                                  ("code,public", "A", 50)]


def test_a_way_s_own_line_beats_the_general_line_and_a_file_with_no_line_has_no_cap():
    lines, _ = budget.parse("LOBSTER-RULES.md 30000\ncode LOBSTER-RULES.md 16000\n", WAYS)
    assert budget.cap_for(lines, "code", "LOBSTER-RULES.md") == 16000
    assert budget.cap_for(lines, "code,public", "LOBSTER-RULES.md") == 30000
    assert budget.cap_for(lines, "code", "START-HERE.txt") is None


def test_the_files_a_budget_names_come_once_each_in_the_order_they_first_appear():
    lines, _ = budget.parse("START-HERE.txt 5000\nLOBSTER-RULES.md 30000\ncode START-HERE.txt 4000\n", WAYS)
    assert budget.files_named(lines) == ["START-HERE.txt", "LOBSTER-RULES.md"]


@pytest.mark.parametrize("size, tokens", [(0, 0), (1, 0), (2, 1), (6, 2), (31151, 7788), (35100, 8775)])
def test_tokens_are_an_estimate_at_four_bytes_a_token_rounded_to_the_nearest(size, tokens):
    assert budget.tokens(size) == tokens
