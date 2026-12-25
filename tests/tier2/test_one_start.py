"""One start of a project at a time (PLAN.md, gardener's Request 61, B, first half): conduct start and conduct restart hold a lock for the project from
their first look until the form is opened or the session is listed, so that two of them never both open one. All is invented."""

import fcntl
import os
import threading

import pytest
from conftest import tree
from test_conduct import opened, sent
from test_conduct_restart import handing_over, session, soups
from test_conduct_status import entry

from bernstein.settings import read_settings

waiting = pytest.mark.xfail(strict=True, reason="waiting for the code")
SAID = ("conduct: another conduct is starting or restarting soups-tools at this moment: nothing was sent or opened. Run this again once that one has ended "
        "(conduct status shows what is alive)\n")


def lock(world, name="soups-tools"):
    return os.path.join(world.home, ".bernstein", "starts", name + ".lock")


@pytest.fixture
def held(world):
    """Another run of conduct holds the lock of soups-tools."""
    os.makedirs(os.path.dirname(lock(world)))
    with open(lock(world), "w", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield world


def free(world):
    """soups-tools with nobody on duty and no session alive."""
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", None)])
    world.live([])
    return folder


def nothing_done(world):
    return sent(world) == [] and opened(world) == [] and not [c for c in world.calls() if c["prog"] == "claude" and "--bg" in c["args"]]


@waiting
@pytest.mark.parametrize("more", [(), ("--again",), ("--background",), ("--beside",)])
def test_a_start_while_another_is_under_way_is_refused_with_nothing_done(held, more):
    free(held)
    code, out, err = held.conduct("start", "soups-tools", *more)
    assert (code, out, err) == (3, "", SAID) and nothing_done(held)


@waiting
def test_a_restart_while_another_is_under_way_is_refused_before_its_stop(held):
    folder = soups(held)
    code, out, err = held.conduct("restart", "soups-tools", sleep=handing_over(held, folder))
    assert (code, out, err) == (3, "", SAID) and nothing_done(held)


@waiting
def test_a_conductor_s_own_restart_is_refused_too(held):
    held.conductor("maestro", "maestro-tools")
    with open(lock(held, "maestro"), "w", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        code, _out, err = held.conduct("restart", "maestro")
    assert (code, err) == (3, SAID.replace("soups-tools", "maestro")) and nothing_done(held)


def test_another_project_is_started_meanwhile(held):
    held.project("pies-tools", "code", sister="")
    held.listing([entry("pies-tools", None)])
    held.live([])
    assert held.conduct("start", "pies-tools")[0] == 0 and len(opened(held)) == 1


def test_it_is_free_again_once_the_other_has_ended(world):
    free(world)
    os.makedirs(os.path.dirname(lock(world)))
    with open(lock(world), "w", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
    assert world.conduct("start", "soups-tools")[0] == 0 and len(opened(world)) == 1          # a file left behind hinders nobody


@waiting
def test_two_starts_really_at_once_open_one_form(world):
    """The first waits for its old session to go; the second is run meanwhile, by another thread."""
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", None, handover=True)])
    world.waiting([("soups-tools", "2026-10-18T09:38:00Z", "Handover 2026-10-18 09:38Z")])
    world.live([session(folder)])
    second = []

    def sleep(seconds):
        if not second:
            other = threading.Thread(target=lambda: second.append(world.conduct("start", "soups-tools")))
            other.start()
            other.join()
            world.live([])
    code, _out, _err = world.conduct("start", "soups-tools", sleep=sleep)
    assert code == 0 and second == [(3, "", SAID)] and len(opened(world)) == len(sent(world)) == 1


@waiting
def test_a_restart_holds_it_until_the_new_session_is_listed_and_a_look_and_a_cancel_are_let_by(world):
    folder = soups(world)
    inner, seen = handing_over(world, folder, after=3), []

    def sleep(seconds):
        inner(seconds)
        other = threading.Thread(target=lambda: seen.append((world.conduct("start", "soups-tools", "--again")[::2], world.conduct("status")[0],
                                                             world.conduct("cancel", "soups-tools", "--dry-run")[2])))
        other.start()
        other.join()
    assert world.conduct("restart", "soups-tools", sleep=sleep)[0] == 0
    assert len(seen) == 4 and all(start == (3, SAID) and status == 0 and SAID not in cancel for start, status, cancel in seen)
    assert len(opened(world)) == 1
    with open(lock(world), encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)            # and it has let it go


def test_a_start_that_is_refused_lets_it_go(world):
    folder = free(world)
    world.live([session(folder)])
    assert [world.conduct("start", "soups-tools")[0] for _ in range(2)] == [3, 3]
    world.live([])
    assert world.conduct("start", "soups-tools")[0] == 0


def test_a_dry_run_writes_no_lock(world):
    folder = soups(world)
    before = tree(world.home)
    assert world.conduct("restart", "soups-tools", "--dry-run", sleep=handing_over(world, folder))[0] == 0
    world.listing([entry("soups-tools", None)])
    world.live([])
    assert world.conduct("start", "soups-tools", "--dry-run")[0] == 0 and tree(world.home) == before


@waiting
def test_where_the_lock_cannot_be_made_nothing_is_started(world, tmp_path):
    free(world)
    (tmp_path / "a file").write_text("", encoding="utf-8")
    world.write_conf(f"STARTS={tmp_path}/a file\n")
    code, out, err = world.conduct("start", "soups-tools")
    assert (code, out) == (4, "") and nothing_done(world)
    assert err == (f"conduct: whether another conduct is starting soups-tools cannot be told ({tmp_path}/a file: File exists): nothing was sent or opened\n")


@pytest.mark.parametrize("name", ["../soups-tools", "a/b", "", "."])
def test_a_name_that_is_no_project_s_makes_no_file(world, name):
    code, _out, _err = world.conduct("start", name)
    assert code != 0 and not os.path.exists(os.path.join(world.home, ".bernstein"))


@waiting
def test_the_setting_is_a_folder_of_bernstein_s_own_by_default():
    assert read_settings("", "/h")["STARTS"] == "/h/.bernstein/starts" and read_settings("STARTS=~/mine\n", "/h")["STARTS"] == "/h/mine"
