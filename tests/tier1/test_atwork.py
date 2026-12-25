"""Who is expected at work: the list `conduct check` keeps for itself, and what puts a project on it or takes it off (PLAN.md, "The standing
check", Settled 253; Request 137). Pure but for the file, which is under tmp_path; every project is invented."""

import datetime
import json

import pytest

from bernstein import atwork

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)


def at(minutes):
    return NOW + datetime.timedelta(minutes=minutes)


def seen(alive=1, since=-30, dormant=False, handover=None, cowork=False, started=None):
    """What one look saw of a project: since, the minutes from NOW its duty began (None: nobody on duty); started, when its newest session
    began (None: not known)."""
    return {"alive": alive, "since": None if since is None else at(since), "dormant": dormant, "handover": handover, "cowork": cowork,
            "started": None if started is None else at(started)}


def on(since=-60, why="it was seen", opening=False):
    return {"on": True, "since": atwork.stamp(at(since)), "why": why, "opening": opening}


def off(since=-60, why="its Stop was sent"):
    return {"on": False, "since": atwork.stamp(at(since)), "why": why, "opening": False}


def settled(record, one, now=NOW):
    return atwork.settle({} if record is None else {"soups": record}, {"soups": one}, now).get("soups")


# --- what one look makes of the list ---

def test_a_project_seen_alive_and_on_duty_goes_on_the_list():
    assert settled(None, seen()) == {"on": True, "since": "2026-10-18T09:40:00Z", "why": atwork.SEEN, "opening": False}


@pytest.mark.parametrize("one", [seen(alive=0), seen(since=None), seen(dormant=True), seen(cowork=True)])
def test_one_with_no_session_nobody_on_duty_dormant_or_in_cowork_does_not(one):
    assert settled(None, one) is None


def test_one_that_is_on_stays_on_when_its_session_goes():
    assert settled(on(), seen(alive=0, since=None)) == on()
    assert atwork.settle({"soups": on()}, {}, NOW) == {"soups": on()}


def test_a_handover_that_says_no_takes_it_off_and_one_that_says_yes_or_nothing_does_not():
    gone = seen(alive=0, since=None, handover={"when": at(-5), "says": "no"})
    assert settled(on(), gone) == {"on": False, "since": "2026-10-18T09:40:00Z", "opening": False,
                                   "why": "its handover of 09:35Z says \"Carry on now: no\""}
    for says in ("yes", None):
        assert settled(on(), seen(alive=0, since=None, handover={"when": at(-5), "says": says})) == on()


def test_a_handover_older_than_its_going_on_says_nothing_of_it():
    assert settled(on(since=-2), seen(alive=0, since=None, handover={"when": at(-5), "says": "no"})) == on(since=-2)


def test_a_restart_keeps_it_on_whatever_the_old_handover_says_until_the_next_session_is_on_duty():
    going = on(since=-10, opening=True)
    assert settled(going, seen(alive=0, since=None, handover={"when": at(-5), "says": "no"})) == going
    assert settled(going, seen(since=-30)) == going                                         # the old session, not gone yet
    assert settled(going, seen(since=-1)) == {**going, "opening": False}


def test_a_dormant_session_goes_off_and_comes_back_on_when_it_no_longer_says_so():
    away = settled(on(), seen(dormant=True))
    assert away == {"on": False, "since": "2026-10-18T09:40:00Z", "why": atwork.DORMANT, "opening": False}
    assert settled(away, seen(dormant=True), at(5)) == away
    assert settled(away, seen(), at(9)) == {"on": True, "since": "2026-10-18T09:49:00Z", "why": atwork.SEEN, "opening": False}


def test_a_session_that_was_sent_its_stop_stays_off_until_another_comes_on_duty():
    assert settled(off(since=-10), seen(since=-30)) == off(since=-10)
    assert settled(off(since=-10), seen(since=-3))["on"] is True


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_next_session_brings_it_back_though_it_took_up_a_duty_nobody_gave_back():
    assert settled(off(since=-10), seen(since=-30, started=-3))["on"] is True
    assert settled(off(since=-10), seen(since=-30, started=-10)) == off(since=-10)          # no later than its going off


