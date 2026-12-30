"""conduct restart: stop a session, wait for its handover, start the next to carry on, and wait for Squirrel to open it
(PLAN.md, "`conduct restart`", Settled 203). lobster-mail, claude and open are the stand-ins; all is invented."""


import json
import os

import pytest
from conftest import CLAUDE, write_tree
from test_conduct import opened, sent
from test_conduct_status import entry
from test_stop_leaves_work import helper

from bernstein import conduct

OLD = "00000000-0000-4000-8000-000000000000"
NEW = "22222222-2222-4222-8222-222222222222"
CARRY_ON = ("Written by bernstein's conduct restart at Squirrel's word.\nThis session follows a restart. Carry on from your "
            "handover: do its next step without waiting to be told, unless it needs Squirrel's word, and ask him if it "
            "does.\n")
UNOPENED = "it has handed over and nothing was opened: "
NOBODY = ". No Start was sent, and nobody is on duty for soups-tools until the next one is opened: "
NOT_SEEN = (f"conduct: {UNOPENED}whether its old session is still open is not known (claude agents --json did not print the expected JSON){NOBODY}run ")
OR_START = ("; where that cannot tell either, look in the app, and start it with conduct start soups-tools{}, which does not tell its session to carry "
            "on\n")


def session(folder, sid=OLD, name="soups-tools · 18 October", status="idle", started=1792051200000):
    return {"pid": 4242, "cwd": folder, "kind": "interactive", "startedAt": started, "sessionId": sid, "name": name,
            "status": status}


def soups(world, duty="fresh", **how):
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", duty, **how)])
    world.live([session(folder)])
    return folder


def handing_over(world, folder, then_new=True, new_folder=None, after=1, old_for=0):
    """A sleep that gives the handover at its first call and, then_new, a new session from the call after `after` more.
    The old session stays alive for old_for calls after the handover's (None: it never goes; 0: it goes with the
    handover, as it does once its archive card is approved). sleep.opened: how many links were opened at each call."""
    calls, seen = [], []

    def sleep(seconds):
        calls.append(seconds)
        seen.append(len(opened(world)))
        k = len(calls)
        if k == 1:
            world.listing([entry("soups-tools", None, handover=True)])
        old = [session(folder)] if old_for is None or k <= old_for else []
        new = [session(new_folder or folder, sid=NEW, name="soups-tools · next", started=1792051300000)]
        world.live(old + (new if then_new and k >= 1 + after else []))
    sleep.calls = calls
    sleep.opened = seen
    return sleep


def subjects(world):
    return [c["args"][c["args"].index("--subject") + 1] for c in sent(world)]


def start_body(world):
    (start,) = [c for c in sent(world) if "Start: soups-tools" in c["args"]]
    return start["stdin"]


def test_a_restart_stops_waits_for_the_handover_starts_and_sees_the_new_session_in_order(world):
    folder = soups(world)
    sleep = handing_over(world, folder)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "")
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    assert len(opened(world)) == 1
    lines = out.splitlines()
    assert lines[0] == "09:40Z Restart of soups-tools, step 1 of 3: stop its session and wait up to 600 seconds for its handover."
    assert "Sent the Stop message to soups-tools." in lines and "soups-tools has handed over." in lines
    assert "09:40Z Step 2 of 3: start the next session." in lines
    assert "Sent the Start message to soups-tools." in lines
    assert "09:40Z Step 3 of 3: wait up to 900 seconds for Squirrel to open it." in lines
    assert lines[-1] == '09:40Z Started, in the right folder: "soups-tools · next".'
    assert lines.index("Sent the Stop message to soups-tools.") < lines.index("09:40Z Step 2 of 3: start the next session.")
    assert sleep.calls == [10, 10]


def test_the_start_carries_the_restart_lines_and_then_the_brief(world, tmp_path):
    folder = soups(world)
    brief = tmp_path / "next.md"
    brief.write_text("Next: render scene 4 with \"$HOME\" as it is.\n")
    code, _, _ = world.conduct("restart", "soups-tools", "--brief", str(brief), sleep=handing_over(world, folder))
    assert code == 0
    body = start_body(world)
    assert CARRY_ON + "\n" + "Next: render scene 4 with \"$HOME\" as it is.\n" in body


