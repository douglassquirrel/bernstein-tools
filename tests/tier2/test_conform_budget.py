"""conform and the template's size budget (Request 90, B): a project's global file over the cap common/budget gives it
is a large: note, never a gap. Invented template, invented sizes."""

import json
import os

import pytest
from conftest import write_tree
from test_conform_all import TEMPLATE, lay

PLAIN = pytest.mark.xfail(strict=True, reason="waiting for the code")
FILLER = "y" * 50
NOTE = "of the template's budget (common/budget)"


def two_claws(world):
    """Two claws in line with a template whose RULES.md (a global file) has a filler added. ok-tools' copy is one byte
    shorter than big-tools' because its name is. Returns (big folder, ok folder, big's size, ok's size)."""
    write_tree(world.template, dict(TEMPLATE, **{"code/RULES.md": "Rules for {{TOOLS}}, serving {{SERVING}}.\n"
                                                  + FILLER}))
    big, ok = lay(world, "big-tools", "code"), lay(world, "ok-tools", "code")
    for folder in (big, ok):
        with open(os.path.join(folder, "RULES.md"), "a", encoding="utf-8") as f:
            f.write(FILLER)
    size = [os.path.getsize(os.path.join(folder, "RULES.md")) for folder in (big, ok)]
    assert size[0] == size[1] + 1
    return big, ok, size[0], size[1]


def budget(world, text):
    write_tree(world.template, {"common/budget": text})


@PLAIN
def test_a_global_file_over_the_cap_is_flagged_a_note_not_a_gap_and_one_at_the_cap_is_not(world):
    big, ok, size_big, size_ok = two_claws(world)
    budget(world, f"# caps\nRULES.md {size_ok}\n")
    code, out, err = world.conform("--all")
    assert (code, err) == (0, "")
    assert out == (f"big-tools (code): {big}\n  in line\n  large: RULES.md is {size_big} bytes, over the {size_ok} "
                   f"{NOTE}\n\nok-tools (code): {ok}\n  in line\n\n2 projects: all in line.\n")
    code, out, _err = world.conform("big-tools")
    assert code == 0 and out == (f"big-tools (code): {big}\n  in line\n  large: RULES.md is {size_big} bytes, over the "
                                 f"{size_ok} {NOTE}\nThe claw is in line.\n")


@PLAIN
def test_a_file_that_is_not_a_global_file_is_never_flagged_whatever_its_cap(world):
    _big, _ok, size_big, size_ok = two_claws(world)
    budget(world, f"CLAUDE.md 1\nSTART-HERE.txt 1\nRULES.md {size_ok}\n")
    code, out, err = world.conform("--all")
    assert (code, err) == (0, "")
    assert out.count("large:") == 1 and f"  large: RULES.md is {size_big} bytes" in out
    assert out.endswith("2 projects: all in line.\n")


@PLAIN
def test_a_line_with_a_way_is_not_used_a_line_that_cannot_be_read_is_skipped_and_the_rest_still_count(world):
    big, _ok, size_big, size_ok = two_claws(world)
    budget(world, f"code RULES.md 1\nRULES.md abc\nnothing\nRULES.md {size_ok}\n")
    code, out, err = world.conform("big-tools")
    assert (code, err) == (0, "")
    assert f"  large: RULES.md is {size_big} bytes, over the {size_ok} {NOTE}\n" in out
    budget(world, "code RULES.md 1\n")
    assert "large" not in world.conform("big-tools")[1]


@PLAIN
def test_json_and_the_sizes_table_carry_the_flag_as_they_carry_the_others(world):
    _big, _ok, size_big, size_ok = two_claws(world)
    budget(world, f"RULES.md {size_ok}\n")
    halves = {h["name"]: h for block in json.loads(world.conform("--all", "--json")[1])["blocks"] for h in block}
    assert halves["big-tools"]["large"] == [f"RULES.md is {size_big} bytes, over the {size_ok} {NOTE}"]
    assert "large" not in halves["ok-tools"]
    out = world.conform("--all", "--sizes")[1]
    assert "  big-tools: CLAUDE.md" in out and ", total" in out
    table = out.split("Start-up size in bytes, largest first:\n")[1]
    assert table.splitlines()[0].endswith(" (large)") and not table.splitlines()[1].endswith(" (large)")


@PLAIN
def test_a_template_with_no_budget_or_none_that_can_be_read_flags_nothing_and_a_start_up_flag_still_comes_first(world):
    big, _ok, _size_big, size_ok = two_claws(world)
    assert "large" not in world.conform("--all")[1]
    with open(os.path.join(world.template, "common", "budget"), "wb") as f:
        f.write(b"RULES.md 1\xff\n")
    code, out, err = world.conform("--all")
    assert (code, err) == (0, "") and "large" not in out
    budget(world, f"RULES.md {size_ok}\n")
    with open(os.path.join(big, "CLAUDE.md"), "a", encoding="utf-8") as f:
        f.write("y" * 41000)
    out = world.conform("big-tools")[1]
    assert out.index("  large: CLAUDE.md is") < out.index("  large: RULES.md is")
