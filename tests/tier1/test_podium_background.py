"""podium's Now page and strip tell a session working in the background from one that uses tokens (Request 100, PLAN.md "Idle or working in
the background", slice 2, step 5): under Working, in a lighter form of its green, with the job's own description as text and how long, a job
that has stopped moving said so in words, and a session that needs him still first with its job in small. What conduct says (`live.working`)
is shown and nothing is worked out. Rows, descriptions and times are invented."""

import re

import pytest
from test_podium_colour import lum, palette, ratio
from test_podium_now import alive, groups, one, text, view, waits
from test_podium_strip import strip

XFAIL = pytest.mark.xfail(strict=True, reason="waiting for the code")
OFF = {"background": False, "kinds": [], "label": None, "seconds": None, "still_minutes": None, "stilled": False, "declared": None, "helpers": 0}


def working(**more):
    return dict(dict(OFF, background=True, kinds=["job"], label="tonight's seven items", seconds=5040), **more)


def bg(name, found=None, **more):
    """A row with a live session whose conduct says `live.working` is found."""
    made = alive(name, **more)
    return dict(made, live=dict(made["live"], working=found))


def said(html, name):
    return text(one(html, name))


# --- the group ---

@XFAIL
def test_an_idle_session_working_in_the_background_is_under_working_with_its_description_and_how_long():
    html = view([bg("a-bg", working())])
    assert groups(html) == {"working": ["a-bg"]}
    assert "in the background: tonight's seven items · 1 h 24 min" in said(html, "a-bg")
    assert 'class="sess g-working bg"' in html


@XFAIL
def test_sessions_using_tokens_come_before_those_working_in_the_background_whatever_their_order():
    html = view([bg("a-bg", working()), alive("b-busy", status="busy"), bg("c-bg", working())])
    assert groups(html) == {"working": ["b-busy", "a-bg", "c-bg"]}


def test_a_session_using_tokens_is_working_as_before_and_says_nothing_of_the_background():
    html = view([bg("a-busy", working(), status="busy")])
    assert 'class="sess g-working"' in html and "in the background" not in html


def test_a_session_not_working_in_the_background_is_idle_with_its_jobs_said_as_before():
    html = view([bg("a-idle", OFF, jobs={"count": 1, "seconds": 3600})])
    assert groups(html) == {"idle": ["a-idle"]} and "a job of its own for 1 h" in said(html, "a-idle")


def test_a_row_conduct_gave_no_working_for_is_idle_as_before():
    assert groups(view([bg("a-old", None)])) == {"idle": ["a-old"]}


# --- the words ---

@XFAIL
@pytest.mark.parametrize("found, words", [
    (working(label=None), "in the background: a job of its own · 1 h 24 min"),
    (dict(OFF, background=True, kinds=["helpers"], helpers=2), "in the background: 2 helper agents"),
    (dict(OFF, background=True, kinds=["helpers"], helpers=1), "in the background: a helper agent"),
    (dict(OFF, background=True, kinds=["server"]), "in the background: waiting on the server"),
    (dict(OFF, background=True, kinds=["card"]), "in the background: waiting for the card"),
    (dict(OFF, background=True, kinds=["declared"], label="the nightly run",
          declared={"what": "the nightly run", "until": "2026-10-18T11:00:00Z", "passed": False}),
     "in the background: the nightly run · until 11:00 UTC"),
    (dict(OFF, background=True, kinds=["declared"], declared={"what": "", "until": "2026-10-18T11:00:00Z", "passed": False}),
     "in the background: a declared end · until 11:00 UTC"),
])
def test_what_it_says_follows_what_it_is_working_at(found, words):
    assert words in said(view([bg("a-bg", found)]), "a-bg")


@XFAIL
def test_a_job_that_has_stopped_moving_says_so_in_words_from_the_limit_on():
    assert "has not moved for 12 min" in said(view([bg("a-bg", working(still_minutes=12, stilled=True))]), "a-bg")
    assert "not moved" not in said(view([bg("a-bg", working(still_minutes=3, stilled=False))]), "a-bg")
    assert "not moved" not in said(view([bg("a-bg", working())]), "a-bg")