def test_without_a_brief_the_start_carries_the_restart_lines_alone(world):
    folder = soups(world)
    assert world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))[0] == 0
    assert CARRY_ON in start_body(world)


def test_a_handover_that_does_not_come_is_exit_5_and_nothing_is_started(world):
    soups(world)
    code, out, err = world.conduct("restart", "soups-tools", "--wait", "30", sleep=lambda seconds: None)
    assert code == 5
    assert subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err == ("conduct: after 30 seconds, still on duty: soups-tools\n"
                   "conduct: the Stop was sent and the handover has not come: nothing was started\n")
    assert "Step 2" not in out


def test_no_new_session_opened_in_time_is_exit_8_with_the_link(world):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=40\n")
    sleep = handing_over(world, folder, then_new=False)
    code, _out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 8
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    link = opened(world)[0][0]
    assert err == (f"conduct: no new session was opened in {folder} in 40 seconds: the Start waits in its mailbox; "
                   f"open it with this link, or tell Squirrel:\n  {link}\n")
    assert sleep.calls == [10] + [10] * 4


def test_a_new_session_in_another_folder_is_said_and_the_wait_goes_on(world, tmp_path):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=30\n")
    elsewhere = str(tmp_path / "somewhere else")
    code, out, _ = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, new_folder=elsewhere))
    assert code == 8
    said = [line for line in out.splitlines() if "not in soups-tools's folder" in line]
    assert said == [(f'09:40Z A new session, "soups-tools · next", is alive in {elsewhere}, not in soups-tools\'s folder '
                    f"({folder}): if it is the restarted one, it was opened in the wrong folder.")]


def test_the_old_session_still_open_after_its_handover_does_not_stop_the_start(world):
    folder = soups(world)
    code, out, _ = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, old_for=None, after=13))
    assert code == 0 and "a second one is never started there" not in out


# Request 77 (Settled 208): wait for the old session to go before opening the link, and open it once more


def test_the_link_is_opened_only_after_the_old_session_has_left_its_folder(world):
    folder = soups(world)
    sleep = handing_over(world, folder, old_for=3, after=4)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "")
    assert sleep.calls == [10] * 5
    assert sleep.opened == [0, 0, 0, 0, 1]          # the handover, three waits for the old one, then one wait for the new
    lines = out.splitlines()
    waits = "09:40Z Waiting up to 120 seconds for its old session to leave its folder before opening the link."
    left = "09:40Z Its old session has left its folder, after 30 seconds."
    assert waits in lines and left in lines
    assert (lines.index("09:40Z Step 2 of 3: start the next session.") < lines.index(waits) < lines.index(left)
            < lines.index("Sent the Start message to soups-tools."))
    assert lines[-1] == '09:40Z Started, in the right folder: "soups-tools · next".'


def test_an_old_session_gone_with_its_handover_is_not_waited_for_or_mentioned(world):
    folder = soups(world)
    sleep = handing_over(world, folder)
    code, out, _ = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 0 and sleep.calls == [10, 10]
    assert "old session" not in out


def test_the_wait_for_the_old_session_is_a_setting(world):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=10\n")
    sleep = handing_over(world, folder, old_for=None, after=2)
    code, out, _ = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 0 and sleep.opened == [0, 0, 1]
    assert "09:40Z Its old session is still alive after 10 seconds, and does nothing any more: opening the link beside it." in out
    world.listing([entry("soups-tools", "fresh")])
    assert "Would wait up to 10 seconds for its old session" in world.conduct("restart", "soups-tools", "--dry-run")[1]


def test_an_old_session_still_alive_at_the_limit_is_said_and_the_link_opened_anyway(world):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=30\n")
    sleep = handing_over(world, folder, old_for=None, after=4)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "")
    assert sleep.opened == [0, 0, 0, 0, 1]
    assert "09:40Z Waiting up to 30 seconds for its old session to leave its folder before opening the link." in out
    assert "09:40Z Its old session is still alive after 30 seconds, and does nothing any more: opening the link beside it." in out
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"] and len(opened(world)) == 1