def test_a_later_session_that_is_not_on_duty_does_not_bring_it_back():
    assert settled(off(since=-10), seen(since=None, started=-3)) == off(since=-10)


def test_one_sent_a_dormant_message_is_told_from_one_that_is_dormant():
    sent = off(since=-10, why="its Dormant was sent")
    assert settled(sent, seen()) == sent                                                    # it has not read it yet
    assert settled(sent, seen(dormant=True)) == {**sent, "why": atwork.DORMANT}


def test_one_that_moved_to_cowork_goes_off():
    assert settled(on(), seen(cowork=True)) == {"on": False, "since": "2026-10-18T09:40:00Z", "why": atwork.COWORK, "opening": False}


def test_settling_leaves_the_records_it_was_given_as_they_were():
    given = {"soups": on(opening=True)}
    atwork.settle(given, {"soups": seen(since=-1), "stews": seen()}, NOW)
    assert given == {"soups": on(opening=True)}


# --- what a handover says ---

@pytest.mark.parametrize(("text", "says"), [
    ("Handed over at 52% context.\nCarry on now: yes, the pie.\n", "yes"),
    ("Handed over at a Stop (full). Carry on now: no. Nothing is left.\n", "no"),
    ("CARRY ON NOW:  No\n", "no"),
    ("**Carry on now:** no\n", "no"),
    ("Nothing is said here.\n", None),
    ('At 80% hand over with "Carry on now: no" if nothing is left.\n', None),
    ("Carry on now: no.\nCarry on now: yes, the pie.\n", None),
    ("Carry on now: nothing much\n", None),
])
def test_a_handover_says_yes_or_no_and_anything_else_is_not_known(text, says):
    assert atwork.carry_on(text) == says


# --- the file ---

def test_no_file_is_an_empty_list_and_a_change_is_kept(tmp_path):
    path = str(tmp_path / "state" / "at-work.json")
    assert atwork.load(path) == ({}, None)
    atwork.keep(path, lambda records: atwork.taken_off(records, "soups", "its Stop was sent", NOW))
    assert atwork.load(path) == ({"soups": off(since=0)}, None)
    atwork.keep(path, lambda records: atwork.put_on(records, "soups", "put on by hand", NOW, opening=True))
    assert atwork.load(path) == ({"soups": on(since=0, why="put on by hand", opening=True)}, None)


@pytest.mark.parametrize("text", ["", "{", "[]", '{"projects": []}', '{"projects": {"soups": {"on": "yes"}}}',
                                  '{"projects": {"soups": {"on": true, "since": "today", "why": "x", "opening": false}}}'])
def test_a_file_that_cannot_be_read_is_said_and_never_taken_as_empty_or_written_over(tmp_path, text):
    path = tmp_path / "at-work.json"
    path.write_text(text)
    assert atwork.load(str(path)) == (None, f"{path} is not the list conduct check keeps")
    with pytest.raises(atwork.ListRefused, match="is not the list conduct check keeps"):
        atwork.keep(str(path), lambda records: records)
    assert path.read_text() == text


def test_a_list_that_did_not_change_is_not_written(tmp_path):
    path = tmp_path / "at-work.json"
    path.write_text(json.dumps({"projects": {"soups": on()}}))
    before = path.read_text()
    assert atwork.keep(str(path), dict) == {"soups": on()}
    assert path.read_text() == before


def test_a_list_another_run_holds_is_refused_after_a_while(tmp_path, monkeypatch):
    import contextlib

    @contextlib.contextmanager
    def held(path, wait=None):
        yield False
    monkeypatch.setattr(atwork.keeping, "locked", held)
    with pytest.raises(atwork.ListRefused, match="another run holds"):
        atwork.keep(str(tmp_path / "at-work.json"), lambda records: records)
