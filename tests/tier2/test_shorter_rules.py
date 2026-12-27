"""Whom conduct asks for a shorter CLAUDE.md before the handover (Request 160): each project that a Stop, or a Dream that ends in one, is sent to; never a
conductor or a feeler. lobster-mail is the stand-in and every project is invented."""

import os

import pytest
from test_conduct import sent
from test_conduct_restart_feeler import agents
from test_feeler_on_the_mac import feeler

ASKS = "Before you hand over, take out of your CLAUDE.md"


def asked(world):
    """{whom: how often its message has the passage} of each message sent."""
    return {c["args"][c["args"].index("--to") + 1]: " ".join(c["stdin"].split()).count(ASKS) for c in sent(world)}


def factory(world):
    """A pair, a lone claw, a feeler, a conductor and a mailbox with no project, each with a session on duty."""
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.project("video-tools", "code", sister="", public=True)
    feeler(world)
    world.conductor("boss", claw="video-tools")
    world.duty(dict.fromkeys(("bernstein", "recipes", "recipes-tools", "video-tools", "agents", "boss", "nowhere"), "fresh"))


WHO = {"recipes": 1, "recipes-tools": 1, "video-tools": 1, "agents": 0, "nowhere": 0}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("verb", [("stop",), ("dream", "--then", "stop")])
def test_a_run_for_all_asks_each_project_once_and_never_a_feeler(world, verb):
    factory(world)
    assert world.conduct(*verb, "--all")[0] == 0
    assert asked(world) == WHO


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("name", ["recipes", "video-tools"])
def test_a_stop_of_one_project_asks_it_and_its_dry_run_shows_it_once(world, name):
    factory(world)
    out = world.conduct("stop", name, "--dry-run")[1]
    assert " ".join(out.split()).count(ASKS) == 1 and sent(world) == []
    assert world.conduct("stop", name)[0] == 0 and sent(world)[0]["stdin"] in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_for_all_shows_each_wording_with_those_it_goes_to(world):
    factory(world)
    code, out, err = world.conduct("stop", "--all", "--dry-run")
    assert (code, err) == (0, "") and " ".join(out.split()).count(ASKS) == 1 and sent(world) == []
    first, second = out.split("Would send to ")[1:]
    assert first.startswith('recipes, recipes-tools, video-tools, as bernstein, subject "Stop: hand over":\n\nStop (from bernstein, ') and ASKS in " ".join(
        first.split())
    assert second.startswith('agents, nowhere, as bernstein, subject "Stop: hand over":\n\nStop (from bernstein, ')
    assert out.endswith("Dry run: nothing was sent.\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_dry_run_of_a_dream_shows_it_only_where_it_ends_in_a_stop(world):
    factory(world)
    shown = {then: " ".join(world.conduct("dream", "recipes", "--dry-run", "--then", then)[1].split()).count(ASKS) for then in ("stop", "dormant")}
    assert shown == {"stop": 1, "dormant": 0}
    assert ASKS not in " ".join(world.conduct("dream", "recipes", "--dry-run", "--until-work")[1].split())


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_restart_asks_a_project_and_not_a_feeler(world):
    from test_conduct_restart import soups
    soups(world)
    assert " ".join(world.conduct("restart", "soups-tools", "--dry-run")[1].split()).count(ASKS) == 1
    agents(world)
    assert ASKS not in " ".join(world.conduct("restart", "agents", "--dry-run")[1].split())


def test_a_project_whose_settings_cannot_be_read_or_that_is_in_two_places_is_not_asked(world):
    """What it is is not known: it may be a feeler."""
    factory(world)
    with open(os.path.join(world.non_code, "recipes", "lobster.conf"), "wb") as f:
        f.write(b"KIND=\xff\n")
    world.project("recipes-tools", "code", under="old")
    for name in ("recipes", "recipes-tools"):
        assert world.conduct("stop", name)[0] == 0
    assert asked(world) == {"recipes": 0, "recipes-tools": 0}


def test_a_conductor_is_not_asked_and_finish_is_as_it_was(world):
    factory(world)
    assert world.conduct("stop", "boss")[0] == 0 and world.conduct("finish", "agents")[0] == 0
    assert asked(world) == {"boss": 0, "agents": 0}
