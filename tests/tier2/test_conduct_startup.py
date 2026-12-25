"""conduct startup (PLAN.md, "Request 148"): the fixed load, the start-up and the reading list of each project's newest session. It only reads.
Every transcript, project and session is invented."""

import json
import os

import pytest
from conftest import tree
from test_conduct_live import listed
from test_conduct_status import entry
from test_conduct_tokens import named, store

from tests.talk import Talk, answer, closed, listing

ONE, TWO, THREE = (f"{n}{n}{n}{n}{n}{n}{n}{n}-0000-4000-8000-000000000000" for n in "123")
HEAD = "Start-ups, in tokens, of each project's newest session (at 2026-10-18T09:40Z):\n"
NO_LISTING = "claude agents --json did not print the expected JSON"


def kept(world, folder, ident, talk):
    return talk.write(os.path.join(store(world), named(folder), ident + ".jsonl"))


def session(folder, name="soups-tools", began="2026-10-18T09:00:00.000Z", size=80_000, results=1):
    """A session that read `results` things, answered its Start at its second request and went on."""
    talk = Talk(folder, began).hook("mail", "mail\n" + listing(name)).said("go")
    talk.asked("m1", size, *((f"c{n}", "Bash", {"command": "ls", "description": f"Look at\nthing {n}"}) for n in range(results)))
    for n in range(results):
        talk.got(f"c{n}", "x" * (1000 * (n + 1)))
    talk.asked("m2", size + 40_000, ("r", "Bash", {"command": "reply"})).got("r", answer(name))
    return talk.asked("m3", size + 90_000, ends=True)


def claw(world, name="soups-tools"):
    return world.project(name, "code", sister="")


def test_a_project_s_start_up_and_what_was_read_on_the_way(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder, results=2))
    code, out, err = world.conduct("startup", "soups-tools")
    assert (code, err) == (0, "")
    whole = len("mail\n" + listing())
    assert out == (HEAD + "soups-tools: fixed load 80,000; start-up 120,000, at request 2, which answered its Start; session 11111111, began 2026-10-18T09:00Z\n"
                   f"  the start hook gave it 4 of its {whole} bytes; the app kept the rest back (in the fixed load)\n"
                   "  read on the way, 3,000 bytes, largest first:\n"
                   "    2,000  command: Look at thing 1\n"
                   "    1,000  command: Look at thing 0\n")


def test_ten_are_said_and_the_rest_added_up(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder, results=12))
    lines = world.conduct("startup", "soups-tools")[1].splitlines()
    assert lines[3] == "  read on the way, 78,000 bytes, largest first:"
    assert lines[4] == "    12,000  command: Look at thing 11" and lines[13] == "     3,000  command: Look at thing 2"
    assert lines[14:] == ["    and 2 more, 3,000 bytes (--json has them)"]


def test_with_no_start_no_hook_and_nothing_read(world):
    folder = claw(world)
    kept(world, folder, ONE, Talk(folder).said("hi").asked("m1", 80_000, ends=True))
    assert world.conduct("startup", "soups-tools")[1] == (
        HEAD + "soups-tools: fixed load 80,000; start-up 80,000, at request 1, the first to end its turn (it had no Start); session 11111111, "
        "began 2026-10-18T09:00Z\n  no output of a start hook\n  read nothing on the way\n")


def test_files_and_what_has_no_size_in_words(world):
    folder = claw(world)
    talk = Talk(folder).hook("mail").asked("m1", 80_000, ("a", "Read", {"file_path": os.path.join(folder, "PLAN.md")}),
                                           ("b", "Read", {"file_path": os.path.join(world.home, "b.md")}), ("t", "ToolSearch", {}))
    talk.got("a", "a" * 50, {"startLine": 1, "numLines": 400, "totalLines": 1200}).got("b", "b" * 7, {"startLine": 1, "numLines": 9, "totalLines": 9})
    talk.got("t", [{"type": "tool_reference", "tool_name": "X"}]).row("system", subtype="compact_boundary")
    kept(world, folder, ONE, talk.asked("m2", 60_000, ends=True))
    assert world.conduct("startup", "soups-tools")[1].splitlines()[2:] == [
        "  its conversation was compacted on the way: the start-up is its size after that",
        "  the start hook gave it 4 bytes (in the fixed load)",
        "  read on the way, 57 bytes, largest first (the size of 1 is not recorded):",
        "    50  file: PLAN.md, lines 1 to 400 of 1,200",
        "     7  file: ~/b.md",
        "     ?  tool: ToolSearch"]


