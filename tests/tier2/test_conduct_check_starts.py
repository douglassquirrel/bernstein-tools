"""conduct check tells bernstein once of each session that started over a token budget (Request 148, step 3). With no budget set nothing is read.
lobster-mail, claude and ps are the stand-ins; every project, session and figure is invented."""

import json
import os

import pytest
from test_conduct_check import SOUPS, STEWS, Factory
from test_conduct_tokens import named, store

from tests.talk import start_up

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
BUDGETS = "FIXED_LOAD_BUDGET=70000\nSTARTUP_BUDGET=150000\n"


@pytest.fixture
def factory(world):
    world.write_conf(BUDGETS)
    return Factory(world)


def begins(factory, name, n=0, **how):
    """The transcript of the n-th session of a project."""
    folder = factory.pids[name][1]
    start_up(folder, name, **how).write(os.path.join(store(factory.world), named(folder), factory.ident(name, n) + ".jsonl"))


def sent(factory):
    return [done for done in factory.did() if done[0] == "send"]


@WAITING
def test_a_session_that_started_over_a_budget_is_told_once_with_both_figures_and_the_largest_things_read(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS, results=4)
    code, out, err = factory.look(0)
    assert (code, err) == (0, "") and "Told bernstein that soups-tools started over budget.\n" in out
    assert sent(factory) == [("send", "podium", "bernstein", "Started over budget: soups-tools", (
        "From conduct check, 2026-10-18T09:40Z. Nothing was done to any session.\n\n"
        '- soups-tools, session "soups-tools 0": fixed load 80,000 of 70,000 tokens, OVER; start-up 112,500 of 150,000 tokens, at request 2, which answered '
        "its Start. Largest read on the way, in bytes: 4,000 command: Look at thing 4; 3,000 command: Look at thing 3; 2,000 command: Look at thing 2.\n\n"
        "Each session is said once. `conduct startup PROJECT` says all that it read.\n"))]
    assert "2026-10-18T09:40Z soups-tools: started over budget: told bernstein\n" in factory.log()
    assert factory.look(1)[1].count("over budget") == 0 and len(sent(factory)) == 1


@WAITING
def test_a_session_still_in_its_start_up_is_judged_once_it_is_over(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS, startup=None)
    assert "over budget" not in factory.look(0)[1] and sent(factory) == []
    begins(factory, SOUPS, startup=151_000)
    factory.look(1)
    ((_do, _by, _to, _subject, body),) = sent(factory)
    assert "start-up 151,000 of 150,000 tokens, OVER, at request 2" in body


@WAITING
def test_one_within_its_budgets_is_never_said_and_not_read_again(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS, fixed=70_000, startup=150_000)
    factory.look(0)
    begins(factory, SOUPS, fixed=90_000, startup=900_000)         # a start-up does not change: what is judged stays judged
    factory.look(1)
    assert sent(factory) == [] and list(factory.state("check-state.json")["starts"]) == [factory.ident(SOUPS)]


@WAITING
def test_several_at_one_look_are_one_mail(factory):
    factory.has(SOUPS, "busy").has(STEWS, "idle")
    begins(factory, SOUPS)
    begins(factory, STEWS)
    factory.look(0)
    ((_do, _by, _to, subject, body),) = sent(factory)
    assert subject == "2 sessions started over budget" and body.count("\n- ") == 2


@WAITING
def test_the_next_session_of_a_project_is_judged_anew(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    factory.has(SOUPS, "idle", "busy")
    begins(factory, SOUPS, 1)
    factory.look(1)
    assert [body.count('session "soups-tools 1"') for *_, body in sent(factory)] == [0, 1]


@WAITING
def test_a_dry_run_says_what_it_would_tell_and_remembers_nothing(factory):
    factory.has(SOUPS, "busy")
    factory.look(0)
    begins(factory, SOUPS)
    before = factory.state("check-state.json")
    code, out, _err = factory.look(1, "--dry-run")
    assert code == 0 and "Would tell bernstein that soups-tools started over budget: fixed load 80,000 of 70,000 tokens, OVER; start-up 112,500" in out
    assert sent(factory) == [] and factory.state("check-state.json") == before


@WAITING
def test_a_mail_that_could_not_be_sent_is_sent_at_the_next_look(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.world.fail("lobster-mail:send")
    code, _out, err = factory.look(0)
    assert code == 4 and "bernstein was not told" in err
    factory.world.fail()
    tried = len(sent(factory))
    assert factory.look(1)[0] == 0 and len(sent(factory)) == tried + 1
    factory.look(2)
    assert len(sent(factory)) == tried + 1


@WAITING
def test_bernstein_s_own_start_is_said_here_and_not_mailed(factory):
    folder = factory.world.conductor("bernstein", claw=SOUPS)
    factory.has(SOUPS, "idle").has("bernstein", "busy", folder=folder)
    begins(factory, "bernstein")
    assert "bernstein started over budget: it is not mailed about itself.\n" in factory.look(0)[1]
    assert sent(factory) == [] and "over budget" not in factory.look(1)[1]


def test_an_old_session_that_has_handed_over_is_not_judged(factory):
    factory.has(SOUPS, "busy")
    factory.look(0)
    factory.has(SOUPS, "idle", duty=None, handover=True)
    begins(factory, SOUPS)
    factory.look(1)
    assert [one for one in sent(factory) if "over budget" in one[3]] == []


@WAITING
def test_with_neither_budget_set_no_transcript_is_read_and_nothing_kept(factory):
    factory.world.write_conf("REQUEST_BUDGET=1000\n")
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    assert "over budget" not in factory.look(0)[1]
    assert sent(factory) == [] and factory.state("check-state.json")["starts"] == {}


@WAITING
def test_a_transcript_that_cannot_be_read_is_said_and_is_no_fault(factory):
    factory.has(SOUPS, "busy")
    code, out, err = factory.look(0)
    assert (code, err) == (0, "") and "soups-tools: its start-up is NOT SEEN: its transcript cannot be read\n" in out and sent(factory) == []


@WAITING
def test_what_was_judged_is_forgotten_a_week_after_its_session_has_gone(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    old = factory.ident(SOUPS)
    factory.has(SOUPS, duty=None).has(STEWS, "busy")
    factory.look(60 * 24 * 6)
    assert old in factory.state("check-state.json")["starts"]
    factory.look(60 * 24 * 7 + 1)
    assert old not in factory.state("check-state.json")["starts"]


@WAITING
def test_json_lists_what_was_told(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    found = json.loads(factory.look(0, "--json")[1])
    assert {"project": SOUPS, "do": "tell", "words": "Told bernstein that soups-tools started over budget."} in found["done"]


@WAITING
def test_a_state_file_from_before_is_read_as_it_is(factory):
    factory.has(SOUPS, "busy")
    factory.look(0)
    path = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    kept = factory.state("check-state.json")
    kept.pop("starts")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(kept, f)
    begins(factory, SOUPS)
    code, _out, err = factory.look(1)
    assert (code, err) == (0, "") and len(sent(factory)) == 1
