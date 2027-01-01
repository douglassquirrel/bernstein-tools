"""conduct check keeps what it would say of sessions over budget or growing fast for one letter a day, where CHECK_LETTER gives a time (Request 164;
PLAN.md, "Request 164"). lobster-mail, claude, ps and session-check are the stand-ins; every project, session and figure is invented."""

import json
import os

import pytest
from test_conduct_check import SOUPS, STEWS, Factory
from test_conduct_check_growth import goes
from test_conduct_check_starts import begins

BUDGETS = "FIXED_LOAD_BUDGET=70000\nGROWTH_BUDGET=6000\n"
AT_TEN = BUDGETS + "CHECK_LETTER=10:00Z\n"      # the first look of a test is at 09:40Z: the set time is its 20th minute
LAST = "Each is said once. `conduct startup PROJECT` and `conduct growth PROJECT` say all that a project's newest session read.\n"
STARTED = "fixed load 80,000 of 70,000 tokens, OVER; start-up 112,500 tokens (no budget), at request 2, which answered its Start."
NO_TIME = ("CHECK_LETTER is 25:00, which is no time of day in UTC, such as 06:00Z: what would wait for the day's letter goes at once")


@pytest.fixture
def factory(world):
    world.write_conf(AT_TEN)
    return Factory(world)


def sent(factory):
    """[(subject, body)] of each mail to bernstein."""
    return [done[3:] for done in factory.did() if done[0] == "send"]


def subjects(factory):
    return [subject for subject, _body in sent(factory)]


