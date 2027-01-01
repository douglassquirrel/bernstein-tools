"""How full a session's context window is, and when bernstein is told (Request 158; PLAN.md, "Request 158"): the levels, what is said again, and what
is kept from one look to the next. Pure: every figure is invented."""

import datetime

import pytest

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)


def at(minutes):
    return NOW + datetime.timedelta(minutes=minutes)


def said_at(looks, warn=60):
    """The looks, each (minutes, percentage or None), at which something is said, with what: a level, or "lost". Each mail goes."""
    from bernstein import filling
    entry, said = None, []
    for minutes, percent in looks:
        entry = filling.seen(entry, percent, at(minutes), gap=False)
        due = filling.due(entry, percent, warn, at(minutes))
        if due:
            said.append((minutes, due))
            entry = filling.told(entry, percent, at(minutes))
    return said


@pytest.mark.parametrize(("percent", "warn", "level"), [
    (59, 60, None), (60, 60, 60), (69, 60, 60), (70, 60, 70), (81, 60, 80), (99, 60, 90), (100, 60, 90), (104, 60, 90),
    (74, 65, 65), (75, 65, 75), (96, 65, 95), (99, 100, None), (100, 100, 100), (0, 1, None)])
def test_the_levels_are_the_warning_and_each_ten_above_it(percent, warn, level):
    from bernstein import filling
    assert filling.level(percent, warn) == level


def test_each_level_is_said_once():
    looks = [(0, 59), (1, 60), (2, 60), (3, 69), (4, 70), (5, 71), (6, 81), (7, 82), (8, 90)]
    assert said_at(looks) == [(1, 60), (4, 70), (6, 80), (8, 90)]


def test_a_jump_says_the_highest_level_reached_and_no_other():
    assert said_at([(0, 58), (1, 81), (2, 81)]) == [(1, 80)]


def test_from_80_it_is_said_again_every_30_minutes_and_under_it_never():
    assert said_at([(n, 80) for n in range(61)]) == [(0, 80), (30, 80), (60, 80)]
    assert said_at([(n, 79) for n in range(61)]) == [(0, 70)]


def test_a_level_reached_between_two_of_those_begins_the_30_minutes_again():
    assert said_at([(0, 85), (20, 90), (30, 91), (49, 91), (50, 91)]) == [(0, 80), (20, 90), (50, 90)]


def test_80_is_said_though_the_levels_do_not_fall_on_it_and_no_level_under_the_warning_is():
    assert said_at([(0, 75), (1, 79), (2, 80), (3, 80), (4, 85)], warn=65) == [(0, 75), (2, 75), (4, 85)]
    assert said_at([(0, 82), (40, 84), (41, 85)], warn=85) == [(41, 85)]


def test_after_a_compaction_the_levels_are_said_again_as_it_climbs():
    assert said_at([(0, 90), (1, 20), (2, 59), (3, 60), (4, 70), (5, 80)]) == [(0, 90), (3, 60), (4, 70), (5, 80)]
    assert said_at([(0, 85), (1, 62), (2, 70)]) == [(0, 80), (2, 70)]


def test_a_level_that_a_compaction_falls_just_under_is_said_again():
    assert said_at([(0, 85), (1, 57), (2, 60), (3, 64), (4, 70)]) == [(0, 80), (2, 60), (4, 70)]


OLD, NEW = {"id": "old"}, {"id": "new"}


def windows_counted(there, since):
    from bernstein import filling
    began = [(session, None if minutes is None else at(minutes), watching) for session, minutes, watching in there]
    return filling.counted(began, None if since is None else at(since))


@pytest.mark.parametrize(("there", "since", "counted"), [
    ([(OLD, 0)], None, [OLD]), ([(OLD, 0)], 5, [OLD]),
    ([(OLD, 0), (NEW, 10)], 11, [NEW]), ([(OLD, 0), (NEW, 10)], 10, [NEW]), ([(NEW, 10), (OLD, 0)], 11, [NEW]),
    ([(OLD, 0), (NEW, 10)], None, [NEW]),
    ([(OLD, 0), (NEW, 10)], 9, [OLD, NEW]), ([(OLD, None), (NEW, 10)], 11, [OLD, NEW]), ([(OLD, 0), (NEW, None)], 11, [OLD, NEW])])
def test_an_older_session_that_watches_no_mail_counts_only_where_the_mail_duty_is_from_before_the_newer_began(there, since, counted):
    assert windows_counted([(session, minutes, False) for session, minutes in there], since) == counted


