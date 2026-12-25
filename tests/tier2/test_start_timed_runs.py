"""conduct start and conduct restart pass over the runs that the app's scheduled tasks started, and `--beside --keep-old WHY` leaves the old session
open (PLAN.md, Request 142). Every project, session, task and message is invented."""

import json
import os

import pytest
from conftest import tree
from test_conduct import opened
from test_conduct_live import listed
from test_conduct_restart import handing_over, session, soups
from test_conduct_restart_conductor import coming, maestro
from test_conduct_restart_conductor import restart as conductor_restart
from test_conduct_restart_conductor import session as conductor_session
from test_start_beside import JOB, NAME, left, refused
from test_start_live import ran, sent

TIMED, OTHER, NEW = (f"{n * 8}-{n * 4}-4{n * 3}-8{n * 3}-{n * 12}" for n in "562")
WHY = "its question to Squirrel waits in its chat"
PASSED = ("Passed over in its folder: {}: a run that one of the app's scheduled tasks started, not a session of soups-tools's.\n")
BEGAN = 1792314000000          # 18 October 2026 09:00Z, before the handover


def timer(folder, status="idle", name="Reminder: the pies", sid=TIMED):
    return listed(folder, name=name, sid=sid, status=status, started=BEGAN)


def beside_a_timer(world, status="idle", **how):
    """The old session after its handover with a timed run beside it; the folder."""
    folder = left(world, **how)
    world.app_record(TIMED, scheduledTaskId="pies")
    world.live([listed(folder, name=NAME), timer(folder, status)])
    return folder


# --- conduct start ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("status", ["idle", "busy", "waiting"])
def test_beside_an_old_session_and_a_timed_run_the_form_is_opened_and_the_old_session_alone_is_named(world, status):
    beside_a_timer(world, status)
    code, out, err = world.conduct("start", "soups-tools", "--beside")
    assert (code, err) == (0, "") and len(ran(world, "open")) == 1
    (start,) = sent(world)
    assert 'An earlier session of this project, "soups · é", is still in this folder.' in start["stdin"] and "Reminder" not in start["stdin"]
    assert PASSED.format(f'"Reminder: the pies", {status}') in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_says_that_it_was_passed_over_and_opens_nothing(world):
    beside_a_timer(world)
    before = tree(world.home)
    code, out, err = world.conduct("start", "soups-tools", "--beside", "--dry-run")
    assert (code, err) == (0, "") and PASSED.format('"Reminder: the pies", idle') in out
    assert sent(world) == ran(world, "open") == [] and tree(world.home) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("flags", [(), ("--beside",)])
def test_a_timed_run_alone_is_no_earlier_session_and_is_not_waited_for(world, flags):
    folder = left(world)
    world.app_record(TIMED, scheduledTaskId="pies")
    world.live([timer(folder)])
    calls = []
    code, out, err = world.conduct("start", "soups-tools", *flags, sleep=calls.append)
    assert (code, err, calls) == (0, "", []) and len(ran(world, "open")) == 1
    assert "An earlier session" not in sent(world)[0]["stdin"] and "beside it" not in out
    assert PASSED.format('"Reminder: the pies", idle') in out


@pytest.mark.parametrize("record", [None, "{ not json", {}, {"scheduledTaskId": None}])
def test_a_session_not_known_to_be_a_timed_run_counts_as_an_ordinary_one(world, record):
    folder = left(world)
    if isinstance(record, str):
        with open(world.app_record(TIMED), "w") as f:
            f.write(record)
    elif record is not None:
        world.app_record(TIMED, **record)
    world.live([listed(folder, name=NAME), timer(folder)])
    refused(world, "2 sessions are alive in its folder")


# --- --keep-old ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_keep_old_tells_the_new_session_to_leave_the_old_one_open_and_why(world):
    left(world)
    code, out, err = world.conduct("start", "soups-tools", "--beside", "--keep-old", WHY)
    assert (code, err) == (0, "") and len(ran(world, "open")) == 1
    body = " ".join(sent(world)[0]["stdin"].split())
    assert ('An earlier session of this project, "soups · é", is still in this folder. It handed over at 09:35Z and is idle. Read its handover '
            "before you touch anything. That session stays open: do not archive it and do not write to it. This stands over START-HERE.txt step 1, "
            f"which says to archive it. Why it stays open: {WHY} It does nothing unless Squirrel writes in it: if he does, two sessions are at work "
            "here, so tell him.") in body
    assert "Then archive" not in body
    assert ('Its old session, "soups · é", is still in the folder: it handed over at 09:35Z. Opening the next one beside it: the old one does '
            f"nothing unless Squirrel writes in it, and the new one is told to leave it open: {WHY}\n") in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_shows_which_of_the_two_the_message_will_say(world):
    left(world)
    keep = world.conduct("start", "soups-tools", "--beside", "--keep-old", WHY, "--dry-run")
    go = world.conduct("start", "soups-tools", "--beside", "--dry-run")
    assert (keep[0], go[0]) == (0, 0) and "do not archive it" in keep[1] and "Then archive that" in go[1] and "do not archive it" not in go[1]
    assert sent(world) == ran(world, "open") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_reason_is_data(world):
    left(world)
    why = "he said \"wait\", é; $HOME `ls` 'x' {name}"
    assert world.conduct("start", "soups-tools", "--beside", "--keep-old", why)[0] == 0
    assert f"Why it stays open: {why}\n" in sent(world)[0]["stdin"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_old_session_alive_it_is_a_plain_start_that_says_so_and_still_asks_that_none_be_archived(world):
    left(world)
    world.live([])
    code, out, err = world.conduct("start", "soups-tools", "--beside", "--keep-old", WHY)
    assert (code, err) == (0, "") and len(ran(world, "open")) == 1
    assert "No old session is alive in its folder, so the Start message names none.\n" in out
    body = " ".join(sent(world)[0]["stdin"].split())
    assert ("If an earlier session of this project is still in Squirrel's list, it stays there: do not archive it and do not write to it. This "
            f"stands over START-HERE.txt step 1, which says to archive it. Why it stays: {WHY}") in body
    assert "is still in this folder" not in body


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("flags", "said"), [
    (("--keep-old", WHY), "--keep-old is only with --beside"),
    (("--beside", "--keep-old", " "), "the reason for --keep-old is empty"),
    (("--beside", "--keep-old", "a\nb"), "the reason for --keep-old must be one line"),
    (("--beside", "--keep-old", "x" * 301), "the reason for --keep-old is longer than 300 characters")])
