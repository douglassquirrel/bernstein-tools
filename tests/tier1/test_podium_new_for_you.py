"""podium's fifth state, "New for you", and Needs you taking the app's own word (Request 102, PLAN.md "`podium`'s fifth state, New for you, and
the app's own word on who is blocked"): an idle session whose newest real reply is later than the last time he opened it, directly under
Needs you; and a session the app says is blocked on him. The facts come from the app's record as conduct gives them (`session.focused`,
`session.summary`). Rows and words are invented. Where the record is missing, or has no `focused` key, everything is as it was."""

import re

import pytest
from test_podium_colour import css, lum, palette, ratio
from test_podium_now import LINK, alive, groups, one, text, view, waits
from test_podium_strip import entry, strip

REPLY = "2026-10-18T09:28:00Z"            # alive()'s last real reply, 12 minutes before NOW
BEFORE, AFTER = "2026-10-18T09:00:00Z", "2026-10-18T09:30:00Z"


def summary(category="completed", detail="Answered the spoon question", needs_action="", asks_user=False, newest=True):
    return {"category": category, "detail": detail, "needs_action": needs_action, "asks_user": asks_user, "newest": newest}


def app(focused=BEFORE, found="none"):
    """The `session` of a row as conduct gives it, with what Request 102 adds."""
    return {"link": LINK, "last_activity": REPLY, "focused": focused, "summary": summary() if found == "none" else found}


def row(name="soups-tools", focused=BEFORE, found="none", **more):
    return alive(name, session=app(focused, found), **more)


