"""conduct tokens (PLAN.md, "`conduct tokens`", Settled 209): a project's token use by kind and its estimated cost over a
period, from its transcripts. Every transcript, project and price is invented; it reads only."""

import json
import os
import subprocess
import sys

import pytest
from conftest import tree
from test_conduct_status import entry

OPUS, HAIKU = "claude-opus-5-5", "claude-haiku-5-5"
PRICES = ("# invented\nDATE=2026-12-01\n"
          f"{OPUS} input=5 output=25 cache_read=0.5 cache_write_5m=6.25 cache_write_1h=10\n"
          f"{HAIKU} input=1 output=5 cache_read=0.1 cache_write_5m=1.25 cache_write_1h=2\n")


def store(world):
    return os.path.join(world.home, ".claude", "projects")


def named(folder):
    return "".join(c if c.isascii() and c.isalnum() else "-" for c in folder)


def reply(mid, when, model=OPUS, input=0, read=0, write=0, w1h=None, output=0, cwd=None):
    usage = {"input_tokens": input, "cache_creation_input_tokens": write, "cache_read_input_tokens": read,
             "output_tokens": output}
    if w1h is not None:
        usage["cache_creation"] = {"ephemeral_5m_input_tokens": write - w1h, "ephemeral_1h_input_tokens": w1h}
    row = {"type": "assistant", "timestamp": when, "message": {"id": mid, "model": model, "usage": usage}}
    if cwd:
        row["cwd"] = cwd
    return json.dumps(row)


