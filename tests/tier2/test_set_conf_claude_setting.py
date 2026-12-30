"""set-conf sets one of a short list of Claude Code's own settings in a project's .claude/settings.json, and takes it out again (bernstein's Request
163). Everything is invented."""

import json
import os

import pytest
from conftest import tree, write_tree
from test_conduct_status import entry
from test_set_conf import pair, setconf
from test_start_hook import FULL

from bernstein import claudesettings

REL, LOCAL = ".claude/settings.json", ".claude/settings.local.json"
KEPT = "_to_delete/before-setting-2026-10-18-0940/.claude/settings.json"
OWN = json.dumps(dict(FULL, hooks=dict(FULL["hooks"], Stop=[{"hooks": [{"type": "command", "command": "/own/é"}]}])), indent=2, ensure_ascii=False) + "\n"
SET, OUT = "bashOutputMaxChars=10000", "bashOutputMaxChars="
AT_ONCE = "Claude Code takes the change up at once, in a session that is running too.\n"            # seen 30 December 2026, Claude Code 2.1.352
LINE = '"bashOutputMaxChars": 10000'


def project(world, text=OWN):
    folder = pair(world)
    if text is not None:
        write_tree(folder, {REL: text})
    return folder


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_it_is_one_line_more_and_everything_else_and_the_old_file_are_kept(world):
    folder = project(world)
    before, path = tree(folder), os.path.join(folder, REL)
    code, out, err = setconf(world, "--dry-run", "recipes", SET)
    assert (code, err) == (0, "") and tree(folder) == before
    assert out == (f"recipes: {path}\n  is:       (no bashOutputMaxChars line)\n  would be: {LINE} (added as the first line)\n"
                   f"  the file as it is would be kept in {folder}/{KEPT}\n"
                   "Dry run: nothing was changed. After the real run recipes is owed a notice by mail of the change.\n" + AT_ONCE)
    code, out, err = setconf(world, "recipes", SET)
    assert (code, err) == (0, "") and out == (
        f"recipes: {path}\n  was: (no bashOutputMaxChars line)\n  now: {LINE} (added as the first line)\n  the file as it was is kept in {folder}/{KEPT}\n"
        "Nothing was committed and nothing was sent: recipes is owed a notice by mail of this change.\n" + AT_ONCE)
    after = tree(folder)
    assert after.pop(REL).decode() == "{\n  " + LINE + "," + OWN[1:] and after.pop(KEPT) == before.pop(REL) and after == before


def test_taken_out_again_the_file_is_as_it_was(world):
    folder = project(world)
    setconf(world, "recipes", SET)
    code, out, err = setconf(world, "--dry-run", "recipes", OUT)
    assert (code, err) == (0, "") and f"  is:       {LINE}\n  would be: (no bashOutputMaxChars line)\n" in out
    code, out, err = setconf(world, "recipes", OUT)
    assert (code, err) == (0, "") and f"  was: {LINE}\n  now: (no bashOutputMaxChars line)\n" in out
    assert tree(folder)[REL].decode() == OWN
    assert setconf(world, "recipes", OUT) == (0, f"recipes: bashOutputMaxChars is not set in {folder}/{REL}: nothing to change\n", "")


