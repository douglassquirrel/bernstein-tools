"""Models and efforts in their order, and what a session runs on beside what was asked (PLAN.md, "`conduct restart` for a conductor
names the model and effort", Request 135; podium's "lower than asked" is the same rule). Pure functions."""

import pytest


def ranks():
    from bernstein import ranks
    return ranks


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("model, effort, asked, lower", [
    ("claude-fable-5-2", "high", ("fable", "high"), False),
    ("claude-opus-5-6", "high", ("fable", "high"), True),
    ("claude-fable-5-2", "medium", ("fable", "high"), True),
    ("claude-fable-5-2", "max", ("opus", "xhigh"), False),                 # better than asked, both
    ("claude-sonnet-5-6", "max", ("opus", "low"), True),                    # one better, one lower
    ("claude-opus-5-6[1m]", "xhigh", ("opus", "xhigh"), False),
    ("some-new-model", "high", ("fable", "high"), False),                    # none of the four words: never marked for its model
    ("some-new-model", "low", ("fable", "high"), True),
    ("claude-fable-5-2", None, ("fable", "high"), False),
    ("claude-opus-5-6", None, ("fable", "high"), True),
    (None, "low", ("fable", "high"), True),
    (None, None, ("fable", "high"), False),
])
def test_a_session_is_lower_than_asked_when_its_model_or_its_effort_is(model, effort, asked, lower):
    assert ranks().lower(model, effort, *asked) is lower


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("model, effort, words", [
    ("fable", "high", ("Fable", "High")), ("opus", "xhigh", ("Opus", "Extra High")), ("haiku", "low", ("Haiku", "Low")),
    ("sonnet", "medium", ("Sonnet", "Medium")), ("opus", "max", ("Opus", "Max")),
])
def test_a_model_and_an_effort_are_written_as_the_message_box_shows_them(model, effort, words):
    assert (ranks().shown(model), ranks().shown(effort)) == words