def test_where_the_listing_cannot_be_read_when_the_wait_for_the_old_one_begins_nothing_is_sent_or_opened(world):
    soups(world)
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) == 1:
            world.listing([entry("soups-tools", None, handover=True)])
            world.live("not json")
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, calls, err) == (5, [10] * 13, NOT_SEEN + "conduct restart soups-tools" + OR_START.format(""))
    assert subjects(world) == ["Stop: hand over"] and opened(world) == [] and "without waiting" not in out


def test_no_new_session_after_the_reopen_wait_opens_the_same_link_once_more_and_sends_one_start(world):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=200\n")
    sleep = handing_over(world, folder, then_new=False)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 8
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    links = opened(world)
    assert len(links) == 2 and links[0] == links[1]
    assert sleep.opened == [0] + [1] * 6 + [2] * 14      # opened again after six waits of 10 seconds, and only once
    assert out.count("opened the same link once more") == 1
    assert ("09:41Z No new session is alive 60 seconds after the link was opened: opened the same link once more (no "
            "second Start).") in out.splitlines()
    assert "in 200 seconds" in err


def test_the_reopen_wait_is_a_setting(world):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=60\nRESTART_REOPEN_WAIT=20\n")
    sleep = handing_over(world, folder, then_new=False)
    assert world.conduct("restart", "soups-tools", sleep=sleep)[0] == 8
    assert sleep.opened == [0, 1, 1, 2, 2, 2, 2]
    world.listing([entry("soups-tools", "fresh")])
    world.live([session(folder)])
    assert "if no new session is alive 20 seconds after it was opened" in world.conduct(
        "restart", "soups-tools", "--dry-run")[1]


def test_a_new_session_that_comes_after_the_second_opening_ends_the_wait_as_before(world):
    folder = soups(world)
    sleep = handing_over(world, folder, after=7)
    code, out, _ = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 0 and len(opened(world)) == 2
    assert out.splitlines()[-1] == '09:41Z Started, in the right folder: "soups-tools · next".'


def test_a_new_session_in_the_wrong_folder_means_the_link_was_opened_and_it_is_not_opened_again(world, tmp_path):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=100\n")
    code, out, _ = world.conduct("restart", "soups-tools",
                                 sleep=handing_over(world, folder, new_folder=str(tmp_path / "elsewhere")))
    assert code == 8 and len(opened(world)) == 1 and "once more" not in out


def test_dry_run_says_both_waits(world):
    soups(world)
    code, out, _ = world.conduct("restart", "soups-tools", "--dry-run")
    assert code == 0 and sent(world) == [] and opened(world) == []
    lines = out.splitlines()
    gone = "Would wait up to 120 seconds for its old session to leave its folder before opening the link, and open nothing if it is still at work then, or if whether it is there cannot be read."
    again = ("Would open the same link once more if no new session is alive 60 seconds after it was opened (never a "
             "second Start).")
    assert lines.index("Would wait up to 600 seconds for its handover, then start the next session.") < lines.index(gone)
    assert lines.index("Would wait up to 900 seconds for Squirrel to open it.") < lines.index(again)
    assert out.endswith("Dry run: nothing was sent or opened.\n")


def test_a_start_waiting_unread_does_not_hold_the_restart_back(world):
    folder = soups(world)
    world.waiting([("bernstein", "2026-10-18T09:35:00Z", "Start: soups-tools")])
    assert world.conduct("restart", "soups-tools", sleep=handing_over(world, folder))[0] == 0
    assert subjects(world) == ["Stop: hand over", "Start: soups-tools"]


def test_dry_run_says_each_step_and_sends_and_opens_nothing(world):
    soups(world)
    code, out, err = world.conduct("restart", "soups-tools", "--dry-run")
    assert (code, err) == (0, "")
    assert sent(world) == [] and opened(world) == []
    assert "Would send to soups-tools, as bernstein, subject \"Stop: hand over\"" in out
    assert "Would send to soups-tools, as bernstein, subject \"Start: soups-tools\"" in out and CARRY_ON in out
    assert "Would wait up to 600 seconds for its handover, then start the next session." in out
    assert "Would wait up to 900 seconds for Squirrel to open it." in out
    assert out.endswith("Dry run: nothing was sent or opened.\n")


