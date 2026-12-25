"""conduct check tells bernstein once for each spell in which a session grows faster than GROWTH_BUDGET (Request 150, second step), and conduct status
says it of that session while the spell lasts. With no budget set nothing is read. Every project, session and figure is invented."""

import json
import os

import pytest
from test_conduct_check import SOUPS, STEWS, Factory
from test_conduct_tokens import named, store

from tests.tier1.test_growth import begun, goes_on

REPEAT = "Each is said once for each spell. `conduct growth PROJECT` says all that it read.\n"


@pytest.fixture
def factory(world):
    world.write_conf("GROWTH_BUDGET=6000\n")
    return Factory(world)


def path_of(factory, name):
    return os.path.join(store(factory.world), named(factory.pids[name][1]), factory.ident(name) + ".jsonl")


def goes(factory, name, *parts):
    """The transcript of a project's session: after its start-up, parts of (replies, tokens each)."""
    talk, first, size = begun(), 1, 112_500
    for replies, each in parts:
        goes_on(talk, replies, each, size=size, first=first)
        first, size = first + replies, size + replies * each
    path = path_of(factory, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(json.dumps(row).replace("soups-tools", name) + "\n" for row in talk.rows))


def sent(factory):
    return [done for done in factory.did() if done[0] == "send"]


def test_a_session_that_grows_too_fast_is_told_once_with_the_figures_and_the_largest_things_read(factory):
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 6_100))
    code, out, err = factory.look(0)
    assert (code, err) == (0, "") and "Told bernstein that soups-tools is growing fast.\n" in out
    assert sent(factory) == [("send", "podium", "bernstein", "Growing fast: soups-tools", (
        "From conduct check, 2026-10-18T09:40Z. Nothing was done to any session.\n\n"
        '- soups-tools, session "soups-tools 0": 6,100 tokens a reply over its last 50, more than the 6,000 of GROWTH_BUDGET: from 112,500 to 417,500. '
        "Largest read in that stretch, in bytes: 149 command: Work 49; 148 command: Work 48; 147 command: Work 47.\n\n" + REPEAT))]
    assert "2026-10-18T09:40Z soups-tools: growing fast: told bernstein\n" in factory.log()
    goes(factory, SOUPS, (51, 6_100))
    assert "growing" not in factory.look(1)[1] and len(sent(factory)) == 1


def test_it_is_told_again_only_after_it_has_fallen_under_the_line(factory):
    factory.has(SOUPS, "busy")
    said = []
    for n, parts in enumerate([[(50, 6_100)], [(50, 6_100), (60, 100)], [(50, 6_100), (60, 100), (55, 7_000)]]):
        goes(factory, SOUPS, *parts)
        factory.look(n)
        said.append(len(sent(factory)))
    assert said == [1, 1, 2]


def test_one_at_the_line_or_with_too_few_replies_is_never_said(factory):
    factory.has(SOUPS, "busy").has(STEWS, "busy")
    goes(factory, SOUPS, (50, 6_000))
    goes(factory, STEWS, (49, 90_000))
    assert "growing" not in factory.look(0)[1] and sent(factory) == []
    kept = factory.state("check-state.json")["growth"]
    assert {ident: one["fast"] for ident, one in kept.items()} == {factory.ident(SOUPS): None, factory.ident(STEWS): None}


def test_a_compaction_does_not_end_a_spell_by_itself(factory):
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 6_100))
    factory.look(0)
    with open(path_of(factory, SOUPS), "a", encoding="utf-8") as f:
        f.write('{"type": "system", "subtype": "compact_boundary"}\n')
    factory.look(1)
    assert factory.state("check-state.json")["growth"][factory.ident(SOUPS)]["fast"]["since"] == "2026-10-18T09:40:00Z" and len(sent(factory)) == 1


def test_a_transcript_that_has_not_changed_is_not_read_again(factory):
    factory.has(SOUPS, "idle")
    goes(factory, SOUPS, (50, 100))
    factory.look(0)
    path = path_of(factory, SOUPS)
    size = os.path.getsize(path)
    assert factory.state("check-state.json")["growth"][factory.ident(SOUPS)]["size"] == size
    os.chmod(path, 0)
    code, out, _err = factory.look(1)
    assert code == 0 and "NOT SEEN" not in out and os.path.getsize(path) == size


def test_one_that_cannot_be_read_is_said_and_is_no_fault(factory):
    factory.has(SOUPS, "idle")
    code, out, _err = factory.look(0)
    assert code == 0 and "soups-tools: its growth is NOT SEEN: its transcript cannot be read\n" in out


def test_a_dry_run_says_it_and_remembers_nothing(factory):
    factory.has(SOUPS, "busy")
    factory.look(0)
    before = factory.state("check-state.json")
    goes(factory, SOUPS, (50, 6_100))
    out = factory.look(1, "--dry-run")[1]
    assert "Would tell bernstein that soups-tools is growing fast: 6,100 tokens a reply over its last 50, more than the 6,000 of GROWTH_BUDGET" in out
    assert sent(factory) == [] and factory.state("check-state.json") == before


