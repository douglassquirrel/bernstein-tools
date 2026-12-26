"""conduct start PROJECT --beside (PLAN.md, Request 139): where the only thing in the way is an old session that has handed over and is idle, the
next one's form is opened at once, beside it. Everything that could leave two sessions at work in one folder is refused. All is invented."""

import json
import os

import pytest
from conftest import CLAUDE, tree
from test_conduct_live import CLI, listed
from test_conduct_status import entry
from test_start_live import leaving, ran, sent
from test_stop_leaves_work import ASKED, REPORTED, helper

NAME = "soups · é"
SHELL = "/bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval "
JOB = f" 4242  4000 02:00:00 claude\n 4260  4242 12:00 {SHELL}'make all'\n"
WATCH = f" 4242  4000 02:00:00 claude\n 4280  4242 45:00 {SHELL}'w'\n 4281  4280 45:00 python3 /x/lobster-mail wait --as soups-tools\n"
AFTER = 1792316400000          # 18 October 2026 09:40Z
LEFT = "nothing was sent or opened"


def reply(world, tool=None):
    """The old session's transcript, its last reply ending in a call of this tool (None: in words)."""
    folder = os.path.join(world.home, ".claude", "projects", "-invented-folder")
    os.makedirs(folder, exist_ok=True)
    end = {"type": "text", "text": "private words"} if tool is None else {"type": "tool_use", "id": "t1", "name": tool, "input": {}}
    with open(os.path.join(folder, CLI + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "assistant", "isSidechain": False, "timestamp": "2026-10-18T09:36:00.000Z",
                            "message": {"model": "invented-model-7", "content": [end]}}) + "\n")


def left(world, duty=None, mail=(("soups-tools", "2026-10-18T09:35:00Z", "Handover 2026-10-18 09:35Z"),), tool=None, ps=CLAUDE, **how):
    """soups-tools after a handover: its old session alive in its folder (how: what the listing says of it); the folder."""
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", duty, handover=bool(mail))])
    world.waiting(list(mail))
    world.live([listed(folder, **{"name": NAME, **how})])
    world.processes(ps)
    reply(world, tool)
    return folder


def refused(world, said, *argv):
    before = tree(world.home)
    for extra in ((), ("--dry-run",)):
        code, out, err = world.conduct("start", "soups-tools", "--beside", *argv, *extra)
        assert (code, out) == (3, "") and said in err and err.endswith(f"{LEFT}\n"), (code, out, err)
    assert sent(world) == ran(world, "open") == [] and tree(world.home) == before


# --- it goes ahead ---

@pytest.mark.parametrize("how", [{}, {"status": "waiting", "tool": "mcp__ccd_session_mgmt__archive_session"}])
def test_beside_an_idle_old_session_or_one_at_its_archive_card_the_form_is_opened_at_once(world, how):
    left(world, **how)
    calls = []
    code, out, err = world.conduct("start", "soups-tools", "--beside", sleep=calls.append)
    assert (code, err, calls) == (0, "", []) and len(sent(world)) == 1 and len(ran(world, "open")) == 1
    assert ('Its old session, "soups · é", is still in the folder: it handed over at 09:35Z. Opening the next one beside it: the old one does '
            "nothing unless Squirrel writes in it, and the new one is told to archive it.\n") in out


def test_the_start_message_names_the_old_session_and_what_to_do_with_it(world):
    left(world)
    assert world.conduct("start", "soups-tools", "--beside")[0] == 0
    body = " ".join(sent(world)[0]["stdin"].split())
    assert ('An earlier session of this project, "soups · é", is still in this folder. It handed over at 09:35Z and is idle. Read its handover '
            "before you touch anything. Then archive that session, as START-HERE.txt step 1 says, sending it nothing. It does nothing unless "
            "Squirrel writes in it: if he does, two sessions are at work here, so tell him.") in body