@pytest.mark.parametrize("how, words", [
    ({"duty": None}, ("nobody is on duty for soups-tools and no session is alive in its folder: there is nothing to "
                     "restart; start it with conduct start")),
    ({"duty": "stale", "reported": {"status": "dormant", "set": "2026-10-18T09:00:00Z", "until": None}},
     "soups-tools is dormant: speak to its session in the app first"),
])
def test_a_project_with_nothing_to_restart_or_dormant_is_refused_and_nothing_is_sent(world, how, words):
    folder = world.project("soups-tools", "code", sister="")
    duty = how.pop("duty")
    world.listing([entry("soups-tools", duty, **how)])
    world.live([] if duty is None else [session(folder)])
    code, _, err = world.conduct("restart", "soups-tools")
    assert (code, err) == (3, f"conduct: {words}: nothing was sent\n")
    assert sent(world) == [] and opened(world) == []


def test_a_conductor_and_an_unknown_project_are_refused(world):
    world.conductor("bernstein")
    code, _, err = world.conduct("restart", "bernstein")
    assert code == 3 and "is a conductor" in err
    code, _, err = world.conduct("restart", "nobody-tools")
    assert code == 3 and err.startswith("conduct: no project nobody-tools")
    assert sent(world) == []


@pytest.mark.parametrize("argv, words", [(("--wait", "0"), "--wait is a number of seconds, at least 1"),
                                         (("--brief", "/no/such/brief.md"), "the brief /no/such/brief.md cannot be read")])
def test_a_bad_wait_or_a_brief_that_cannot_be_read_is_exit_2_before_anything_is_sent(world, argv, words):
    soups(world)
    code, _, err = world.conduct("restart", "soups-tools", *argv)
    assert code == 2 and words in err
    assert world.calls() == []


def test_a_cowork_project_is_restarted_and_its_new_session_said_to_be_out_of_sight(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.listing([entry("recipes", "fresh")])
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        world.listing([entry("recipes", None, handover=True)])
    code, out, _ = world.conduct("restart", "recipes", sleep=sleep)
    assert code == 0
    assert [c["args"][c["args"].index("--subject") + 1] for c in sent(world)] == ["Stop: hand over", "Start: recipes"]
    assert out.splitlines()[-1] == ("09:40Z recipes runs in Claude Cowork: whether its new session was opened cannot be "
                                    "seen from the Mac.")


def test_help_names_restart(world):
    code, out, _ = world.conduct("--help")
    assert code == 0 and "conduct restart <project> [--brief FILE] [--wait SECONDS] [--no-form] [--dry-run]" in out




def test_a_project_with_no_mailbox_is_refused_and_nothing_is_sent(world):
    world.project("soups-tools", "code", sister="")
    world.listing([])
    code, _, err = world.conduct("restart", "soups-tools")
    assert (code, err) == (3, f"conduct: there is no mailbox soups-tools in {world.mail}: nothing was sent\n")
    assert sent(world) == []


def test_where_the_listing_cannot_be_read_part_way_through_the_wait_for_the_old_one_nothing_is_sent_or_opened(world):
    soups(world)
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) == 1:
            world.listing([entry("soups-tools", None, handover=True)])
        if len(calls) == 2:
            world.live("not json")
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert (code, calls, err) == (5, [10] * 13, NOT_SEEN + "conduct restart soups-tools" + OR_START.format(""))
    assert out.splitlines()[-1] == "09:40Z Waiting up to 120 seconds for its old session to leave its folder before opening the link."
    assert subjects(world) == ["Stop: hand over"] and opened(world) == []


def test_the_dry_run_of_a_cowork_project_says_neither_wait(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.listing([entry("recipes", "fresh")])
    code, out, _ = world.conduct("restart", "recipes", "--dry-run")
    assert code == 0 and "old session" not in out and "once more" not in out
    assert "Would wait up to 900 seconds for Squirrel to open it." in out


def test_a_wait_for_the_old_session_that_is_not_a_multiple_of_ten_seconds_ends_at_its_limit(world):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=15\n")
    sleep = handing_over(world, folder, old_for=None, after=3)
    code, out, _ = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 0 and sleep.calls == [10, 10, 5, 10]
    assert "09:40Z Its old session is still alive after 15 seconds, and does nothing any more: opening the link beside it." in out


def test_the_link_is_not_opened_again_when_the_reopen_wait_is_the_whole_wait(world):
    folder = soups(world)
    world.write_conf("RESTART_OPEN_WAIT=60\n")
    code, out, _ = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, then_new=False))
    assert code == 8 and len(opened(world)) == 1 and "once more" not in out


