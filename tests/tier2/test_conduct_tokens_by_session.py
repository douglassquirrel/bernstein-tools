"""conduct tokens --by-session and --session ID: each session's figures and each helper agent's apart (PLAN.md, Settled 247;
Request 132). Every transcript, project, description and price is invented; it reads only."""

import json
import os

import pytest
from conftest import tree
from test_conduct_status import entry
from test_conduct_tokens import HAIKU, OPUS, PRICES, named, prices, reply, soups, store, transcript
from test_conduct_tokens_workflows import workflow_file

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")

A, B = "aaaaaaaa-1111-4111-8111-111111111111", "bbbbbbbb-2222-4222-8222-222222222222"
FROM = ("--from", "2026-10-18T09:00Z")
KINDS = "; input {}, cache read 0, cache write 5m 0, 1h 0, output {}"
WHOLE = ("soups-tools: 6 replies in 2 sessions and 3 helper agents" + KINDS.format("1,700,000", "400,000")
         + "; about $10.10; earliest reply 2026-10-18T08:00Z")
FLOWS = ("soups-tools: of which workflows: 1 helper agent in 1 workflow, 1 reply" + KINDS.format("0", "200,000") + "; about $1.00")
SESSION_A = [
    f"  session {A}: 1 reply at 2026-10-18T09:10Z by {OPUS}" + KINDS.format("1,000,000", "40,000")
    + "; about $6.00; began before the period",
    f'    helper agent-h1, "Draw the storyboard": 1 reply at 2026-10-18T09:15Z by {HAIKU}' + KINDS.format("500,000", "100,000")
    + "; about $1.00",
    f"    helper agent-h2, no description recorded: 1 reply at 2026-10-18T09:16Z by {OPUS}" + KINDS.format("200,000", "0")
    + "; about $1.00",
    f'    helper agent-w1 of workflow wf_a1, "check:pages": 1 reply at 2026-10-18T09:17Z by {HAIKU}' + KINDS.format("0", "200,000")
    + "; about $1.00",
]
SESSION_B = [f"  session {B}: 2 replies from 2026-10-18T09:30Z to 2026-10-18T09:35:20Z by {HAIKU}, {OPUS}"
             + KINDS.format("0", "60,000") + "; about $1.10"]


def film(world):
    """soups-tools: session A, begun before 09:00Z, with two helpers and a workflow's; and session B, on two models."""
    folder = world.project("soups-tools", "code", sister="")
    transcript(world, folder, A, reply("m0", "2026-10-18T08:00:00Z", input=99_999),
               reply("m1", "2026-10-18T09:10:00Z", input=1_000_000, output=40_000))
    h1 = transcript(world, folder, "agent-h1", reply("h1", "2026-10-18T09:15:00Z", model=HAIKU, input=500_000, output=100_000),
                    helper_of=A)
    with open(h1[:-len(".jsonl")] + ".meta.json", "w", encoding="utf-8") as f:
        json.dump({"description": "Draw the storyboard", "agentType": "general-purpose", "prompt": "SECRET-PROMPT"}, f)
    transcript(world, folder, "agent-h2", reply("h2", "2026-10-18T09:16:00Z", input=200_000), helper_of=A)
    workflow_file(world, folder, A, "wf_a1", "agent-w1.jsonl", reply("w1", "2026-10-18T09:17:00Z", model=HAIKU, output=200_000))
    workflow_file(world, folder, A, "wf_a1", "agent-w1.meta.json", '{"description": "check:pages"}')
    workflow_file(world, folder, A, "wf_a1", "journal.jsonl", json.dumps({"type": "launched"}))
    transcript(world, folder, B, reply("m2", "2026-10-18T09:30:00Z", output=40_000),
               reply("m3", "2026-10-18T09:35:20Z", model=HAIKU, output=20_000))
    return folder


@waiting
def test_each_session_and_each_helper_is_a_line_under_the_project_s_own(world):
    folder = film(world)
    prices(world)
    before = tree(os.path.join(store(world), named(folder)))
    code, out, err = world.conduct("tokens", "soups-tools", *FROM, "--by-session")
    assert (code, err) == (0, "")
    assert out.splitlines()[1:] == [WHOLE, FLOWS, *SESSION_A, *SESSION_B]
    assert "SECRET-PROMPT" not in out
    assert tree(os.path.join(store(world), named(folder))) == before and world.calls() == []       # it only reads


@waiting
def test_the_lines_without_the_flag_are_the_same_lines_with_it(world):
    film(world)
    prices(world)
    plain = world.conduct("tokens", "soups-tools", *FROM)[1]
    assert plain.splitlines()[1:] == [WHOLE, FLOWS]
    assert world.conduct("tokens", "soups-tools", *FROM, "--by-session")[1].startswith(plain)


