"""podium's Needs you in the order Squirrel has agreed (PLAN.md, Request 140), on Now and on the strip: the order file's, bernstein first, the
longest wait first within one place; a Start whose session has not come; what only he can do marked; and when a status was set. All is invented."""

import re

import pytest
from test_podium_now import NOW, TOKEN, alive, one, text, waits, without

from bernstein import nowpage

FORM = "claude://code/new?folder=%2Fx&q=a%20%22b%22"
UNSET = "In order of the longest wait: no order file is set (NEEDS_ORDER)."


def order(*names, why=None):
    return {"names": list(names), "why": why}


def now(rows, **more):
    return nowpage.now_view(rows, NOW, token=TOKEN, **more)


def strip(rows, **more):
    return nowpage.strip_view(rows, NOW, token=TOKEN, **more)


def needs(html):
    (group,) = re.findall(r'<section class="grp" data-group="needs">(.*?)</section>', html, re.DOTALL) or [""]
    return re.findall(r'data-project="([^"]+)"', group)


def asked(name, since):
    return alive(name, asked=True, last=since)


def unopened(name="pies-tools", sent="2026-10-18T09:20:00Z", link=FORM):
    return dict(without(name), start_waiting={"sent": sent, "link": link})


OLD, MID, NEW = "2026-10-18T08:00:00Z", "2026-10-18T09:00:00Z", "2026-10-18T09:30:00Z"
BOTH = pytest.mark.parametrize("page", [now, strip])


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_the_files_order_comes_first_then_those_not_in_it_the_longest_wait_first(page):
    rows = [asked("x-late", NEW), asked("second", OLD), asked("first", NEW), asked("w-early", MID)]
    assert needs(page(rows, order=order("first", "nobody", "second"))) == ["first", "second", "w-early", "x-late"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_bernstein_is_first_whatever_the_file_says(page):
    rows = [asked("first", OLD), asked("bernstein", NEW)]
    assert needs(page(rows, order=order("first"))) == needs(page(rows, order=order("first", "bernstein"))) == ["bernstein", "first"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_a_name_twice_in_the_file_has_its_first_place(page):
    rows = [asked("a", OLD), asked("b", NEW)]
    assert needs(page(rows, order=order("b", "a", "b"))) == ["b", "a"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
@pytest.mark.parametrize("why", ["no order file is set (NEEDS_ORDER)", "the order file could not be read (No such file or directory)"])
def test_with_no_order_it_is_the_longest_wait_first_and_one_line_says_so(page, why):
    html = page([asked("late", NEW), asked("early", OLD)], order={"names": None, "why": why})
    assert needs(html) == ["early", "late"] and text(html).count(f"In order of the longest wait: {why}.") == 1


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_the_line_is_not_there_with_an_order_nor_where_nobody_waits(page):
    assert "In order of" not in page([asked("a", OLD)], order=order("a"))
    assert "In order of" not in page([alive("a")], order={"names": None, "why": "x"}) and needs(page([alive("a")], order=order())) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_the_other_groups_keep_their_order(page):
    rows = [alive("p-late", **waits(["x"], since=NEW)), alive("p-early", **waits(["x"], since=OLD))]
    html = page(rows, order=order("p-late", "p-early"))
    assert html.index('data-project="p-early"') < html.index('data-project="p-late"')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_a_start_whose_session_has_not_come_is_listed_marked_and_has_its_link(page):
    html = page([unopened(), asked("a", OLD)], order=order("pies-tools"))
    assert needs(html) == ["pies-tools", "a"] and "Needs you (2)" in text(html)
    entry = re.search(r'<li [^>]*data-project="pies-tools".*?</li>', html, re.DOTALL).group(0)
    assert "its Start waits for you to press send in the app's form" in text(entry).replace("&#x27;", "'")
    assert "only you" in text(entry) and "20 min" in text(entry) and 'href="claude://code/new?folder=%2Fx&amp;q=a%20%22b%22"' in entry


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_a_start_is_not_listed_once_the_session_is_up_or_where_none_waits(page):
    assert needs(page([dict(alive("pies-tools"), start_waiting={"sent": OLD, "link": FORM})], order=order())) == []
    assert needs(page([dict(without("pies-tools"), start_waiting=None), without("b")], order=order())) == []


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
@pytest.mark.parametrize("odd", ["x", [], {"sent": None, "link": None}, {"sent": "x", "link": 5}])
def test_a_start_waiting_of_another_shape_breaks_nothing(page, odd):
    html = page([dict(without("pies-tools"), start_waiting=odd), asked("a", OLD)], order=order())
    assert "a" in needs(html) and "None" not in text(html)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("link", ["javascript:alert(1)", "https://x.test/", None])
def test_a_link_that_is_not_the_apps_own_is_not_made_one(link):
    for page in (now, strip):
        html = page([unopened(link=link)], order=order())
        assert needs(html) == ["pies-tools"] and "x.test" not in html and "alert" not in html


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_a_session_at_an_approval_or_question_box_is_marked_and_nothing_is_guessed_from_words(page):
    rows = [alive("a-box", status="waiting", tool="Bash"), alive("b-question", status="waiting", tool="AskUserQuestion"),
            asked("c-asked", OLD), alive("d-says", **waits(["user"], words="waiting for user: approve the install, only you can"))]
    html = page(rows, order=order())
    marked = [name for name in needs(html)
              if '<span class="only">only you</span>' in re.search(rf'<li [^>]*data-project="{name}".*?</li>', html, re.DOTALL).group(0)]
    assert sorted(marked) == ["a-box", "b-question"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_a_status_s_words_say_when_it_was_set(page):
    html = page([alive("a", **waits(["user"]))], order=order())
    assert "which spoon · 30 min · said at 09:10Z" in text(html).replace(" ·", " ·").replace("  ", " ")
    older = page([alive("a", **waits(["user"], since="2026-10-17T22:05:00Z"))], order=order())
    assert "said at 22:05Z on 17 October" in text(older)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@BOTH
def test_words_that_are_not_a_status_s_and_a_status_with_no_time_say_none(page):
    assert "said at" not in page([asked("a", OLD)], order=order())
    odd = alive("a", **waits(["user"]))
    odd["reported"] = dict(odd["reported"], set=None)
    assert "said at" not in page([odd], order=order()) and "None" not in text(page([odd], order=order()))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_tabs_count_has_the_starts_too():
    rows = [unopened(), asked("a", OLD), alive("b")]
    assert nowpage.needs_count(rows, NOW) == 2
    assert 'data-needs="2"' in now(rows, order=order()) and 'data-needs="2"' in strip(rows, order=order())


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_names_and_words_are_escaped():
    html = now([unopened(name="<b>x"), alive("a", **waits(["user"], words="waiting for user: <i>"))], order={"names": None, "why": "<u>"})
    assert "<b>x" not in html and "<i>" not in html and "<u>" not in html
    assert one(now([asked("a", OLD)]), "a")
