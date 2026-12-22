"""conduct tokens counts a workflow's helper agents with the session that ran them, and shows them apart (PLAN.md,
Settled 240). Every transcript, project and price is invented; it reads only."""

import json
import os

import pytest
from conftest import tree
from test_conduct_tokens import HAIKU, OPUS, PRICES, named, prices, reply, soups, store, transcript

MAIN = ("soups-tools: 6 replies in 2 sessions and 3 helper agents; input 2,300,000, cache read 2,000,000, cache write 5m "
        "200,000, 1h 100,000, output 136,000{}; earliest reply 2026-10-18T08:00Z")
APART = ("soups-tools: of which workflows: 2 helper agents in 1 workflow, 2 replies; input 500,000, cache read 0, cache "
         "write 5m 0, 1h 0, output 30,000{}")


def workflow_file(world, folder, session, run, name, *lines):
    """A file of a workflow the session ran: <session>/subagents/workflows/<run>/<name>."""
    path = os.path.join(store(world), named(folder), session, "subagents", "workflows", run, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in lines))
    return path


def soups_with_a_workflow(world):
    """soups-tools as in the other tests (4 replies, 2 sessions, 1 helper), whose first session also ran a workflow of two
    helpers on two models."""
    folder = soups(world)
    workflow_file(world, folder, "s1", "wf_a1", "agent-w1.jsonl",
                  reply("w1", "2026-10-18T09:16:00Z", input=100_000, output=20_000))
    workflow_file(world, folder, "s1", "wf_a1", "agent-w2.jsonl",
                  reply("w2", "2026-10-18T09:17:00Z", model=HAIKU, input=400_000, output=10_000))
    workflow_file(world, folder, "s1", "wf_a1", "journal.jsonl", json.dumps({"type": "launched"}),
                  json.dumps({"type": "result", "agentId": "w1", "result": "done"}))
    workflow_file(world, folder, "s1", "wf_a1", "agent-w1.meta.json", "{}")
    return folder


def test_a_workflow_s_helpers_are_in_the_totals_and_on_a_line_of_their_own(world):
    folder = soups_with_a_workflow(world)
    path = prices(world)
    before = tree(os.path.join(store(world), named(folder)))
    code, out, err = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z")
    assert (code, err) == (0, "")
    assert out == (f"Tokens from 2026-10-18T09:00Z up to now (2026-10-18T09:40Z); dollars estimated at the prices of "
                   f"2026-12-01 in {path}:\n" + MAIN.format("; about $14.23") + "\n" + APART.format("; about $1.45") + "\n")
    assert tree(os.path.join(store(world), named(folder))) == before             # it only reads


def test_without_a_prices_file_the_workflows_line_gives_tokens_only(world):
    soups_with_a_workflow(world)
    out = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z")[1]
    assert out.splitlines()[1:] == [MAIN.format(""), APART.format("")]


def test_a_project_that_ran_no_workflow_has_no_such_line(world):
    soups(world)
    prices(world)
    out = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z")[1]
    assert "workflow" not in out and len(out.splitlines()) == 2


def test_a_workflow_helper_on_a_model_with_no_price_is_named_and_left_out_of_both_lines_dollars(world):
    soups_with_a_workflow(world)
    prices(world, PRICES.replace(HAIKU, "claude-other-1"))
    lines = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z")[1].splitlines()
    assert lines[1] == MAIN.format(f"; about $13.25, not counting {HAIKU}, which has no price")
    assert lines[2] == APART.format(f"; about $1.00, not counting {HAIKU}, which has no price")


def test_the_json_gives_the_workflows_apart_for_each_project_per_model_and_in_total(world):
    soups_with_a_workflow(world)
    stews = world.project("stews-tools", "code", sister="")
    transcript(world, stews, "t1", reply("n1", "2026-10-18T09:05:00Z", input=10, output=1))
    workflow_file(world, stews, "t1", "wf_c3", "agent-w5.jsonl", reply("w5", "2026-10-18T09:06:00Z", input=5, output=2))
    world.project("pies-tools", "code", sister="")
    prices(world)
    code, out, _ = world.conduct("tokens", "soups-tools", "stews-tools", "pies-tools", "--from", "2026-10-18T09:00Z",
                                 "--json")
    assert code == 0
    got = json.loads(out)
    soup, stew, pie = got["projects"]
    assert (soup["replies"], soup["sessions"], soup["helpers"]) == (6, 2, 3)
    assert soup["dollars"] == pytest.approx(14.23)
    w = soup["workflows"]
    assert (w["runs"], w["helpers"], w["replies"], w["unpriced"]) == (1, 2, 2, [])
    assert w["tokens"] == {"input": 500_000, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0, "output": 30_000}
    assert w["dollars"] == pytest.approx(1.45)
    assert w["by_model"][OPUS] == {"replies": 1, "tokens": {"input": 100_000, "cache_read": 0, "cache_write_5m": 0,
                                                            "cache_write_1h": 0, "output": 20_000},
                                   "dollars": pytest.approx(1.00)}
    assert w["by_model"][HAIKU]["dollars"] == pytest.approx(0.45) and set(w["by_model"]) == {OPUS, HAIKU}
    assert (stew["workflows"]["runs"], stew["workflows"]["helpers"], stew["workflows"]["tokens"]["input"]) == (1, 1, 5)
    nothing = {"input": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0, "output": 0}
    assert pie["workflows"] == {"runs": 0, "helpers": 0, "replies": 0, "tokens": nothing, "dollars": None,
                                "unpriced": [], "by_model": {}}
    total = got["total"]["workflows"]
    assert (total["runs"], total["helpers"], total["replies"], total["unpriced"]) == (2, 3, 3, [])
    assert total["tokens"] == {"input": 500_005, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0, "output": 30_002}
    assert total["dollars"] == pytest.approx(1.450075) and "by_model" not in total
    assert got["total"]["helpers"] == 4