def three_kept(factory):
    """Two sessions over their start-up budget and one growing fast, seen at three looks."""
    factory.has(SOUPS, "busy").has(STEWS, "busy")
    begins(factory, SOUPS)
    outs = [factory.look(0)]
    goes(factory, STEWS, (10, 100))
    outs.append(factory.look(1))
    goes(factory, STEWS, (50, 6_100))
    return [*outs, factory.look(2)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_is_seen_before_the_set_time_goes_in_one_letter_at_the_first_look_after_it(factory):
    outs = three_kept(factory)
    assert [(code, err) for code, _out, err in outs] == [(0, "")] * 3
    assert "Kept for the day's letter that soups-tools started over budget.\n" in outs[0][1]
    assert "Kept for the day's letter that stews-tools is growing fast.\n" in outs[2][1]
    assert factory.look(19)[1].count("letter") == 0 and sent(factory) == []
    code, out, err = factory.look(20)
    assert (code, err) == (0, "") and "Sent bernstein the day's letter: 2 started over budget, 1 growing fast.\n" in out
    ((subject, body),) = sent(factory)
    assert subject == "The day's letter: 2 started over budget, 1 growing fast"
    head, soups, started, growing, last = [part for part in body.split("\n") if part]
    assert (head, last + "\n") == ("From conduct check, 2026-10-18T10:00Z. Nothing was done to any session.", LAST)
    assert soups.startswith(f'- seen 2026-10-18T09:40Z: soups-tools, session "soups-tools 0", started over budget: {STARTED} Largest read on the way, in bytes: ')
    assert started.startswith('- seen 2026-10-18T09:41Z: stews-tools, session "stews-tools 0", started over budget: fixed load 80,000 of 70,000 tokens, OVER')
    assert growing == ('- seen 2026-10-18T09:42Z: stews-tools, session "stews-tools 0", is growing fast: 6,100 tokens a reply over its last 50, more than the '
                       "6,000 of GROWTH_BUDGET: from 112,500 to 417,500. Largest read in that stretch, in bytes: 149 command: Work 49; 148 command: Work 48; "
                       "147 command: Work 47.")
    assert factory.look(21)[1].count("letter") == 0 and len(sent(factory)) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_log_has_what_was_kept_and_what_was_sent(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    factory.look(20)
    assert "2026-10-18T09:40Z soups-tools: started over budget: kept for the day's letter\n" in factory.log()
    assert "2026-10-18T10:00Z the check: the day's letter, 1 started over budget: told bernstein\n" in factory.log()


def test_a_day_with_nothing_kept_has_no_letter(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS, fixed=70_000)
    for minutes in (0, 20, 21, 60 * 24 + 20):
        factory.look(minutes)
    assert "letter" not in "".join(subjects(factory)) and "letter" not in factory.log()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_is_seen_after_the_set_time_waits_for_the_next_day(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(21)
    factory.look(60 * 24 + 19)
    assert sent(factory) == []
    factory.look(60 * 24 + 20)
    assert subjects(factory) == ["The day's letter: 1 started over budget"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_nobody_looked_at_the_set_time_it_goes_once_at_the_first_look_after_it(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    for minutes in (80, 81, 82):
        factory.look(minutes)
    assert subjects(factory) == ["The day's letter: 1 started over budget"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_letter_that_could_not_be_sent_is_kept_and_goes_at_the_next_look_with_what_was_seen_since(factory):
    factory.has(SOUPS, "busy").has(STEWS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    factory.world.fail("lobster-mail:send")
    begins(factory, STEWS)
    code, _out, err = factory.look(20)
    assert code == 4 and "bernstein was not told" in err
    factory.world.fail()
    tried = len(sent(factory))
    assert factory.look(21)[0] == 0
    assert subjects(factory)[tried:] == ["The day's letter: 2 started over budget"]
    factory.look(22)
    assert len(sent(factory)) == tried + 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_is_kept_as_sent_before_anything_else_is_read(factory, monkeypatch):
    """A look that podium ends, or that a fault nobody foresaw ends, after the letter went must not send it again."""
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    seen = []

    def ended(look, *_given):
        seen.append(factory.state("check-state.json")["letter"])
        raise RuntimeError("nobody foresaw this")
    monkeypatch.setattr("bernstein.conduct.FactoryLook.see_windows", ended)
    for minutes in (20, 21):
        with pytest.raises(RuntimeError):
            factory.look(minutes)
    assert seen == [[], []] and subjects(factory) == ["The day's letter: 1 started over budget"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_growing_fast_is_marked_in_status_at_once_and_said_once_for_each_spell(factory):
    factory.has(SOUPS, "busy")
    goes(factory, SOUPS, (50, 6_100))
    factory.world.figure(factory.ident(SOUPS), tokens=417_500, measures={"requests": 52, "startup": None, "latest": 200_000, "growth": None, "read": 9_000_000})
    factory.look(0)
    assert "  GROWING FAST since 09:40Z: 6,100 tokens a reply" in factory.world.conduct("status")[1] and sent(factory) == []
    goes(factory, SOUPS, (50, 6_100), (60, 100))
    factory.look(1)
    goes(factory, SOUPS, (50, 6_100), (60, 100), (55, 7_000))
    factory.look(2)
    factory.look(20)
    assert [subject for subject in subjects(factory) if "letter" in subject] == ["The day's letter: 1 started over budget, 2 growing fast"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_all_else_is_mailed_at_once_as_before(factory):
    factory.has(SOUPS, "idle").has(STEWS, "busy")
    factory.look(0)
    begins(factory, SOUPS)
    factory.has(STEWS)
    for minutes in (1, 2, 3, 4):
        factory.look(minutes)
    ((subject, _body),) = sent(factory)
    assert "stews-tools" in subject and "letter" not in subject
    assert [one["project"] for one in factory.state("check-state.json")["letter"]] == [SOUPS]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_window_is_mailed_at_once_as_before(factory):
    factory.has(SOUPS, "busy", window=72)
    factory.look(0)
    assert subjects(factory) == ["Window at 72%: soups-tools"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_bernstein_s_own_is_said_here_and_neither_kept_nor_mailed(factory):
    folder = factory.world.conductor("bernstein", claw=SOUPS)
    factory.has(SOUPS, "idle").has("bernstein", "busy", folder=folder)
    begins(factory, "bernstein")
    assert "bernstein started over budget: it is not mailed about itself.\n" in factory.look(0)[1]
    factory.look(20)
    assert sent(factory) == [] and factory.state("check-state.json")["letter"] == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_dry_run_says_what_is_kept_and_when_it_goes_and_writes_and_sends_nothing(factory):
    factory.has(SOUPS, "busy").has(STEWS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    begins(factory, STEWS)
    before = factory.state("check-state.json")
    code, out, err = factory.look(1, "--dry-run")
    assert (code, err) == (0, "")
    assert ("Kept for the day's letter, which goes at the first look from 2026-10-18T10:00Z on: seen 2026-10-18T09:40Z: soups-tools, session "
            f'"soups-tools 0", started over budget: {STARTED}') in out
    assert f"Would keep for the day's letter that stews-tools started over budget: {STARTED}" in out and "Would tell" not in out
    assert sent(factory) == [] and factory.state("check-state.json") == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_dry_run_from_the_set_time_on_gives_the_letter_itself(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    before = factory.state("check-state.json")
    out = factory.look(20, "--dry-run")[1]
    assert ('Would send to bernstein, as podium, subject "The day\'s letter: 1 started over budget":\n\nFrom conduct check, 2026-10-18T10:00Z. Nothing was '
            "done to any session.\n\n- seen 2026-10-18T09:40Z: soups-tools, ") in out
    assert "Kept for" not in out and sent(factory) == [] and factory.state("check-state.json") == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_json_has_what_was_kept_and_sent_among_what_was_done(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    found = json.loads(factory.look(0, "--json")[1])
    assert found["done"] == [{"project": SOUPS, "do": "keep", "words": "Kept for the day's letter that soups-tools started over budget."}]
    found = json.loads(factory.look(20, "--json")[1])
    assert found["done"] == [{"project": "", "do": "tell", "words": "Sent bernstein the day's letter: 1 started over budget."}]


def test_with_the_setting_left_out_each_is_mailed_at_once_as_before(factory):
    factory.world.write_conf(BUDGETS)
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    assert subjects(factory) == ["Started over budget: soups-tools"] and "CHECK_LETTER" not in sent(factory)[0][1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_time_that_is_none_is_said_and_the_letters_go_at_once(factory):
    factory.world.write_conf(BUDGETS + "CHECK_LETTER=25:00\n")
    factory.has(SOUPS, "busy").has(STEWS, "busy")
    begins(factory, SOUPS)
    goes(factory, STEWS, (50, 6_100))
    code, out, err = factory.look(0)
    assert code == 4 and err == f"conduct check: {NO_TIME}\n" and "2 expected at work, 2 awake.\n" in out
    assert subjects(factory) == ["2 sessions started over budget", "Growing fast: stews-tools"]
    assert all(body.endswith(f" {NO_TIME}.\n") for _subject, body in sent(factory))
    assert factory.look(1, "--dry-run")[::2] == (4, f"conduct check: {NO_TIME}\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_time_that_is_none_stops_no_other_command(factory):
    factory.world.write_conf(BUDGETS + "CHECK_LETTER=25:00\n")
    factory.has(SOUPS, "busy").look(0)
    code, _out, err = factory.world.conduct("status")
    assert (code, err) == (0, "")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("setting", ["", "CHECK_LETTER=25:00\n"])
def test_what_was_kept_goes_at_once_when_the_time_is_taken_out_or_spoilt(factory, setting):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    factory.world.write_conf(BUDGETS + setting)
    factory.look(1)
    factory.look(2)
    assert subjects(factory) == ["The day's letter: 1 started over budget"]
    assert sent(factory)[0][1].endswith(f" {NO_TIME}.\n" if setting else LAST)


def rewritten(factory, **changes):
    path = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    kept = dict(factory.state("check-state.json"), **changes)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({key: value for key, value in kept.items() if value != "taken out"}, f)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_an_earlier_version_kept_is_read(factory):
    factory.has(SOUPS, "busy").look(0)
    rewritten(factory, letter="taken out")
    begins(factory, SOUPS)
    code, _out, err = factory.look(1)
    assert (code, err) == (0, "") and len(factory.state("check-state.json")["letter"]) == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_odd_letter_is_a_file_that_cannot_be_read_and_what_it_held_is_judged_again(factory):
    factory.has(SOUPS, "busy")
    begins(factory, SOUPS)
    factory.look(0)
    rewritten(factory, letter=[{"project": SOUPS}])
    code, _out, err = factory.look(1)
    assert code == 0 and "what earlier looks saw is forgotten" in err
    assert [one["seen"] for one in factory.state("check-state.json")["letter"]] == ["2026-10-18T09:41:00Z"]