# A stop that failed, though the handover came (gardener's reading of Request 61, A): what is said of the old session is what was seen


def background(world, duty="stale"):
    """soups-tools with one background session; that session."""
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", duty)])
    mine = dict(session(folder), kind="background", id="0a1b2c3d")
    world.live([mine])
    return mine


def once_stopped(world, *left):
    """What `claude agents --json` shows once `claude stop` has run."""
    write_tree(world.bin, {"live-stopped.json": json.dumps(list(left))})


def steps(world, *then):
    """A sleep at whose first call the handover comes, and which then does each of these."""
    left = [lambda: world.listing([entry("soups-tools", None, handover=True)]), *then]
    return lambda seconds: left.pop(0)() if left else None


def test_a_ring_that_failed_does_not_hold_the_restart_back_once_the_handover_has_come_and_the_session_is_ended(world):
    mine = background(world)
    once_stopped(world)
    world.fail("claude:-p")
    new = session(mine["cwd"], sid=NEW, name="soups-tools · next", started=1792051300000)
    code, out, err = world.conduct("restart", "soups-tools", sleep=steps(world, lambda: world.live([new])))
    assert code == 0 and subjects(world) == ["Stop: hand over", "Start: soups-tools"] and len(opened(world)) == 1
    assert err.startswith("conduct: the Stop message was sent to soups-tools, but its session (") and "was not rung: " in err
    assert "still open" not in err and "nothing was started" not in err
    lines = out.splitlines()
    assert lines.index("Ended soups-tools's background session 0a1b2c3d: the conversation is kept.") < lines.index(
        "09:40Z It has handed over all the same: going on.") < lines.index("09:40Z Step 2 of 3: start the next session.")
    assert lines[-1] == '09:40Z Started, in the right folder: "soups-tools · next".'


def test_a_ring_that_failed_does_not_hold_the_restart_back_while_the_old_session_sits_at_its_archive_card(world):
    folder = soups(world, "stale")
    world.fail("claude:-p")
    sleep = handing_over(world, folder, old_for=3, after=4)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 0 and "was not rung: " in err and subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    assert "09:40Z Its old session has left its folder, after 30 seconds." in out.splitlines()
    assert sleep.opened == [0, 0, 0, 0, 1]


def test_an_old_session_that_could_not_be_ended_is_said_to_be_open_and_nothing_is_started(world):
    background(world)
    world.fail("claude:stop:3")
    code, _out, err = world.conduct("restart", "soups-tools", sleep=steps(world))
    assert code == 7 and subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err.endswith(f"\nconduct: {UNOPENED}its old session is still open{NOBODY}once the old one has ended, run conduct restart soups-tools\n")


def test_where_the_listing_is_lost_after_the_session_was_ended_whether_it_is_open_is_said_to_be_not_known(world):
    mine = background(world)
    once_stopped(world, mine)
    code, _out, err = world.conduct("restart", "soups-tools", sleep=steps(world, lambda: world.fail("claude:agents")))
    assert code == 7 and subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err.endswith(f"\nconduct: {UNOPENED}whether its old session is still open is not known (claude agents --json failed (exit 1)){NOBODY}run "
                        "conduct restart soups-tools" + OR_START.format(""))


@pytest.mark.parametrize("extra", [(), ("--dry-run",)])
def test_with_nobody_on_duty_and_the_listing_unread_it_is_not_said_that_no_session_is_alive(world, extra):
    soups(world, None)
    world.fail("claude:agents")
    code, out, err = world.conduct("restart", "soups-tools", *extra)
    assert (code, out, subjects(world), opened(world)) == (4, "", [], [])
    assert err == ("conduct: nobody is on duty for soups-tools, and whether a session is alive in its folder is not known (claude agents --json failed "
                   "(exit 1)): nothing was sent. Run this again, or look in the app and start it with conduct start\n")


# --- an old session still at work when the wait has run out (Squirrel, 25 December 2026, "193 do it"; Settled 264): nothing is opened beside it ---

