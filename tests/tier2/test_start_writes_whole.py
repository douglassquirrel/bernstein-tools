"""conduct start puts the template's files in a project whole: whatever fails, the project keeps its rules, its guard and its mail hook
(gardener's Request 61, E). Everything here is invented."""

import os

import pytest
from conftest import tree
from test_conduct import MARK, opened, rolled_out, sent
from test_script_guard import a_claw
from test_start_hook import REL, on_the_mac

WAITING = "waiting for the code"
KEPT = "_to_delete/before-global-update-2026-10-18-0940"


@pytest.fixture
def full(monkeypatch):
    """full(ending): from now on nothing can be renamed into a place that ends so; the disk is full."""
    real = os.replace

    def fill(ending):
        def replace(source, target):
            if str(target).endswith(ending) and "_to_delete" not in str(target):
                raise OSError(28, "No space left on device")
            return real(source, target)
        monkeypatch.setattr(os, "replace", replace)
    return fill


def two_behind(world):
    """recipes-tools with two global files behind, RULES.md before inbox/README.md in the template's list; no other to add."""
    return rolled_out(world, own={"inbox/README.md": "Old inbox.\n", "REFERENCE.md": "Reference for recipes-tools.\n" + MARK})


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_global_files_that_cannot_be_replaced_are_all_still_in_their_places(world, full):
    folder = two_behind(world)
    before = tree(folder)
    full("RULES.md")
    code, out, err = world.conduct("start", "recipes-tools")
    assert (code, out) == (4, "")
    assert err == (f"conduct: a global file in {folder} could not be replaced (No space left on device): nothing was sent or opened\n")
    assert tree(folder) == before and sent(world) == [] and opened(world) == []


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_where_one_is_replaced_and_the_next_is_not_both_are_whole_and_the_message_says_which_and_where_the_old_copy_is(world, full):
    folder = two_behind(world)
    before = tree(folder)
    full("inbox/README.md")
    code, _out, err = world.conduct("start", "recipes-tools")
    assert code == 4 and sent(world) == [] and opened(world) == []
    assert err == (f"conduct: a global file in {folder} could not be replaced (No space left on device); the new one is in its place already: "
                   f"{folder}/RULES.md (the file as it was is in {folder}/{KEPT}/RULES.md); every other file is as it was: nothing was sent "
                   "or opened\n")
    after = tree(folder)
    assert after == {**before, "RULES.md": after["RULES.md"], f"{KEPT}/RULES.md": before["RULES.md"]} and b"Rules v2" in after["RULES.md"]


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_a_guard_that_cannot_be_put_in_leaves_the_settings_file_in_its_place(world, full):
    folder, path = a_claw(world)
    before = tree(folder)
    full(REL)
    code, _out, err = world.conduct("start", "word-tools")
    assert code == 4 and tree(folder) == before and sent(world) == []
    assert err == f"conduct: the script guard could not be put in {path} (No space left on device): nothing was sent or opened\n"


@pytest.mark.xfail(strict=True, reason=WAITING)
def test_a_mail_hook_that_cannot_be_put_in_leaves_the_settings_file_in_its_place(world, full):
    folder, _hook = on_the_mac(world, "{}\n")
    before = tree(folder)
    full(REL)
    code, _out, err = world.conduct("start", "recipes")
    assert code == 4 and tree(folder) == before
    assert err == (f"conduct: the lobster-mail start hook could not be put in {folder}/{REL} (No space left on device): nothing was sent or "
                   "opened\n")
