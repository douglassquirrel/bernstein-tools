"""conduct check tells bernstein when the context window of a session of a project expected at work is filling (Request 158; PLAN.md, "Request 158").
lobster-mail, claude, ps and session-check are the stand-ins; every project, session and figure is invented."""

import json
import os

import pytest
from test_conduct_check import SOUPS, STEWS, Factory, at, iso
from test_conduct_check_growth import goes, path_of
from test_second_look import talk
from test_two_accounts import factory as two_accounts  # noqa: F401 (a fixture)

from tests.talk import Talk

BEFORE = "2026-10-01T09:00:00Z"         # a mail duty from before any session here began
LAST = ("Each is said once at 60% (not while it is busy) and at each 10 above it; from 80% it is urgent, and said again every 30 minutes until the session has handed over or "
        "ended.\n")
HEAD = "Nothing was done to any session.\n\n"


@pytest.fixture
def factory(world):
    return Factory(world)


def full(factory, name, percent, n=0, **how):
    factory.world.figure(factory.ident(name, n), percent=percent, **how)
    return factory


def sent(factory):
    """[(subject, body, whether it was marked urgent)] of each mail to bernstein."""
    return [(c["args"][c["args"].index("--subject") + 1], c["stdin"], "--urgent" in c["args"])
            for c in factory.world.calls() if c["prog"] == "lobster-mail" and c["args"][0] == "send"]