SHELL = "/bin/zsh -c source /h/.claude/shell-snapshots/snapshot-zsh-1.sh && eval "
JOB = f" 4242  4000 02:00:00 claude\n 4260  4242 12:00 {SHELL}'make all'\n"
WATCH = f" 4242  4000 02:00:00 claude\n 4280  4242 45:00 {SHELL}'w'\n 4281  4280 45:00 python3 /x/lobster-mail wait --as soups-tools\n"
ARCHIVE = "mcp__ccd_session_mgmt__archive_session"


def staying(world, folder, *others, **how):
    """A sleep that gives the handover at its first call and leaves the old session alive for good, as how says; others: more old ones."""
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        world.listing([entry("soups-tools", None, handover=True)])
        world.waiting([("soups-tools", "2026-10-18T09:35:00Z", "Handover 2026-10-18 09:35Z")])
        world.live([dict(session(folder), **how), *others])
    sleep.calls = calls
    return sleep


def last_reply(world, tool):
    """The old session's transcript, whose last reply calls this tool."""
    write_tree(os.path.join(world.home, ".claude", "projects", "-invented-folder"), {OLD + ".jsonl": json.dumps(
        {"type": "assistant", "isSidechain": False, "timestamp": "2026-10-18T09:36:00.000Z",
         "message": {"model": "invented-model-7", "content": [{"type": "tool_use", "id": "t1", "name": tool, "input": {}}]}}) + "\n"})


@pytest.mark.parametrize("how, ps, tool, why", [
    ({"status": "busy"}, CLAUDE, None, "it is busy"),
    ({}, JOB, None, "it has 1 command of its own still running, whose end wakes it"),
    ({}, WATCH, None, "it is still watching its mail, and new mail wakes it"),
    ({"status": "waiting"}, CLAUDE, "AskUserQuestion", ("it waits at a card that is not its archive card (AskUserQuestion), and goes on with its work once that is "
                                                   "answered")),
    ({"status": None}, CLAUDE, None, "what it is doing is not known"),
    ({"pid": None}, CLAUDE, None, "whether it has commands of its own running is not known")])
def test_nothing_is_sent_or_opened_beside_an_old_session_still_at_work(world, how, ps, tool, why):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=20\n")
    world.processes(ps)
    if tool:
        last_reply(world, tool)
    sleep = staying(world, folder, **how)
    code, out, err = world.conduct("restart", "soups-tools", sleep=sleep)
    assert code == 5 and sleep.calls == [10, 10, 10]
    assert subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err == (f'conduct: {UNOPENED}its old session, "soups-tools · 18 October", is still at work after 20 seconds ({why}){NOBODY}once the old one '
                   "has finished, run conduct restart soups-tools\n")
    assert "Step 3 of 3" not in out and "opening the link anyway" not in out


def test_nor_beside_one_whose_helper_agent_has_long_been_silent(world):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=20\n")
    helper(world, minutes_ago=30, sid=OLD)
    code, _out, err = world.conduct("restart", "soups-tools", sleep=staying(world, folder))
    assert code == 5 and opened(world) == [] and "(it has 1 helper agent still at work, whose end wakes it; one that died without a word never ends: " in err
    assert f'archive the old session, "soups-tools · 18 October" (id {OLD}), in the app, then run this again). No Start was sent' in err


def test_nor_beside_one_that_the_process_list_does_not_show(world):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=20\n")
    world.processes("  300     1 05:00:00 something else\n")
    code, _out, err = world.conduct("restart", "soups-tools", sleep=staying(world, folder))
    assert code == 5 and opened(world) == [] and "(whether it has commands of its own running is not known)" in err


def test_the_line_to_run_again_has_the_brief_and_opens_the_next_session_once_the_old_one_is_quiet(world, tmp_path):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=10\nRESTART_OPEN_WAIT=20\n")
    brief = tmp_path / "my brief.txt"
    brief.write_text("Look at the taps first.\n", encoding="utf-8")
    code, _out, err = world.conduct("restart", "soups-tools", "--brief", str(brief), sleep=staying(world, folder, status="busy"))
    assert code == 5 and err.endswith(f"run conduct restart soups-tools --brief '{brief}'\n")
    world.live([session(folder)])
    code, _out, _err = world.conduct("restart", "soups-tools", "--brief", str(brief), sleep=lambda seconds: None)
    assert code == 8 and len(opened(world)) == 1 and subjects(world) == ["Stop: hand over", "Start: soups-tools"]
    assert CARRY_ON in start_body(world) and "Look at the taps first." in start_body(world)