def transcript(world, folder, ident, *lines, cwd=None, helper_of=None):
    """A session's transcript (or, with helper_of, a helper agent's) in the store, its first line saying its cwd."""
    cwd = cwd or folder
    base = os.path.join(store(world), named(cwd))
    path = (os.path.join(base, helper_of, "subagents", ident + ".jsonl") if helper_of
            else os.path.join(base, ident + ".jsonl"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    first = json.dumps({"type": "user", "timestamp": "2026-10-18T07:00:00Z", "cwd": cwd, "message": {"content": "hi"}})
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(line + "\n" for line in (first,) + lines))
    return path


def prices(world, text=PRICES):
    path = os.path.join(world.home, ".bernstein", "token-prices.conf")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def soups(world):
    """soups-tools: two sessions (one started in a folder inside it) and a helper agent; a reply before 09:00Z."""
    folder = world.project("soups-tools", "code", sister="")
    transcript(world, folder, "s1",
               reply("m0", "2026-10-18T08:00:00Z", input=99_999),
               reply("m1", "2026-10-18T09:10:00Z", input=1_000_000, read=2_000_000, write=300_000, w1h=100_000,
                     output=50_000),
               reply("m1", "2026-10-18T09:10:01Z", input=1_000_000, read=2_000_000, write=300_000, w1h=100_000,
                     output=50_000),
               reply("m2", "2026-10-18T09:20:00Z", input=200_000, output=10_000))
    transcript(world, folder, "s2", reply("m3", "2026-10-18T09:30:00Z", input=100_000, output=40_000),
               cwd=os.path.join(folder, "sub"))
    transcript(world, folder, "agent-h1", reply("h1", "2026-10-18T09:15:00Z", model=HAIKU, input=500_000, output=6_000),
               helper_of="s1")
    return folder


LINE = ("soups-tools: 4 replies in 2 sessions and 1 helper agent; input 1,800,000, cache read 2,000,000, cache write 5m "
        "200,000, 1h 100,000, output 106,000{}; earliest reply 2026-10-18T08:00Z")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_project_s_tokens_and_dollars_over_a_period(world):
    soups(world)
    path = prices(world)
    code, out, err = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z")
    assert (code, err) == (0, "")
    assert out == (f"Tokens from 2026-10-18T09:00Z up to now (2026-10-18T09:40Z); dollars estimated at the prices of "
                   f"2026-12-01 in {path}:\n" + LINE.format("; about $12.78") + "\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_without_a_prices_file_it_gives_tokens_only_and_says_why(world):
    soups(world)
    code, out, _ = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z", "--to", "2026-10-18T10:00Z")
    path = os.path.join(world.home, ".bernstein", "token-prices.conf")
    assert code == 0
    assert out == (f"Tokens from 2026-10-18T09:00Z up to 2026-10-18T10:00Z; no dollars: there is no prices file {path} "
                   "(TOKEN_PRICES).\n" + LINE.format("") + "\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_model_with_no_price_is_named_and_left_out_of_the_dollars(world):
    soups(world)
    prices(world, PRICES.replace(HAIKU, "claude-other-1"))
    out = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z")[1]
    assert f"; about $12.25, not counting {HAIKU}, which has no price;" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_json_gives_the_same_figures_per_project_per_model_and_in_total(world):
    folder = soups(world)
    prices(world)
    code, out, _ = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:00Z", "--json")
    assert code == 0
    got = json.loads(out)
    assert (got["from"], got["to"], got["now"]) == ("2026-10-18T09:00:00Z", None, "2026-10-18T09:40:00Z")
    assert got["prices"]["date"] == "2026-12-01"
    (p,) = got["projects"]
    assert (p["project"], p["folder"], p["counted"], p["note"]) == ("soups-tools", folder, True, None)
    assert (p["replies"], p["sessions"], p["helpers"], p["earliest"]) == (4, 2, 1, "2026-10-18T08:00:00Z")
    assert p["tokens"] == {"input": 1_800_000, "cache_read": 2_000_000, "cache_write_5m": 200_000,
                           "cache_write_1h": 100_000, "output": 106_000}
    assert p["dollars"] == pytest.approx(12.78) and p["unpriced"] == []
    assert p["by_model"][HAIKU]["replies"] == 1 and p["by_model"][HAIKU]["dollars"] == pytest.approx(0.53)
    assert p["by_model"][OPUS]["tokens"]["output"] == 100_000
    assert got["total"]["replies"] == 4 and got["total"]["dollars"] == pytest.approx(12.78)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_several_projects_get_a_total_and_one_it_cannot_count_is_said(world):
    soups(world)
    stews = world.project("stews-tools", "code", sister="")
    transcript(world, stews, "t1", reply("n1", "2026-10-18T09:05:00Z", input=10, output=1))
    world.project("pies-tools", "code", sister="")
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    code, out, _ = world.conduct("tokens", "soups-tools", "stews-tools", "pies-tools", "recipes", "--from",
                                 "2026-10-18T09:00Z")
    assert code == 0
    lines = out.splitlines()
    assert lines[1] == LINE.format("")
    assert lines[2] == ("stews-tools: 1 reply in 1 session; input 10, cache read 0, cache write 5m 0, 1h 0, output 1; "
                        "earliest reply 2026-10-18T09:05Z")
    assert lines[3] == f"pies-tools: no transcripts for its folder in {store(world)}."
    assert lines[4] == "recipes: runs in Claude Cowork, whose files hold no token figures: not counted."
    assert lines[5] == ("all: 5 replies in 3 sessions and 1 helper agent; input 1,800,010, cache read 2,000,000, cache "
                        "write 5m 200,000, 1h 100,000, output 106,001")
    assert len(lines) == 6


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_all_is_every_mailbox_with_a_project_and_a_conductor_is_counted_too(world):
    soups(world)
    conductor = world.conductor("bernstein")
    transcript(world, conductor, "c1", reply("k1", "2026-10-18T09:01:00Z", input=3, output=2))
    world.listing([entry("bernstein", "fresh"), entry("soups-tools", None), entry("nowhere", None)])
    code, out, _ = world.conduct("tokens", "--all", "--from", "2026-10-18T09:00Z")
    assert code == 0
    lines = out.splitlines()
    assert lines[1].startswith("bernstein: 1 reply in 1 session; input 3, ")
    assert lines[2] == LINE.format("")
    assert lines[3] == "nowhere: no project folder for this mailbox: not counted."
    assert lines[4].startswith("all: 5 replies in 3 sessions and 1 helper agent; ")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_period_with_no_replies_says_so_with_the_earliest_reply_found(world):
    soups(world)
    out = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:35Z")[1]
    assert out.splitlines()[1] == "soups-tools: no replies in the period; earliest reply 2026-10-18T08:00Z"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_lines_it_cannot_read_and_replies_not_the_shape_expected_are_said_and_not_added_in(world):
    folder = world.project("soups-tools", "code", sister="")
    transcript(world, folder, "s1", reply("m1", "2026-10-18T09:10:00Z", input=4), "{half a line",
               json.dumps({"type": "assistant", "timestamp": "2026-10-18T09:11:00Z", "message": {"id": "x", "model": OPUS}}),
               json.dumps({"type": "assistant", "timestamp": "2026-10-18T09:12:00Z", "message": {"id": "y", "model": OPUS}}))
    lines = world.conduct("tokens", "soups-tools")[1].splitlines()
    assert lines[0].startswith("Tokens from the first reply up to now (2026-10-18T09:40Z); ")
    assert lines[1].startswith("soups-tools: 1 reply in 1 session; input 4, ")
    assert lines[2] == "soups-tools: 1 line could not be read and 2 replies were not the shape expected: not counted."


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv, why", [
    (("soups-tools", "--from", "yesterday"), "--from yesterday is not a time: give YYYY-MM-DDTHH:MMZ or YYYY-MM-DD (UTC)"),
    (("soups-tools", "--to", "2026-10-18 10:00"),
     "--to 2026-10-18 10:00 is not a time: give YYYY-MM-DDTHH:MMZ or YYYY-MM-DD (UTC)"),
    (("soups-tools", "--from", "2026-10-18T10:00Z", "--to", "2026-10-18T10:00Z"), "--from must be before --to"),
    (("soups-tools", "--all"), "name projects or give --all, not both"),
    ((), "name a project, or give --all"),
])
def test_a_bad_argument_is_exit_2_and_nothing_is_read(world, argv, why):
    world.project("soups-tools", "code", sister="")
    assert world.conduct("tokens", *argv) == (2, "", f"conduct: {why}\n")
    assert world.calls() == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_prices_file_that_is_wrong_is_exit_2_naming_it_and_the_line(world):
    soups(world)
    path = prices(world, "DATE=2026-12-01\nclaude-x input=1\n")
    code, out, err = world.conduct("tokens", "soups-tools")
    assert (code, out) == (2, "")
    assert err == (f"conduct: the prices file {path}: line 2: claude-x needs input, output, cache_read, cache_write_5m and "
                   "cache_write_1h\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_unknown_project_is_exit_3(world):
    code, _, err = world.conduct("tokens", "nobody-tools")
    assert code == 3 and err.startswith("conduct: no project nobody-tools")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_transcripts_that_cannot_be_read_are_exit_4(world):
    world.project("soups-tools", "code", sister="")
    os.makedirs(os.path.dirname(store(world)), exist_ok=True)
    with open(store(world), "w") as f:
        f.write("not a folder")
    code, out, err = world.conduct("tokens", "soups-tools")
    assert (code, out) == (4, "")
    assert err.startswith(f"conduct: the transcripts in {store(world)} cannot be read (")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_writes_nothing_and_runs_nothing_for_named_projects(world):
    soups(world)
    prices(world)
    before = tree(world.home)
    assert world.conduct("tokens", "soups-tools", "--json")[0] == 0
    assert tree(world.home) == before and world.calls() == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_prices_file_is_a_setting(world, tmp_path):
    soups(world)
    elsewhere = tmp_path / "my prices.conf"
    elsewhere.write_text(PRICES.replace("2026-12-01", "2026-11-30"))
    world.write_conf(f"TOKEN_PRICES={elsewhere}\n")
    assert f"at the prices of 2026-11-30 in {elsewhere}:" in world.conduct("tokens", "soups-tools")[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_help_names_tokens(world):
    code, out, _ = world.conduct("--help")
    assert code == 0 and "conduct tokens PROJECT [PROJECT ...] | --all [--from TIME] [--to TIME] [--json]" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_command_runs_as_a_program(world):
    soups(world)
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    done = subprocess.run([sys.executable, os.path.join(here, "conduct"), "tokens", "soups-tools", "--from",
                           "2026-10-18T09:00Z", "--to", "2026-10-18T09:40Z"], capture_output=True, text=True,
                          check=False, env={"HOME": world.home, "PATH": world.bin + ":/usr/bin:/bin",
                                            "BERNSTEIN_CONF": world.conf})
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines()[1] == LINE.format("")