# --- New for you ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_an_idle_session_whose_newest_reply_is_after_the_last_time_he_opened_it_is_new_for_him():
    html = view([row()])
    assert groups(html) == {"new": ["soups-tools"]} and "New for you (1)" in text(html)
    assert re.findall(r'<section class="grp" data-group="(\w+)">', strip([row()])) == ["new"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_comes_directly_under_needs_you_and_before_the_other_groups():
    rows = [row("e-idle", focused=AFTER), row("f-new"), alive("a-asked", asked=True), alive("c-busy", status="busy"),
            alive("d-project", **waits(["x-tools"], words="waiting for x-tools: y"))]
    assert list(groups(view(rows))) == ["needs", "new", "project", "working", "idle"]
    assert re.findall(r'<section class="grp" data-group="(\w+)">', strip(rows)) == ["needs", "new", "project", "working", "idle"]


@pytest.mark.parametrize("focused", [AFTER, REPLY, "2026-10-18T09:39:00Z"])
def test_opening_it_at_or_after_the_reply_clears_it_it_is_idle_again(focused):
    assert list(groups(view([row(focused=focused)]))) == ["idle"]
    assert re.findall(r'data-group="(\w+)"', strip([row(focused=focused)])) == ["idle"]


@pytest.mark.parametrize("focused", [None, "yesterday", 5])
def test_where_the_time_of_opening_is_not_known_nothing_is_guessed_and_it_is_idle(focused):
    assert list(groups(view([row(focused=focused)]))) == ["idle"]


def test_a_row_whose_record_has_no_focused_key_or_no_record_at_all_is_as_it_was():
    old = alive("soups-tools", session={"link": LINK, "last_activity": REPLY})
    none = alive("soups-tools", session=None)
    for one_row in (old, none):
        assert list(groups(view([one_row]))) == ["idle"]


def test_with_no_real_reply_yet_there_is_nothing_new():
    assert list(groups(view([row(last=None)]))) == ["idle"]


@pytest.mark.parametrize("make, group", [
    (lambda: row(status="busy"), "working"), (lambda: row(status="waiting", tool="AskUserQuestion"), "needs"),
    (lambda: row(asked=True), "needs"),
    (lambda: row(**waits(["x-tools"], words="waiting for x-tools: y")), "project")])
def test_only_an_idle_session_that_wants_nothing_of_him_and_waits_for_no_one_is_new(make, group):
    assert list(groups(view([make()]))) == [group]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_its_words_are_the_apps_own_few_words_and_how_long_ago_the_reply_was():
    html = view([row()])
    assert "Answered the spoon question · 12 min" in text(one(html, "soups-tools"))
    assert text(entry(strip([row()]), "soups-tools")) == "soups-tools Answered the spoon question · 12 min"


@pytest.mark.parametrize("found", [None, summary(newest=False), summary(detail=""), summary(category="unheard_of", detail="")])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_without_the_apps_words_about_the_newest_reply_it_says_it_has_a_reply_for_him(found):
    assert "has a reply for you · 12 min" in text(one(view([row(found=found)]), "soups-tools"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_words_are_text_never_markup_and_a_long_word_wraps():
    html = view([row(found=summary(detail='<b onclick="x()">bold</b> ' + "w" * 120))])
    assert "<b" not in one(html, "soups-tools") and "&lt;b onclick" in html
    assert "overflow-wrap: anywhere" in css()


# --- the tab's title counts Needs you alone ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_tabs_count_is_those_who_need_him_and_not_those_with_something_new():
    html = view([row("a-new"), row("b-asked", found=summary(asks_user=True, category="blocked", needs_action="Say yes")),
                 alive("c-idle")])
    assert 'data-needs="1"' in html and "New for you (1)" in text(html) and "Needs you (1)" in text(html)
    assert 'data-needs="1"' in strip([row("a-new"), row("b-asked", found=summary(asks_user=True, needs_action="x"))])


# --- Needs you takes the app's word ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_the_app_says_asks_him_is_in_needs_you_with_what_is_wanted_in_its_words():
    html = view([row(found=summary(category="blocked", detail="Two proposals put", needs_action="Say yes to each", asks_user=True))])
    assert list(groups(html)) == ["needs"] and "Say yes to each" in text(one(html, "soups-tools"))
    assert text(entry(strip([row(found=summary(asks_user=True, needs_action="Say yes to each"))]), "soups-tools")).startswith(
        "soups-tools Say yes to each · ")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_blocked_with_something_needed_is_enough_without_asks_user():
    html = view([row(found=summary(category="blocked", needs_action="Pick a spoon"))])
    assert list(groups(html)) == ["needs"] and "Pick a spoon" in text(html)


@pytest.mark.parametrize("found", [summary(category="blocked", needs_action=""), summary(category="completed", needs_action="Pick one"),
                                   summary(category="review_ready", needs_action="Look"), summary(category="something_new")])
def test_blocked_with_nothing_needed_or_another_category_does_not_make_it_need_him(found):
    assert "needs" not in groups(view([row(found=found)]))


def test_a_summary_about_an_older_reply_is_never_used_for_needs_you():
    html = view([row(found=summary(category="blocked", needs_action="Say yes", asks_user=True, newest=False))])
    assert "needs" not in groups(html)


def test_the_session_s_own_status_words_come_before_the_apps():
    html = view([row(found=summary(asks_user=True, needs_action="the app's words"), **waits(["user"], words="waiting for user: which spoon"))])
    assert list(groups(html)) == ["needs"]
    assert "which spoon" in text(one(html, "soups-tools")) and "the app's words" not in text(html)


def test_a_session_that_says_it_waits_for_a_project_stays_where_it_is():
    html = view([row(found=summary(asks_user=True, needs_action="Say yes"), **waits(["x-tools"], words="waiting for x-tools: y"))])
    assert list(groups(html)) == ["project"]


def test_a_busy_session_stays_working_whatever_the_app_says():
    assert list(groups(view([row(status="busy", found=summary(asks_user=True, needs_action="Say yes"))]))) == ["working"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_needs_you_session_is_never_also_new_for_you():
    html = view([row(found=summary(asks_user=True, needs_action="Say yes"))])
    assert groups(html) == {"needs": ["soups-tools"]}


# --- the colour: warm like Needs you, lighter and quieter ---

def spread(colour):
    channels = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    return (max(channels) - min(channels)) / max(channels)


@pytest.mark.parametrize("dark", [False, True])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_new_colour_is_of_the_warm_family_and_quieter_than_needs_you(dark):
    p = palette(dark)
    for part in ("tint", "edge", "head"):
        red, green, blue = [int(p[f"--new-{part}"][i:i + 2], 16) for i in (1, 3, 5)]
        assert red >= green >= blue, part
    assert spread(p["--new-tint"]) < spread(p["--needs-tint"]) and spread(p["--new-edge"]) < spread(p["--needs-edge"])


@pytest.mark.parametrize("dark", [False, True])
@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_new_colour_is_told_from_the_other_four_and_its_words_are_as_readable(dark):
    p = palette(dark)
    for other in ("needs", "project", "working", "idle"):
        assert p["--new-edge"] != p[f"--{other}-edge"] and p["--new-tint"] != p[f"--{other}-tint"]
    assert ratio(p["--new-tint"], p["--needs-tint"]) >= 1.05 and ratio(p["--new-edge"], p["--needs-edge"]) >= 1.3
    assert ratio(p["--ink"], p["--new-tint"]) >= 7 and ratio(p["--muted-on"], p["--new-tint"]) >= 4.5
    assert ratio(p["--link-on"], p["--new-tint"]) >= 4.5 and ratio(p["--new-head"], p["--bg"]) >= 4.5
    assert lum(p["--new-tint"]) != lum(p["--idle-tint"])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_rule_gives_the_new_class_its_colours_on_both_pages_and_its_heading():
    text_ = css()
    rule = re.search(r"\.g-new \{([^}]*)\}", text_).group(1)
    assert "--g-tint: var(--new-tint)" in rule and "--g-edge: var(--new-edge)" in rule and "--g-head: var(--new-head)" in rule
    assert re.search(r"h2\.g-new \{ color: var\(--g-head\); \}", text_)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_each_state_is_told_by_its_heading_and_words_and_not_by_colour_alone():
    rows = [alive("a", asked=True), row("b"), alive("c", **waits(["x-tools"], words="waiting for x-tools: y")),
            alive("d", status="busy"), alive("e")]
    assert re.findall(r"<h2[^>]*>([^<]+)</h2>", view(rows)) == ["Needs you (1)", "New for you (1)", "Waiting on a project (1)",
                                                                  "Working (1)", "Idle (1)"]
    assert re.findall(r'<h2 class="g-(\w+)">', strip(rows)) == ["needs", "new", "project", "working", "idle"]
