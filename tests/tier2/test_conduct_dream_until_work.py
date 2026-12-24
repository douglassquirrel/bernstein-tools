"""conduct dream --until-work: the command that sends the dream that breaks off for real work (PLAN.md, Settled 248;
Request 134). lobster-mail is the stand-in; the projects are invented."""

import pytest
from conftest import NOW, tree
from test_conduct import held, paces, sent

from bernstein.conduct import dream_message

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")


def calls_that_change(world):
    return [c["args"][:2] for c in world.calls() if c["prog"] == "lobster-mail" and c["args"][0] not in ("duty", "check", "list")]


@waiting
def test_it_sends_the_message_that_gives_way_to_work_and_says_what_follows(world):
    world.duty({"recipes": "fresh"})
    before = tree(world.home)
    code, out, err = world.conduct("dream", "recipes", "--until-work", "--minutes", "90")
    assert (code, err) == (0, "")
    assert [(m["args"][4], m["args"][6]) for m in sent(world)] == [("recipes", "Dream: until 11:10 UTC")]
    assert sent(world)[0]["stdin"] == dream_message("recipes", NOW, 90, "work")
    assert out == ("Sent the Dream message to recipes: until 11:10 UTC, breaking off for real work, then back to its ordinary "
                   "work.\n")
    assert paces(world) == [] and len(calls_that_change(world)) == 1 and tree(world.home) == before


@waiting
def test_with_all_each_session_on_duty_gets_it_the_quiet_watch_never_and_a_conductor_and_an_idle_mailbox_are_passed_over(world):
    world.conductor("maestro")
    world.project("maestro-tools", "code", sister="maestro")
    world.listing([held("bernstein", "mac"), held("maestro", "mac"), held("recipes", "device"), held("recipes-tools", "mac"),
                   {"mailbox": "old", "duty": None, "new": 0, "open": 0, "handover_waiting": False, "duty_changing": False}])
    code, _, err = world.conduct("dream", "--all", "--until-work")
    assert (code, err) == (0, "")
    assert [(m["args"][4], m["stdin"]) for m in sent(world)] == [
        (name, dream_message(name, NOW, 60, "work")) for name in ("recipes", "recipes-tools")]


@waiting
def test_the_dry_run_prints_the_message_whole_and_sends_nothing(world):
    world.duty({"recipes": "fresh"}, holder="device")
    code, out, err = world.conduct("dream", "recipes", "--until-work", "--dry-run")
    assert (code, err) == (0, "")
    assert out == ("Would send to recipes, as bernstein, subject \"Dream: until 10:40 UTC\":\n\n"
                   + dream_message("recipes", NOW, 60, "work") + "\nDry run: nothing was sent.\n")
    assert calls_that_change(world) == []


@waiting
@pytest.mark.parametrize("then", ["dormant", "stop"])
@pytest.mark.parametrize("who", ["recipes", "--all"])
def test_it_is_refused_with_then_for_it_neither_goes_dormant_nor_stops(world, then, who):
    world.duty({"recipes": "fresh"})
    assert world.conduct("dream", who, "--until-work", "--then", then) == (
        2, "", "conduct: --until-work goes back to its ordinary work at the end: it takes no --then\n")
    assert world.calls() == []


@waiting
def test_it_refuses_a_conductor_a_bad_length_and_nobody_on_duty_as_every_dream_does(world):
    world.conductor("maestro")
    world.project("maestro-tools", "code", sister="maestro")
    world.duty({"maestro": "fresh", "recipes": "stale"})
    code, _, err = world.conduct("dream", "maestro", "--until-work")
    assert code == 3 and err.startswith("conduct: maestro is a conductor")
    assert world.conduct("dream", "recipes", "--until-work", "--minutes", "4") == (
        2, "", "conduct: --minutes must be from 5 to 240, not 4\n")
    assert world.conduct("dream", "recipes", "--until-work")[:2] == (0, "Nobody is on duty for recipes: nothing to dream.\n")
    assert sent(world) == []


@waiting
def test_help_names_it(world):
    out = world.conduct("--help")[1]
    assert "conduct dream <project> | --all --until-work [--minutes N] [--no-ring] [--dry-run]\n" in out


def test_a_shortened_flag_is_refused(world):
    world.duty({"recipes": "fresh"})
    assert world.conduct("dream", "recipes", "--until")[0] == 2 and sent(world) == []