def test_the_json_of_a_project_with_no_workflow_and_no_prices_file_has_the_part_all_zero(world):
    soups(world)
    got = json.loads(world.conduct("tokens", "soups-tools", "--json")[1])
    nothing = {"input": 0, "cache_read": 0, "cache_write_5m": 0, "cache_write_1h": 0, "output": 0}
    blank = {"runs": 0, "helpers": 0, "replies": 0, "tokens": nothing, "dollars": None, "unpriced": []}
    assert got["projects"][0]["workflows"] == dict(blank, by_model={})
    assert got["total"]["workflows"] == blank


def test_the_line_for_all_says_the_workflows_of_every_project_together(world):
    soups_with_a_workflow(world)
    stews = world.project("stews-tools", "code", sister="")
    transcript(world, stews, "t1", reply("n1", "2026-10-18T09:05:00Z", input=10, output=1))
    workflow_file(world, stews, "t1", "wf_c3", "agent-w5.jsonl", reply("w5", "2026-10-18T09:06:00Z", input=5, output=2))
    workflow_file(world, stews, "t1", "wf_d4", "agent-w6.jsonl", reply("w6", "2026-10-18T09:07:00Z", input=1, output=1))
    lines = world.conduct("tokens", "soups-tools", "stews-tools", "--from", "2026-10-18T09:00Z")[1].splitlines()
    assert lines[3] == ("stews-tools: 3 replies in 1 session and 2 helper agents; input 16, cache read 0, cache write 5m 0, 1h "
                        "0, output 4; earliest reply 2026-10-18T09:05Z")
    assert lines[4] == ("stews-tools: of which workflows: 2 helper agents in 2 workflows, 2 replies; input 6, cache read 0, "
                        "cache write 5m 0, 1h 0, output 3")
    assert lines[5] == ("all: 9 replies in 3 sessions and 5 helper agents; input 2,300,016, cache read 2,000,000, cache "
                        "write 5m 200,000, 1h 100,000, output 136,004")
    assert lines[6] == ("all: of which workflows: 4 helper agents in 3 workflows, 4 replies; input 500,006, cache read 0, "
                        "cache write 5m 0, 1h 0, output 30,003")
    assert len(lines) == 7


def test_a_workflow_helper_s_record_cut_short_is_said_and_the_rest_is_still_counted(world):
    folder = soups_with_a_workflow(world)
    workflow_file(world, folder, "s1", "wf_a1", "agent-w3.jsonl",
                  reply("w3", "2026-10-18T09:18:00Z", input=1, output=1), reply("w4", "2026-10-18T09:19:00Z", output=9)[:-30])
    lines = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z")[1].splitlines()
    assert lines[1].startswith("soups-tools: 7 replies in 2 sessions and 4 helper agents; input 2,300,001,")
    assert lines[2].startswith("soups-tools: of which workflows: 3 helper agents in 1 workflow, 3 replies; input 500,001,")
    assert lines[3] == "soups-tools: 1 line could not be read: not counted."
    assert len(lines) == 4


def test_a_helper_s_several_replies_and_a_model_unpriced_only_outside_the_workflows_are_said_where_they_belong(world):
    soups_with_a_workflow(world)
    stews = world.project("stews-tools", "code", sister="")
    transcript(world, stews, "t1", reply("n1", "2026-10-18T09:05:00Z", model="claude-other-1", input=10, output=1))
    workflow_file(world, stews, "t1", "wf_c3", "agent-w5.jsonl", reply("w5", "2026-10-18T09:06:00Z", input=5, output=2),
                  reply("w6", "2026-10-18T09:06:30Z", input=1, output=1), reply("w7", "2026-10-18T09:07:00Z", input=1, output=1))
    prices(world)
    out = world.conduct("tokens", "soups-tools", "stews-tools", "--from", "2026-10-18T09:00Z", "--json")[1]
    got = json.loads(out)
    stew = got["projects"][1]
    assert (stew["workflows"]["runs"], stew["workflows"]["helpers"], stew["workflows"]["replies"]) == (1, 1, 3)
    assert (stew["unpriced"], stew["workflows"]["unpriced"]) == (["claude-other-1"], [])
    assert (got["total"]["unpriced"], got["total"]["workflows"]["unpriced"]) == (["claude-other-1"], [])
    assert got["total"]["workflows"]["replies"] == 5
    lines = world.conduct("tokens", "soups-tools", "stews-tools", "--from", "2026-10-18T09:00Z")[1].splitlines()
    assert lines[4] == ("stews-tools: of which workflows: 1 helper agent in 1 workflow, 3 replies; input 7, cache read 0, "
                        "cache write 5m 0, 1h 0, output 4; about $0.00")
    assert lines[6].startswith("all: of which workflows: 3 helper agents in 2 workflows, 5 replies; input 500,007,")
    assert lines[6].endswith("; about $1.45")