@pytest.mark.parametrize("how, tool", [({}, None), ({"status": "waiting"}, ARCHIVE)])
def test_beside_one_that_is_idle_or_sits_at_its_archive_card_the_next_is_opened_and_its_start_names_it(world, how, tool):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=20\nRESTART_OPEN_WAIT=20\n")
    if tool:
        last_reply(world, tool)
    code, out, _err = world.conduct("restart", "soups-tools", sleep=staying(world, folder, **how))
    assert code == 8 and len(opened(world)) == 1
    assert "09:40Z Its old session is still alive after 20 seconds, and does nothing any more: opening the link beside it." in out
    body = " ".join(start_body(world).split())
    assert ('An earlier session of this project, "soups-tools · 18 October", is still in this folder. It handed over at 09:35Z and is idle.' in body
            and "Then archive that session, as START-HERE.txt step 1 says" in body)


def test_of_two_old_sessions_each_must_be_quiet(world):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=10\nRESTART_OPEN_WAIT=20\n")
    second = session(folder, sid=OLD.replace("0000-4000", "0001-4000"), name="the second")
    world.live([session(folder), second])
    code, _out, err = world.conduct("restart", "soups-tools", sleep=staying(world, folder, dict(second, status="busy")))
    assert code == 5 and 'its old session, "the second", is still at work' in err and opened(world) == []


def test_the_dry_run_says_that_nothing_would_be_opened_beside_one_at_work(world):
    soups(world)
    out = world.conduct("restart", "soups-tools", "--dry-run")[1]
    assert ("Would wait up to 120 seconds for its old session to leave its folder before opening the link, and open nothing if it is still at work "
            "then, or if whether it is there cannot be read.\n") in out


def test_the_line_to_run_again_keeps_the_wait_that_was_given(world, tmp_path):
    folder = soups(world)
    world.write_conf("RESTART_GONE_WAIT=10\n")
    brief = tmp_path / "next.md"
    brief.write_text("Look at the taps first.\n", encoding="utf-8")
    code, _out, err = world.conduct("restart", "soups-tools", "--brief", str(brief), "--wait", "900", sleep=staying(world, folder, status="busy"))
    assert code == 5 and err.endswith(f": once the old one has finished, run conduct restart soups-tools --wait 900 --brief {brief}\n")


def test_both_lines_keep_what_was_given_where_the_listing_could_not_be_read(world, tmp_path):
    soups(world)
    brief = tmp_path / "my brief.txt"
    brief.write_text("Look at the taps first.\n", encoding="utf-8")
    code, _out, err = world.conduct("restart", "soups-tools", "--wait", "900", "--brief", str(brief),
                                    sleep=steps(world, lambda: world.live("not json")))
    assert (code, err) == (5, NOT_SEEN + f"conduct restart soups-tools --wait 900 --brief '{brief}'" + OR_START.format(f" --brief '{brief}'"))


# --- the last look, just before the form, fails alone (gardener's I2, 30 December) ---

LOST = "claude agents --json gave no answer in 5 seconds"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_whose_last_look_alone_fails_opens_no_form_and_gives_the_line_to_run(world, monkeypatch):
    folder = soups(world)
    monkeypatch.setattr(conduct, "folder_free", lambda *_a, **_how: LOST)
    code, out, err = world.conduct("restart", "soups-tools", sleep=handing_over(world, folder, then_new=False))
    assert code == 4 and subjects(world) == ["Stop: hand over"] and opened(world) == []
    assert err.startswith(f"conduct: the listing of live sessions could not be read ({LOST}), so whether a session is alive in its folder is not known: nothing was "
                          "sent or opened. Run this again; if it says the same, let Squirrel look in the app, and where no session of soups-tools is open "
                          "there, run conduct start soups-tools with --looked\n")
    assert f"{UNOPENED}" in err and "as you have looked" not in out
