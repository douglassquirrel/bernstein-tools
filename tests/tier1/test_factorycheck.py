"""What `conduct check` makes of a look: what is wrong with a project, how long it has been so, and what is to be done (PLAN.md, "The standing
check", Settled 253; Request 137). Pure: every project, session and message is invented."""

import datetime

import pytest

from bernstein import factorycheck as fc

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)
LONG_AGO = NOW - datetime.timedelta(days=1)


def at(minutes):
    return NOW + datetime.timedelta(minutes=minutes)


def mail(minutes, sender="stews", subject="Pies", urgent=False):
    return {"from": sender, "subject": subject, "sent": at(-minutes), "urgent": urgent}


def work(*jobs, helpers=0):
    """What a project's sessions run of their own: (minutes or None, description or None) for each command."""
    return {"jobs": [{"seconds": None if m is None else m * 60, "what": what} for m, what in jobs], "helpers": helpers}


def project(*statuses, watching=True, unread=(), pace="normal", handover=None, start=None, asks=False, runs=None, gathering=None):
    return {"sessions": [{"status": status, "name": f"soups {n}"} for n, status in enumerate(statuses)], "watching": watching,
            "unread": list(unread), "pace": pace, "handover": handover, "start": start, "asks": asks, "work": runs or work(),
            "gathering": None if gathering is None else at(gathering)}


def faults(one, counted_from=LONG_AGO):
    return fc.judge(one, NOW, counted_from)


# --- what is wrong ---

@pytest.mark.parametrize("one", [
    project("idle"), project("busy", watching=False), project("waiting", watching=False), project("busy", unread=[mail(19)]),
    project("idle", unread=[mail(4)]), project("idle", pace="eager"), project("busy", "idle", watching=False),
    project("busy", pace="normal", unread=[mail(20)])])
def test_nothing_is_wrong(one):
    assert faults(one) == {}


def test_no_session_alive_is_gone():
    assert faults(project()) == {"gone": "no session is alive in its folder"}


def test_a_session_that_has_handed_over_is_gone_though_it_is_still_open():
    assert faults(project("idle", watching=False, handover={"when": at(-6), "says": "yes"})) == {
        "gone": "it handed over at 09:34Z (\"Carry on now: yes\") and no session has taken over"}
    assert faults(project(handover={"when": at(-6), "says": None})) == {"gone": "it handed over at 09:34Z and no session has taken over"}


def test_a_start_that_waits_unread_for_less_than_ten_minutes_is_a_project_starting():
    assert faults(project(start=at(-9))) == {}
    assert faults(project(start=at(-10))) == {"gone": "no session is alive in its folder; its Start of 09:30Z waits unread"}


def test_the_relaxed_pace_is_wrong_whatever_the_session_does():
    assert faults(project("busy", watching=False, pace="relaxed")) == {"pace": "its mail pace is relaxed"}
    assert set(faults(project("idle", watching=False, pace="relaxed"))) == {"pace", "asleep"}
    assert set(faults(project(pace="relaxed"))) == {"gone"}               # nobody there to have a pace


def test_idle_with_no_mail_watch_of_its_own_is_asleep_with_mail_or_without():
    assert faults(project("idle", watching=False)) == {"asleep": "idle, with no mail watch running"}


def test_idle_with_mail_unread_over_five_minutes_is_asleep_though_a_watch_runs():
    assert faults(project("idle", unread=[mail(6), mail(50, "pies-tools", 'The "crust"')])) == {
        "asleep": 'idle, with 2 messages unread, the oldest for 50 minutes ("The \\"crust\\"" from pies-tools)'}
    assert faults(project("idle", unread=[mail(6)], watching=False)) == {
        "asleep": 'idle, with no mail watch running and 1 message unread, for 6 minutes ("Pies" from stews)'}


def test_whether_a_watch_runs_not_being_known_is_not_taken_for_none():
    assert faults(project("idle", watching=None)) == {}
    assert "asleep" in faults(project("idle", watching=None, unread=[mail(6)]))


CANNOT_TELL = "claude lists it as busy, and its transcript cannot tell whether its turn is over"


