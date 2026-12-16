"""conform: what a session loads at its start, in bytes, and a flag on the large (Request 83, Settled 212). Sizes only."""

import json
import os
import re

import pytest
from conftest import write_tree
from test_conform_all import TEMPLATE, lay

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
SECRET = "SECRET-WORDS-THAT-MUST-NOT-APPEAR"


def padded(folder, rel, size):
    """Make a file in a folder exactly size bytes, with filler after what it holds."""
    path = os.path.join(folder, rel)
    with open(path, "ab") as f:
        f.write(b"y" * (size - os.path.getsize(path)))


def memory_of(world, folder, files):
    base = os.path.join(world.home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", folder), "memory")
    write_tree(base, files)
    return base


def two_claws(world):
    write_tree(world.template, TEMPLATE)
    big, ok = lay(world, "big-tools", "code"), lay(world, "ok-tools", "code")
    padded(big, "CLAUDE.md", 41000)
    padded(ok, "CLAUDE.md", 39000)
    return big, ok


@WAITING
def test_only_the_claude_md_over_the_limit_is_flagged_and_a_flag_is_a_note_not_a_gap(world):
    big, ok = two_claws(world)
    code, out, err = world.conform("--all")
    assert (code, err) == (0, "")
    assert out == (f"big-tools (code): {big}\n  in line\n  large: CLAUDE.md is 41,000 bytes, over the 40,000 of "
                   f"CLAUDE_MD_WARN\n\nok-tools (code): {ok}\n  in line\n\n2 projects: all in line.\n")
    code, out, _err = world.conform("big-tools")
    assert code == 0 and out == (f"big-tools (code): {big}\n  in line\n  large: CLAUDE.md is 41,000 bytes, over the "
                                 "40,000 of CLAUDE_MD_WARN\nThe claw is in line.\n")


@WAITING
def test_sizes_adds_each_projects_figures_and_a_table_largest_total_first(world):
    big, ok = two_claws(world)
    code, out, err = world.conform("--all", "--sizes")
    assert (code, err) == (0, "")
    assert out == (
        f"big-tools (code): {big}\n  in line\n  large: CLAUDE.md is 41,000 bytes, over the 40,000 of CLAUDE_MD_WARN\n"
        "  start-up: CLAUDE.md 41,000, rules 17, memory 0, total 41,017 bytes\n\n"
        f"ok-tools (code): {ok}\n  in line\n  start-up: CLAUDE.md 39,000, rules 16, memory 0, total 39,016 bytes\n\n"
        "Start-up size in bytes, largest first:\n"
        "  big-tools: CLAUDE.md 41,000, rules 17, memory 0, total 41,017 (large)\n"
        "  ok-tools: CLAUDE.md 39,000, rules 16, memory 0, total 39,016\n"
        "2 projects: all in line.\n")


@WAITING
def test_the_table_follows_the_totals_whatever_the_order_of_the_projects(world):
    big, ok = two_claws(world)
    padded(ok, "CLAUDE.md", 45000)
    padded(big, "CLAUDE.md", 41000)
    out = world.conform("--all", "--sizes")[1]
    assert out.index("  ok-tools: CLAUDE.md 45,000") < out.index("  big-tools: CLAUDE.md 41,000")


@WAITING
def test_the_rules_it_loads_are_counted_and_other_files_are_not(world):
    big, _ok = two_claws(world)
    write_tree(big, {"LOBSTER-RULES.md": "r" * 100, "PLAN.md": "p" * 5000})
    out = world.conform("--all", "--sizes")[1]
    assert "  start-up: CLAUDE.md 41,000, rules 117, memory 0, total 41,117 bytes\n" in out


@WAITING
def test_the_memory_folder_is_counted_by_the_name_claude_code_gives_it_and_flagged_over_its_limit(world):
    _big, ok = two_claws(world)
    memory_of(world, ok, {"MEMORY.md": f"{SECRET}\n" + "m" * 30, "notes/a.md": "a" * 21000})
    memory_of(world, "/somewhere/else", {"MEMORY.md": "m" * 90000})                   # another folder's: not counted
    code, out, err = world.conform("--all", "--sizes")
    assert (code, err) == (0, "")
    size = 21000 + 30 + len(SECRET) + 1
    assert f"  large: memory is {size:,} bytes, over the 20,000 of MEMORY_WARN\n" in out
    assert f"  start-up: CLAUDE.md 39,000, rules 16, memory {size:,}, total {39000 + 16 + size:,} bytes\n" in out
    assert SECRET not in out and SECRET not in world.conform("--all", "--json")[1]


@WAITING
def test_an_absent_memory_folder_and_one_that_cannot_be_read_are_not_faults(world):
    _big, ok = two_claws(world)
    base = memory_of(world, ok, {"MEMORY.md": "m" * 10, "locked/x.md": "x" * 500})
    os.chmod(os.path.join(base, "locked"), 0)
    try:
        code, out, err = world.conform("--all", "--sizes")
    finally:
        os.chmod(os.path.join(base, "locked"), 0o700)
    assert (code, err) == (0, "") and "ok-tools: CLAUDE.md 39,000, rules 16, memory 10, total 39,026" in out or os.geteuid() == 0


@WAITING
def test_the_limits_are_settings_and_the_flags_follow_them(world):
    _big, ok = two_claws(world)
    memory_of(world, ok, {"MEMORY.md": "m" * 21000})
    world.write_conf("CLAUDE_MD_WARN=30000\nMEMORY_WARN=25000\n")
    out = world.conform("--all")[1]
    assert out.count("  large: CLAUDE.md is") == 2 and "over the 30,000 of CLAUDE_MD_WARN" in out
    assert "memory is" not in out
    world.write_conf("CLAUDE_MD_WARN=41000\nMEMORY_WARN=20999\n")
    out = world.conform("--all")[1]
    assert "CLAUDE.md is" not in out and "  large: memory is 21,000 bytes, over the 20,999 of MEMORY_WARN\n" in out


@WAITING
def test_json_gives_the_flags_always_and_the_figures_with_sizes_and_nothing_else_changes(world):
    _big, _ok = two_claws(world)
    plain = json.loads(world.conform("--all", "--json")[1])
    halves = {h["name"]: h for block in plain["blocks"] for h in block}
    assert halves["big-tools"]["large"] == ["CLAUDE.md is 41,000 bytes, over the 40,000 of CLAUDE_MD_WARN"]
    assert "large" not in halves["ok-tools"] and "startup" not in halves["big-tools"]
    sized = json.loads(world.conform("--all", "--json", "--sizes")[1])
    halves = {h["name"]: h for block in sized["blocks"] for h in block}
    assert halves["big-tools"]["startup"] == {"claude_md": 41000, "rules": 17, "memory": 0, "total": 41017}
    assert halves["ok-tools"]["startup"] == {"claude_md": 39000, "rules": 16, "memory": 0, "total": 39016}
    assert sized["totals"] == plain["totals"]


@WAITING
def test_a_pair_named_alone_shows_each_halfs_figures_with_sizes(world):
    write_tree(world.template, TEMPLATE)
    nc = lay(world, "menus", "non-code", "menus-tools")
    tools = lay(world, "menus-tools", "code", "menus")
    code, out, err = world.conform("menus", "menus-tools", "--sizes")
    assert (code, err) == (0, "")
    assert out == (f"menus (non-code): {nc}\n  in line\n  start-up: CLAUDE.md 51, rules 13, memory 0, total 64 bytes\n"
                   f"menus-tools (code): {tools}\n  in line\n  start-up: CLAUDE.md 51, rules 19, memory 0, total 70 bytes\n"
                   "Both halves are in line.\n"), out


@WAITING
def test_sizes_alone_with_nothing_to_size_and_a_project_that_cannot_be_checked_say_nothing_odd(world):
    write_tree(world.template, TEMPLATE)
    lay(world, "menus", "non-code", "menus-tools")
    with open(os.path.join(world.non_code, "menus", "lobster.conf"), "w") as f:
        f.write("KIND=bogus\n")
    _code, out, _err = world.conform("--all", "--sizes")
    assert "cannot be checked" in out and "Start-up size" not in out


@WAITING
def test_a_bad_limit_is_refused_naming_the_line_and_nothing_is_checked(world):
    write_tree(world.template, TEMPLATE)
    world.write_conf("MEMORY_WARN=lots\n")
    code, out, err = world.conform("--all")
    assert code == 2 and out == ""
    assert "line 1: MEMORY_WARN must be a whole number from 1 to 1000000000" in err