def test_a_start_up_not_over_has_no_figure_and_no_list(world):
    folder = claw(world)
    kept(world, folder, ONE, Talk(folder).hook("mail\n" + listing()).asked("m1", 80_000, ends=True))
    assert world.conduct("startup", "soups-tools")[1] == (
        HEAD + "soups-tools: fixed load 80,000; start-up not known: it has not answered its Start yet; session 11111111, began 2026-10-18T09:00Z\n"
        f"  the start hook gave it {len('mail' + listing()) + 1} bytes (in the fixed load)\n")


def test_the_json_has_everything(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder))
    code, out, err = world.conduct("startup", "soups-tools", "--json")
    assert (code, err) == (0, "")
    assert json.loads(out) == {"now": "2026-10-18T09:40:00Z", "projects": [{
        "project": "soups-tools", "folder": folder, "session": ONE, "alive": False, "note": None, "began": "2026-10-18T09:00:00Z",
        "fixed_load": 80_000, "startup": 120_000, "request": 2, "rule": "answered", "why": None, "compacted": False,
        "hook": {"bytes": 4, "whole_bytes": len("mail\n" + listing())}, "read_bytes": 1000,
        "read": [{"kind": "command", "what": "Look at thing 0", "bytes": 1000, "lines": None, "command": "ls"}]}]}


def test_the_newest_session_is_the_one_that_began_last(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder, began="2026-10-18T08:58:00.000Z", size=50_000))
    kept(world, folder, TWO, session(folder))
    kept(world, folder, THREE, Talk(folder, "2026-10-18T09:30:00.000Z").asked("m1", 1_000, ends=True))
    os.utime(os.path.join(store(world), named(folder), ONE + ".jsonl"), (2_000_000_000, 2_000_000_000))
    world.app_record(THREE, scheduledTaskId="hourly")
    assert "; session 22222222, " in world.conduct("startup", "soups-tools")[1]


def test_a_session_alive_goes_before_a_newer_one_that_is_gone(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder))
    kept(world, folder, TWO, session(folder, began="2026-10-18T09:01:00.000Z"))
    world.live([listed(folder, sid=ONE)])
    (row,) = json.loads(world.conduct("startup", "soups-tools", "--json")[1])["projects"]
    assert (row["session"], row["alive"]) == (ONE, True)


def test_with_no_name_it_is_every_project_at_work(world):
    soups, stews, conductor = claw(world), claw(world, "stews-tools"), world.conductor("maestro")
    claw(world, "pies-tools")
    kept(world, soups, ONE, session(soups))
    kept(world, stews, TWO, session(stews, "stews-tools"))
    kept(world, conductor, THREE, Talk(conductor).asked("m1", 70_000, ends=True))
    world.live([listed(soups, sid=ONE), listed(conductor, sid=THREE), listed(stews, sid=TWO)])
    world.app_record(TWO, scheduledTaskId="hourly")
    world.listing([entry(name) for name in ("maestro", "nobody", "pies-tools", "soups-tools", "stews-tools")])
    code, out, err = world.conduct("startup", "--json")
    assert (code, err) == (0, "")
    assert [(row["project"], row["session"]) for row in json.loads(out)["projects"]] == [("maestro", THREE), ("soups-tools", ONE)]


def test_with_no_name_and_nobody_at_work_it_says_so(world):
    claw(world)
    world.live([])
    world.listing([entry("soups-tools")])
    assert world.conduct("startup") == (0, "No project has a session at work.\n", "")
    assert json.loads(world.conduct("startup", "--json")[1])["projects"] == []