def test_keep_old_is_refused_without_beside_or_with_no_reason_of_one_line(world, flags, said):
    left(world)
    code, out, err = world.conduct("start", "soups-tools", *flags)
    assert (code, out) == (2, "") and said in err and sent(world) == ran(world, "open") == []


def test_keep_old_is_refused_with_no_reason_at_all_and_shortened(world):
    left(world)
    for flags in (("--beside", "--keep-old"), ("--beside", "--keep", WHY)):
        assert world.conduct("start", "soups-tools", *flags)[0] == 2
    assert sent(world) == ran(world, "open") == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("how", "said"), [({"status": "busy"}, "is busy"), ({"ps": JOB}, "has 1 command of its own still running"),
                                           ({"status": "waiting", "tool": "AskUserQuestion"}, "is not its archive card (AskUserQuestion)")])
def test_what_beside_refuses_keep_old_does_not_let_by(world, how, said):
    left(world, **how)
    refused(world, said, "--keep-old", WHY)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_help_names_it(world):
    assert "--keep-old" in world.conduct("start", "--help")[1]


# --- conduct restart ---

def reminded(world, folder, record=2, new=None, where=None):
    """A sleep that gives the handover at its first call and, from the third on, a timed run just begun in the folder (or in `where`), whose record
    the app has from call number `record`; from call number `new`, the real next session."""
    calls, handed = [], handing_over(world, folder, then_new=False)

    def sleep(seconds):
        handed(seconds)
        calls.append(seconds)
        if len(calls) >= record:
            world.app_record(TIMED, scheduledTaskId="pies")
        real = [session(folder, sid=NEW, name="soups-tools · next", started=1792316500000)] if new and len(calls) >= new else []
        if real:
            world.app_record(NEW)
        if len(calls) >= 3:
            world.live([timer(where or folder), *real])
    sleep.calls = calls
    return sleep


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_never_reports_a_reminder_that_begins_while_it_waits_as_the_new_session(world):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=100\n")
    code, out, err = world.conduct("restart", "soups-tools", sleep=reminded(world, folder))
    assert code == 8 and "Started" not in out and err.startswith(f"conduct: no new session was opened in {folder} in 100 seconds")
    assert len(opened(world)) == 2 and "opened the same link once more" in out            # as where nothing has come


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reminder_whose_record_comes_a_moment_after_it_is_not_the_new_session_either(world):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=100\n")
    world.app_record(OTHER)
    code, out, _err = world.conduct("restart", "soups-tools", sleep=reminded(world, folder, record=4))
    assert code == 8 and "Started" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_real_next_session_is_seen_beside_the_reminder(world):
    folder = soups(world)
    code, out, err = world.conduct("restart", "soups-tools", sleep=reminded(world, folder, new=5))
    assert (code, err) == (0, "") and out.splitlines()[-1].endswith('Started, in the right folder: "soups-tools · next".')


def test_a_new_session_the_app_never_records_is_the_new_one_after_one_more_look(world):
    folder = soups(world)
    world.app_record(OTHER)
    sleep = handing_over(world, folder)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "") and out.splitlines()[-1].endswith('Started, in the right folder: "soups-tools · next".')
    assert len(opened(world)) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_reminder_in_another_folder_is_not_said_to_be_the_restarted_one(world, tmp_path):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=40\n")
    code, out, _err = world.conduct("restart", "soups-tools", sleep=reminded(world, folder, where=str(tmp_path / "pies-tools")))
    assert code == 8 and "wrong folder" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_does_not_wait_for_a_reminder_to_leave_the_folder(world):
    folder = soups(world)
    world.app_record(TIMED, scheduledTaskId="pies")
    world.app_record(NEW)
    world.live([session(folder), timer(folder)])
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        handed(seconds)
        with open(os.path.join(world.bin, "live.json"), encoding="utf-8") as f:
            there = json.load(f)
        world.live([*there, timer(folder)])
    handed = handing_over(world, folder)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "") and calls == [10, 10] and "to leave its folder" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_conductors_restart_passes_over_a_reminder_too(world):
    folder = maestro(world)
    world.write_conf("RESTART_OPEN_WAIT=40\n")
    world.app_record(TIMED, scheduledTaskId="pies")

    def sleep(_seconds):
        world.live([conductor_session(folder), timer(folder)])
    code, out, _err = conductor_restart(world, sleep=sleep)
    assert code == 8 and "Started" not in out and "archive" not in out


def test_a_conductors_next_session_is_still_seen(world):
    folder = maestro(world)
    assert conductor_restart(world, sleep=coming(world, folder))[0] == 0
