"""conduct check looks at the duty again just before each ring, keeps what it did after each ring and each pace, and rings nobody once the look is
five minutes old (PLAN.md, Request 133, points 1 and 4). Everything is invented."""

import datetime
import io

import pytest
from test_conduct_check import Factory, at

from bernstein import bell, conduct

NAMES = ("pies-tools", "soups-tools", "stews-tools")


@pytest.fixture
def asleep(world, monkeypatch):
    """Three projects asleep since the look before this one; ring(does) puts `does(how many were rung before)` in the place of each ring."""
    factory = Factory(world)
    for name in NAMES:
        factory.has(name, "idle", watch=False)
    factory.look(0)
    factory.look(1)
    factory.lay()
    factory.rung = []

    def ring(does):
        def instead(_claude, session, _every, _env, saying=None):
            does(len(factory.rung))
            factory.rung.append(session["name"].split()[0])
            return "rung", None
        monkeypatch.setattr(bell, "ring", instead)
    factory.ring = ring
    return factory


def look(factory, seconds=lambda: 0):
    out, err = io.StringIO(), io.StringIO()
    code = conduct.main(["check"], env=factory.world.env(), today=at(2), out=out, err=err, sleep=lambda s: None,
                        clock=lambda: at(2) + datetime.timedelta(seconds=seconds()))
    return code, out.getvalue(), err.getvalue()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_hands_over_while_others_are_rung_is_not_rung(asleep):
    def does(n):
        if n == 1:
            asleep.has("stews-tools", "idle", watch=False, duty=None, handover=True).mail("stews-tools", (0, "stews-tools", "Handover 2026-10-18 09:42Z"))
            asleep.lay()
    asleep.ring(does)
    code, out, err = look(asleep)
    assert (code, err) == (0, "") and asleep.rung == ["pies-tools", "soups-tools"]
    assert "Did not ring stews-tools: it has handed over.\n" in out
    assert asleep.log().endswith("stews-tools: idle, with no mail watch running: not rung, it has handed over\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_the_duties_cannot_be_read_then_nobody_else_is_rung_and_that_is_said(asleep):
    asleep.ring(lambda n: asleep.world.fail("lobster-mail:duty"))
    code, out, err = look(asleep)
    why = "whether it has handed over is not known (the duty listing could not be read)"
    assert code == 4 and asleep.rung == ["pies-tools"]
    for name in NAMES[1:]:
        assert f"Did not ring {name}: {why}.\n" in out and f"conduct check: {name} was not rung: {why}\n" in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_look_that_is_ended_in_the_middle_of_its_rings_has_kept_those_it_made(asleep):
    kept = []
    asleep.ring(lambda n: kept.append(asleep.state("check-state.json")))
    assert look(asleep)[0] == 0
    assert [sorted(one["rings"]) for one in kept] == [[], ["pies-tools"], ["pies-tools", "soups-tools"]]
    assert [spell["acted"] is not None for spell in (kept[2]["spells"][name]["asleep"] for name in NAMES)] == [True, True, False]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_pace_that_was_set_is_kept_before_the_first_ring(asleep):
    asleep.has("jams-tools", "idle", pace="relaxed", watch=False)
    asleep.mail("jams-tools", (30, "bernstein", "Request 9"))
    asleep.look(1)
    kept = []
    asleep.ring(lambda n: kept.append(asleep.state("check-state.json")))
    look(asleep)
    assert list(kept[0]["paces"]) == ["jams-tools"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_nobody_is_rung_once_the_look_is_five_minutes_old_and_the_next_look_goes_on_with_them(asleep):
    asleep.ring(lambda n: None)
    code, out, err = look(asleep, seconds=lambda: 160 * len(asleep.rung))
    assert (code, err) == (0, "") and asleep.rung == ["pies-tools", "soups-tools"]
    assert "Did not ring stews-tools: this look is over five minutes old already, so it is left for the next one.\n" in out
    kept = asleep.state("check-state.json")
    assert sorted(kept["rings"]) == ["pies-tools", "soups-tools"] and kept["spells"]["stews-tools"]["asleep"]["acted"] is None
