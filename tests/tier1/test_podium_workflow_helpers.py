"""podium's Now page and strip say how many of a session's helper agents are a workflow's (Request 125, PLAN.md "A workflow's helpers count
as work"): "in the background: 2 helper agents, 1 of them in a workflow", "a helper agent, in a workflow" for one, as before where none
is, and the same in small beside a job. What conduct says (`live.working`) is shown and nothing is worked out. Rows are invented."""

import html as markup

import pytest
from test_podium_background import OFF, bg, said, working
from test_podium_now import one, text, view
from test_podium_strip import strip
from test_podium_strip_actions import ask_text


def helping(helpers, workflow):
    return dict(OFF, background=True, kinds=["helpers"], helpers=helpers, workflow_helpers=workflow)


@pytest.mark.parametrize("helpers, workflow, words", [
    (2, 1, "in the background: 2 helper agents, 1 of them in a workflow"),
    (3, 3, "in the background: 3 helper agents, 3 of them in a workflow"),
    (1, 1, "in the background: a helper agent, in a workflow"),
])
def test_the_now_page_says_how_many_are_a_workflow_s(helpers, workflow, words):
    assert words in said(view([bg("a-bg", helping(helpers, workflow))]), "a-bg")


@pytest.mark.parametrize("found", [helping(2, 0), dict(OFF, background=True, kinds=["helpers"], helpers=2)])
def test_with_none_in_a_workflow_or_no_count_it_says_what_it_said(found):
    words = said(view([bg("a-bg", found)]), "a-bg")
    assert "in the background: 2 helper agents" in words and "workflow" not in words


def test_the_strip_says_it_too():
    entry = markup.unescape(text(strip([bg("a-bg", helping(2, 1))])))
    assert "in the background: 2 helper agents, 1 of them in a workflow" in entry


def test_beside_a_job_it_is_said_in_small():
    html = view([bg("a-bg", dict(working(), kinds=["job", "helpers"], helpers=2, workflow_helpers=1))])
    assert "2 helper agents writing, 1 of them in a workflow" in markup.unescape(one(html, "a-bg"))


def test_one_beside_a_job_in_a_workflow_is_said_in_small_in_the_singular():
    html = view([bg("a-bg", dict(working(), kinds=["job", "helpers"], helpers=1, workflow_helpers=1))])
    assert "a helper agent writing, in a workflow" in markup.unescape(one(html, "a-bg"))


@pytest.mark.parametrize("bad", [None, "1", -1, True, 1.5])
def test_a_count_that_is_not_a_count_is_passed_over(bad):
    words = said(view([bg("a-bg", dict(helping(2, 0), workflow_helpers=bad))]), "a-bg")
    assert "in the background: 2 helper agents" in words and "workflow" not in words


def test_the_strip_s_question_before_a_shut_down_says_it_too():
    html = strip([bg("soups", helping(2, 1))])
    assert "Running under it: 2 helper agents, 1 of them in a workflow. Shutting down ends them." in ask_text(html, "soups", "stop")