def asked(factory):
    return [c["args"][c["args"].index("--transcript") + 1] for c in factory.world.calls() if c["prog"] == "session-check"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_window_at_60_is_told_once_with_all_that_bernstein_needs_to_act(factory):
    factory.has(SOUPS, "idle")
    goes(factory, SOUPS, (50, 6_100))
    full(factory, SOUPS, 63)
    code, out, err = factory.look(0)
    assert (code, err) == (0, "") and "Told bernstein that soups-tools is at 63% of its context window.\n" in out
    assert sent(factory) == [("Window at 63%: soups-tools", (
        "From conduct check, 2026-10-18T09:40Z. " + HEAD
        + '- soups-tools, session "soups-tools 0": 63% of its context window, 630,000 of 1,000,000 tokens; it grows by 6,100 tokens a reply over its last '
        "50; idle since 09:55Z; it has not handed over.\n\n" + LAST), False)]
    assert "2026-10-18T09:40Z soups-tools: at 63% of its context window: told bernstein\n" in factory.log()
    assert factory.look(1)[1] == "2026-10-18T09:41Z: 1 expected at work, 1 awake.\nsoups-tools: awake (idle, its mail watch running), 63%\n"
    assert len(sent(factory)) == 1


def test_59_is_not_said_and_a_level_already_said_is_not_said_again(factory):
    factory.has(SOUPS, "idle")
    said = []
    for n, percent in enumerate([59, 60, 69, 70, 81]):
        full(factory, SOUPS, percent).look(n)
        said.append(len(sent(factory)))
    assert said == [0, 1, 1, 2, 3]
    assert [(subject, urgent) for subject, _body, urgent in sent(factory)] == [
        ("Window at 60%: soups-tools", False), ("Window at 70%: soups-tools", False), ("Window at 81%: soups-tools", True)]


def test_from_80_it_is_said_again_every_30_minutes_until_it_has_handed_over(factory):
    full(factory.has(SOUPS, "idle"), SOUPS, 80)
    for minutes in range(0, 64, 3):
        factory.look(minutes)
    assert [urgent for _subject, _body, urgent in sent(factory)] == [True, True, True]
    factory.has(SOUPS, "idle", duty=None, handover=True).mail(SOUPS, (-64, SOUPS, "Handover 2026-10-18 10:44Z"))
    for minutes in range(66, 130, 3):
        assert "80%" not in factory.look(minutes)[1]
    assert [subject for subject, _body, _urgent in sent(factory) if "Window" in subject] == ["Window at 80%: soups-tools"] * 3


def test_an_old_session_still_open_beside_its_successor_is_not_said(factory):
    full(factory.has(SOUPS, "idle"), SOUPS, 85).look(0)
    factory.has(SOUPS, "idle", "busy", since=iso(2), started=1)
    full(full(factory, SOUPS, 85), SOUPS, 5, n=1)
    for minutes in range(3, 70, 3):
        assert "soups-tools: awake (busy), 5%\n" in factory.look(minutes)[1]
    assert len(sent(factory)) == 1


def test_an_older_session_whose_own_mail_watch_runs_is_looked_at_too(factory):
    """As after a dormant spell or a reset: it took the mail duty after the newer one began, and works on beside it."""
    factory.has(SOUPS, "busy", "idle", since=iso(-10), started=-60, watch=0)
    full(full(factory, SOUPS, 85), SOUPS, 5, n=1)
    assert ", 85% and 5%\n" in factory.look(0)[1]
    assert [(subject, urgent) for subject, _body, urgent in sent(factory)] == [("Window at 85%: soups-tools", True)]


def test_where_the_processes_cannot_be_read_an_older_session_is_looked_at(factory):
    """Whether it watches the mail is not known then."""
    factory.has(SOUPS, "idle", "busy", since=iso(-10), started=-60)
    full(full(factory, SOUPS, 85), SOUPS, 5, n=1).world.fail("ps")
    code, out, _err = factory.look(0)
    assert code == 4 and ", 85% and 5%\n" in out and [subject for subject, _body, _urgent in sent(factory)] == ["Window at 85%: soups-tools"]


def test_two_that_began_in_the_same_second_are_both_looked_at(factory):
    """As a conversation and its copy, whose transcripts begin with the same line."""
    factory.has(SOUPS, "idle", "busy", since=iso(-10), started=-1)
    for n in range(2):
        folder = factory.pids[SOUPS][1]
        Talk(folder, "2026-10-18T09:20:00.000Z").said("go").write(os.path.join(os.path.dirname(path_of(factory, SOUPS)), factory.ident(SOUPS, n) + ".jsonl"))
    full(full(factory, SOUPS, 65), SOUPS, 5, n=1)
    assert ", 65% and 5%\n" in factory.look(0)[1] and len(sent(factory)) == 1


def test_so_it_is_where_the_app_has_started_both_anew(factory):
    """The app starts every session's process again when it opens, all at once: only the transcripts then say which is the older."""
    factory.has(SOUPS, "idle", "busy", since=iso(-10), started=-1)
    for n, began in enumerate(("2026-10-18T07:00:00.000Z", "2026-10-18T09:20:00.000Z")):
        folder = factory.pids[SOUPS][1]
        Talk(folder, began).said("go").write(os.path.join(os.path.dirname(path_of(factory, SOUPS)), factory.ident(SOUPS, n) + ".jsonl"))
    full(full(factory, SOUPS, 85), SOUPS, 5, n=1)
    assert "soups-tools: awake (busy), 5%\n" in factory.look(0)[1] and sent(factory) == []


def test_a_project_out_of_sight_has_its_windows_looked_at_all_the_same(factory):
    full(factory.has(SOUPS, "idle").mail(SOUPS, (1, "stews", "Pies")), SOUPS, 60).look(0)
    factory.world.fail("lobster-mail:check")
    out = full(factory, SOUPS, 92).look(1)[1]
    assert "its new mail cannot be read" in out and "), 92%\n" in out
    assert [subject for subject, _body, _urgent in sent(factory)] == ["Window at 60%: soups-tools", "Window at 92%: soups-tools"]


def test_why_a_window_is_not_known_is_that_session_s_own(factory):
    factory.has(SOUPS, "busy", window=None).has(STEWS, "busy", window=None)
    factory.world.figure(factory.ident(SOUPS), text="no figure", code=2)
    for minutes in (0, 4, 8, 11):
        factory.look(minutes)
    ((_subject, body, _urgent),) = sent(factory)
    assert [line.rsplit(": ", 1)[1] for line in body.splitlines() if line.startswith("- ")] == [
        f"{os.path.join(factory.world.bin, 'session-check')} context failed (exit 2).", "session-check context cannot tell."]


def test_a_new_session_of_the_same_project_starts_afresh(factory):
    full(factory.has(SOUPS, "busy"), SOUPS, 72).look(0)
    factory.pids[SOUPS] = (7000, factory.pids[SOUPS][1])
    full(factory.has(SOUPS, "idle"), SOUPS, 61).look(1)
    assert [subject for subject, _body, _urgent in sent(factory)] == ["Window at 72%: soups-tools", "Window at 61%: soups-tools"]


def test_a_busy_session_is_said_with_when_its_turn_began(factory):
    factory.has(SOUPS, "busy")
    path = path_of(factory, SOUPS)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps({"type": "user", "timestamp": "2026-10-18T09:01:00.000Z", "message": {"role": "user", "content": "go"}}) + "\n")
        f.write(json.dumps({"type": "assistant", "timestamp": "2026-10-18T09:30:00.000Z",
                            "message": {"id": "m1", "content": [{"type": "tool_use", "id": "c", "name": "Bash", "input": {}}]}}) + "\n")
    full(factory, SOUPS, 75).look(0)
    ((_subject, body, _urgent),) = sent(factory)
    assert "; busy since 09:01Z; it has not handed over.\n" in body and "how fast it grows is not known (" in body