@XFAIL
def test_a_session_that_still_counts_as_working_when_its_job_has_stopped_is_under_working():
    assert groups(view([bg("a-bg", working(still_minutes=12, stilled=True))])) == {"working": ["a-bg"]}


@XFAIL
def test_what_else_it_is_working_at_is_in_small():
    html = view([bg("a-bg", dict(working(), kinds=["job", "helpers", "server"], helpers=2))])
    assert "2 helper agents writing" in one(html, "a-bg") and "waits on the server" in one(html, "a-bg")


@XFAIL
def test_a_description_is_text_never_markup():
    html = view([bg("a-bg", working(label="<script>alert(1)</script> & <b>x</b>"))])
    assert "<script>" not in html and "&lt;script&gt;alert(1)&lt;/script&gt; &amp; &lt;b&gt;x&lt;/b&gt;" in html


@XFAIL
def test_a_declared_end_that_has_passed_is_said_and_the_session_is_idle():
    found = dict(OFF, declared={"what": "the nightly run", "until": "2026-10-18T09:30:00Z", "passed": True})
    html = view([bg("a-idle", found)])
    assert groups(html) == {"idle": ["a-idle"]} and "its declared end (09:30 UTC) has passed" in said(html, "a-idle")


# --- Needs you still first ---

@XFAIL
@pytest.mark.parametrize("kind, row", [
    ("needs", {"status": "waiting", "tool": "AskUserQuestion"}),
    ("needs", {"asked": True}),
    ("project", waits(["stews-tools"], words="waiting for stews-tools: a tool")),
])
def test_a_session_waiting_for_him_or_a_project_keeps_its_group_with_its_job_in_small(kind, row):
    html = view([bg("a-one", working(), **row)])
    assert list(groups(html)) == [kind]
    assert "in the background: tonight's seven items" in said(html, "a-one") and 'class="small"' in one(html, "a-one")


@XFAIL
def test_a_session_needing_him_is_counted_as_needing_him_and_not_as_working_in_the_background():
    html = view([bg("a-needs", working(), asked=True), bg("b-bg", working())])
    assert groups(html) == {"needs": ["a-needs"], "working": ["b-bg"]} and 'data-needs="1"' in html


# --- the strip ---

@XFAIL
def test_the_strip_says_it_in_its_words_and_the_time_apart():
    html = strip([bg("a-bg", working())])
    entry = re.search(r'<li class="sl g-working bg" data-project="a-bg">.*?</li>', html, re.DOTALL).group(0)
    assert re.search(r'<span class="words">in the background: tonight&#x27;s seven items</span><span class="when"> · 1 h 24 min</span>', entry)


@XFAIL
def test_the_strip_marks_a_still_job_in_its_words_too():
    entry = text(strip([bg("a-bg", working(still_minutes=12, stilled=True))]))
    assert "in the background: tonight's seven items · has not moved for 12 min" in entry


# --- the colour: a lighter form of working's green ---

@XFAIL
@pytest.mark.parametrize("dark", [False, True])
def test_the_background_green_is_lighter_than_working_s_and_its_words_stay_readable(dark):
    p = palette(dark)
    assert lum(p["--background-tint"]) > lum(p["--working-tint"]) and lum(p["--background-edge"]) > lum(p["--working-edge"])
    assert ratio(p["--background-tint"], p["--working-tint"]) >= 1.15 and ratio(p["--background-edge"], p["--working-edge"]) >= 1.5
    assert ratio(p["--ink"], p["--background-tint"]) >= 4.5


@XFAIL
def test_one_rule_gives_the_entry_on_both_pages_the_lighter_colours_and_the_heading_is_not_changed():
    from test_podium_colour import css
    rule = re.search(r"\.g-working\.bg \{([^}]*)\}", css()).group(1)
    assert "--g-tint: var(--background-tint)" in rule and "--g-edge: var(--background-edge)" in rule and "--g-head" not in rule
