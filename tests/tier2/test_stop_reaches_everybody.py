"""conduct stop --all sends its Stop to everybody it can, and names each mailbox of which it cannot be told who is on duty there (gardener's I1 of 30
December 2026): one whose duty changes at every look, one that lobster-mail cannot read, and one that it passes over. Everything is invented."""

import pytest
from test_conduct_status import entry
from test_stop_background import sent
from test_stop_looks_that_fail import looks, three

PIES, SOUPS, STEWS = "pies-tools", "soups-tools", "stews-tools"
CHANGED = "its duty kept changing while it was read, so its session is starting or ending just now. Run this again, or look in the app"
UNREAD = "its mailbox cannot be read (/mail/soups-tools/new: Permission denied). Look in the app"
PASSED_OVER = "lobster-mail passed over its folder in the mail root, which is no whole mailbox. Look in the app"


def unreadable(name):
    """A mailbox as lobster-mail lists it where it cannot read its files."""
    return {"mailbox": name, "duty": None, "duty_changing": False, "new": None, "open": None, "handover_waiting": None, "pace": None, "reported": None,
            "cannot_read": f"/mail/{name}/new: Permission denied"}


TROUBLES = [([entry(SOUPS, changing=True)], (), CHANGED), ([unreadable(SOUPS)], (), UNREAD), ([], (SOUPS,), PASSED_OVER)]
troubled = pytest.mark.parametrize("trouble, skipped, why", TROUBLES, ids=["changing", "unreadable", "skipped"])


def listed_with(world, trouble, skipped, others="fresh"):
    three(world)
    world.listing([entry(PIES, others), *trouble, entry(STEWS, others)], skipped=skipped)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_everybody_else_is_sent_the_stop_and_the_one_in_doubt_is_named(world, trouble, skipped, why):
    listed_with(world, trouble, skipped)
    code, out, err = world.conduct("stop", "--all", "--no-ring")
    assert sent(world) == [PIES, STEWS]
    assert out == f"Sent the Stop message to {PIES}.\nSent the Stop message to {STEWS}.\n"
    assert (code, err) == (4, f"conduct: {SOUPS} was sent no Stop: {why}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_the_dry_run_names_it_too_and_sends_nothing(world, trouble, skipped, why):
    listed_with(world, trouble, skipped)
    code, out, err = world.conduct("stop", "--all", "--no-ring", "--dry-run")
    assert sent(world) == [] and f"Would send to {PIES}, {STEWS}, as bernstein" in out
    assert (code, err) == (4, f"conduct: {SOUPS} would be sent no Stop: {why}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_with_nobody_else_on_duty_it_is_not_said_that_nobody_is(world, trouble, skipped, why):
    listed_with(world, trouble, skipped, others=None)
    code, out, err = world.conduct("stop", "--all", "--no-ring")
    assert (code, out, err) == (4, "", f"conduct: {SOUPS} was sent no Stop: {why}\n")


def test_a_duty_that_settles_at_a_later_look_is_sent_its_stop(world):
    listed_with(world, [entry(SOUPS, changing=True)], ())
    sleep = looks(world, lambda: world.listing([entry(name, "fresh") for name in (PIES, SOUPS, STEWS)]))
    code, _out, err = world.conduct("stop", "--all", "--no-ring", sleep=sleep)
    assert (code, err) == (0, "") and sent(world) == [PIES, SOUPS, STEWS] and sleep.waits == [1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_several_in_doubt_are_each_named(world):
    three(world)
    world.listing([entry(PIES, "fresh"), entry(SOUPS, changing=True)], skipped=[STEWS])
    code, _out, err = world.conduct("stop", "--all", "--no-ring")
    assert sent(world) == [PIES]
    assert (code, err) == (4, f"conduct: {SOUPS} was sent no Stop: {CHANGED}\nconduct: {STEWS} was sent no Stop: {PASSED_OVER}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_folder_of_the_mail_root_that_is_no_projects_and_a_conductors_mailbox_are_not_named(world):
    three(world)
    world.listing([entry("bernstein", changing=True), *(entry(name, "fresh") for name in (PIES, SOUPS, STEWS))], skipped=["old-letters"])
    code, _out, err = world.conduct("stop", "--all", "--no-ring")
    assert (code, err) == (0, "") and sent(world) == [PIES, SOUPS, STEWS]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_project_is_stopped_whatever_becomes_of_anothers_duty(world):
    listed_with(world, [entry(SOUPS, changing=True)], ())
    code, out, err = world.conduct("stop", PIES, "--no-ring")
    assert (code, out, err) == (0, f"Sent the Stop message to {PIES}.\n", "")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@troubled
def test_a_stop_for_the_one_in_doubt_alone_is_refused_with_the_reason(world, trouble, skipped, why):
    listed_with(world, trouble, skipped)
    code, out, err = world.conduct("stop", SOUPS, "--no-ring")
    assert (code, out, err) == (4, "", f"conduct: {SOUPS} was sent no Stop: {why}\n") and sent(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_wait_sees_the_others_hand_over_and_says_of_whom_it_is_not_known(world):
    three(world)
    late = [entry(PIES, None, handover=True), entry(SOUPS, changing=True), entry(STEWS, "fresh")]
    code, _out, err = world.conduct("stop", "--all", "--no-ring", "--wait", "10", sleep=looks(world, lambda: world.listing(late)))
    assert sent(world) == [PIES, SOUPS, STEWS]
    assert code == 5 and err == (f"conduct: after 10 seconds, still on duty: {STEWS}\nconduct: after 10 seconds, whether {SOUPS} has handed over is not known: "
                                f"{CHANGED}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_no_duty_can_be_read_at_all_it_is_said_that_nobody_was_sent_a_stop(world):
    three(world)
    world.fail("lobster-mail:duty")
    code, _out, err = world.conduct("stop", "--all", "--no-ring")
    assert code == 4 and sent(world) == []
    assert err == ("conduct: lobster-mail duty status --all failed (exit 1)\n  lobster-mail: stub failure\nconduct: no Stop was sent to anybody. Run this "
                   "again; if it fails again, stop each session in the app\n")