def unsure(*others, **how):
    """A project whose first session is listed as busy, and whose transcript cannot tell."""
    one = project("busy", *others, **how)
    one["sessions"][0]["unsure"] = True
    return one


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_its_transcript_cannot_tell_it_is_not_said_to_be_busy_nor_counted_as_awake():
    assert fc.well(unsure(), NOW) == CANNOT_TELL and fc.awake(unsure(), False) is None
    assert faults(unsure(unread=[mail(21)])) == {"held": CANNOT_TELL + ', with 1 message unread, for 21 minutes ("Pies" from stews)'}
    assert faults(unsure(watching=False, unread=[mail(19)])) == {}


@pytest.mark.parametrize("other, said", [
    ("busy", "busy"), pytest.param("waiting", "at a question to Squirrel", marks=pytest.mark.xfail(strict=True, reason="waiting for the code"))])
def test_what_is_known_of_another_session_of_its_own_is_said_first(other, said):
    assert fc.well(unsure(other), NOW) == said and fc.awake(unsure(other), False) is True


def test_two_that_cannot_tell_do_not_make_the_check_blind():
    assert fc.all_unknown([unsure(), unsure()]) is None


def test_mail_unread_over_twenty_minutes_behind_a_turn_or_a_question_is_held_up():
    assert faults(project("busy", unread=[mail(21)])) == {"held": 'busy, with 1 message unread, for 21 minutes ("Pies" from stews)'}
    assert faults(project("waiting", unread=[mail(21)])) == {
        "held": 'at a question to Squirrel, with 1 message unread, for 21 minutes ("Pies" from stews)'}
    assert list(faults(project(None, unread=[mail(21)]))) == ["held"]     # a status not known is no idle one


def test_after_a_gap_mail_counts_as_unread_from_the_first_look_on():
    assert faults(project("idle", unread=[mail(120)]), counted_from=at(-4)) == {}
    assert "asleep" in faults(project("idle", unread=[mail(120)]), counted_from=at(-6))
    assert faults(project("busy", unread=[mail(120)]), counted_from=at(-19)) == {}


# --- how long it has been so ---

def spell(since, acted=None, told=None, what="x"):
    return {"since": fc.stamp(at(since)), "acted": None if acted is None else fc.stamp(at(acted)),
            "told": None if told is None else fc.stamp(at(told)), "what": what}


def test_a_spell_begins_goes_on_with_the_newest_words_and_ends():
    first = fc.advance({}, {"soups": {"asleep": "x"}}, {}, NOW, False)
    assert first == {"soups": {"asleep": spell(0)}}
    assert fc.advance(first, {"soups": {"asleep": "y"}}, {}, at(1), False) == {"soups": {"asleep": spell(0, what="y")}}
    assert fc.advance(first, {"soups": {}}, {}, at(1), False) == {}


def test_a_spell_of_a_project_that_is_no_longer_expected_ends():
    assert fc.advance({"soups": {"gone": spell(-9)}}, {}, {}, NOW, False) == {}


def test_what_could_not_be_seen_at_this_look_stands():
    old = {"soups": {"asleep": spell(-9), "pace": spell(-9)}}
    assert fc.advance(old, {"soups": {}}, {"soups": {"asleep"}}, NOW, False) == {"soups": {"asleep": spell(-9)}}
    assert fc.advance(old, {}, {"soups": set(fc.KINDS)}, NOW, False) == old


def test_after_a_gap_every_wait_begins_again_and_what_was_told_stays_told():
    old = {"soups": {"asleep": spell(-90, acted=-85)}, "stews": {"gone": spell(-90, told=-80)}}
    assert fc.advance(old, {"soups": {"asleep": "x"}, "stews": {"gone": "x"}}, {}, NOW, True) == {
        "soups": {"asleep": spell(0, acted=0)}, "stews": {"gone": spell(0, told=-80)}}


@pytest.mark.parametrize(("last", "gap"), [(None, True), (-1, False), (-5, False), (-6, True), (3, True)])
def test_a_gap_is_more_than_five_minutes_since_the_last_look_or_a_clock_that_went_back(last, gap):
    assert fc.is_gap(None if last is None else fc.stamp(at(last)), NOW) is gap


# --- what is to be done ---

def steps(spells, one=None, rings=(), paces=()):
    return [(step["do"], step["kind"]) for step in planned(spells, one, rings, paces)]


def planned(spells, one=None, rings=(), paces=()):
    return fc.plan("soups", spells, one or project("idle", watching=False), [fc.stamp(at(m)) for m in rings],
                   [fc.stamp(at(m)) for m in paces], NOW)


