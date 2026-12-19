"""conform: a PLAN.md or DIARY.md over its limit is a note, never a gap (Request 93, Settled 218)."""

import json
import os

import pytest
from conftest import tree, write_tree
from test_conform_all import TEMPLATE, lay
from test_conform_sizes import padded


def paper(folder, name, size):
    with open(os.path.join(folder, name), "wb") as f:
        f.write(b"x" * size)


def claw(world, name="big-tools", **more):
    write_tree(world.template, TEMPLATE)
    return lay(world, name, "code", **more)


def tools_conf(world, text):
    write_tree(world.home, {".lobster-tools.conf": text})


def test_a_plan_or_diary_one_byte_over_is_noted_one_at_the_limit_is_not_and_the_exit_code_stays_0(world):
    big = claw(world)
    paper(big, "PLAN.md", 100000)
    paper(big, "DIARY.md", 100001)
    note = "  large: DIARY.md is 100,001 bytes, over the 100,000 of DIARY_MD_WARN\n"
    assert world.conform("big-tools") == (0, f"big-tools (code): {big}\n  in line\n{note}The claw is in line.\n", "")
    assert world.conform("--all") == (0, f"big-tools (code): {big}\n  in line\n{note}\n1 project: all in line.\n", "")
    paper(big, "PLAN.md", 100001)
    assert world.conform("--all")[1].count("  large: ") == 2


def test_the_notes_follow_those_on_what_is_loaded_at_the_start_and_json_lists_them_together(world):
    big = claw(world)
    padded(big, "CLAUDE.md", 41000)
    paper(big, "PLAN.md", 120000)
    paper(big, "DIARY.md", 462268)
    (half,), = json.loads(world.conform("--all", "--json")[1])["blocks"]
    assert half["large"] == ["CLAUDE.md is 41,000 bytes, over the 40,000 of CLAUDE_MD_WARN",
                             "PLAN.md is 120,000 bytes, over the 100,000 of PLAN_MD_WARN",
                             "DIARY.md is 462,268 bytes, over the 100,000 of DIARY_MD_WARN"]
    assert "papers" not in half


def test_sizes_shows_the_files_that_are_there_apart_from_the_start_up_total_and_its_mark(world):
    big = claw(world)
    paper(big, "DIARY.md", 462268)
    start = "CLAUDE.md 35, rules 17, memory 0, total 52"
    out = world.conform("--all", "--sizes")[1]
    assert out == (f"big-tools (code): {big}\n  in line\n  large: DIARY.md is 462,268 bytes, over the 100,000 of DIARY_MD_WARN\n"
                   f"  start-up: {start} bytes\n  plan and diary: DIARY.md 462,268 bytes (read in parts: not in the start-up "
                   f"total)\n\nStart-up size in bytes, largest first:\n  big-tools: {start}\n1 project: all in line.\n")
    paper(big, "PLAN.md", 5000)
    assert ("  plan and diary: PLAN.md 5,000, DIARY.md 462,268 bytes (read in parts: not in the start-up total)\n"
            in world.conform("big-tools", "--sizes")[1])
    padded(big, "CLAUDE.md", 41000)
    assert "total 41,017 (large)\n" in world.conform("--all", "--sizes")[1]


def test_json_with_sizes_gives_both_files_null_for_one_that_is_not_there(world):
    big = claw(world)
    paper(big, "PLAN.md", 0)
    (half,), = json.loads(world.conform("--all", "--json", "--sizes")[1])["blocks"]
    assert "  plan and diary: PLAN.md 0 bytes (" in world.conform("--all", "--sizes")[1]
    assert half["papers"] == {"plan_md": 0, "diary_md": None} and sorted(half["startup"]) == [
        "claude_md", "memory", "rules", "total"]
    assert "large" not in half


def test_a_public_tools_projects_files_are_those_of_the_outer_folder_never_the_checkouts(world):
    outer = claw(world, public=True)
    paper(outer, "PLAN.md", 100001)
    paper(os.path.join(outer, "big-tools"), "DIARY.md", 300000)
    out = world.conform("--all")[1]
    assert "  large: PLAN.md is 100,001 bytes" in out and "over the 100,000 of DIARY_MD_WARN" not in out


@pytest.mark.parametrize("kind", ["non-code", "feeler", "conductor"])
def test_every_kind_of_project_is_measured_the_conductor_too(world, kind):
    write_tree(world.template, TEMPLATE)
    if kind == "conductor":
        folder = world.conductor("maestro")
        lay(world, "maestro-tools", "code", "maestro")
    else:
        folder = lay(world, "maestro", kind, "maestro-tools" if kind == "non-code" else "")
    paper(folder, "DIARY.md", 100001)
    assert "  large: DIARY.md is 100,001 bytes, over the 100,000 of DIARY_MD_WARN\n" in world.conform("--all")[1]


def test_the_limits_come_from_lobster_tools_settings_and_the_path_of_that_file_is_a_setting(world):
    big = claw(world)
    paper(big, "PLAN.md", 100001)
    tools_conf(world, "MAIL_ROOT=~/elsewhere\nPLAN_MD_WARN=100,001\n")
    assert "large:" not in world.conform("--all")[1]
    tools_conf(world, "PLAN_MD_WARN=100,000\n")
    assert "over the 100,000 of PLAN_MD_WARN" in world.conform("--all")[1]
    write_tree(world.home, {"other.conf": "PLAN_MD_WARN=90000\n"})
    world.write_conf("LOBSTER_TOOLS_CONF=~/other.conf\n")
    assert "over the 90,000 of PLAN_MD_WARN" in world.conform("--all")[1]


@pytest.mark.parametrize("argv", [("--all",), ("big-tools",)])
def test_a_limit_that_is_not_a_number_stops_conform_before_it_checks_anything(world, argv):
    claw(world)
    tools_conf(world, 'DIARY_MD_WARN=a lot of "bytes" $HOME\n')
    assert world.conform(*argv) == (2, "", (f"conform: {world.home}/.lobster-tools.conf: DIARY_MD_WARN is \"a lot of \"bytes\" "
                                           "$HOME\": give a whole number of bytes, such as 100000\n"))


def test_with_neither_file_there_nothing_is_said_of_them(world):
    claw(world)
    out = world.conform("--all", "--sizes")[1]
    assert "in line" in out and "plan and diary" not in out and "large:" not in out


def test_conform_writes_nothing_and_never_shows_what_the_files_hold(world):
    big = claw(world)
    with open(os.path.join(big, "DIARY.md"), "w") as f:
        f.write("SECRET-WORDS " * 10000)
    before = tree(world.code)
    out = world.conform("--all", "--sizes")[1] + world.conform("--all", "--sizes", "--json")[1]
    assert out.count("DIARY_MD_WARN") == 2 and "SECRET" not in out and tree(world.code) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_help_of_both_commands_says_so(world):
    shown = " ".join(world.conform("--help")[1].split())
    assert "CLAUDE_MD_WARN, MEMORY_WARN, PLAN_MD_WARN or DIARY_MD_WARN is always flagged" in shown
    assert "and the PLAN.md and DIARY.md beside it" in shown
    assert "every PLAN.md and DIARY.md over its limit" in " ".join(world.conduct("--help")[1].split())
