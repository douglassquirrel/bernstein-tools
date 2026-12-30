"""conduct dormant, wake and dream with --all tell everybody they can, and name each mailbox of which it cannot be told who is on duty there, as conduct
stop --all does (test_stop_reaches_everybody.py). Everything is invented."""

import pytest
from test_conduct_status import entry
from test_stop_background import sent
from test_stop_looks_that_fail import looks
from test_stop_reaches_everybody import (
    CHANGED,
    PASSED_OVER,
    PIES,
    SOUPS,
    STEWS,
    UNREAD,
    listed_with,
    troubled,
)

verbs = pytest.mark.parametrize("verb, kind", [("dormant", "Dormant"), ("wake", "Wake"), ("dream", "Dream")])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@verbs
@troubled
def test_everybody_else_is_told_and_the_one_in_doubt_is_named(world, verb, kind, trouble, skipped, why):
    listed_with(world, trouble, skipped)
    code, out, err = world.conduct(verb, "--all", "--no-ring")
    assert sent(world) == [PIES, STEWS] and PIES in out and SOUPS not in out
    assert (code, err) == (4, f"conduct: {SOUPS} was sent no {kind}: {why}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@verbs
@troubled
def test_the_dry_run_names_it_too_and_sends_nothing(world, verb, kind, trouble, skipped, why):
    listed_with(world, trouble, skipped)
    code, out, err = world.conduct(verb, "--all", "--no-ring", "--dry-run")
    assert sent(world) == [] and f"Would send to {PIES}, as bernstein" in out.replace("then send to it", f"Would send to {PIES}")
    assert (code, err) == (4, f"conduct: {SOUPS} would be sent no {kind}: {why}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@verbs
@troubled
def test_with_nobody_else_on_duty_it_is_not_said_that_nobody_is(world, verb, kind, trouble, skipped, why):
    listed_with(world, trouble, skipped, others=None)
    code, out, err = world.conduct(verb, "--all", "--no-ring")
    assert (code, err) == (4, f"conduct: {SOUPS} was sent no {kind}: {why}\n") and sent(world) == []
    assert out.startswith("Nobody else is known to be on duty anywhere but bernstein: nothing to ")


@verbs
def test_a_duty_that_settles_at_a_later_look_is_told(world, verb, kind):
    listed_with(world, [entry(SOUPS, changing=True)], ())
    sleep = looks(world, lambda: world.listing([entry(name, "fresh") for name in (PIES, SOUPS, STEWS)]))
    code, _out, err = world.conduct(verb, "--all", "--no-ring", sleep=sleep)
    assert (code, err) == (0, "") and sent(world) == [PIES, SOUPS, STEWS]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@verbs
def test_one_project_is_told_whatever_becomes_of_anothers_duty_and_the_one_in_doubt_alone_is_refused(world, verb, kind):
    listed_with(world, [entry(SOUPS, changing=True)], ())
    code, _out, err = world.conduct(verb, PIES, "--no-ring")
    assert (code, err) == (0, "") and sent(world) == [PIES]
    assert world.conduct(verb, SOUPS, "--no-ring") == (4, "", f"conduct: {SOUPS} was sent no {kind}: {CHANGED}\n") and sent(world) == [PIES]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@verbs
def test_where_no_duty_can_be_read_at_all_it_is_said_that_nobody_was_told(world, verb, kind):
    listed_with(world, [], ())
    world.fail("lobster-mail:duty")
    code, _out, err = world.conduct(verb, "--all", "--no-ring")
    assert (code, err) == (4, ("conduct: lobster-mail duty status --all failed (exit 1)\n  lobster-mail: stub failure\n"
                               f"conduct: no {kind} was sent to anybody. Run this again\n")) and sent(world) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_message_that_fails_is_named_beside_the_one_in_doubt(world):
    listed_with(world, [entry(SOUPS, changing=True)], (), others="fresh")
    world.fail("lobster-mail:send")
    code, _out, err = world.conduct("dormant", "--all", "--no-ring")
    assert code == 4 and err.count(" was sent no Dormant: ") == 3 and CHANGED in err and UNREAD not in err and PASSED_OVER not in err
