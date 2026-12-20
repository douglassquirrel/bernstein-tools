"""conduct status --json while another run holds the lock on the file the look and the accounts are kept in (Request 108, PLAN.md question 160): the
status is given in time, as it always is, and nothing is kept and nothing said; the message about the file stays for a real fault. The lock is the
file's name and ".lock"; every figure and word is invented."""

import fcntl
import json
import os

import pytest
from test_conduct_moving import FIFTEEN_BEFORE, background, kept, now
from test_status_accounts import ASKED, lines, setup, summary_of
from test_status_now import alive

from bernstein import keeping


@pytest.fixture
def held(world, monkeypatch):
    """Another run holding the lock on the world's looks file, and a wait short enough for a test."""
    monkeypatch.setattr(keeping, "LOCK_WAIT", 0.05)
    os.makedirs(os.path.dirname(world.looks), exist_ok=True)
    other = open(world.looks + ".lock", "w")  # noqa: SIM115 (held open on purpose, closed below)
    fcntl.flock(other, fcntl.LOCK_EX)
    yield other
    other.close()


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_accounts_are_shown_and_not_kept_while_the_lock_is_held(world, held):
    setup(world, lines(("said", None), ("reply", ("u-1", "Shall I?"))), ASKED, about="u-1", last="u-1")
    found, _out = summary_of(world)
    assert found["detail"] == "Two proposals put" and found["asks_user"] is True
    assert not os.path.exists(world.looks)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_verdicts_are_given_and_the_look_is_not_replaced_while_the_lock_is_held(world, held):
    alive(world)
    kept(world)
    now(world)
    code, _out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "") and background(world)["jobs"][0]["moving"] is False
    with open(world.looks, encoding="utf-8") as f:
        assert json.load(f)["at"] == FIFTEEN_BEFORE


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_with_no_one_holding_the_lock_the_look_is_kept_and_the_lock_file_is_the_only_other_thing_there(world):
    alive(world)
    kept(world)
    now(world)
    code, _out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "")
    with open(world.looks, encoding="utf-8") as f:
        assert json.load(f)["at"] == "2026-10-18T09:40:00Z"
    assert sorted(os.listdir(os.path.dirname(world.looks))) == ["looks.json", "looks.json.lock"]


def test_a_folder_that_cannot_be_made_is_still_said_with_the_lock_in_the_way(world, tmp_path):
    blocked = tmp_path / "a file"
    blocked.write_text("x")
    world.write_conf(f"LOOKS={blocked}/looks.json\n")
    alive(world)
    now(world)
    code, _out, err = world.conduct("status", "--json")
    assert code == 0 and "the last look could not be kept in" in err and "looks.json" in err
