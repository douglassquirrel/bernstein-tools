"""A project's own "disableAllHooks" turns off every hook that conduct start puts in, so the start, its message and conform say so, and the
permissions.allow lines that a start adds are named (gardener's I3 of 30 December 2026). Claude Code goes by .claude/settings.local.json before
.claude/settings.json (code.claude.com, "settings precedence", read on 30 December 2026). Everything is invented."""

import json
import os
import shlex

import pytest
from conftest import tree, write_tree
from test_session_setting import HOOK, calls, ganglion
from test_start_hook import FULL, REL, on_the_mac

LOCAL = ".claude/settings.local.json"
OFF, ON = '{"disableAllHooks": true}\n', '{"disableAllHooks": false}\n'


def with_hook(world, **more):
    """The text of a settings file with the lobster-mail start hook and these keys."""
    return json.dumps(dict(json.loads(HOOK.replace("ROOT", json.dumps(shlex.quote(world.mail))[1:-1])), **more)) + "\n"


def beware(folder, rel):
    return (f'BEWARE: "disableAllHooks" is true in {os.path.join(folder, rel)}, so no hook runs in this project: its session does not read its mail as it '
            "starts, and nothing guards its commands. That line is left as it is: Squirrel decides whether it goes.\n")


def message(rel):
    return (f'NO HOOK RUNS IN THIS PROJECT: "disableAllHooks" is true in {rel}. So nothing read your mail as this\n'
            "session started: run lobster-mail start yourself, as START-HERE.txt says, and nothing guards your commands. bernstein left\n"
            "that line as it is. Tell Squirrel, who decides whether it goes.\n\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("own, local, rel", [
    (True, None, REL), (False, OFF, LOCAL), (None, OFF, LOCAL), (True, OFF, LOCAL), (True, "not json\n", REL), (True, "[1]\n", REL)])
def test_a_start_says_that_no_hook_runs_and_leaves_the_line_alone(world, own, local, rel):
    folder = ganglion(world, "SESSION=code")
    write_tree(folder, {REL: with_hook(world, **({} if own is None else {"disableAllHooks": own})), **({LOCAL: local} if local else {})})
    before = tree(folder)
    code, out, err = world.conduct("start", "--dry-run", "recipes")
    assert (code, err) == (0, "") and beware(folder, rel) in out and calls(world, "send") == []
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "") and out.count(beware(folder, rel)) == 1 and tree(folder) == before
    assert message(rel) in calls(world, "send")[0]["stdin"]


@pytest.mark.parametrize("own, local", [(False, None), (None, None), (True, ON), ("true", None), (1, None)])
def test_nothing_is_said_where_the_hooks_run(world, own, local):
    folder = ganglion(world, "SESSION=code")
    write_tree(folder, {REL: with_hook(world, **({} if own is None else {"disableAllHooks": own})), **({LOCAL: local} if local else {})})
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "") and "disableAllHooks" not in out + calls(world, "send")[0]["stdin"]


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_tools_project_is_told_too_and_one_in_claude_cowork_is_not(world):
    folder = ganglion(world)
    write_tree(folder, {REL: with_hook(world, disableAllHooks=True)})
    tools = os.path.join(world.code, "recipes-tools")
    write_tree(tools, {REL: with_hook(world, disableAllHooks=True)})
    assert beware(tools, REL) in world.conduct("start", "recipes-tools")[1]
    code, out, _err = world.conduct("start", "recipes")
    assert code == 0 and "disableAllHooks" not in out


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_hooks_that_a_start_puts_in_beside_that_line_are_said_not_to_run(world):
    folder, _hook = on_the_mac(world, OFF)
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "") and "Put the template's hooks in" in out and beware(folder, REL) in out
    assert json.loads(tree(folder)[REL])["disableAllHooks"] is True and message(REL) in calls(world, "send")[0]["stdin"]


# --- the lines of permissions.allow ---

ADDED = "Bash(/l/lobster-mail:*)"


def allowing(world, own):
    folder, _hook = on_the_mac(world, json.dumps(own) + "\n")
    write_tree(world.template, {"non-code/" + REL: json.dumps(FULL).replace("ROOT", "{{MAIL_ROOT_SHELL}}")})
    return os.path.join(folder, REL)


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_the_allow_lines_that_go_in_with_the_hooks_are_named(world):
    path = allowing(world, {"permissions": {"allow": ["Bash(ls:*)"]}})
    code, out, err = world.conduct("start", "--dry-run", "recipes")
    assert (code, err) == (0, "") and f"Would add to permissions.allow in {path}, so that it runs unasked: {ADDED}\n" in out
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "") and f"Added to permissions.allow in {path}, so that it runs unasked: {ADDED}\n" in out
    assert (f"It also added this to permissions.allow, so that it runs unasked:\n{ADDED}\n") in calls(world, "send")[0]["stdin"]


@pytest.mark.parametrize("own", [{"permissions": {"allow": [ADDED]}}, {"permissions": "odd"}])
def test_nothing_is_said_of_permissions_where_none_went_in(world, own):
    allowing(world, own)
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "") and "Put the template's hooks in" in out and "permissions.allow" not in out + calls(world, "send")[0]["stdin"]


# --- conform ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("own, local, rel", [(True, None, REL), (False, OFF, LOCAL)])
def test_conform_lists_a_project_whose_hooks_are_turned_off(world, own, local, rel):
    folder = ganglion(world, "SESSION=code")
    write_tree(folder, {REL: with_hook(world, disableAllHooks=own), **({LOCAL: local} if local else {})})
    code, out, _err = world.conform("recipes-tools")
    assert code == 1 and f'hooks that run: "disableAllHooks" is true in {rel}, so none does' in out
