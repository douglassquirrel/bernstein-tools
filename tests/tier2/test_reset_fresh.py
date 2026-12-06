"""conduct reset of a fresh duty whose session is gone (PLAN.md, "`conduct reset` for a fresh duty whose session is gone",
Settled 189): no session alive in the project's folder and no mail watch running for it on the Mac, and reset does what it
does for a stale duty; anything else, and it refuses as before, saying why. Projects, sessions and processes are invented."""

import os

import pytest
from conftest import NOW
from test_conduct_live import listed
from test_conduct_live_verbs import BEAT, claws
from test_conduct_status import entry
from test_session_setting import ganglion

from bernstein.conduct import reset_note

GONE = (f"soups-tools: mac is on duty, fresh (last beat {BEAT}), but no session is alive in its folder and no mail watch "
        "is running for it on this Mac: its session is gone, which is what reset is for.\n")
WATCH = "  412 /x/lobster-tools/lobster-mail wait --as soups-tools --session mac --timeout 2700\n"
OTHERS = ("    1 /sbin/launchd\n  500 /x/lobster-tools/lobster-mail wait --as stews-tools --session mac\n"
          "  501 /x/lobster-tools/lobster-mail start --as soups-tools\n")
WAITING = [("m-stop", "bernstein", "Stop: hand over"), ("m-start", "bernstein", "Start: soups-tools"),
           ("m-own", "soups-tools", "Handover 2026-10-17 18:00Z")]
CLOSED = [("m-stop", "Stop: hand over"), ("m-start", "Start: soups-tools")]


def refused(reason, name="soups-tools", holder="mac"):
    return (3, "", (f"conduct: a session is on duty for {name} ({holder}, last beat {BEAT}): reset is for a session that "
                    f"is gone, and {reason}. Use conduct stop; or, if that session has just died, run reset again once "
                    "its duty has gone stale\n"))


def writes(world):
    return [c["args"] for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] in ("done", "handover")]


def progs(world):
    return [c["prog"] for c in world.calls()]


def gone(world):
    """soups-tools on duty, fresh, with conduct's Start and a Stop waiting, no session alive, other processes only."""
    folders = claws(world, soups="fresh")
    world.boxed("new", WAITING)
    world.processes(OTHERS)
    return folders


def test_the_dry_run_names_the_facts_and_what_it_would_do_and_changes_nothing(world):
    gone(world)
    code, out, err = world.conduct("reset", "--dry-run", "soups-tools")
    assert (code, err) == (0, "")
    assert out.startswith(GONE + "Would close in soups-tools's mailbox, as soups-tools:\n"
                          "  m-stop (\"Stop: hand over\")\n  m-start (\"Start: soups-tools\")\n"
                          "Would give up the duty of mac and leave this note for soups-tools's next session, as its "
                          "handover:\n\n")
    assert out.endswith("Dry run: nothing was closed, given up or sent.\n")
    assert writes(world) == []


def test_the_real_run_closes_conducts_messages_gives_up_the_duty_and_leaves_the_note(world):
    gone(world)
    code, out, err = world.conduct("reset", "soups-tools")
    assert (code, err) == (0, "")
    root = ["--root", world.mail]
    assert writes(world) == [["done", "--as", "soups-tools", "m-stop"] + root,
                             ["done", "--as", "soups-tools", "m-start"] + root,
                             ["handover", "--as", "soups-tools", "--session", "mac"] + root + ["-"]]
    (handover,) = [c for c in world.calls() if c["args"][:1] == ["handover"]]
    assert handover["stdin"] == reset_note(NOW, CLOSED, entry("soups-tools", "fresh")["duty"], None)
    assert out.startswith(GONE + "Closed in soups-tools's mailbox: m-stop (\"Stop: hand over\")\n")
    assert out.endswith("soups-tools is reset: conduct start soups-tools will start it afresh.\n")
    assert progs(world).count("claude") == 1 and progs(world).count("ps") == 1


def test_a_note_given_with_handover_is_passed_on(world, tmp_path):
    gone(world)
    note = tmp_path / "note.md"
    note.write_text("Read the 20:20Z handover in done/: it is the real one.\n", encoding="utf-8")
    assert world.conduct("reset", "soups-tools", "--handover", str(note))[0] == 0
    (handover,) = [c for c in world.calls() if c["args"][:1] == ["handover"]]
    assert handover["stdin"] == reset_note(NOW, CLOSED, entry("soups-tools", "fresh")["duty"],
                                           "Read the 20:20Z handover in done/: it is the real one.\n")