def test_nothing_is_done_until_it_has_lasted():
    assert steps({"asleep": spell(-1)}) == [("wait", "asleep")]
    assert planned({"asleep": spell(-1)})[0]["when"] == at(1)
    assert steps({"gone": spell(-2)}, project()) == [("wait", "gone")]
    assert steps({"asleep": spell(-2)}) == [("ring", "asleep")]
    assert steps({"gone": spell(-3)}, project()) == [("tell", "gone")]


def test_the_relaxed_pace_is_set_and_an_idle_session_rung_with_it():
    relaxed = project("idle", watching=False, pace="relaxed")
    assert steps({"pace": spell(-2), "asleep": spell(0)}, relaxed) == [("pace", "pace"), ("ring", "asleep")]
    assert steps({"pace": spell(-2)}, project("busy", pace="relaxed")) == [("pace", "pace")]


def test_a_session_is_rung_once_and_bernstein_told_once_when_it_sleeps_on():
    assert steps({"asleep": spell(-6, acted=-4)}) == []
    (told,) = planned({"asleep": spell(-9, acted=-5, what="idle, with no mail watch running")})
    assert (told["do"], told["words"]) == ("tell", "idle, with no mail watch running, 5 minutes after it was rung")
    assert steps({"asleep": spell(-9, acted=-5, told=0)}) == []


@pytest.mark.parametrize(("one", "why"), [
    (project("idle", "idle", watching=False), "2 sessions are alive in its folder"),
    (project("idle", watching=False, asks=True), "it waits for Squirrel's answer")])
def test_one_that_may_not_be_rung_is_told_of(one, why):
    (told,) = planned({"asleep": spell(-2, what="idle")}, one)
    assert (told["do"], told["words"]) == ("tell", f"idle; it was not rung: {why}")


def test_a_fourth_ring_or_a_fourth_pace_within_the_hour_is_told_of_and_not_done():
    assert steps({"asleep": spell(-2)}, rings=(-59, -40, -20)) == [("tell", "asleep")]
    assert steps({"asleep": spell(-2)}, rings=(-61, -40, -20)) == [("ring", "asleep")]
    assert steps({"pace": spell(-2)}, project("busy", pace="relaxed"), paces=(-59, -40, -20)) == [("tell", "pace")]


def test_a_pace_that_went_back_in_the_same_spell_is_told_of():
    assert steps({"pace": spell(-4, acted=-1)}, project("busy", pace="relaxed")) == [("tell", "pace")]


@pytest.mark.parametrize("kind", ["gone", "held", "blind"])
def test_what_it_cannot_mend_is_told_once(kind):
    assert steps({kind: spell(-3)}) == [("tell", kind)]
    assert steps({kind: spell(-3, told=-1)}) == []


# --- the message to bernstein ---

def tell(name, kind, words):
    return {"project": name, "do": "tell", "kind": kind, "words": words, "since": at(-4)}


def test_the_message_names_each_project_what_is_wrong_and_since_when():
    subject, body = fc.message([tell("soups", "gone", "no session is alive in its folder")], NOW)
    assert subject == "Factory check: soups is gone"
    assert body.startswith("From conduct check, 2026-10-18T09:40Z. It starts, stops and archives nothing; this is what it could not mend.\n\n"
                           "- soups is gone, since 09:36Z: no session is alive in its folder.\n")


def test_several_go_in_one_message():
    subject, body = fc.message([tell("soups", "gone", "a"), tell("stews", "asleep", "b"), tell("", "live", "the listing cannot be read")], NOW)
    assert subject == "Factory check: 3 things need you"
    assert "- soups is gone, since 09:36Z: a.\n- stews is asleep, since 09:36Z: b.\n- The check is blind, since 09:36Z: the listing cannot be read.\n" in body


# --- something of its own running (Request 137's corrections, Settled 258) ---

SUITE = (12, "the whole suite")


@pytest.mark.parametrize("runs", [work(SUITE), work((59, None)), work(helpers=1), work((90, "a server"), SUITE)])
def test_an_idle_session_whose_own_command_or_helper_still_runs_is_not_asleep(runs):
    assert faults(project("idle", watching=False, runs=runs)) == {}
    assert faults(project("idle", watching=False, runs=runs, unread=[mail(20)])) == {}