def test_what_cannot_be_seen_is_said_and_the_rest_goes_on(world):
    soups, pies, stews = claw(world), claw(world, "pies-tools"), claw(world, "stews-tools")
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    kept(world, soups, ONE, session(soups))
    os.chmod(kept(world, stews, TWO, session(stews, "stews-tools")), 0)
    world.live([listed(pies, sid=THREE), listed(stews, sid=TWO)])
    code, out, err = world.conduct("startup", "recipes", "pies-tools", "stews-tools", "soups-tools")
    assert (code, err) == (0, "")
    lines = out.splitlines()
    assert lines[1:4] == ["recipes: runs in Claude Cowork, whose files hold no token figures: no start-up figure.",
                          "pies-tools: NOT SEEN: the transcript of its session 33333333 was not found.",
                          "stews-tools: NOT SEEN: the transcript of its session 22222222 cannot be read (Permission denied)."]
    assert lines[4].startswith("soups-tools: fixed load 80,000; ")


def test_a_project_that_never_had_a_session(world):
    claw(world)
    os.makedirs(store(world))
    assert world.conduct("startup", "soups-tools")[1] == HEAD + f"soups-tools: no transcripts for its folder in {store(world)}.\n"


def test_a_listing_that_cannot_be_read_is_said_and_a_named_project_s_newest_transcript_taken(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder))
    world.live("Please sign in.")
    code, out, err = world.conduct("startup", "soups-tools", "--json")
    assert code == 0 and json.loads(out)["projects"][0]["alive"] is None
    assert err == f"conduct startup: the listing of live sessions could not be read ({NO_LISTING}): the session is the one that began last\n"


def test_with_no_name_a_listing_that_cannot_be_read_ends_it(world):
    world.live("Please sign in.")
    world.listing([entry("soups-tools")])
    assert world.conduct("startup") == (4, "", (f"conduct: the listing of live sessions could not be read ({NO_LISTING}): who is at work is not known; "
                                               "name a project to see its newest session\n"))


def test_a_name_that_is_no_project_and_a_store_that_cannot_be_read(world):
    code, out, err = world.conduct("startup", "nowhere")
    assert (code, out) == (3, "") and "nowhere" in err
    claw(world)
    os.makedirs(os.path.dirname(store(world)), exist_ok=True)
    with open(store(world), "w") as f:
        f.write("not a folder")
    code, out, err = world.conduct("startup", "soups-tools")
    assert (code, out) == (4, "") and err.startswith(f"conduct: the transcripts in {store(world)} cannot be read (")


def test_it_writes_nothing_and_runs_only_the_listing_of_live_sessions(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder))
    before = tree(world.home)
    assert world.conduct("startup", "soups-tools")[0] == 0
    assert tree(world.home) == before and [call["prog"] for call in world.calls()] == ["claude"]


def test_help_names_it(world):
    assert "conduct startup [PROJECT ...] [--json]\n" in world.conduct("--help")[1]


def test_a_session_listed_without_its_id_is_not_seen(world):
    folder = claw(world)
    kept(world, folder, ONE, session(folder))
    world.live([{key: value for key, value in listed(folder).items() if key != "sessionId"}])
    assert world.conduct("startup", "soups-tools")[1] == HEAD + "soups-tools: NOT SEEN: the listing of live sessions does not give its session's id.\n"


def test_a_start_that_was_closed_without_an_answer_seen_is_said_so(world):
    folder = claw(world)
    talk = Talk(folder).hook("mail\n" + listing()).asked("m1", 80_000, ("a", "Bash", {"command": "x"})).got("a", closed())
    kept(world, folder, ONE, talk.asked("m2", 90_000, ends=True))
    assert "; start-up 80,000, at request 1, which closed its Start (no answer to it was seen); session " in world.conduct("startup", "soups-tools")[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_whose_transcript_stands_in_two_folders_is_said_so(world):
    folder = claw(world)
    for place in (folder, os.path.join(folder, "sub")):
        kept(world, place, ONE, session(folder))
    world.live([listed(folder, sid=ONE)])
    assert world.conduct("startup", "soups-tools")[1] == HEAD + (
        f"soups-tools: NOT SEEN: its session 11111111 has 2 transcripts in {store(world)}, and which is its own is not known.\n")
