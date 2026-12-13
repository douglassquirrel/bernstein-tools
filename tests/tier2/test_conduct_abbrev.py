"""No flag of conduct's is taken from its first letters (LOBSTER-RULES.md, non-negotiable 7, Squirrel, 12 December 2026;
put right with Request 77, Settled 208): a shortened flag is refused with exit 2 and nothing is run."""

import pytest


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv", [("restart", "soups-tools", "--wai", "30"), ("start", "soups-tools", "--dry"),
                                  ("start", "soups-tools", "--back"), ("stop", "--al"), ("status", "--js"),
                                  ("watch", "soups-tools", "--time", "5"), ("restart", "soups-tools", "--brie", "x.md")])
def test_a_shortened_flag_is_refused_with_exit_2_and_nothing_is_run(world, argv):
    world.project("soups-tools", "code", sister="")
    code, out, err = world.conduct(*argv)
    assert (code, out) == (2, "")
    assert err.startswith("conduct: unrecognized arguments: ") and err.endswith(" (conduct --help shows the form)\n")
    assert world.calls() == []


def test_the_whole_flag_is_still_taken(world):
    world.project("soups-tools", "code", sister="")
    code, _, err = world.conduct("restart", "soups-tools", "--wait", "0")
    assert (code, err) == (2, "conduct: --wait is a number of seconds, at least 1 (conduct --help shows the form)\n")