UNSEEN = dict(project("idle", watching=None), work=None)            # the process listing could not be read


def test_an_idle_session_whose_own_work_is_not_known_is_not_called_asleep():
    assert faults(dict(UNSEEN, unread=[mail(6)])) == {} and faults(dict(UNSEEN, unread=[mail(20)])) == {}
    assert faults(dict(UNSEEN, unread=[mail(21)])) == {
        "held": 'idle, with what it runs of its own not known and 1 message unread, for 21 minutes ("Pies" from stews)'}
    assert fc.well(UNSEEN, NOW) == "idle; whether its mail watch runs is not known"


def test_one_gone_whose_old_session_s_work_is_not_known_is_said_to_be_gone_and_no_more():
    assert faults(dict(UNSEEN, handover={"when": at(-6), "says": None})) == {"gone": "it handed over at 09:34Z and no session has taken over"}


@pytest.mark.parametrize("runs", [work((60, "a server")), work((None, "of no known age"))])
def test_a_command_of_an_hour_or_of_no_known_age_hides_nobody(runs):
    assert faults(project("idle", watching=False, runs=runs)) == {"asleep": "idle, with no mail watch running"}


def test_mail_unread_over_twenty_minutes_is_told_whatever_an_idle_session_runs():
    assert faults(project("idle", watching=False, runs=work(SUITE), unread=[mail(21)])) == {
        "held": 'idle, with a command of its own running ("the whole suite", for 12 minutes) and 1 message unread, for 21 minutes ("Pies" from stews)'}


@pytest.mark.parametrize(("runs", "said"), [
    (work(SUITE), 'a command of its own running ("the whole suite", for 12 minutes)'),
    (work((1, None)), "a command of its own running (with no description, for 1 minute)"),
    (work(SUITE, (3, None)), '2 commands of its own running ("the whole suite", for 12 minutes; with no description, for 3 minutes)'),
    (work(helpers=1), "a helper agent at work"),
    (work(SUITE, helpers=2), 'a command of its own running ("the whole suite", for 12 minutes) and 2 helper agents at work')])
def test_what_an_idle_session_runs_of_its_own_is_named(runs, said):
    assert fc.well(project("idle", watching=False, runs=runs), NOW) == "idle, with " + said


def test_with_its_watch_running_that_is_what_is_said():
    assert fc.well(project("idle", runs=work(SUITE)), NOW) == "idle, its mail watch running"


def test_gone_with_the_old_session_still_at_a_command_of_its_own_says_so_and_names_it():
    left = {"when": at(-6), "says": "yes"}
    before = 'it handed over at 09:34Z ("Carry on now: yes") and no session has taken over'
    assert faults(project("idle", handover=left, runs=work((75, "the proofs")))) == {
        "gone": before + '; its old session is still alive, with a command of its own running ("the proofs", for 75 minutes)'}
    assert faults(project("idle", handover=left, runs=work((None, None)))) == {
        "gone": before + "; its old session is still alive, with a command of its own running (with no description, for a time that is not known)"}


# --- a watch that gathers mail (lobster-tools' Request 96, Settled 260) ---

@pytest.mark.parametrize(("status", "minutes"), [("idle", 7), ("idle", 59), ("busy", 25), ("waiting", 25)])
def test_mail_that_a_watch_is_gathering_is_not_mail_left_unread(status, minutes):
    assert faults(project(status, unread=[mail(minutes)], gathering=3)) == {}
    assert faults(project(status, unread=[mail(minutes)], gathering=0)) == {}         # not yet past


@pytest.mark.parametrize("gathering", [None, -1])
def test_once_the_gathering_is_over_mail_counts_from_when_it_was_sent(gathering):
    assert faults(project("idle", unread=[mail(7)], gathering=gathering)) == {
        "asleep": 'idle, with 1 message unread, for 7 minutes ("Pies" from stews)'}


def test_an_urgent_message_is_never_gathered_and_is_the_only_one_named():
    assert faults(project("idle", unread=[mail(9), mail(7, subject="Stop", urgent=True)], gathering=3)) == {
        "asleep": 'idle, with 1 message unread, for 7 minutes ("Stop" from stews)'}


def test_a_gathering_does_not_hide_that_no_watch_runs():
    assert faults(project("idle", watching=False, gathering=3)) == {"asleep": "idle, with no mail watch running"}
