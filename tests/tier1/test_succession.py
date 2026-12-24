"""A conductor's own restart: the first line of its next session, and which handover is this session's
(PLAN.md, "`conduct restart` for a conductor", Settled 246; Request 131). Pure functions; all is invented."""

import datetime

import pytest

UTC = datetime.timezone.utc
STARTED = datetime.datetime(2026, 10, 18, 7, 0, tzinfo=UTC)


def succession():
    from bernstein import succession
    return succession


def message(ident, date, sender="maestro", subject="Handover 2026-10-18 09:38Z"):
    return {"id": ident, "from": sender, "date": date, "subject": subject, "box": "new"}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_first_line_names_the_title_the_folder_the_restart_and_what_to_do_next():
    line = succession().first_line("/Users/sq/projects/code/maestro-code", "maestro · 18 October", "maestro", "fable", "xhigh")
    assert line == (
        "Before you press send: set the model to Fable and the effort to Extra High. Session title: maestro · 18 October. This session must work in /Users/sq/projects/code/maestro-code. If your "
        "working folder is anything else, say \"the app opened me in the wrong folder\" and stop. Otherwise: this session "
        "follows a restart of maestro's own session, which handed over and then ran conduct restart maestro to open this "
        "one. Start as CLAUDE.md there says, then carry on from the handover: do its next step without waiting to be "
        "told, unless it needs Squirrel's word, and ask him if it does.")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_first_line_keeps_a_folder_and_a_title_with_quotes_dollars_and_accents_as_they_are():
    line = succession().first_line('/Users/sq/so "né" $HOME/maestro', "maestro · 1 août `x`", "maestro", "opus", "high")
    assert 'must work in /Users/sq/so "né" $HOME/maestro. If' in line
    assert line.startswith("Before you press send: set the model to Opus and the effort to High. Session title: maestro · 1 août `x`. ")


def test_the_newest_handover_sent_since_this_session_started_is_this_sessions():
    listed = [message("h0", "2026-10-18T06:30:00Z"), message("h1", "2026-10-18T09:20:00Z"),
              message("h2", "2026-10-18T09:38:00Z"), message("m3", "2026-10-18T09:39:00Z", subject="Re: a question")]
    assert succession().handover(listed, "maestro", STARTED) == (listed[2], None)


def test_a_handover_sent_the_second_this_session_started_counts():
    listed = [message("h1", "2026-10-18T07:00:00Z")]
    assert succession().handover(listed, "maestro", STARTED) == (listed[0], None)


def test_only_an_earlier_sessions_handover_gives_none_and_names_the_newest_of_them():
    listed = [message("h0", "2026-10-17T22:00:00Z"), message("h1", "2026-10-18T06:59:59Z")]
    assert succession().handover(listed, "maestro", STARTED) == (None, listed[1])


@pytest.mark.parametrize("listed", [
    [],
    [message("x1", "2026-10-18T09:38:00Z", sender="maestro-tools")],              # another mailbox's handover
    [message("x2", "2026-10-18T09:38:00Z", subject="Re: Handover 2026-10-18")],     # a reply about one
    [message("x3", "2026-10-18T09:38:00Z", sender="bernstein", subject="Start: maestro")],
])
def test_no_handover_of_the_conductors_own_gives_none_and_none(listed):
    assert succession().handover(listed, "maestro", STARTED) == (None, None)


def test_where_the_sessions_start_is_not_known_the_newest_handover_waiting_is_taken():
    listed = [message("h0", "2026-10-17T22:00:00Z"), message("h1", "2026-10-18T06:30:00Z")]
    assert succession().handover(listed, "maestro", None) == (listed[1], None)


def test_a_handover_whose_date_cannot_be_read_is_not_this_sessions_and_is_named_when_alone():
    odd = message("h9", "yesterday")
    assert succession().handover([odd], "maestro", STARTED) == (None, odd)
    good = message("h1", "2026-10-18T09:38:00Z")
    assert succession().handover([odd, good], "maestro", STARTED) == (good, None)
    assert succession().handover([odd], "maestro", None) == (odd, None)


@pytest.mark.parametrize("stamp, when", [
    ("2026-10-18T07:00:00Z", STARTED), (None, None), ("not a time", None), ("", None),
])
def test_a_listed_sessions_start_is_read_as_a_time_or_not_known(stamp, when):
    assert succession().started_at({"started": stamp}) == when
    assert succession().started_at(None) is None


@pytest.mark.parametrize("date, words", [
    ("2026-10-18T09:38:00Z", "09:38Z"), ("2026-10-17T22:05:59Z", "22:05Z on 17 October"), ("yesterday", "at a time that cannot be read"),
])
def test_a_time_is_said_as_the_hour_and_minute_and_with_its_day_when_that_is_not_today(date, words):
    today = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=UTC)
    assert succession().said(date, today) == words
