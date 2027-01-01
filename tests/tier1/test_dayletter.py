"""The day's letter of conduct check (Request 164; PLAN.md, "Request 164"): which time of day is set, when what is kept goes, and what the letter says.
Pure: every project, session and figure is invented."""

import datetime

import pytest

UTC = datetime.timezone.utc


def at(text):
    return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)


def one(seen="2026-10-18T09:40:00Z", project="soups-tools", what="started over budget", words="start-up 112,500 of 90,000 tokens, OVER."):
    return {"project": project, "session": f"{project} 0", "what": what, "words": words, "seen": seen}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("value", "hour", "minute"), [("06:00Z", 6, 0), ("06:00", 6, 0), ("00:00Z", 0, 0), ("23:59Z", 23, 59)])
def test_a_time_of_day_is_read_with_its_z_or_without(value, hour, minute):
    from bernstein import dayletter
    assert dayletter.time_of(value) == (datetime.time(hour, minute), None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_nothing_set_is_no_time_and_no_fault():
    from bernstein import dayletter
    assert dayletter.time_of("") == (None, None)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("value", ["25:00", "24:00Z", "06:60", "6:00", "0600", "06:00 BST", "06:00z", "six", "٠٦:٠٠", "2026-10-18T06:00Z", "06:00Z\n"])
def test_what_is_no_time_of_day_is_said_with_what_becomes_of_the_letters(value):
    from bernstein import dayletter
    assert dayletter.time_of(value) == (None, (f"CHECK_LETTER is {value}, which is no time of day in UTC, such as 06:00Z: what would wait for the day's "
                                               "letter goes at once"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("seen", "goes"), [
    ("2026-10-18T09:40:00Z", "2026-10-19T06:00:00Z"), ("2026-10-18T05:59:59Z", "2026-10-18T06:00:00Z"),
    ("2026-10-18T06:00:00Z", "2026-10-19T06:00:00Z"), ("2026-12-31T06:01:00Z", "2027-01-01T06:00:00Z")])
def test_what_is_kept_goes_at_the_first_set_time_after_it_was_seen(seen, goes):
    from bernstein import dayletter
    assert dayletter.goes([one(seen)], datetime.time(6, 0)) == at(goes)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_oldest_kept_says_when_the_letter_goes():
    from bernstein import dayletter
    kept = [one("2026-10-18T09:40:00Z"), one("2026-10-17T23:00:00Z"), one("2026-10-18T10:00:00Z")]
    assert dayletter.goes(kept, datetime.time(6, 0)) == at("2026-10-18T06:00:00Z")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("now", "due"), [("2026-10-19T05:59:59Z", False), ("2026-10-19T06:00:00Z", True), ("2026-10-21T17:00:00Z", True)])
def test_it_is_due_from_the_set_time_on_however_late_the_look(now, due):
    from bernstein import dayletter
    assert dayletter.due([one()], datetime.time(6, 0), at(now)) is due


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_nothing_kept_none_is_due_and_with_no_time_set_what_is_kept_is_due_at_once():
    from bernstein import dayletter
    assert dayletter.due([], datetime.time(6, 0), at("2026-10-19T06:00:00Z")) is False
    assert dayletter.due([], None, at("2026-10-19T06:00:00Z")) is False
    assert dayletter.due([one()], None, at("2026-10-18T09:40:00Z")) is True


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_letter_has_each_with_its_time_its_session_and_its_figures():
    from bernstein import dayletter
    kept = [one(), one("2026-10-18T11:05:00Z", "stews-tools", "is growing fast", "6,100 tokens a reply."), one("2026-10-18T12:00:00Z", "pies-tools")]
    assert dayletter.message(kept, at("2026-10-19T06:00:00Z")) == ("The day's letter: 2 started over budget, 1 growing fast", (
        "From conduct check, 2026-10-19T06:00Z. Nothing was done to any session.\n\n"
        '- seen 2026-10-18T09:40Z: soups-tools, session "soups-tools 0", started over budget: start-up 112,500 of 90,000 tokens, OVER.\n'
        '- seen 2026-10-18T11:05Z: stews-tools, session "stews-tools 0", is growing fast: 6,100 tokens a reply.\n'
        '- seen 2026-10-18T12:00Z: pies-tools, session "pies-tools 0", started over budget: start-up 112,500 of 90,000 tokens, OVER.\n\n'
        "Each is said once. `conduct startup PROJECT` and `conduct growth PROJECT` say all that a project's newest session read.\n"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_subject_names_only_what_there_is():
    from bernstein import dayletter
    assert dayletter.message([one(what="is growing fast")], at("2026-10-19T06:00:00Z"))[0] == "The day's letter: 1 growing fast"


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("odd", [7, {}, [7], [{}], [dict(one(), seen="then")], [dict(one(), words=None)], [dict(one(), project=7)], [dict(one(), what="is gone")],
                                 [dict(one(), session=None)]])
def test_what_is_not_of_the_shape_is_refused(odd):
    from bernstein import dayletter
    with pytest.raises((KeyError, TypeError, ValueError)):
        dayletter.check(odd)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_what_is_of_the_shape_passes():
    from bernstein import dayletter
    dayletter.check([])
    dayletter.check([one(), one(what="is growing fast")])