def test_the_dry_run_says_the_same_shows_the_message_and_opens_nothing(world):
    left(world)
    before = tree(world.home)
    code, out, err = world.conduct("start", "soups-tools", "--beside", "--dry-run")
    assert (code, err) == (0, "") and 'Its old session, "soups · é", is still in the folder' in out and "An earlier session of this project" in out
    assert sent(world) == ran(world, "open") == [] and tree(world.home) == before


def test_with_no_session_alive_it_is_a_plain_start(world):
    left(world)
    world.live([])
    plain = world.conduct("start", "soups-tools", "--dry-run")
    assert world.conduct("start", "soups-tools", "--beside", "--dry-run") == plain and plain[0] == 0
    assert world.conduct("start", "soups-tools", "--beside")[0] == 0 and len(ran(world, "open")) == 1
    assert "An earlier session of this project" not in sent(world)[0]["stdin"]


def test_without_the_flag_the_old_session_is_waited_for_as_before(world):
    left(world)
    sleep = leaving(world, 2)
    code, out, _err = world.conduct("start", "soups-tools", sleep=sleep)
    assert code == 0 and len(sleep.calls) == 2 and "beside" not in out


def test_a_name_with_quotes_and_a_line_break_is_data(world):
    left(world, name='so "up"\n$HOME')
    code, out, _err = world.conduct("start", "soups-tools", "--beside")
    assert code == 0 and '"so \\"up\\"\\n$HOME"' in out and '"so \\"up\\"\\n$HOME"' in sent(world)[0]["stdin"]


# --- it refuses ---

@pytest.mark.parametrize("how, said", [
    ({"status": "busy"}, "is busy"),
    ({"status": None}, "what it is doing is not known"),
    ({"kind": "background"}, "is not one opened in the app"),
    ({"started": AFTER}, "started after the newest handover"),
    ({"started": None}, "when it started is not known"),
    ({"mail": ()}, "no handover of its own waits in its mailbox"),
    ({"mail": (("pies-tools", "2026-10-18T09:35:00Z", "Handover 2026-10-18 09:35Z"),)}, "no handover of its own waits in its mailbox"),
    ({"mail": (("soups-tools", "2026-10-18T09:35:00Z", "A note to myself"),)}, "no handover of its own waits in its mailbox"),
    ({"duty": "stale"}, "its duty is still held"),
    ({"ps": JOB}, "has 1 command of its own still running"),
    ({"ps": WATCH}, "is still watching its mail"),
    ({"pid": None}, "whether it has commands of its own running is not known"),
    ({"status": "waiting", "tool": "Bash"}, "waits at a card that is not its archive card (Bash)"),
    ({"status": "waiting", "tool": "AskUserQuestion"}, "waits at a card that is not its archive card (AskUserQuestion)"),
    ({"status": "waiting", "tool": None}, "waits at a card that is not known to be its archive card"),
])
def test_an_old_session_that_could_go_on_working_is_refused_and_the_reason_named(world, how, said):
    left(world, **how)
    refused(world, said)


def test_a_session_on_duty_is_refused_as_ever(world):
    left(world, duty="fresh")
    refused_as_ever = world.conduct("start", "soups-tools", "--beside")
    assert refused_as_ever == world.conduct("start", "soups-tools") and refused_as_ever[0] == 3 and ran(world, "open") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_that_the_process_list_does_not_show_is_refused(world):
    left(world, ps="  300     1 05:00:00 something else\n")
    refused(world, "whether it has commands of its own running is not known")


def dead(ident):
    """What is said of a helper agent that may have died, with the old session to archive then."""
    return (f'whose end wakes it; one that died without a word never ends: if so, archive the old session, "soups · é"{ident}, in the app, then run this '
            "again")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_refusal_names_the_old_session_to_archive_where_its_helper_agent_has_died(world):
    left(world)
    helper(world, ASKED, minutes_ago=90)
    refused(world, f"it has 1 helper agent still at work, {dead(f' (id {CLI})')}; {LEFT}\n")


