"""The passage in which a Stop, and a Dream that ends in one, ask for a shorter CLAUDE.md (Request 160): the words of the two messages."""

import datetime

import pytest

NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)
PASSAGE = ("Before you hand over, take out of your CLAUDE.md what a new session does not need to act: history, answered questions, a rule said twice. Move it "
           "to the diary, or leave it to git. Take out no rule that still holds. Say in your handover, in a line each, what you took out. If nothing can "
           "go, or your window is at 80% or over, leave it.")


def flat(text):
    return " ".join(text.split())


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_stop_message_asks_for_it_before_the_handover():
    from bernstein.conduct import stop_message
    asked, plain = stop_message(NOW, shorten=True), stop_message(NOW)
    assert flat(asked) == flat(plain).replace("to hand over and stop. At the next", f"to hand over and stop. {PASSAGE} At the next")
    assert flat(plain).count("Before you hand over") == 0
    assert asked.index("Before you hand over") < asked.index("send the handover with")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_passage_is_a_paragraph_of_its_own_with_no_long_line():
    from bernstein.conduct import stop_message
    paragraphs = stop_message(NOW, shorten=True).split("\n\n")
    assert flat(paragraphs[2]) == PASSAGE and max(map(len, paragraphs[2].splitlines())) <= 100


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_dream_that_ends_in_a_stop_says_first_that_the_dream_is_over():
    from bernstein.conduct import dream_message
    asked, plain = (dream_message("recipes", NOW, 60, "stop", shorten=shorten) for shorten in (True, False))
    assert flat(asked) == flat(plain).replace(
        "with no question. Then hand over and stop:",
        f"with no question. Then the dream is over, and its rule to change nothing else with it: {PASSAGE} Then hand over and stop:")
    assert plain == dream_message("recipes", NOW, 60, "stop") and "Before you hand over" not in plain


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_no_other_dream_asks_for_it():
    from bernstein.conduct import dream_message
    for then in ("dormant", "work"):
        assert dream_message("recipes", NOW, 60, then, shorten=True) == dream_message("recipes", NOW, 60, then)
