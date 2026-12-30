"""rename-lobster and promote-lobster hold the project's start lock while they run, see a Start that waits unread, and look once more who is there
just before they move anything (gardener's Request 130, point 3). git, lobster-mail, python3 and claude are the stand-ins; every project is invented."""

import fcntl
import os

import pytest
from conftest import tree
from test_conduct_live import listed
from test_conduct_status import entry
from test_promote_lobster import NEW, a_feeler
from test_rename_lobster import voice

from bernstein import newlobster, rename

RENAME, PROMOTE = ("voice-tools", "cast-tools"), ("trial", NEW)
WAITS = "a Start sent to {} at 09:35Z waits unread in its mailbox, so its session may be opening now"


def lock(world, name):
    return os.path.join(world.home, ".bernstein", "starts", name + ".lock")


@pytest.fixture(params=["rename", "promote"])
def move(request, world):
    """(the project, its folder, a run of the command)."""
    if request.param == "rename":
        return "voice-tools", voice(world), lambda *more: world.rename(*more, *RENAME)
    return "trial", a_feeler(world), lambda *more: world.promote(*more, *PROMOTE)


def refused(world, move, words, code=3, dry=("--dry-run",)):
    for argv in ((), dry):
        before = tree(world.home)
        got, out, err = move[2](*argv)
        assert (got, out) == (code, "") and words in err and "nothing was changed" in err, err
        assert tree(world.home) == before


def test_a_start_that_waits_unread_is_not_moved_from_under(world, move):
    world.waiting([("bernstein", "2026-10-18T09:35:00Z", f"Start: {move[0]}")])
    refused(world, move, WAITS.format(move[0]))


def test_an_older_start_that_nobody_read_holds_nothing_back(world, move):
    world.waiting([("bernstein", "2026-10-18T09:25:00Z", f"Start: {move[0]}")])
    assert move[2]()[0] == 0


def test_mail_that_cannot_be_read_is_not_taken_for_no_start(world, move):
    world.waiting("not json")
    refused(world, move, f"lobster-mail check --json did not print the expected JSON for {move[0]}", code=4)


def test_while_a_conduct_starts_the_project_it_is_not_moved(world, move):
    os.makedirs(os.path.dirname(lock(world, move[0])))
    with open(lock(world, move[0]), "w", encoding="utf-8") as held:
        fcntl.flock(held, fcntl.LOCK_EX)
        refused(world, move, f"another conduct is starting or restarting {move[0]} at this moment, or another command is moving it", dry=())


def test_the_lock_is_held_until_it_has_moved(world, move, monkeypatch):
    seen, real = [], os.rename

    def free():
        with open(lock(world, move[0]), "w", encoding="utf-8") as another:         # as another process would ask for it
            try:
                fcntl.flock(another, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
        return True

    def looked(source, target):
        if source == move[1]:
            seen.append(free())
        return real(source, target)
    monkeypatch.setattr(os, "rename", looked)
    assert move[2]()[0] == 0
    assert seen == [False] and free()


def came(world, name, folder, what):
    """What may come while a move is being prepared, and the words it is refused with."""
    if what == "duty":
        world.listing([entry(name, "fresh"), entry("bernstein", None), entry("lobster-tools", None)])
        return f"mac is on duty for {name} (last beat 2026-10-18T09:30:00Z)"
    if what == "session":
        world.live([listed(folder)])
        return "a session is alive in its folder"
    world.waiting([("bernstein", "2026-10-18T09:35:00Z", f"Start: {name}")])
    return WAITS.format(name)


@pytest.mark.parametrize("what", ["duty", "session", "start"])
def test_whoever_came_while_the_claw_was_made_is_seen_before_the_feeler_is_moved(world, monkeypatch, what):
    folder, words = a_feeler(world), []
    monkeypatch.setattr(newlobster, "venv", lambda *given: words.append(came(world, "trial", folder, what)))
    before = tree(folder)
    code, out, err = world.promote(*PROMOTE)
    assert code == 3 and words[0] in err and f"Made the claw {NEW}-tools" in out and "Renamed" not in out
    assert err.endswith(f"; trial was left as it is. Done: the claw {NEW}-tools made. Left: the folder, the mailbox, its lobster.conf, the lines in other "
                        "projects, and what its own session does.\n")
    assert "nothing was changed" not in err and tree(folder) == before and os.path.isdir(os.path.join(world.mail, "trial"))


def test_in_place_the_feelers_settings_are_not_changed_under_a_session_that_came(world, monkeypatch):
    folder = a_feeler(world)
    monkeypatch.setattr(newlobster, "venv", lambda *given: came(world, "trial", folder, "session"))
    before = tree(folder)
    code, _out, err = world.promote("trial", "trial")
    assert code == 3 and "Done: the claw trial-tools made. Left: its lobster.conf, and what its own session does." in err and tree(folder) == before


@pytest.mark.parametrize("what", ["duty", "session", "start"])
def test_whoever_came_since_the_first_look_is_seen_before_a_claw_is_renamed(world, monkeypatch, what):
    folder, words, real = voice(world), [], rename.left_lines

    def meanwhile(*given):
        words.append(came(world, "voice-tools", folder, what))
        return real(*given)
    monkeypatch.setattr(rename, "left_lines", meanwhile)
    before = tree(folder)
    code, out, err = world.rename(*RENAME)
    assert (code, out) == (3, "") and words[0] in err and err.endswith("nothing was changed\n") and tree(folder) == before


def test_duties_that_cannot_be_read_just_before_the_move_are_not_taken_for_nobody(world, monkeypatch):
    folder, real = voice(world), rename.left_lines

    def meanwhile(*given):
        world.fail("lobster-mail:duty")
        return real(*given)
    monkeypatch.setattr(rename, "left_lines", meanwhile)
    before = tree(folder)
    code, out, err = world.rename(*RENAME)
    assert (code, out) == (5, "") and "lobster-mail duty status --all" in err and err.endswith("nothing was changed\n") and tree(folder) == before


def test_a_name_that_is_no_projects_makes_no_lock(world):
    voice(world)
    for run in (lambda: world.rename("../voice-tools", "cast-tools"), lambda: world.conduct("start", "../voice-tools")):
        code, out, _err = run()
        assert code in (2, 3) and out == ""
    assert not os.path.exists(os.path.dirname(lock(world, "x")))
