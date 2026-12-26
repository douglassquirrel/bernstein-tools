"""The doorbell for a session whose mail watch has ended (Request 116, part 3; PLAN.md Settled 238, open question 168): a session alive and idle
on the Mac whose duty is fresh at the normal pace, with no `lobster-mail wait` or `checkin` running for it in the process listing, is rung by
stop, dormant, wake and dream (and so restart), as a relaxed one is. One with a watch running, a busy one, one of several, one that is
dormant and one held by Cowork are not. The claude, lobster-mail and ps here are the stand-ins; every name is invented."""

import pytest
from test_conduct_live import NAME, listed
from test_conduct_ring import RANG, VERBS, WORD, claw, ran, sent
from test_conduct_status import entry

WATCH = "  300 /Users/x/lobster-mail wait --as soups-tools --session mac --timeout 2700 --root /Users/x/mail\n"
OTHER = "  301 /Users/x/lobster-mail wait --as stews --session mac --timeout 2700\n"
CHECKIN = "  302 /Users/x/lobster-mail checkin --as soups-tools --session mac\n"


@pytest.mark.parametrize("verb", VERBS)
def test_an_idle_session_with_a_fresh_duty_and_no_watch_running_is_rung(world, verb):
    claw(world, "fresh")
    world.processes(OTHER)                                       # another project's watch is not this one's
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and out.endswith(RANG) and sent(world) == [("soups-tools", WORD[verb])]
    assert len(ran(world, "-p")) == 1


@pytest.mark.parametrize("verb", VERBS)
@pytest.mark.parametrize("running", [WATCH, WATCH.replace("wait", "wait --timeout 2700 --extra"), CHECKIN,
                                     "  303 /bin/sh -c lobster-mail wait --as soups-tools --session mac\n"])
def test_a_session_with_a_watch_running_is_not_rung(world, verb, running):
    claw(world, "fresh")
    world.processes(OTHER + running)
    code, out, err = world.conduct(verb, "soups-tools")
    assert (code, err) == (0, "") and "Rang" not in out and sent(world) == [("soups-tools", WORD[verb])]
    assert ran(world, "-p") == []


def test_the_control_is_that_the_same_session_with_no_watch_is_rung(world):
    claw(world, "fresh")
    world.processes("")
    assert world.conduct("stop", "soups-tools")[1].endswith(RANG)


def test_a_busy_session_with_no_watch_is_not_rung_for_it_will_end_its_turn_and_start_one(world):
    claw(world, "fresh", status="busy")
    world.processes("")
    code, out, err = world.conduct("stop", "soups-tools")
    assert (code, err) == (0, "") and "Rang" not in out and ran(world, "-p") == []
    world.processes("")
    claw(world, "fresh", status="idle")
    assert world.conduct("stop", "soups-tools")[1].endswith(RANG)                    # the control: idle is rung


def test_one_of_several_sessions_is_not_rung_for_which_is_not_clear(world):
    claw(world, "fresh", sessions=2)
    world.processes("")
    code, _out, err = world.conduct("stop", "soups-tools")
    assert (code, err) == (0, "") and ran(world, "-p") == [] and sent(world) == [("soups-tools", "Stop")]
    claw(world, "fresh", sessions=1)
    assert world.conduct("stop", "soups-tools")[1].endswith(RANG)                    # the control


def test_a_dormant_session_and_one_held_by_cowork_are_not_rung_for_their_own_reasons(world):
    folder = world.project("soups-tools", "code", sister="")
    world.live([listed(folder, name=NAME)])
    world.processes("")
    world.listing([entry("soups-tools", "fresh", reported={"status": "dormant", "set": "2026-10-18T09:00:00Z", "until": None})])
    assert "Rang" not in world.conduct("stop", "soups-tools")[1]
    cowork = entry("soups-tools", "fresh")
    cowork["duty"]["holder"] = "cowork-device"
    world.listing([cowork])
    assert "Rang" not in world.conduct("stop", "soups-tools")[1]
    world.listing([entry("soups-tools", "fresh")])
    assert world.conduct("stop", "soups-tools")[1].endswith(RANG)                    # the control


def test_a_listing_of_processes_that_cannot_be_read_rings_the_idle_session_all_the_same_and_the_dry_run_says_so(world):
    claw(world, "fresh")
    world.fail("ps")
    code, out, err = world.conduct("stop", "--dry-run", "soups-tools")
    assert (code, err) == (0, "")
    assert ("The processes on this Mac could not be listed, so whether soups-tools is watching its mail is not known: it would be rung "
            "all the same.\n") in out
    assert "Would ring soups-tools's session" in out and ran(world, "-p") == []
    code, out, err = world.conduct("stop", "soups-tools")
    assert (code, err) == (0, "") and out.endswith(RANG)


def test_the_dry_run_says_it_would_ring_and_rings_nobody(world):
    claw(world, "fresh")
    world.processes("")
    code, out, err = world.conduct("dormant", "--dry-run", "soups-tools")
    assert (code, err) == (0, "") and "Would ring soups-tools's session" in out and ran(world, "-p") == [] and sent(world) == []


def test_no_ring_still_rings_nobody(world):
    claw(world, "fresh")
    world.processes("")
    assert len(ran(world, "-p")) == 0 and world.conduct("dormant", "soups-tools")[1].endswith(RANG)     # the control: it rings without the flag
    code, out, err = world.conduct("stop", "--no-ring", "soups-tools")
    assert (code, err) == (0, "") and "Rang" not in out and len(ran(world, "-p")) == 1                 # and the one ring is the first's


def test_a_restart_rings_a_session_whose_watch_has_ended(world):
    claw(world, "fresh")
    world.processes("")
    world.conduct("restart", "soups-tools")
    assert len(ran(world, "-p")) == 1


def test_conduct_status_offers_stop_for_a_fresh_session_with_no_watch_as_it_did(world):
    claw(world, "fresh")
    world.processes("")
    code, out, _err = world.conduct("status", "--json")
    assert code == 0
    import json
    (row,) = [r for r in json.loads(out)["mailboxes"] if r["mailbox"] == "soups-tools"]
    assert row["offers"]["stop"] == {"ok": True, "why": None}


def test_the_processes_are_listed_once_for_all_the_projects_and_again_only_after_each_ring(world):
    folders = [world.project(name, "code", sister="") for name in ("soups-tools", "stews-tools", "pies-tools")]
    world.listing([entry(name, "fresh") for name in ("soups-tools", "stews-tools", "pies-tools")])
    world.live([listed(folder, name=f"s{n}") for n, folder in enumerate(folders)])
    world.processes("")
    code, out, err = world.conduct("stop", "--all", "--keep")
    assert (code, err) == (0, "") and out.count("Rang") == 3
    assert len([c for c in world.calls() if c["prog"] == "ps" and c["args"] == ["-axo", "pid=,command="]]) == 3        # once, and before each ring but the first


def test_a_dry_run_with_a_listing_of_processes_that_can_be_read_does_not_say_it_could_not(world):
    claw(world, "fresh")
    world.processes("")
    out = world.conduct("stop", "--dry-run", "soups-tools")[1]
    assert "Would ring soups-tools's session" in out and "could not be listed" not in out