def test_what_cannot_be_read_of_it_is_said_and_the_level_is_told_all_the_same(factory):
    full(factory.has(SOUPS, "waiting"), SOUPS, 65).look(0)
    ((_subject, body, _urgent),) = sent(factory)
    assert ("; how fast it grows is not known (its transcript cannot be read); at a question to Squirrel, since when is not known; it has not handed over."
            ) in body


def test_several_are_told_in_one_mail_the_fullest_first_urgent_when_one_of_them_is(factory):
    full(full(factory.has(SOUPS, "idle", "busy", since=BEFORE).has(STEWS, "busy"), SOUPS, 61), SOUPS, 12, n=1)
    out = full(factory, STEWS, 88).look(0)[1]
    ((subject, body, urgent),) = sent(factory)
    assert (subject, urgent) == ("2 windows are filling", True)
    assert [line.split(";")[0] for line in body.splitlines() if line.startswith("- ")] == [
        '- stews-tools, session "stews-tools 0": 88% of its context window, 880,000 of 1,000,000 tokens',
        '- soups-tools, session "soups-tools 0": 61% of its context window, 610,000 of 1,000,000 tokens']
    assert "soups-tools: awake (busy), 61% and 12%\n" in out and "stews-tools: awake (busy), 88%\n" in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_levels_go_by_the_setting(factory):
    factory.world.write_conf("CONTEXT_WARN=75\n")
    full(factory.has(SOUPS, "idle"), SOUPS, 74).look(0)
    assert sent(factory) == []
    full(factory, SOUPS, 75).look(1)
    assert "Each is said once at 75% (not while it is busy) and at each 10 above it; " in sent(factory)[0][1]


def test_bernstein_s_own_session_is_told_to_bernstein_like_the_others(factory):
    factory.has(SOUPS, "idle").has("bernstein", "busy", folder=factory.world.conductor("bernstein", claw=SOUPS))
    out = full(full(factory, SOUPS, 10), "bernstein", 82).look(0)[1]
    assert "Told bernstein that bernstein is at 82% of its context window.\n" in out
    assert [(subject, urgent) for subject, _body, urgent in sent(factory)] == [("Window at 82%: bernstein", True)]


def test_a_session_on_the_second_account_is_looked_at_like_the_others(two_accounts):  # noqa: F811
    factory = two_accounts.has(STEWS, "busy")
    factory.world.figure(factory.ident(STEWS), percent=71, account="second")
    out = factory.look(0)[1]
    assert "stews-tools: awake (busy), 71%\n" in out and sent(factory)[0][0] == "Window at 71%: stews-tools"


def test_a_figure_that_cannot_be_read_is_never_taken_for_not_full_and_is_told_once_after_10_minutes(factory):
    factory.has(SOUPS, "busy", window=None)
    assert "soups-tools: awake (busy), window not known\n" in factory.look(0)[1]
    for minutes in range(3, 40, 3):
        factory.look(minutes)
    assert sent(factory) == [("Window not known: soups-tools", (
        "From conduct check, 2026-10-18T09:52Z. " + HEAD
        + '- soups-tools, session "soups-tools 0": how full its context window is has not been known since 09:40Z: session-check context cannot tell.\n\n'
        "It may be full. Each is said once for as long as it lasts.\n"), False)]
    assert "2026-10-18T09:52Z soups-tools: of a context window that is not known: told bernstein\n" in factory.log()
    full(factory, SOUPS, 76)
    assert factory.look(40)[1].splitlines()[1] == "soups-tools: awake (busy), 76%" and len(sent(factory)) == 2


def test_why_session_check_gave_nothing_is_in_that_mail(factory):
    factory.has(SOUPS, "busy")
    factory.world.figure(factory.ident(SOUPS), text="no figure", code=2)
    for minutes in (0, 4, 8, 11):
        factory.look(minutes)
    ((_subject, body, _urgent),) = sent(factory)
    assert f"since 09:40Z: {os.path.join(factory.world.bin, 'session-check')} context failed (exit 2).\n" in body