def test_the_same_value_changes_nothing_and_says_so(world):
    folder = project(world)
    setconf(world, "recipes", SET)
    before = tree(folder)
    assert setconf(world, "recipes", SET) == (0, f"recipes: bashOutputMaxChars is already 10000 in {folder}/{REL}: nothing to change\n", "")
    assert tree(folder) == before


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_of_several_the_one_on_duty_is_passed_over_and_named_and_the_facts_are_written(world, tmp_path):
    folder = project(world)
    tools = os.path.join(world.code, "recipes-tools")
    write_tree(tools, {REL: '{"bashOutputMaxChars": 30000}\n'})
    menus = world.project("menus", "non-code")
    write_tree(menus, {REL: "{}\n"})
    world.listing([entry("recipes"), entry("recipes-tools"), entry("menus", "fresh")])
    path = tmp_path / "facts.json"
    code, out, err = setconf(world, "--facts-to", str(path), SET, "recipes", "menus", "recipes-tools")
    assert code == 3 and err.startswith("set-conf: menus was passed over: mac is on duty for menus (last beat ") and tree(menus)[REL] == b"{}\n"
    assert out == (f"recipes: {LINE} added (there was no bashOutputMaxChars line); the file as it was is kept in {folder}/{KEPT}\n"
                   f'recipes-tools: "bashOutputMaxChars": 30000 is now {LINE}; the file as it was is kept in {tools}/{KEPT}\n'
                   "Nothing was committed and nothing was sent: recipes and recipes-tools are owed a notice by mail of this change.\n"
                   f"The facts for a notice are in {path}.\n" + AT_ONCE)
    facts = json.loads(path.read_text(encoding="utf-8"))
    assert facts["recipes"] == {"KEPT": f"{folder}/{KEPT}", "KEY": "bashOutputMaxChars", "WAS": "", "NOW": LINE, "WHEN": facts["recipes"]["WHEN"]}
    code, out, _err = setconf(world, "--facts-to", str(path), OUT, "recipes", "recipes-tools")
    assert code == 0 and f"recipes: {LINE} taken out; the file as it was is kept in " in out
    assert json.loads(path.read_text(encoding="utf-8"))["recipes"]["NOW"] == ""
    code, out, _err = setconf(world, "--dry-run", SET, "recipes", "recipes-tools")
    assert f"recipes: {LINE} would be added (there is no bashOutputMaxChars line); the file as it is would be kept in " in out


@pytest.mark.parametrize("argument, words", [
    ("bashOutputMaxChars=lots", "bashOutputMaxChars is a whole number from 4000 to 128000, or empty to take it out, not lots; nothing was changed"),
    ("bashOutputMaxChars=1", "bashOutputMaxChars is a whole number from 4000 to 128000, or empty to take it out, not 1; nothing was changed"),
    ("hooks={}", "set-conf does not know the setting hooks: it sets "), ("permissions=", "set-conf does not know the setting permissions: it sets "),
    ("model=opus", "set-conf does not know the setting model: it sets "), ("env={}", "set-conf does not know the setting env: it sets ")])
def test_another_setting_or_a_value_out_of_bounds_is_refused(world, argument, words):
    folder = project(world)
    before = tree(folder)
    for argv in (("recipes", argument), ("--dry-run", argument, "recipes", "recipes-tools")):
        code, out, err = setconf(world, *argv)
        assert (code, out) == (3, "") and err.startswith(f"set-conf: {words}")
    assert "KEEP_OUTPUT" in setconf(world, "recipes", "hooks={}")[2] and "bashOutputMaxChars" in setconf(world, "recipes", "hooks={}")[2]
    assert tree(folder) == before


@pytest.mark.parametrize("text, why", [
    (None, "is not there: conduct start puts the template's in place"), ("not json\n", "is no settings file (it is not valid JSON): it is left alone"),
    ("[1]\n", "is no settings file (it is not a JSON object): it is left alone")])
def test_a_file_that_is_missing_or_no_settings_is_refused_and_left_alone(world, text, why):
    folder = project(world, text)
    before = tree(folder)
    code, out, err = setconf(world, "recipes", SET)
    assert (code, out) == (3, "") and err == f"set-conf: {folder}/{REL} {why}; nothing was changed\n" and tree(folder) == before


@pytest.mark.parametrize("what", ["link", "folder", "linked folder"])
def test_a_link_or_a_folder_in_its_place_is_left_alone(world, tmp_path, what):
    folder = project(world, None)
    (tmp_path / "settings.json").write_text("{}\n", encoding="utf-8")
    if what == "linked folder":
        os.symlink(tmp_path, os.path.join(folder, ".claude"))
    else:
        os.makedirs(os.path.join(folder, REL) if what == "folder" else os.path.join(folder, ".claude"))
    if what == "link":
        os.symlink(tmp_path / "settings.json", os.path.join(folder, REL))
    code, out, err = setconf(world, "recipes", SET)
    at = os.path.join(folder, ".claude" if what == "linked folder" else REL)
    assert (code, out) == (3, "") and err == f"set-conf: {at} is a {what.split()[-1] if what != 'linked folder' else 'link'}, " \
        f"not a {'folder' if what == 'linked folder' else 'file'}: it is left alone; nothing was changed\n"
    assert (tmp_path / "settings.json").read_text(encoding="utf-8") == "{}\n"


