"""What conduct sends that must turn a session at once is marked urgent, so that a mail watch that gathers for ten minutes ends there and then
(PLAN.md, Settled 260). That `lobster-mail wait --gather` does end is lobster-tools' own, tried by hand on scratch. All is invented."""

import json
import os

import pytest
from test_conduct_check import SOUPS, Factory, at, iso


@pytest.fixture
def factory(world):
    return Factory(world)


def sends(world):
    """[(the subject's first word, whether it was marked urgent)] of what was sent."""
    return [(a[a.index("--subject") + 1].split(":")[0].split()[0], "--urgent" in a)
            for a in (c["args"] for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "send")]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("argv", [("stop", SOUPS), ("stop", "--all"), ("dormant", SOUPS), ("dormant", "--all"), ("dream", SOUPS), ("dream", "--all"),
                                  ("dream", SOUPS, "--until-work")])
def test_a_session_that_gathers_mail_is_sent_it_urgent(factory, argv):
    factory.has(SOUPS, "idle").mail(SOUPS, (1, "stews", "Pies")).gathers(SOUPS, 9).lay()
    assert factory.world.conduct(*argv)[0] == 0
    assert sends(factory.world) == [(argv[0].capitalize(), True)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_wake_a_withdrawn_stop_and_a_finish_are_urgent_too(factory):
    world = factory.world
    folder = world.project("taster", "non-code", sister="")
    with open(os.path.join(folder, "lobster.conf"), "w") as f:
        f.write("KIND=feeler\nSELF=taster\nSESSION=code\nMODEL=opus\nEFFORT=high\n")
    factory.has(SOUPS, "idle").has("taster", "idle", folder=folder).lay()
    assert world.conduct("wake", SOUPS)[0] == 0 and world.conduct("finish", "taster")[0] == 0
    world.boxed("new", [("s1", "bernstein", "Stop: hand over")])
    listing = os.path.join(world.bin, "list-new.json")
    with open(listing, encoding="utf-8") as f:
        held = json.load(f)
    held[0]["date"] = iso(3)
    with open(listing, "w", encoding="utf-8") as f:
        json.dump(held, f)
    assert world.conduct("cancel", SOUPS, now=at(4))[0] == 0
    found = sends(world)
    assert len(found) == 3 and all(urgent for _word, urgent in found), found


def test_a_start_is_not_since_a_new_session_reads_its_mail_first(factory):
    factory.has(SOUPS, duty=None).lay()
    assert factory.world.conduct("start", SOUPS)[0] == 0
    assert sends(factory.world) == [("Start", False)]
