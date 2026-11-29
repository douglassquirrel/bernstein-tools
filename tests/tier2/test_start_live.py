"""conduct start never opens a second session in a live folder: it reads the listing of live sessions first (PLAN.md,
Settled 184). Every name and folder is invented."""

import os

import pytest
from conftest import tree
from test_conduct_live import listed
from test_conduct_status import entry
from test_session_setting import ganglion


def claw(world, *alive):
    """A lone tools project, soups-tools, with nobody on duty and these sessions alive; its folder."""
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", None)])
    world.live([listed(folder if where is None else where, name=name, status=status) for name, status, where in alive])
    return folder


def ran(world, prog):
    return [c for c in world.calls() if c["prog"] == prog]


def sent(world):
    return [c for c in ran(world, "lobster-mail") if c["args"][0] == "send"]


def refused(world, said, name="soups-tools", *argv):
    """A start, and its dry run, refused (exit 3) with nothing sent, opened or written."""
    before = tree(world.home)
    for extra in ((), ("--dry-run",)):
        assert world.conduct("start", name, *argv, *extra) == (3, "", f"conduct: {said}\n")
    assert sent(world) == ran(world, "open") == [] and tree(world.home) == before


ONE = ('a session is alive in its folder ("soups · é", {}): a second one is never started there. Speak to that session, '
       "or stop it, first; nothing was sent or opened")


@pytest.mark.parametrize("status", ["idle", "busy"])
@pytest.mark.parametrize("extra", [(), ("--again",), ("--pace", "relaxed")])
def test_a_session_alive_in_the_folder_with_nobody_on_duty_is_refused(world, status, extra):
    claw(world, ("soups · é", status, None))
    refused(world, ONE.format(status), "soups-tools", *extra)


def test_a_session_alive_although_its_duty_is_stale_is_refused(world):
    claw(world, ("soups · é", "idle", None))
    world.listing([entry("soups-tools", "stale", pace="relaxed")])
    refused(world, ONE.format("idle"))


def test_a_session_alive_after_its_handover_is_refused_until_it_is_archived(world):
    claw(world, ("soups · é", "idle", None))
    world.listing([entry("soups-tools", None, handover=True)])
    refused(world, ONE.format("idle"))


def test_several_sessions_alive_are_all_named(world):
    claw(world, ("first", "idle", None), ("second", "busy", None))
    refused(world, '2 sessions are alive in its folder ("first", idle; "second", busy): another is never started there. '
            "Speak to them, or stop them, first; nothing was sent or opened")


def test_a_ganglion_on_the_mac_is_looked_at_too(world):
    folder = ganglion(world, "SESSION=code")
    world.live([listed(folder, name="soups · é")])
    refused(world, ONE.format("idle"), "recipes")


def test_a_session_alive_in_another_folder_does_not_hold_the_start(world):
    claw(world, ("elsewhere", "idle", world.home))
    code, out, err = world.conduct("start", "soups-tools")
    assert (code, err) == (0, "") and len(ran(world, "open")) == len(sent(world)) == 1 and "alive" not in out


def test_a_start_reads_only_the_listing(world):
    claw(world)
    world.conduct("start", "soups-tools")
    assert [c["args"] for c in ran(world, "claude")] == [["agents", "--json"]]


def test_a_cowork_project_is_started_without_reading_it(world):
    folder = ganglion(world)
    world.live([listed(folder)])
    assert world.conduct("start", "recipes")[0] == 0 and ran(world, "claude") == []


@pytest.mark.parametrize("broken, why", [("not found", "claude was not found"),
                                         ("fails", "claude agents --json failed (exit 1)")])
def test_a_listing_that_cannot_be_read_is_said_and_the_start_goes_on(world, broken, why):
    claw(world)
    if broken == "not found":
        os.remove(os.path.join(world.bin, "claude"))
    else:
        world.fail("claude")
    code, out, err = world.conduct("start", "soups-tools")
    assert (code, err) == (0, "") and len(ran(world, "open")) == len(sent(world)) == 1
    assert out.startswith(f"The listing of live sessions could not be read ({why}): whether a session is alive in its "
                          "folder is not known.\n")
    assert world.conduct("start", "soups-tools", "--dry-run")[1].startswith("The listing of live sessions could not")
