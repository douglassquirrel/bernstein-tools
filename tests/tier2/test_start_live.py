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


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("broken, why", [("not found", "claude was not found"),
                                         ("fails", "claude agents --json failed (exit 1)")])
def test_where_the_listing_cannot_be_read_no_form_is_opened_until_somebody_has_looked(world, broken, why):
    claw(world)
    if broken == "not found":
        os.remove(os.path.join(world.bin, "claude"))
    else:
        world.fail("claude")
    for flags in ((), ("--dry-run",), ("--again",), ("--no-form",)):
        code, out, err = world.conduct("start", "soups-tools", *flags)
        assert (code, out) == (4, "") and ran(world, "open") == sent(world) == []
        assert err == (f"conduct: the listing of live sessions could not be read ({why}), so whether a session is alive in its folder is not known: nothing was "
                       "sent or opened. Run this again; if it says the same, look in the app, and where no session of soups-tools is open there, run it "
                       "with --looked\n")
    code, out, err = world.conduct("start", "soups-tools", "--looked")
    assert (code, err) == (0, "") and len(ran(world, "open")) == len(sent(world)) == 1
    assert out.startswith(f"The listing of live sessions could not be read ({why}): whether a session is alive in its "
                          "folder is not known; going on, as you have looked (--looked).\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_is_asked_three_times_before_that_is_said(world, monkeypatch):
    from bernstein import live
    claw(world)
    real, asked = live.read, []

    def read(*argv, **more):
        asked.append(1)
        return real(*argv, **more) if len(asked) == 3 else (None, "claude agents --json gave no answer in 5 seconds")
    monkeypatch.setattr(live, "read", read)
    code, out, err = world.conduct("start", "soups-tools")
    assert (code, err) == (0, "") and len(asked) == 3 and len(ran(world, "open")) == 1 and "could not be read" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_seen_alive_is_never_passed_by_for_having_looked(world):
    claw(world, ("soups · é", "idle", None))
    code, _out, err = world.conduct("start", "soups-tools", "--looked")
    assert code == 3 and "is never started there" in err and ran(world, "open") == sent(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("flag", ["--background", "--beside"])
def test_looked_is_for_a_form_beside_which_nobody_is_known_to_be(world, flag):
    claw(world)
    assert world.conduct("start", "soups-tools", "--looked", flag) == (
        2, "", f"conduct: --looked is not for {flag}, which starts nothing where it cannot see who is there\n")


# Request 77 (Settled 208): a session that has just handed over is waited for, up to RESTART_GONE_WAIT, never opened beside


def handed_over(world, when="2026-10-18T09:35:00Z", sender="soups-tools", subject="Handover 2026-10-18 09:35Z"):
    """soups-tools with nobody on duty, one session alive in its folder, and a handover waiting in its mailbox."""
    folder = claw(world, ("soups · é", "idle", None))
    world.listing([entry("soups-tools", None, handover=True)])
    world.waiting([(sender, when, subject)])
    return folder


def leaving(world, after):
    """A sleep after whose call number `after` no session is alive any more."""
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        if len(calls) == after:
            world.live([])
    sleep.calls = calls
    return sleep


WAITS = "A session is alive in its folder and soups-tools handed over at 09:35Z: waiting up to {} seconds for it to go."


def test_a_session_that_has_just_handed_over_is_waited_for_and_the_start_goes_on_once_it_has_gone(world):
    handed_over(world)
    sleep = leaving(world, 2)
    code, out, err = world.conduct("start", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "") and sleep.calls == [10, 10]
    assert len(sent(world)) == len(ran(world, "open")) == 1
    lines = out.splitlines()
    assert lines[:2] == [WAITS.format(120), "It has gone, after 20 seconds."]
    assert lines.index("It has gone, after 20 seconds.") < lines.index("Sent the Start message to soups-tools.")


def test_a_look_that_fails_does_not_end_the_wait_for_a_session_that_has_just_handed_over(world):
    handed_over(world)
    then = [lambda: world.live("not json"), lambda: world.live([])]
    calls = []

    def sleep(seconds):
        calls.append(seconds)
        then.pop(0)()
    code, out, err = world.conduct("start", "soups-tools", sleep=sleep)
    assert (code, err, calls) == (0, "", [10, 10]) and len(sent(world)) == len(ran(world, "open")) == 1
    assert out.splitlines()[:2] == [WAITS.format(120), "It has gone, after 20 seconds."]


def test_a_session_that_has_just_handed_over_and_stays_past_the_limit_is_refused_as_before(world):
    handed_over(world)
    world.write_conf("RESTART_GONE_WAIT=30\n")
    sleep = leaving(world, 99)
    code, out, err = world.conduct("start", "soups-tools", sleep=sleep)
    assert (code, out, err) == (3, WAITS.format(30) + "\n", f"conduct: {ONE.format('idle')}\n")
    assert sleep.calls == [10, 10, 10]
    assert sent(world) == ran(world, "open") == []


@pytest.mark.parametrize("when, sender, subject, extra", [
    ("2026-10-18T09:25:00Z", "soups-tools", "Handover 2026-10-18 09:25Z", ()),       # fifteen minutes old: not just now
    ("2026-10-18T09:35:00Z", "bernstein", "Handover 2026-10-18 09:35Z", ()),          # not the project's own
    ("2026-10-18T09:35:00Z", "soups-tools", "Notes for later", ()),                    # not a handover
    ("2026-10-18T09:35:00Z", "soups-tools", "Handover 2026-10-18 09:35Z", ("--background",)),  # opens no link: as before
])
def test_without_a_handover_of_its_own_just_now_a_live_session_is_refused_at_once_as_before(world, when, sender, subject,
                                                                                            extra):
    handed_over(world, when, sender, subject)
    sleep = leaving(world, 1)
    code, out, err = world.conduct("start", "soups-tools", *extra, sleep=sleep)
    said = ONE.format("idle").replace("opened", "started" if extra else "opened")
    assert (code, out, err) == (3, "", f"conduct: {said}\n")
    assert sleep.calls == [] and sent(world) == ran(world, "open") == []


def test_the_dry_run_says_it_would_wait_for_a_session_that_has_just_handed_over(world):
    handed_over(world)
    sleep = leaving(world, 1)
    code, out, err = world.conduct("start", "soups-tools", "--dry-run", sleep=sleep)
    assert (code, err) == (0, "") and sleep.calls == []
    assert out.startswith("A session is alive in its folder and soups-tools handed over at 09:35Z: would wait up to 120 "
                          "seconds for it to go, and refuse if it had not.\n")
    assert "Would send to soups-tools, as bernstein, subject \"Start: soups-tools\"" in out
    assert sent(world) == ran(world, "open") == []


def test_a_handover_just_now_with_no_session_alive_starts_at_once(world):
    claw(world)
    world.listing([entry("soups-tools", None, handover=True)])
    world.waiting([("soups-tools", "2026-10-18T09:35:00Z", "Handover 2026-10-18 09:35Z")])
    sleep = leaving(world, 1)
    code, out, err = world.conduct("start", "soups-tools", sleep=sleep)
    assert (code, err) == (0, "") and sleep.calls == [] and "waiting up to" not in out
    assert len(sent(world)) == len(ran(world, "open")) == 1


def test_with_no_handover_listed_the_mailbox_is_not_read_for_one(world):
    claw(world, ("soups · é", "idle", None))
    world.waiting([("soups-tools", "2026-10-18T09:35:00Z", "Handover 2026-10-18 09:35Z")])
    code, _, _ = world.conduct("start", "soups-tools", "--again")
    assert code == 3
    assert [c["args"][0] for c in ran(world, "lobster-mail") if c["args"][0] == "check"] == []
