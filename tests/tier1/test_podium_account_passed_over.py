"""An account by the app about a keep-warm turn is not used by podium, neither for the words nor for the group (Request 107, PLAN.md question
159). conduct replaces such an account by the one kept for the real reply before it (or by none); this pins podium's own side, so that a
`blocked` about a "warm" never puts an idle session under Needs you, and an account conduct has put in its place is used as any other.
Rows and words are invented."""

import pytest
from test_podium_new_for_you import AFTER, BEFORE, row, summary
from test_podium_now import groups, one, text, view

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")


def passed(**more):
    return dict(summary(category="blocked", detail="tail cut off", needs_action="check session", **more), passed_over=True, real="u-1")


@waiting
def test_a_blocked_account_about_a_keep_warm_turn_puts_an_idle_session_nowhere_near_needs_you():
    html = view([row(focused=AFTER, found=passed())])
    assert list(groups(html)) == ["idle"] and "check session" not in text(html)


@waiting
def test_an_account_that_asks_the_user_but_is_about_a_keep_warm_turn_is_not_used_either():
    html = view([row(focused=AFTER, found=passed(asks_user=True))])
    assert list(groups(html)) == ["idle"] and "check session" not in text(html)


@waiting
def test_new_for_you_is_unaffected_and_does_not_use_the_words_of_an_account_about_a_keep_warm_turn():
    html = view([row(focused=BEFORE, found=passed())])
    assert list(groups(html)) == ["new"] and "tail cut off" not in text(html) and "has a reply for you" in text(one(html, "soups-tools"))


def test_the_account_conduct_put_in_its_place_is_used_as_any_other():
    kept = dict(summary(category="blocked", detail="Two proposals put", needs_action="Say yes to each", asks_user=True),
                passed_over=False, real="u-1", remembered=True)
    html = view([row(focused=AFTER, found=kept)])
    assert list(groups(html)) == ["needs"] and "Say yes to each" in text(one(html, "soups-tools"))


def test_an_account_with_passed_over_false_is_as_it_was():
    html = view([row(found=dict(summary(asks_user=True, needs_action="Say yes", category="blocked"), passed_over=False, real="u-2"))])
    assert list(groups(html)) == ["needs"]
