"""conduct waiting: each project whose PLAN.md or DIARY.md is over its limit (Request 93, Settled 218). Sizes invented."""

import json
import os

import pytest
from conftest import tree, write_tree
from test_conduct_context import LIVE
from test_conduct_waiting import a_world
from test_conduct_waiting_budget import over

waits = pytest.mark.xfail(strict=True, reason="waiting for the code")
HEAD = "Plans and diaries over their limit:\n"


def paper(folder, name, size):
    with open(os.path.join(folder, name), "wb") as f:
        f.write(b"x" * size)


@waits
def test_each_project_over_has_a_line_the_largest_file_first_before_the_projects_blocks(world):
    w = a_world(world)
    paper(w["outer"], "PLAN.md", 120000)
    paper(w["outer"], "DIARY.md", 130000)
    paper(w["recipes"], "DIARY.md", 907107)
    paper(w["bernstein"], "DIARY.md", 100001)                                  # the conductor counts too
    paper(w["video"], "PLAN.md", 100000)                                       # exactly at the limit
    code, out, err = world.conduct("waiting")
    assert (code, err) == (0, "")
    assert out.startswith(
        HEAD + "  recipes: DIARY.md is 907,107 bytes, over the 100,000 of DIARY_MD_WARN\n"
        "  recipes-tools: DIARY.md is 130,000 bytes, over the 100,000 of DIARY_MD_WARN; "
        "PLAN.md is 120,000 bytes, over the 100,000 of PLAN_MD_WARN\n"
        "  bernstein: DIARY.md is 100,001 bytes, over the 100,000 of DIARY_MD_WARN\n\nbernstein\n")


@waits
def test_projects_of_one_size_are_in_name_order_whatever_folder_they_are_in(world):
    w = a_world(world)
    for at in ("video", "recipes", "outer"):
        paper(w[at], "PLAN.md", 100001)
    names = [line.split(":")[0].strip() for line in world.conduct("waiting")[1].split("\n\n")[0].splitlines()[1:]]
    assert names == ["recipes", "recipes-tools", "video-tools"]


@waits
def test_json_has_the_same_as_a_list_and_an_empty_one_with_none_over(world):
    w = a_world(world)
    assert json.loads(world.conduct("waiting", "--json")[1])["papers_over"] == []
    paper(w["outer"], "PLAN.md", 120000)
    said = json.loads(world.conduct("waiting", "--json")[1])
    assert said["papers_over"] == [{"project": "recipes-tools", "folder": w["outer"], "files": [
        {"file": "PLAN.md", "bytes": 120000, "limit": 100000, "setting": "PLAN_MD_WARN"}]}]


@waits
def test_with_none_over_the_part_is_left_out_and_a_checkouts_own_files_are_not_the_projects(world):
    w = a_world(world)
    paper(w["checkout"], "PLAN.md", 300000)
    paper(w["filer"], "DIARY.md", 300000)                                      # a repository that is no lobster project
    assert HEAD not in world.conduct("waiting")[1]
    paper(w["outer"], "PLAN.md", 300000)
    assert world.conduct("waiting")[1].count("300,000 bytes") == 1


@waits
def test_the_part_comes_after_the_sessions_over_their_token_budget(world):
    w = a_world(world)
    world.live([over(world, w, ident=LIVE)])
    paper(w["recipes"], "PLAN.md", 100001)
    parts = world.conduct("waiting")[1].split("\n\n")
    assert [p.splitlines()[0] for p in parts[:3]] == ["Sessions over their token budget:", HEAD.strip(), "bernstein"]


@waits
def test_a_large_file_is_not_something_waiting_and_changes_no_total_and_no_exit_code(world):
    w = a_world(world)
    before = json.loads(world.conduct("waiting", "--json")[1])
    paper(w["recipes"], "DIARY.md", 500000)
    code, out, _err = world.conduct("waiting", "--json")
    after = json.loads(out)
    assert code == 0 and len(after["papers_over"]) == 1 and after["totals"] == before["totals"]
    assert after["projects"] == before["projects"]


@waits
def test_the_limits_come_from_lobster_tools_settings(world):
    w = a_world(world)
    paper(w["recipes"], "DIARY.md", 5001)
    write_tree(world.home, {".lobster-tools.conf": "DIARY_MD_WARN=5_000\n"})
    assert world.conduct("waiting")[1].startswith(
        HEAD + "  recipes: DIARY.md is 5,001 bytes, over the 5,000 of DIARY_MD_WARN\n\n")


@waits
def test_a_bad_limit_stops_waiting_before_it_asks_anything_and_no_other_verb(world):
    a_world(world)
    write_tree(world.home, {".lobster-tools.conf": "PLAN_MD_WARN=lots\n"})
    assert world.conduct("waiting") == (2, "", (f"conduct: {world.home}/.lobster-tools.conf: PLAN_MD_WARN is \"lots\": give a "
                                               "whole number of bytes, such as 100000\n"))
    assert world.calls() == []
    assert world.conduct("status")[0] == 0


@waits
@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every folder")
@pytest.mark.parametrize("where", ["", "video"])
def test_a_folder_that_cannot_be_looked_into_is_named_and_the_rest_is_reported(world, where):
    w = a_world(world)
    paper(w["recipes"], "DIARY.md", 100001)
    locked = os.path.join(world.code, where, "locked $HOME-tools")
    write_tree(locked, {"lobster.conf": "KIND=code\n"})
    paper(locked, "DIARY.md", 900000)
    os.chmod(locked, 0)
    try:
        code, out, err = world.conduct("waiting")
    finally:
        os.chmod(locked, 0o700)
    assert code == 0 and out.startswith(HEAD + "  recipes: DIARY.md") and "900,000" not in out
    assert err == f"conduct waiting: {locked} cannot be read: whether it is a project, and how big its PLAN.md and DIARY.md are, " \
                  "is not known\n"


@waits
def test_waiting_still_writes_nothing(world):
    w = a_world(world)
    paper(w["recipes"], "DIARY.md", 100001)
    before = tree(world.code), tree(world.non_code), tree(world.mail)
    assert HEAD in world.conduct("waiting")[1]
    assert (tree(world.code), tree(world.non_code), tree(world.mail)) == before
