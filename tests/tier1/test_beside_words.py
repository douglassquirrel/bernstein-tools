"""What is said of an old session whose helper agent is at work, in the pure words of beside.py; the names are invented."""

import pytest

from bernstein import beside

WORK = {"jobs": 0, "watching": False, "helpers": 1}


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_session_with_no_id_is_named_by_its_title_alone():
    assert beside.of_its_own({"name": "soups", "id": None, "kind": "interactive"}, WORK).endswith('archive the old session, "soups", in the app, then run this again')


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_one_in_the_background_is_not_in_the_app_and_nothing_is_said_of_archiving():
    assert beside.of_its_own({"name": "soups", "id": "x", "kind": "background"}, dict(WORK, helpers=2)) == (
        "it has 2 helper agents still at work, whose end wakes it")