@waiting
def test_the_json_lists_the_sessions_with_their_helpers_and_their_figures_add_up_to_the_total(world):
    film(world)
    prices(world)
    code, out, _ = world.conduct("tokens", "soups-tools", *FROM, "--by-session", "--json")
    got = json.loads(out)
    (p,) = got["projects"]
    a, b = p["by_session"]
    assert code == 0 and (a["session"], b["session"], p["sessions"], p["helpers"]) == (A, B, 2, 3)
    assert set(a) == {"session", "replies", "tokens", "dollars", "unpriced", "by_model", "first", "last", "began_before",
                      "went_on_after", "helpers", "by_helper"}
    assert (a["first"], a["last"], a["began_before"], a["went_on_after"], a["helpers"]) == (
        "2026-10-18T09:10:00Z", "2026-10-18T09:10:00Z", True, False, 3)
    assert [(h["helper"], h["asked"], h["workflow"]) for h in a["by_helper"]] == [
        ("agent-h1", "Draw the storyboard", None), ("agent-h2", None, None), ("agent-w1", "check:pages", "wf_a1")]
    assert set(a["by_helper"][0]) == {"helper", "asked", "workflow", "replies", "tokens", "dollars", "unpriced", "by_model", "first",
                                      "last", "began_before", "went_on_after"}
    assert b["by_model"][HAIKU] == {"replies": 1, "tokens": {"input": 0, "cache_read": 0, "cache_write_5m": 0,
                                                             "cache_write_1h": 0, "output": 20_000}, "dollars": pytest.approx(0.1)}
    parts = [a, b, *a["by_helper"], *b["by_helper"]]
    assert sum(x["replies"] for x in parts) == got["total"]["replies"] == 6
    assert sum(x["dollars"] for x in parts) == pytest.approx(got["total"]["dollars"]) == pytest.approx(10.10)
    for kind, n in got["total"]["tokens"].items():
        assert sum(x["tokens"][kind] for x in parts) == n
    assert "SECRET-PROMPT" not in out


def test_without_the_flags_the_json_has_the_keys_it_had(world):
    film(world)
    (p,) = json.loads(world.conduct("tokens", "soups-tools", *FROM, "--json")[1])["projects"]
    assert list(p) == ["project", "folder", "counted", "note", "replies", "sessions", "helpers", "tokens", "dollars", "unpriced",
                       "by_model", "earliest", "unread_lines", "odd_replies", "workflows"]


@waiting
@pytest.mark.parametrize("given", [A, "aaaaaaaa", "AAAAAAAA-1111"])
def test_one_session_picked_out_by_its_id_or_its_beginning_is_all_that_is_counted(world, given):
    film(world)
    prices(world)
    code, out, err = world.conduct("tokens", "soups-tools", *FROM, "--session", given)
    assert (code, err) == (0, "")
    alone = f"soups-tools, session {A} alone: "
    assert out.splitlines()[1:] == [
        alone + "4 replies in 1 session and 3 helper agents" + KINDS.format("1,700,000", "340,000")
        + "; about $9.00; earliest reply 2026-10-18T08:00Z",
        FLOWS.replace("soups-tools: ", alone), *SESSION_A]
    (p,) = json.loads(world.conduct("tokens", "soups-tools", *FROM, "--session", given, "--json")[1])["projects"]
    assert (p["session"], p["replies"], [s["session"] for s in p["by_session"]]) == (A, 4, [A])


@waiting
def test_a_session_with_no_replies_in_the_period_is_said_and_nothing_is_listed(world):
    film(world)
    code, out, _ = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:20Z", "--session", A)
    assert code == 0
    assert out.splitlines()[1:] == [f"soups-tools, session {A} alone: no replies in the period; earliest reply 2026-10-18T08:00Z"]


@waiting
@pytest.mark.parametrize("flags", [(), ("--json",)])
def test_an_id_that_matches_no_session_is_exit_3_and_nothing_is_listed(world, flags):
    film(world)
    code, out, err = world.conduct("tokens", "soups-tools", "--session", "cccccccc", *flags)
    assert (code, out) == (3, "")
    assert err == ("conduct: no session of soups-tools has the id cccccccc, or one that begins so (conduct tokens soups-tools "
                   "--by-session lists them): nothing was counted\n")


@waiting
def test_a_beginning_that_two_sessions_share_is_exit_3(world):
    folder = film(world)
    transcript(world, folder, "aaaaaaaa-3333", reply("m9", "2026-10-18T09:00:00Z"))
    code, out, err = world.conduct("tokens", "soups-tools", "--session", "aaaaaaaa")
    assert (code, out) == (3, "")
    assert err == "conduct: 2 sessions of soups-tools have an id that begins aaaaaaaa: give more of it; nothing was counted\n"


@waiting
@pytest.mark.parametrize("argv, why", [
    (("--all", "--session", A), "--session is for one project: name it, and no other"),
    (("soups-tools", "stews-tools", "--session", A), "--session is for one project: name it, and no other"),
    (("soups-tools", "--session", "aaaaaaa"), ('--session must be a session'"'"'s id, or its first 8 characters or more, not "aaaaaaa"')),
    (("soups-tools", "--session", ""), ('--session must be a session'"'"'s id, or its first 8 characters or more, not ""')),
])
def test_a_session_with_all_or_several_projects_or_too_short_is_exit_2_and_nothing_is_read(world, argv, why):
    film(world)
    assert world.conduct("tokens", *argv) == (2, "", f"conduct: {why}\n")
    assert world.calls() == []


