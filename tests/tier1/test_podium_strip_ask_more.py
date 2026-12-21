"""podium's strip: the question before a Shut down or a Restart also says the session's own status line and the card job it holds
(Request 116, part 2; PLAN.md Settled 238, open question 168), beside what runs under it (Request 104). Rows and words are invented."""

import html as markup
import re

import pytest
from test_podium_background import OFF, bg, working
from test_podium_now import alive
from test_podium_strip import strip
from test_podium_strip_actions import ask_text

WAITING = pytest.mark.xfail(strict=True, reason="waiting for the code")
SAID = "waiting for user: two proposals, and my yes to them"
DOING = {"words": "writing the tests of conduct cancel", "reported": None, "task": None, "step": None, "of": None, "step_words": None,
         "call": None}


def with_status(row, words=SAID, **more):
    return dict(row, reported=dict({"status": words, "set": "2026-10-18T09:20:00Z", "until": None}, **more))


def with_job(row, doing=DOING):
    return dict(row, live=dict(row["live"], doing=doing))


@WAITING
@pytest.mark.parametrize("verb, word", [("stop", "Shut down"), ("restart", "Restart")])
def test_the_question_says_the_status_line_the_session_reported(verb, word):
    html = strip([with_status(bg("soups", OFF))])
    said = ask_text(html, "soups", verb)
    assert f"It reported: {SAID}" in said
    assert said.index("It reported:") < said.index("Nothing is running under it.") and said.endswith(f"{word} Cancel")


@WAITING
@pytest.mark.parametrize("verb", ["stop", "restart"])
def test_the_question_says_the_card_job_the_session_holds(verb):
    html = strip([with_job(alive("soups", status="busy"))])
    assert "It holds: writing the tests of conduct cancel" in ask_text(html, "soups", verb)


@WAITING
def test_the_status_line_and_the_job_and_what_runs_under_it_are_all_said_in_that_order():
    html = strip([with_job(with_status(bg("soups", working())))])
    said = ask_text(html, "soups", "stop")
    assert said.index("It reported:") < said.index("It holds:") < said.index("Running under it:")


@WAITING
@pytest.mark.parametrize("row", [alive("soups"), with_status(alive("soups"), words=""), with_status(alive("soups"), words="   "),
                                 dict(alive("soups"), reported=None), dict(alive("soups"), reported={"status": 7}),
                                 dict(alive("soups"), reported="waiting")])
def test_no_status_line_says_nothing_of_one(row):
    assert "It reported" not in ask_text(strip([row]), "soups", "stop")
    assert "It reported" in ask_text(strip([with_status(alive("soups"))]), "soups", "stop")      # the control


@WAITING
@pytest.mark.parametrize("doing", [None, {}, {"words": ""}, {"words": 7}, "writing"])
def test_no_job_says_nothing_of_one(doing):
    assert "It holds" not in ask_text(strip([with_job(alive("soups", status="busy"), doing)]), "soups", "stop")
    assert "It holds" in ask_text(strip([with_job(alive("soups", status="busy"))]), "soups", "stop")      # the control


@WAITING
def test_words_with_html_in_them_are_text_in_the_question_and_never_markup():
    odd = "<b>bold</b> & <script>alert(1)</script>"
    html = strip([with_job(with_status(alive("soups", status="busy"), words=odd), dict(DOING, words=odd))])
    assert "<script>" not in html and "<b>bold</b>" not in html
    said = ask_text(html, "soups", "stop")
    assert f"It reported: {odd}" in said and f"It holds: {odd}" in said


@WAITING
def test_a_long_status_line_is_cut_to_a_few_hundred_characters_and_the_whole_is_not_lost_for_good():
    long = "word " * 200
    said = ask_text(strip([with_status(alive("soups"), words=long)]), "soups", "stop")
    line = re.search(r"It reported: (.*?)(?: Nothing is running| It holds|$)", said).group(1)
    assert len(line) <= 241 and line.endswith("…")


@WAITING
def test_the_new_lines_are_in_the_hidden_question_and_nothing_else_of_the_entry_changes():
    html = strip([with_job(with_status(alive("soups", status="busy")))])
    entry = re.search(r'<li class="sl[^"]*" data-project="soups">(.*?)</li>', html, re.DOTALL).group(1)
    shown = entry.split('<div class="ask"')[0]
    assert "It reported" not in shown and "It holds" not in shown                       # not on the card itself
    assert entry.count("It reported") == 2 and entry.count("It holds") == 2             # in each of the two questions
    assert markup.unescape(entry).count('hidden>') >= 2


def test_nothing_is_refused_for_what_is_said_the_buttons_are_as_they_were():
    html = strip([with_job(with_status(alive("soups", status="busy")))])
    assert 'class="askgo" data-verb="stop" data-project="soups">Shut down</button>' in html
    assert 'class="askgo" data-verb="restart" data-project="soups">Restart</button>' in html