def test_a_dry_run_says_each_percentage_and_what_would_be_told_and_keeps_nothing(factory):
    factory.has(SOUPS, "idle").has(STEWS, "busy")
    factory.look(0)
    before = {name: factory.state(name) for name in ("check-state.json",)}
    figures = os.path.join(factory.world.home, ".bernstein", "figures.json")
    kept = os.path.exists(figures)
    goes(factory, SOUPS, (50, 100))
    out = full(full(factory, SOUPS, 85), STEWS, 5).look(1, "--dry-run")[1]
    assert "soups-tools: awake (idle, its mail watch running), 85%\n" in out and "stews-tools: awake (busy), 5%\n" in out
    assert ("Would tell bernstein, marked urgent, of soups-tools: 85% of its context window, 850,000 of 1,000,000 tokens; it grows by 100 tokens a reply over "
            "its last 50; idle since 09:55Z; it has not handed over.\n") in out
    assert sent(factory) == [] and {name: factory.state(name) for name in before} == before and os.path.exists(figures) == kept


def test_json_and_what_podium_reads_have_the_percentages(factory):
    full(factory.has(SOUPS, "busy", "idle", window=None, since=BEFORE), SOUPS, 41)
    row = json.loads(factory.look(0, "--json")[1])["projects"][0]
    assert row["windows"] == [{"session": factory.ident(SOUPS), "percent": 41}, {"session": factory.ident(SOUPS, 1), "percent": None}]
    assert factory.state("check-state.json")["look"]["projects"][0]["windows"] == row["windows"]


def test_a_mail_that_could_not_be_sent_is_tried_at_the_next_look(factory):
    full(factory.has(SOUPS, "idle"), SOUPS, 60)
    factory.world.fail("lobster-mail:send")
    assert factory.look(0)[0] == 4
    factory.world.fail()
    before = len(sent(factory))
    assert factory.look(1)[0] == 0 and len(sent(factory)) == before + 1
    factory.look(2)
    assert len(sent(factory)) == before + 1


def test_a_transcript_that_has_not_changed_is_not_read_again(factory):
    factory.has(SOUPS, "idle")
    goes(factory, SOUPS, (50, 100))
    full(factory, SOUPS, 20)
    for minutes in (0, 1, 2):
        assert ", 20%\n" in factory.look(minutes)[1]
    assert asked(factory) == [factory.ident(SOUPS)]
    goes(factory, SOUPS, (51, 100))
    full(factory, SOUPS, 21)
    assert ", 21%\n" in factory.look(3)[1] and len(asked(factory)) == 2


def test_a_project_not_expected_is_not_asked_about(factory):
    full(factory.has(SOUPS, "busy", duty=None), SOUPS, 95)
    factory.look(0)
    assert asked(factory) == [] and sent(factory) == []


def test_what_an_earlier_version_kept_is_read(factory):
    full(factory.has(SOUPS, "idle"), SOUPS, 60)
    factory.look(0)
    path = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    kept = factory.state("check-state.json")
    del kept["windows"]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(kept, f)
    code, _out, err = factory.look(1)
    assert (code, err) == (0, "") and factory.state("check-state.json")["windows"][factory.ident(SOUPS)]["told"] == {"when": f"{at(1):%Y-%m-%dT%H:%M:%SZ}",
                                                                                                                    "percent": 60}


@pytest.mark.parametrize("entry", [{"told": None, "lost": None}, {"seen": "2026-10-18T09:40:00Z", "told": {"when": "2026-10-18T09:40:00Z"}, "lost": None},
                                   {"seen": "2026-10-18T09:40:00Z", "told": {"when": "2026-10-18T09:40:00Z", "percent": "60"}, "lost": None},
                                   {"seen": "2026-10-18T09:40:00Z", "told": None, "lost": {"since": "then", "told": False}}])
def test_an_odd_entry_is_a_file_that_cannot_be_read_and_the_look_goes_on(factory, entry):
    factory.has(SOUPS, "busy").look(0)
    path = os.path.join(factory.world.home, ".bernstein", "check-state.json")
    kept = dict(factory.state("check-state.json"), windows={factory.ident(SOUPS): entry})
    with open(path, "w", encoding="utf-8") as f:
        json.dump(kept, f)
    code, _out, err = factory.look(1)
    assert code == 0 and "what earlier looks saw is forgotten" in err


def test_a_session_asleep_is_rung_before_any_window_is_looked_at(factory):
    factory.has(SOUPS, "idle", watch=False)
    full(factory, SOUPS, 60)
    factory.look(0)
    factory.look(3)
    programs = [c["prog"] for c in factory.world.calls() if c["prog"] == "session-check" or c["prog"] == "claude" and c["args"][0] == "-p"]
    assert programs == ["session-check", "claude", "session-check"]


