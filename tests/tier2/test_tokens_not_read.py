"""conduct tokens names the transcripts it may not read, beside what it printed before: its figures may be too low by them. Everything is invented."""

import json
import os

import pytest
from test_conduct_status import entry
from test_conduct_tokens import named, prices, reply, soups, store, transcript
from test_conduct_usage import shut


def tokens(world, *argv):
    code, out, err = world.conduct("tokens", *argv)
    assert (code, err) == (0, "")
    return out


def total_and_rows(world, *argv):
    found = json.loads(tokens(world, *argv, "--json"))
    return found["total"], {row["project"]: row for row in found["projects"]}


def closed(world, request, folder, ident="s9", when="2026-10-18T09:40:00Z", **how):
    return shut(request, transcript(world, folder, ident, reply(ident, when, output=40_000), **how))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_that_may_not_be_read_is_named_and_the_rest_is_as_it_was(world, request):
    prices(world)
    folder = soups(world)
    before, (total, rows) = tokens(world, "soups-tools"), total_and_rows(world, "soups-tools")
    assert rows["soups-tools"].pop("unread_transcripts") == [] and total.pop("unread_transcripts") == []
    path = closed(world, request, folder)
    assert tokens(world, "soups-tools") == (before + f"soups-tools: 1 transcript that cannot be read was not counted, so its figures may be too low: {path}.\n")
    now_total, now_rows = total_and_rows(world, "soups-tools")
    assert now_rows["soups-tools"].pop("unread_transcripts") == [path] and now_total.pop("unread_transcripts") == [path]
    assert (now_total, now_rows) == (total, rows)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_project_of_which_none_can_be_read_is_not_said_to_have_none(world, request):
    folder = world.project("stews-tools", "code", sister="")
    path, _second = closed(world, request, folder), closed(world, request, folder, "s99")
    assert tokens(world, "stews-tools").splitlines()[1:] == [
        f"stews-tools: 2 transcripts that cannot be read were not counted, so its figures may be too low: {path} and 1 more."]
    assert total_and_rows(world, "stews-tools")[1]["stews-tools"]["counted"] is False


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_last_changed_before_the_period_is_not_named(world, request):
    folder = soups(world)
    path = transcript(world, folder, "s9", reply("s9", "2025-10-18T09:40:00Z", output=40_000))
    os.utime(path, (1_000_000_000, 1_000_000_000))
    shut(request, path)
    assert "cannot be read" not in tokens(world, "soups-tools", "--from", "2026-10-18T09:00:00Z")
    assert "1 transcript that cannot be read" in tokens(world, "soups-tools")


@pytest.mark.parametrize("whose, said", [pytest.param("s1", 1, marks=pytest.mark.xfail(strict=True, reason="waiting for the code")), ("s2", 0)])
def test_with_one_session_asked_for_only_its_own_are_named(world, request, whose, said):
    folder = world.project("soups-tools", "code", sister="")
    ids = {name: f"{name * 4}-0000-4000-8000-000000000000" for name in ("s1", "s2")}
    for ident in ids.values():
        transcript(world, folder, ident, reply(ident, "2026-10-18T09:40:00Z", output=40_000))
    path = os.path.join(store(world), named(folder), ids["s1"], "subagents", "agent-1.jsonl")
    os.makedirs(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as f:
        f.write("{}\n")
    shut(request, path)
    assert tokens(world, "soups-tools", "--session", ids[whose]).count("transcript that cannot be read") == said


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_all_names_one_once_in_the_total_though_two_projects_might_own_it(world, request):
    folder = world.project("soups-tools", "code", sister="")
    other = world.project("soups", "code", sister="")
    for at, ident in ((folder, "s1"), (other, "s2")):
        transcript(world, at, ident, reply(ident, "2026-10-18T09:40:00Z", output=40_000))
    path = closed(world, request, folder)
    world.listing([entry("soups"), entry("soups-tools")])
    total, rows = total_and_rows(world, "--all")
    assert total["unread_transcripts"] == [path] and [row["unread_transcripts"] for row in rows.values()] == [[path], [path]]
