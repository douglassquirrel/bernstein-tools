"""podium's strip: the question before a Shut down or a Restart also says the session's own status line and the jobs it holds on the server's
card (Request 116, part 2; PLAN.md Settled 238, open question 168), beside what runs under it (Request 104). Rows and words are invented."""

import re

import pytest
from test_podium_background import OFF, bg
from test_podium_now import alive
from test_podium_strip import strip
from test_podium_strip_actions import ask_text

SAID = "waiting for user: two proposals, and my yes to them"
CARD = [{"job": 241, "place": 0}, {"job": 244, "place": 2}]


def with_status(row, words=SAID, **more):
    return dict(row, reported=dict({"status": words, "set": "2026-10-18T09:20:00Z", "until": None}, **more))


def with_card(row, places=CARD):
    return dict(row, card_places=places)


@pytest.mark.parametrize("verb, word", [("stop", "Shut down"), ("restart", "Restart")])
def test_the_question_says_the_status_line_the_session_reported(verb, word):
    html = strip([with_status(bg("soups", OFF))])
    said = ask_text(html, "soups", verb)
    assert f"It reported: {SAID}" in said
    assert said.index("It reported:") < said.index("Nothing is running under it.") and said.endswith(f"{word} Cancel")


@pytest.mark.parametrize("verb", ["stop", "restart"])
def test_the_question_says_the_card_jobs_the_session_holds_as_the_projects_page_does(verb):
    said = ask_text(strip([with_card(alive("soups", status="busy"))]), "soups", verb)
    assert "It holds: job 241 on the card; job 244 2nd in the queue" in said


def test_the_status_line_and_the_card_jobs_and_what_runs_under_it_are_all_said_in_that_order():
    from test_podium_background import working
    said = ask_text(strip([with_card(with_status(bg("soups", working())))]), "soups", "stop")
    assert said.index("It reported:") < said.index("It holds:") < said.index("Running under it:")


@pytest.mark.parametrize("row", [alive("soups"), with_status(alive("soups"), words=""), with_status(alive("soups"), words="   "),
                                 dict(alive("soups"), reported=None), dict(alive("soups"), reported={"status": 7}),
                                 dict(alive("soups"), reported="waiting")])
def test_no_status_line_says_nothing_of_one(row):
    assert "It reported" not in ask_text(strip([row]), "soups", "stop")
    assert "It reported" in ask_text(strip([with_status(alive("soups"))]), "soups", "stop")      # the control


@pytest.mark.parametrize("places", [None, [], "job 3", [3], [{"job": 3}], [{"place": 0}], [{"job": "3", "place": 0}],
                                    [{"job": 3, "place": "0"}], [{"job": True, "place": 0}], [{"job": 3, "place": -1}], {"job": 3, "place": 0}])
def test_no_card_job_says_nothing_of_one(places):
    assert "It holds" not in ask_text(strip([with_card(alive("soups", status="busy"), places)]), "soups", "stop")
    assert "It holds" in ask_text(strip([with_card(alive("soups", status="busy"))]), "soups", "stop")      # the control


def test_a_card_job_that_is_not_understood_does_not_hide_the_ones_that_are():
    said = ask_text(strip([with_card(alive("soups"), [{"job": "x"}, {"job": 5, "place": 1}, 7])]), "soups", "stop")
    assert "It holds: job 5 1st in the queue" in said and "job x" not in said


def test_words_with_html_in_them_are_text_in_the_question_and_never_markup():
    odd = "<b>bold</b> & <script>alert(1)</script>"
    html = strip([with_status(alive("soups", status="busy"), words=odd)])
    assert "<script>" not in html and "<b>bold</b>" not in html
    assert f"It reported: {odd}" in ask_text(html, "soups", "stop")


def test_a_long_status_line_is_cut_to_a_few_hundred_characters():
    long = "word " * 200
    said = ask_text(strip([with_status(alive("soups"), words=long)]), "soups", "stop")
    line = re.search(r"It reported: (.*?)(?: Nothing is running| What is running| It holds|$)", said).group(1)
    assert len(line) <= 241 and line.endswith("…")


def test_a_status_line_over_several_lines_is_one_line_of_words():
    html = strip([with_status(alive("soups"), words="waiting for user:\n  which\tspoon\n")])
    assert '<p class="askrun">It reported: waiting for user: which spoon</p>' in html              # in the markup itself, not as a page would show it


def test_the_new_lines_are_in_the_hidden_question_and_nothing_else_of_the_entry_changes():
    html = strip([with_card(with_status(alive("soups", status="busy")))])
    entry = re.search(r'<li class="sl[^"]*" data-project="soups">(.*?)</li>', html, re.DOTALL).group(1)
    shown = entry.split('<div class="ask"')[0]
    assert "It reported" not in shown and "It holds" not in shown                       # not on the card itself
    assert entry.count("It reported") == 2 and entry.count("It holds") == 2             # in each of the two questions
    assert entry.count(" hidden>") == 2


def test_nothing_is_refused_for_what_is_said_the_buttons_are_as_they_were():
    html = strip([with_card(with_status(alive("soups", status="busy")))])
    assert 'class="askgo" data-verb="stop" data-project="soups">Shut down</button>' in html
    assert 'class="askgo" data-verb="restart" data-project="soups">Restart</button>' in html