@pytest.mark.parametrize("trouble, code", [(entry("recipes", "fresh"), 3), (entry("recipes", "stale"), 3), (entry("recipes", changing=True), 4)])
def test_nothing_is_changed_while_somebody_is_or_may_be_on_duty(world, trouble, code):
    folder = project(world)
    before = tree(folder)
    world.listing([trouble])
    for dry in ((), ("--dry-run",)):
        got, out, err = setconf(world, *dry, "recipes", SET)
        assert (got, out) == (code, "") and err.endswith("nothing was changed\n")
    assert tree(folder) == before


def test_a_mailbox_that_cannot_be_read_is_not_taken_for_nobody_on_duty(world):
    folder = project(world)
    world.listing([dict(entry("recipes"), cannot_read="/mail/recipes/new: Permission denied")])
    code, out, err = setconf(world, "recipes", SET)
    assert (code, out) == (4, "") and err == ("set-conf: whether a session is on duty for recipes is not known: its mailbox cannot be read (/mail/recipes/new: "
                                              "Permission denied). Look in the app\n  nothing was changed\n")
    assert LINE not in tree(folder)[REL].decode()


LOCALLY = [('{"bashOutputMaxChars": 50000}\n', "BEWARE: {} sets bashOutputMaxChars too, and Claude Code goes by that one.\n"), ('{"env": {}}\n', None),
           ("not json\n", "BEWARE: {} cannot be read (it is not valid JSON), so whether it sets bashOutputMaxChars too, by which Claude Code would go, is not known.\n")]


@pytest.mark.parametrize("local, said", LOCALLY)
@pytest.mark.parametrize("before, given", [(OWN, SET), (OWN, OUT), ("{\n  " + LINE + "," + OWN[1:], SET)], ids=["set", "not set", "set already"])
def test_it_is_said_where_the_projects_local_settings_go_before(world, local, said, before, given, request):
    if said and not (before == OWN and given == SET and "50000" in local):
        request.applymarker(pytest.mark.xfail(strict=True, reason="waiting for the code"))
    folder = project(world, before)
    write_tree(folder, {LOCAL: local})
    code, out, err = setconf(world, "recipes", given)
    assert (code, err) == (0, "") and tree(folder)[LOCAL].decode() == local
    assert out.startswith(said.format(f"{folder}/{LOCAL}")) if said else "BEWARE" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_local_settings_that_may_not_be_read_are_not_taken_for_none(world, request):
    folder = project(world)
    write_tree(folder, {LOCAL: "{}\n"})
    os.chmod(os.path.join(folder, LOCAL), 0)
    request.addfinalizer(lambda: os.chmod(os.path.join(folder, LOCAL), 0o600))
    out = setconf(world, "recipes", SET)[1]
    assert out.startswith(f"BEWARE: {folder}/{LOCAL} cannot be read (Permission denied), so whether it sets bashOutputMaxChars too")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_text_that_would_say_more_than_the_change_is_never_written(world, monkeypatch):
    folder = project(world)
    before = tree(folder)
    monkeypatch.setattr(claudesettings, "with_first", lambda *_given: '{"bashOutputMaxChars": 10000}')
    code, out, err = setconf(world, "recipes", SET)
    assert (code, out) == (4, "") and tree(folder) == before
    assert err == (f"set-conf: the new text of {folder}/{REL} would have changed more than bashOutputMaxChars: a fault of set-conf's own, to be told to "
                   "bernstein-tools; nothing was changed\n")


def test_the_next_start_leaves_it_alone_and_brings_its_own_hooks_beside_it(world):
    folder = project(world, "{}\n")
    with open(os.path.join(folder, "lobster.conf"), "a", encoding="utf-8") as f:
        f.write("SESSION=code\n")
    setconf(world, "recipes", SET)
    write_tree(world.template, {"non-code/" + REL: json.dumps(FULL).replace("ROOT", "{{MAIL_ROOT_SHELL}}")})
    code, out, err = world.conduct("start", "recipes")
    found = json.loads(tree(folder)[REL])
    assert (code, err) == (0, "") and "Put the template's hooks in" in out and found["bashOutputMaxChars"] == 10000 and "SessionStart" in found["hooks"]


def test_help_names_it_and_set_model_does_not_take_it(world):
    from test_set_model import setmodel
    assert "bashOutputMaxChars" in setconf(world, "--help")[1]
    folder = project(world)
    assert setmodel(world, "recipes", SET)[0] in (2, 3) and tree(folder)[REL].decode() == OWN