def test_a_state_that_is_not_known_is_given_no_time(factory):
    factory.has(SOUPS, "compacting")
    goes(factory, SOUPS, (50, 100))
    full(factory, SOUPS, 65).look(0)
    assert "; in a state that is not known, since when is not known; it has not handed over.\n" in sent(factory)[0][1]


def test_figures_that_cannot_be_kept_are_said_and_the_mail_goes_all_the_same(factory):
    kept = os.path.join(factory.world.home, "a folder")
    os.makedirs(kept)
    factory.world.write_conf(f"FIGURES={kept}\n")
    factory.has(SOUPS, "idle")
    goes(factory, SOUPS, (50, 100))
    code, _out, err = full(factory, SOUPS, 65).look(0)
    assert code == 4 and err.startswith(f"conduct check: the context figures could not be kept in {kept} (")
    assert len(sent(factory)) == 1 and factory.look(1)[0] == 4 and len(sent(factory)) == 1


# --- a busy session at the first level (Request 164) ---

def looks(factory, *states):
    """A look a minute, each at (status, percent) of one session; [(subject, whether urgent)] of the mails."""
    for minutes, (status, percent) in enumerate(states):
        full(factory.has(SOUPS, status), SOUPS, percent).look(minutes)
    return [(subject, urgent) for subject, _body, urgent in sent(factory)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_busy_session_at_60_is_not_mailed_and_its_percentage_is_shown(factory):
    assert looks(factory, ("busy", 60), ("busy", 63), ("busy", 69)) == []
    assert "soups-tools: awake (busy), 69%\n" in factory.look(3)[1]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_is_mailed_once_when_it_is_no_longer_busy_and_still_there(factory):
    assert looks(factory, ("busy", 63), ("idle", 64), ("busy", 65), ("idle", 66)) == [("Window at 64%: soups-tools", False)]


def test_one_that_waits_for_an_answer_is_no_longer_busy(factory):
    assert looks(factory, ("busy", 63), ("waiting", 63)) == [("Window at 63%: soups-tools", False)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_busy_from_63_to_70_is_one_mail_at_70(factory):
    assert looks(factory, ("busy", 63), ("busy", 69), ("busy", 70), ("busy", 71), ("idle", 72)) == [("Window at 70%: soups-tools", False)]


def test_a_jump_from_58_to_82_while_busy_is_the_urgent_mail_as_before(factory):
    assert looks(factory, ("busy", 58), ("busy", 82)) == [("Window at 82%: soups-tools", True)]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_that_was_compacted_before_it_was_idle_is_never_mailed(factory):
    assert looks(factory, ("busy", 66), ("busy", 12), ("idle", 14)) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_bernstein_s_own_window_goes_by_the_same_rule(factory):
    folder = factory.world.conductor("bernstein", claw=SOUPS)
    factory.has(SOUPS, "idle").has("bernstein", "busy", folder=folder)
    full(factory, "bernstein", 63).look(0)
    assert sent(factory) == []
    factory.has("bernstein", "idle", folder=folder)
    full(factory, "bernstein", 64).look(1)
    assert [subject for subject, _body, _urgent in sent(factory)] == ["Window at 64%: bernstein"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_busy_one_at_60_is_not_in_the_mail_of_another_and_a_dry_run_does_not_say_it_would_be(factory):
    full(full(factory.has(SOUPS, "busy").has(STEWS, "busy"), SOUPS, 61), STEWS, 75)
    out = factory.look(0, "--dry-run")[1]
    assert "of stews-tools: 75%" in out and "of soups-tools" not in out
    factory.look(0)
    ((subject, body, _urgent),) = sent(factory)
    assert subject == "Window at 75%: stews-tools" and "soups-tools" not in body


def test_one_of_which_it_cannot_be_told_whether_it_is_busy_is_mailed_as_before(factory):
    factory.has(SOUPS, "busy")
    factory.sessions[SOUPS][0].update(kind="background", id="4000aaaa")
    talk(factory.world, [], sid=factory.ident(SOUPS))
    full(factory, SOUPS, 63)
    assert "cannot tell whether its turn is over, 63%\n" in factory.look(0)[1] and len(sent(factory)) == 1


def test_where_the_warning_is_at_80_or_over_a_busy_session_is_mailed_and_the_mail_does_not_say_otherwise(factory):
    factory.world.write_conf("CONTEXT_WARN=85\n")
    full(factory.has(SOUPS, "busy"), SOUPS, 86).look(0)
    ((_subject, body, urgent),) = sent(factory)
    assert urgent and "Each is said once at 85% and at each 10 above it; " in body