@pytest.mark.parametrize(("watching", "counted"), [(True, [OLD, NEW]), (None, [OLD, NEW]), (False, [NEW])])
def test_an_older_session_counts_too_where_it_watches_the_mail_or_that_is_not_known(watching, counted):
    for of_the_newer in (True, False, None):
        assert windows_counted([(OLD, 0, watching), (NEW, 10, of_the_newer)], 11) == counted


def test_of_no_session_none_counts():
    assert windows_counted([], 5) == []


def test_all_that_began_last_in_the_same_second_count():
    third = {"id": "third"}
    assert windows_counted([(OLD, 10, False), (NEW, 10, False)], 11) == [OLD, NEW]
    assert windows_counted([(third, 0, False), (OLD, 10, False), (NEW, 10, False)], 11) == [OLD, NEW]


def test_a_dip_of_five_points_says_no_level_twice():
    assert said_at([(0, 70), (1, 65), (2, 70), (3, 80), (4, 79), (5, 80), (6, 75), (7, 80)]) == [(0, 70), (3, 80)]
    assert said_at([(0, 70), (1, 64), (2, 70)]) == [(0, 70), (2, 70)]


def test_a_figure_not_known_for_10_minutes_is_said_once_for_as_long_as_it_lasts():
    assert said_at([(n, None) for n in range(40)]) == [(10, "lost")]
    assert said_at([(0, None), (9, None), (10, 30), (11, None), (20, None), (21, None)]) == [(21, "lost")]


def test_a_level_said_stands_while_the_figure_is_not_known():
    assert said_at([(0, 71), (1, None), (2, 72), (3, None), (4, 80)]) == [(0, 70), (4, 80)]


def test_after_a_gap_the_10_minutes_begin_again_but_what_was_said_stays_said():
    from bernstein import filling
    before = filling.seen(None, None, at(0), gap=False)
    assert filling.due(filling.seen(before, None, at(60), gap=False), None, 60, at(60)) == "lost"
    after = filling.seen(before, None, at(60), gap=True)
    assert filling.due(after, None, 60, at(60)) is None and filling.due(after, None, 60, at(70)) == "lost"
    told = filling.told(before, None, at(10))
    assert filling.due(filling.seen(told, None, at(90), gap=True), None, 60, at(120)) is None


@pytest.mark.parametrize(("grown", "words"), [
    ({"rate": 6_100, "replies": 50, "why": None}, "it grows by 6,100 tokens a reply over its last 50"),
    ({"rate": 0, "replies": 50, "why": None}, "it has not grown over its last 50 replies"),
    ({"rate": -20, "replies": 50, "why": None}, "it has not grown over its last 50 replies"),
    ({"rate": None, "replies": 12, "why": "12 replies since its start-up, of 50"}, "how fast it grows is not known (12 replies since its start-up, of 50)"),
    (None, "how fast it grows is not known (its transcript cannot be read)")])
def test_how_fast_it_grows_in_words(grown, words):
    from bernstein import filling
    assert filling.growth_words(grown) == words


@pytest.mark.parametrize(("doing", "since", "words"), [
    ("idle", "2026-10-18T09:12:00Z", "idle since 09:12Z"), ("busy", "2026-10-17T22:01:00Z", "busy since 22:01Z on 17 October"),
    ("at a question to Squirrel", "2026-10-18T09:12:00Z", "at a question to Squirrel since 09:12Z"),
    ("idle", None, "idle, since when is not known")])
def test_what_it_is_doing_and_since_when_in_words(doing, since, words):
    from bernstein import filling
    assert filling.doing_words(doing, since, NOW) == words


@pytest.mark.parametrize(("percents", "words"), [([], ""), ([63], ", 63%"), ([None], ", window not known"), ([63, 12], ", 63% and 12%"),
                                                 ([63, None], ", 63% and window not known")])
def test_what_a_project_s_line_ends_with(percents, words):
    from bernstein import filling
    assert filling.line_words([{"session": "x", "percent": percent} for percent in percents]) == words


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize(("percent", "warn", "due"), [(60, 60, None), (69, 60, None), (70, 60, 70), (82, 60, 80), (75, 75, None), (79, 75, None), (80, 75, 75),
                                                      (85, 85, 85), (72, 70, None)])
def test_a_busy_session_is_said_from_the_second_level_on_and_always_from_80(percent, warn, due):
    from bernstein import filling
    entry = filling.seen(None, percent, at(0), gap=False)
    assert filling.due(entry, percent, warn, at(0), busy=True) == due


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_busy_session_whose_figure_is_not_known_is_said_as_before():
    from bernstein import filling
    entry = filling.seen(None, None, at(0), gap=False)
    assert filling.due(entry, None, 60, at(10), busy=True) == "lost"
