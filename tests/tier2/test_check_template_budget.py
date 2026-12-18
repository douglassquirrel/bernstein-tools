"""new-lobster --check-template and the template's size budget (Request 90, A), on invented templates with
invented sizes: the size of each budgeted file in each way, the always-read total, over budget (exit 6), a line
that cannot be read (exit 4, which beats 6), and that nothing is written and --show is the same."""

import pytest
from conftest import tree
from test_check_template import lines_of, sound

SMALL = {half + "/" + name: text for half in ("code", "non-code", "feeler") for name, text in (
    ("CLAUDE.md", "c" * 49 + "\n"), ("START-HERE.txt", "s" * 99 + "\n"), ("LOBSTER-RULES.md", "r" * 999 + "\n"))}
ALWAYS = "  always read: {} bytes, about {} tokens (an estimate, 4 bytes a token)"


def budgeted(world, budget, **changes):
    """A sound template whose three always-read files have the sizes 50, 100 and 1,000 bytes in every half,
    with this budget."""
    files = {**SMALL, **({"common/budget": budget} if budget else {}), **changes}
    sound(world, **files)


def block(out, way):
    """The indented lines under a way's line, not its faults."""
    said = lines_of(out)
    at = next(i for i, line in enumerate(said) if line.startswith(way + ": "))
    found = []
    for line in said[at + 1:]:
        if not line.startswith("  ") or line.startswith("  fault:"):
            break
        found.append(line)
    return found


def test_a_file_over_its_way_s_own_cap_is_over_budget_in_that_way_only_and_the_exit_code_is_6(world):
    budgeted(world, "LOBSTER-RULES.md 40000\ncode,public LOBSTER-RULES.md 30000\n",
             **{"code/LOBSTER-RULES.md": "r" * 31000 + "\n"})
    before = tree(world.template)
    code, out, err = world.run("--check-template")
    assert (code, err) == (6, "")
    assert block(out, "code,public") == ["  LOBSTER-RULES.md: 31001 bytes, over budget (30000)",
                                         ALWAYS.format(31151, 7788)]
    assert block(out, "code") == ["  LOBSTER-RULES.md: 31001 bytes (40000)", ALWAYS.format(31151, 7788)]
    assert block(out, "feeler") == ["  LOBSTER-RULES.md: 1000 bytes (40000)", ALWAYS.format(1150, 288)]
    assert "Budget: common/budget, 2 lines\n" in out
    assert out.endswith("\n34 ways: all render clean; 1 file over budget.\n")
    assert out.count("over budget") == 2           # the way's line, and the last line
    assert tree(world.template) == before and world.calls() == []


def test_a_file_exactly_at_its_cap_is_not_over_and_the_exit_code_is_0(world):
    budgeted(world, "LOBSTER-RULES.md 1000\n")
    code, out, err = world.run("--check-template")
    assert (code, err) == (0, "")
    assert block(out, "feeler") == ["  LOBSTER-RULES.md: 1000 bytes (1000)", ALWAYS.format(1150, 288)]
    assert "over budget" not in out
    assert out.endswith("\n34 ways: all render clean.\n")


def test_each_file_the_budget_names_is_shown_in_the_budget_s_order_and_one_no_way_renders_is_not_shown(world):
    budgeted(world, "# caps\nSTART-HERE.txt 100\nREFERENCE.md 500\nLOBSTER-RULES.md 40000\n")
    code, out, err = world.run("--check-template")
    assert (code, err) == (0, "")
    assert block(out, "feeler") == ["  START-HERE.txt: 100 bytes (100)", "  LOBSTER-RULES.md: 1000 bytes (40000)",
                                    ALWAYS.format(1150, 288)]
    assert "Budget: common/budget, 3 lines\n" in out


def test_the_size_is_the_bytes_of_the_utf8_text_not_its_characters(world):
    budgeted(world, "CLAUDE.md 100\n", **{"non-code/CLAUDE.md": "é" * 60 + "\n"})
    code, out, err = world.run("--check-template")
    assert (code, err) == (6, "")
    assert block(out, "non-code") == ["  CLAUDE.md: 121 bytes, over budget (100)", ALWAYS.format(1221, 305)]
    assert block(out, "code") == ["  CLAUDE.md: 50 bytes (100)", ALWAYS.format(1150, 288)]
    assert out.endswith("\n34 ways: all render clean; 1 file over budget.\n")


def test_a_line_that_cannot_be_read_is_a_fault_of_the_template_naming_it_and_the_exit_code_is_4(world):
    budgeted(world, "LOBSTER-RULES.md 40000\nSTART-HERE.txt abc\n")
    code, out, err = world.run("--check-template")
    assert (code, err) == (4, "")
    assert '  fault: common/budget line 2: "START-HERE.txt abc": MAX_BYTES must be a whole number above 0\n' in out
    assert block(out, "feeler") == ["  LOBSTER-RULES.md: 1000 bytes (40000)", ALWAYS.format(1150, 288)]
    assert out.endswith("\n34 ways: 1 fault in the template itself.\n")


def test_a_way_that_is_not_one_of_the_34_is_a_fault_naming_the_line(world):
    budgeted(world, "claws,public LOBSTER-RULES.md 100\n")
    code, out, err = world.run("--check-template")
    assert (code, err) == (4, "")
    assert ('  fault: common/budget line 1: "claws,public LOBSTER-RULES.md 100": there is no way called '
            'claws,public\n') in out


def test_a_fault_beats_a_file_over_budget_in_the_exit_code_and_both_are_said_on_the_last_line(world):
    budgeted(world, "LOBSTER-RULES.md 30000\nSTART-HERE.txt abc\n", **{"code/LOBSTER-RULES.md": "r" * 31000 + "\n"})
    code, out, err = world.run("--check-template")
    assert (code, err) == (4, "")
    assert out.endswith("\n34 ways: 1 fault in the template itself; 1 file over budget.\n")


def test_a_template_with_a_fault_in_a_way_and_a_file_over_budget_is_4_and_says_both(world):
    budgeted(world, "LOBSTER-RULES.md 30000\n", **{"code/LOBSTER-RULES.md": "r" * 31000 + "\n",
                                                   "feeler/CLAUDE.md": "{{Name}}\n"})
    code, out, err = world.run("--check-template")
    assert (code, err) == (4, "")
    assert out.endswith("\n34 ways: 6 faults in 6 ways; 1 file over budget.\n")


def test_show_prints_the_same_file_with_a_budget_as_without(world):
    budgeted(world, "LOBSTER-RULES.md 100\n")
    code, with_budget, err = world.run("--check-template", "--show", "code", "LOBSTER-RULES.md")
    assert (code, err) == (0, "")
    budgeted(world, "")
    code, without, err = world.run("--check-template", "--show", "code", "LOBSTER-RULES.md")
    assert (code, err) == (0, "")
    assert with_budget == without == "r" * 999 + "\n"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_budget_that_is_not_utf8_text_is_a_fault_of_the_template_not_a_traceback(world):
    budgeted(world, "LOBSTER-RULES.md 100\n")
    with open(world.template + "/common/budget", "wb") as f:
        f.write(b"LOBSTER-RULES.md 1\xff00\n")
    code, out, err = world.run("--check-template")
    assert (code, err) == (4, "")
    assert "  fault: common/budget is not plain UTF-8 text\n" in out
    assert "Budget: none" not in out
    assert out.endswith("\n34 ways: 1 fault in the template itself.\n")
