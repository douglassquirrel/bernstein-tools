"""conduct growth (Request 150, first step): each session's growth over its last replies, fastest first, and what it read in them. It only reads.
Every session and figure is invented."""

import json
import os

import pytest
from conftest import tree
from test_conduct_live import listed
from test_conduct_status import entry
from test_conduct_tokens import named, store

from tests.tier1.test_growth import begun, goes_on

pytestmark = pytest.mark.xfail(strict=True, reason="waiting for the code")
ONE, TWO, THREE = (f"{n * 8}-0000-4000-8000-000000000000" for n in "123")
HEAD = "Growth over the last {} replies of each project's newest session, in tokens a reply, fastest first (at 2026-10-18T09:40Z):\n"


def works(world, name, ident, replies, each):
    """A project whose session, alive, has gone on for so many replies since its start-up."""
    folder = world.project(name, "code", sister="")
    talk = goes_on(begun(), replies, each)
    for row in talk.rows:
        row["cwd"] = folder
    text = [json.dumps(row).replace("soups-tools", name) + "\n" for row in talk.rows]
    path = os.path.join(store(world), named(folder), ident + ".jsonl")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(text))
    return listed(folder, sid=ident)


def three(world, extra=""):
    world.write_conf(extra)
    world.live([works(world, "pies-tools", ONE, 60, 1_000), works(world, "soups-tools", TWO, 60, 6_500), works(world, "stews-tools", THREE, 12, 9_000)])
    world.listing([entry(name) for name in ("pies-tools", "soups-tools", "stews-tools")])


def test_everybody_at_work_fastest_first_and_those_with_no_figure_last(world):
    three(world, "GROWTH_BUDGET=6000\n")
    code, out, err = world.conduct("growth")
    assert (code, err) == (0, "")
    lines = out.splitlines(True)
    assert lines[0] == HEAD.format(50)
    assert lines[1] == "soups-tools: 6,500 a reply, OVER the 6,000 of GROWTH_BUDGET: from 177,500 to 502,500; session 22222222, newest reply 2026-10-18T10:05Z\n"
    assert lines[2:5] == ["  read in that stretch, 6,725 bytes, largest first:\n", "    159  command: Work 59\n", "    158  command: Work 58\n"]
    assert lines[13] == "    and 40 more, 5,180 bytes (--json has them)\n"
    assert lines[14] == "pies-tools: 1,000 a reply: from 122,500 to 172,500; session 11111111, newest reply 2026-10-18T10:05Z\n"
    assert lines[-1] == "stews-tools: no figure yet: 12 replies since its start-up, of 50; session 33333333\n"


def test_with_no_line_set_none_is_over(world):
    three(world)
    code, out, _err = world.conduct("growth")
    assert code == 0 and "soups-tools: 6,500 a reply: from " in out and "OVER" not in out


def test_the_stretch_is_a_setting(world):
    three(world, "GROWTH_STRETCH=10\n")
    out = world.conduct("growth")[1]
    assert out.startswith(HEAD.format(10) + "stews-tools: 9,000 a reply: from 130,500 to 220,500; ")


def test_the_json_has_everything(world):
    three(world, "GROWTH_BUDGET=6000\n")
    found = json.loads(world.conduct("growth", "soups-tools", "--json")[1])
    (row,) = found.pop("projects")
    assert found == {"now": "2026-10-18T09:40:00Z", "stretch": 50, "budget": 6000}
    assert (row["project"], row["session"], row["alive"], row["note"], row["rate"], row["over"], row["replies"]) == ("soups-tools", TWO, True, None, 6_500, True, 50)
    assert len(row["read"]) == 50 and row["read_bytes"] == 6_725


def test_what_cannot_be_seen_is_said_last_and_the_rest_goes_on(world):
    three(world)
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    code, out, _err = world.conduct("growth", "recipes", "soups-tools")
    assert code == 0 and out.splitlines()[-1] == "recipes: runs in Claude Cowork, whose files hold no token figures: no growth figure."
    world.live([])
    world.listing([])
    assert world.conduct("growth") == (0, "No project has a session at work.\n", "")


def test_it_writes_nothing(world):
    three(world)
    before = tree(world.home)
    assert world.conduct("growth", "soups-tools")[0] == 0 and tree(world.home) == before


def test_help_names_it(world):
    assert "conduct growth [PROJECT ...] [--json]\n" in world.conduct("--help")[1]


@pytest.mark.parametrize("line, why", [
    ("GROWTH_BUDGET=99", "GROWTH_BUDGET must be 0 (none) or a whole number from 100 to 1000000"),
    ("GROWTH_STRETCH=9", "GROWTH_STRETCH must be a whole number from 10 to 1000"), ("GROWTH_STRETCH=0", "GROWTH_STRETCH must be a whole number from 10 to 1000")])
def test_a_setting_that_is_no_such_number_is_refused(world, line, why):
    world.write_conf(line + "\n")
    code, _out, err = world.conduct("growth")
    assert code == 2 and why in err