@waiting
def test_a_project_with_nothing_to_count_is_exit_3_with_session_and_its_usual_line_with_by_session(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.project("pies-tools", "code", sister="")
    note = "recipes: runs in Claude Cowork, whose files hold no token figures: not counted."
    assert world.conduct("tokens", "recipes", "--session", A) == (3, "", f"conduct: {note}\n")
    transcript(world, world.project("soups-tools", "code", sister=""), A)
    code, _, err = world.conduct("tokens", "pies-tools", "--session", A)
    assert (code, err) == (3, f"conduct: pies-tools: no transcripts for its folder in {store(world)}.\n")
    code, out, _ = world.conduct("tokens", "recipes", "pies-tools", "--by-session")
    assert code == 0 and out.splitlines()[1] == note and len(out.splitlines()) == 3


@waiting
def test_by_session_with_all_lists_each_project_s_sessions_under_it_and_the_total_last(world):
    film(world)
    stews = world.project("stews-tools", "code", sister="")
    transcript(world, stews, "t1", reply("n1", "2026-10-18T09:05:00Z", output=1))
    world.listing([entry("soups-tools", None), entry("stews-tools", None)])
    prices(world)
    lines = world.conduct("tokens", "--all", *FROM, "--by-session")[1].splitlines()
    assert lines[1:8] == [WHOLE, FLOWS, *SESSION_A, *SESSION_B]
    assert lines[8].startswith("stews-tools: 1 reply in 1 session; ")
    assert lines[9] == f"  session t1: 1 reply at 2026-10-18T09:05Z by {OPUS}" + KINDS.format("0", "1") + "; about $0.00"
    assert lines[10].startswith("all: 7 replies in 3 sessions and 3 helper agents; ")


@waiting
def test_a_model_with_no_price_is_named_on_its_own_line_and_no_prices_file_gives_tokens_only(world):
    film(world)
    out = world.conduct("tokens", "soups-tools", *FROM, "--by-session")[1]
    assert "about $" not in out and SESSION_B[0].replace("; about $1.10", "") in out.splitlines()
    prices(world, PRICES.replace(HAIKU, "claude-other-1"))
    lines = world.conduct("tokens", "soups-tools", *FROM, "--by-session")[1].splitlines()
    assert SESSION_A[1].replace("about $1.00", f"about $0.00, not counting {HAIKU}, which has no price") in lines
    assert SESSION_B[0].replace("about $1.10", f"about $1.00, not counting {HAIKU}, which has no price") in lines


@waiting
def test_a_period_that_cuts_a_session_at_both_ends_says_both_and_one_with_only_a_helper_s_replies_says_so(world):
    folder = film(world)
    transcript(world, folder, "t9", *(reply(f"k{i}", f"2026-10-18T{t}:00Z") for i, t in enumerate(("08:50", "09:20", "09:38"))))
    lines = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:15Z", "--to", "2026-10-18T09:32Z", "--by-session")[1].splitlines()
    assert f"  session {A}: no replies of its own in the period; began before the period" in lines
    assert next(line for line in lines if B in line).endswith("; went on after the period")
    assert next(line for line in lines if "session t9" in line).endswith("; began before the period and went on after it")
    out = world.conduct("tokens", "soups-tools", "--from", "2026-10-18T09:31Z", "--to", "2026-10-18T09:33Z", "--by-session")[1]
    assert "  session" not in out


@waiting
def test_a_reply_copied_into_a_resumed_session_is_counted_once_under_the_one_begun_first(world):
    folder = soups(world)
    first = json.dumps({"type": "user", "timestamp": "2026-10-18T06:00:00Z", "cwd": folder})
    path = transcript(world, folder, "s0", reply("m1", "2026-10-18T09:10:00Z", output=5), reply("k1", "2026-10-18T09:12:00Z", output=7))
    with open(path, encoding="utf-8") as f:
        rows = f.read().splitlines()
    with open(path, "w", encoding="utf-8") as f:                    # s0 began at 06:00Z, before s1, and both hold m1
        f.write("\n".join([first, *rows[1:]]) + "\n")
    (p,) = json.loads(world.conduct("tokens", "soups-tools", *FROM, "--by-session", "--json")[1])["projects"]
    own = {s["session"]: s["replies"] for s in p["by_session"]}
    assert own == {"s0": 2, "s1": 1, "s2": 1} and p["replies"] == 5
    assert p["replies"] == sum(own.values()) + sum(h["replies"] for s in p["by_session"] for h in s["by_helper"])


@pytest.mark.parametrize("flag", ["--by", "--by-sess", "--sess"])
def test_a_shortened_flag_is_refused(world, flag):
    film(world)
    code, out, err = world.conduct("tokens", "soups-tools", flag, A)
    assert (code, out) == (2, "") and err.startswith("conduct: ")


@waiting
def test_help_names_both_flags(world):
    out = world.conduct("--help")[1]
    assert "conduct tokens PROJECT [PROJECT ...] | --all [--from TIME] [--to TIME] [--by-session] [--json]\n" in out
    assert "conduct tokens PROJECT --session ID [--from TIME] [--to TIME] [--json]\n" in out