def test_a_mail_that_could_not_be_sent_is_tried_at_the_next_look_though_nothing_has_changed(factory):
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 6_100))
    factory.world.fail("lobster-mail:send")
    assert factory.look(0)[0] == 4
    factory.world.fail()
    tried = len(sent(factory))
    assert factory.look(1)[0] == 0 and len(sent(factory)) == tried + 1


def test_bernstein_s_own_growth_is_said_here_and_not_mailed(factory):
    folder = factory.world.conductor("bernstein", claw=SOUPS)
    factory.has(SOUPS, "idle").has("bernstein", "busy", folder=folder)
    goes(factory, SOUPS, (50, 100))
    goes(factory, "bernstein", (50, 6_100))
    assert "bernstein is growing fast: it is not mailed about itself.\n" in factory.look(0)[1] and sent(factory) == []


def test_with_no_budget_set_nothing_is_read_and_nothing_kept(factory):
    factory.world.write_conf("STARTUP_BUDGET=0\n")
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 90_000))
    assert "growing" not in factory.look(0)[1] and factory.state("check-state.json")["growth"] == {}


def test_status_says_it_while_the_spell_lasts(factory):
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 6_100))
    factory.world.figure(factory.ident(SOUPS), tokens=417_500, measures={"requests": 52, "startup": None, "latest": 200_000, "growth": None, "read": 9_000_000})
    factory.look(0)
    row = json.loads(factory.world.conduct("status", "--json")[1])["mailboxes"][0]
    assert row["context"]["growing"] == {"since": "2026-10-18T09:40:00Z", "rate": 6_100}
    assert "  GROWING FAST since 09:40Z: 6,100 tokens a reply" in factory.world.conduct("status")[1]
    goes(factory, SOUPS, (50, 6_100), (60, 100))
    factory.look(1)
    assert json.loads(factory.world.conduct("status", "--json")[1])["mailboxes"][0]["context"]["growing"] is None
    assert "GROWING" not in factory.world.conduct("status")[1]


def test_a_state_that_cannot_be_read_leaves_status_whole(factory):
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 100))
    factory.world.figure(factory.ident(SOUPS), tokens=1, measures={"requests": 52, "startup": None, "latest": 200_000, "growth": None, "read": 9_000_000})
    factory.look(0)
    with open(os.path.join(factory.world.home, ".bernstein", "check-state.json"), "w") as f:
        f.write('{"growth": [7]}')
    code, out, err = factory.world.conduct("status", "--json")
    assert (code, err) == (0, "") and json.loads(out)["mailboxes"][0]["context"]["growing"] is None


WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")


@WAITING
@pytest.mark.parametrize("part, settings", [("startups.Starts.of", "STARTUP_BUDGET=100000\n"), ("growth.read", "GROWTH_BUDGET=6000\n")])
def test_a_fault_nobody_foresaw_in_reading_a_transcript_keeps_nobody_from_being_rung(factory, monkeypatch, part, settings):
    factory.world.write_conf(settings)
    factory.has(SOUPS, "idle", watch=False)
    factory.look(0)
    goes(factory, SOUPS, (50, 6_100))

    def broken(*_given):
        raise RuntimeError("nobody foresaw this")
    monkeypatch.setattr("bernstein." + part, broken)
    for minutes in (1, 2, 3):
        with pytest.raises(RuntimeError):
            factory.look(minutes)
    assert [done[0] for done in factory.did()] == ["ring"]
    assert factory.state("check-state.json")["looked"] == "2026-10-18T09:43:00Z"


@WAITING
@pytest.mark.parametrize("entry", [{"seen": "2026-10-18T09:40:00Z", "fast": None}, {"size": "7", "seen": "2026-10-18T09:40:00Z", "fast": None}])
def test_an_odd_entry_of_the_growth_kept_is_a_file_that_cannot_be_read_and_the_look_goes_on(factory, entry):
    factory.has(SOUPS, "busy")
    factory.look(0)
    path = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    kept = dict(factory.state("check-state.json"), growth={factory.ident(SOUPS): entry})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(kept, f)
    code, _out, err = factory.look(1)
    assert code == 0 and "what earlier looks saw is forgotten" in err


@WAITING
def test_status_says_nothing_of_it_once_no_budget_is_set_nor_of_a_session_that_has_gone(factory):
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 6_100))
    factory.world.app_record(factory.ident(SOUPS))
    factory.world.figure(factory.ident(SOUPS), tokens=417_500, measures={"requests": 52, "startup": None, "latest": 200_000, "growth": None, "read": 9_000_000})
    factory.look(0)
    assert "GROWING FAST" in factory.world.conduct("status")[1]
    factory.world.write_conf("GROWTH_BUDGET=0\n")
    assert "GROWING FAST" not in factory.world.conduct("status")[1]