@pytest.mark.parametrize("status", ["busy", "idle", "waiting"])
def test_a_session_alive_in_the_folder_in_any_state_is_refused_as_before(world, status):
    soups, _stews = gone(world)
    world.live([listed(soups, status=status)])
    for argv in (("reset", "soups-tools"), ("reset", "--dry-run", "soups-tools")):
        assert world.conduct(*argv) == refused(f'a session is alive in its folder ("soups-tools · 18 October", '
                                               f'{status})')
    assert writes(world) == [] and "ps" not in progs(world)


def test_a_mail_watch_running_for_the_mailbox_is_refused_naming_it(world):
    gone(world)
    world.processes(OTHERS + WATCH)
    for argv in (("reset", "soups-tools"), ("reset", "--dry-run", "soups-tools")):
        assert world.conduct(*argv) == refused(
            "a mail watch is running for it on this Mac (process 412: /x/lobster-tools/lobster-mail wait --as "
            "soups-tools --session mac --timeout 2700)")
    world.processes(OTHERS + WATCH + "  413 /bin/zsh -c lobster-mail checkin --as soups-tools\n")
    assert world.conduct("reset", "soups-tools") == refused(
        "2 mail watches are running for it on this Mac (process 412: /x/lobster-tools/lobster-mail wait --as "
        "soups-tools --session mac --timeout 2700; process 413: /bin/zsh -c lobster-mail checkin --as soups-tools)")
    assert writes(world) == []


def test_a_listing_of_live_sessions_that_cannot_be_read_is_refused_saying_why(world):
    gone(world)
    world.fail("claude")
    assert world.conduct("reset", "soups-tools") == refused(
        "the listing of live sessions could not be read (claude agents --json failed (exit 1)), so whether its "
        "session is alive is not known")
    assert writes(world) == [] and "ps" not in progs(world)


def test_a_process_listing_that_cannot_be_read_is_refused_saying_why(world):
    gone(world)
    world.fail("ps")
    ps = os.path.join(world.bin, "ps")
    assert world.conduct("reset", "soups-tools") == refused(
        f"the processes on this Mac could not be listed ({ps} -axo pid=,command= failed (exit 1)), so whether a mail "
        "watch is running is not known")
    assert writes(world) == []


def test_a_cowork_project_and_a_duty_held_by_a_cowork_session_are_refused_unlooked_at(world):
    ganglion(world)
    world.listing([entry("recipes", "fresh")])
    assert world.conduct("reset", "recipes") == refused(
        "it runs as a Claude Cowork session, which nothing on this Mac can see", name="recipes")
    gone(world)
    held = entry("soups-tools", "fresh")
    held["duty"]["holder"] = "device"
    world.listing([held])
    assert world.conduct("reset", "soups-tools") == refused(
        "its duty is held by a Claude Cowork session (device), which nothing on this Mac can see", holder="device")
    assert writes(world) == [] and "claude" not in progs(world) and "ps" not in progs(world)


def test_a_ganglion_on_the_mac_whose_session_is_gone_is_reset(world):
    folder = ganglion(world, "SESSION=code")
    world.listing([entry("recipes", "fresh")])
    world.processes(OTHERS)
    code, out, err = world.conduct("reset", "recipes")
    assert (code, err) == (0, "") and out.startswith(f"recipes: mac is on duty, fresh (last beat {BEAT}), but no session")
    assert writes(world)[-1][:2] == ["handover", "--as"] and os.path.isdir(folder)


def test_a_stale_duty_and_nobody_on_duty_never_list_the_processes(world):
    claws(world, soups="stale", stews=None)
    world.boxed("new", WAITING)
    assert world.conduct("reset", "soups-tools")[0] == 0
    assert world.conduct("reset", "stews-tools")[0] == 0
    assert "ps" not in progs(world)


def test_a_mailbox_name_is_only_data_in_the_process_listing(world):
    gone(world)
    world.processes(OTHERS + "  9 lobster-mail wait --as soups.tools\n  10 lobster-mail wait --as 'soups-tools'\n")
    assert world.conduct("reset", "--dry-run", "soups-tools")[0] == 0


def test_a_mailbox_whose_project_cannot_be_found_is_refused_saying_why(world):
    world.listing([entry("menus", "fresh")])
    code, out, err = world.conduct("reset", "menus")
    assert (code, out) == (3, "")
    assert err.startswith("conduct: a session is on duty for menus (mac, last beat 2026-10-18T09:30:00Z): reset is for a "
                          "session that is gone, and its project cannot be read (")
    assert err.endswith("), so whether its session is alive is not known. Use conduct stop; or, if that session has just "
                        "died, run reset again once its duty has gone stale\n")
    assert writes(world) == [] and "claude" not in progs(world)