def test_a_command_beside_the_helper_agent_is_what_is_named_first(world):
    left(world, ps=JOB)
    helper(world, ASKED)
    code, _out, err = world.conduct("start", "soups-tools", "--beside")
    assert code == 3 and "has 1 command of its own still running, whose end wakes it; nothing was sent" in err


def test_a_helper_agent_at_work_is_refused_while_it_writes(world):
    left(world)
    helper(world, ASKED, minutes_ago=0)
    refused(world, "has 1 helper agent still at work, whose end wakes it")


@pytest.mark.parametrize("minutes_ago", [4, 90])
def test_and_however_long_it_has_written_nothing(world, minutes_ago):
    left(world)
    helper(world, ASKED, minutes_ago=minutes_ago)
    refused(world, "has 1 helper agent still at work, whose end wakes it")


def test_one_that_has_handed_its_report_over_just_now_holds_nothing_up(world):
    left(world)
    helper(world, REPORTED, minutes_ago=0)
    assert world.conduct("start", "soups-tools", "--beside")[0] == 0 and len(ran(world, "open")) == 1


def test_two_sessions_alive_are_refused(world):
    folder = left(world)
    world.live([listed(folder, name=NAME), listed(folder, name="soups · two", sid="22222222-2222-4222-8222-222222222222")])
    refused(world, "2 sessions are alive in its folder")


def test_a_listing_of_sessions_or_of_processes_that_cannot_be_read_is_refused(world):
    left(world)
    world.fail("ps")
    refused(world, "whether it has commands of its own running is not known")
    world.live("not the listing")
    refused(world, "the listing of live sessions could not be read")


def test_background_with_it_is_refused(world):
    left(world)
    refused(world, "--beside is not for a session started in the background", "--background")


def test_a_cowork_project_is_refused(world):
    world.project("soups", "non-code", sister="soups-tools")
    world.project("soups-tools", "code", sister="soups")
    world.listing([entry("soups", None, handover=True)])
    code, out, err = world.conduct("start", "soups", "--beside")
    assert (code, out) == (3, "") and "soups runs in Claude Cowork" in err and sent(world) == ran(world, "open") == []


def test_a_conductor_is_refused_as_ever(world):
    world.conductor("maestro")
    world.project("maestro-tools", "code", sister="maestro")
    assert world.conduct("start", "maestro", "--beside")[0] == 3 and ran(world, "open") == []


def test_a_start_still_unread_stops_it_as_ever(world):
    left(world, mail=(("soups-tools", "2026-10-18T09:35:00Z", "Handover 2026-10-18 09:35Z"),
                      ("bernstein", "2026-10-18T09:38:00Z", "Start: soups-tools")))
    code, _out, err = world.conduct("start", "soups-tools", "--beside")
    assert code == 3 and "is still waiting unread in its mailbox" in err
    assert world.conduct("start", "soups-tools", "--beside", "--again")[0] == 0 and len(ran(world, "open")) == 1


def test_the_flag_shortened_is_refused_and_help_names_it(world):
    assert world.conduct("start", "soups-tools", "--besid")[0] == 2
    assert "--beside" in world.conduct("start", "--help")[1]


@pytest.mark.parametrize("printed", ["not json", '{"a": 1}', '[{"from": "soups-tools"}]'])
def test_a_mail_listing_that_is_not_the_expected_json_is_exit_4_and_nothing_is_opened(world, printed):
    left(world)
    with open(os.path.join(world.bin, "check.json"), "w", encoding="utf-8") as f:
        f.write(printed)
    code, out, err = world.conduct("start", "soups-tools", "--beside", "--again")
    assert (code, out, err) == (4, "", "conduct: lobster-mail check --json did not print the expected JSON for soups-tools\n")
    assert sent(world) == ran(world, "open") == []
