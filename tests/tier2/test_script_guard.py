"""The script guard in every project on the Mac (PLAN.md, "The script guard in every project on the Mac", Settled
178): conform asks for it, and conduct start puts it in, from the template's .claude/settings.json. The guard and the
hooks here are invented; nothing of the real template is."""

import json
import os
import shlex

from conftest import write_tree
from test_conform import feeler_in_line, pair_in_line, write

GUARD = {"matcher": "Bash", "hooks": [{"type": "command", "command": "$HOME/l/script-guard"}]}
OLD_GUARD = {"matcher": "Bash", "hooks": [{"type": "command", "command": "/old/place/script-guard"}]}


def start_hook(root):
    return {"hooks": [{"type": "command",
                       "command": f'"$HOME/l/lobster-mail" start --project "$CLAUDE_PROJECT_DIR" --root {root}'}]}


def settings(root, guard=None, **more):
    """A settings file's text with the lobster-mail start hook for root, the guard entry if given, and more keys."""
    hooks = {"SessionStart": [start_hook(root)]}
    if guard is not None:
        hooks["PreToolUse"] = [guard]
    return json.dumps(dict(more, hooks=hooks), indent=4) + "\n"


def guarded_template(world, halves=("code", "non-code", "feeler")):
    """The template's .claude/settings.json in each half, with the mail hook and the guard."""
    write_tree(world.template, {f"{half}/.claude/settings.json": settings("{{MAIL_ROOT_SHELL}}", GUARD)
                                for half in halves})


def says(folder, line):
    with open(os.path.join(folder, "lobster.conf"), "a") as f:
        f.write(line + "\n")


ABSENT = "  missing: the script guard (a PreToolUse hook for Bash running script-guard) in .claude/settings.json\n"
OLDER = "  missing: the template's current script guard in .claude/settings.json\n"


# --- conform ---

def test_conform_asks_every_tools_project_and_a_ganglion_on_the_mac_for_the_guard(world):
    nc, outer, _checkout = pair_in_line(world)
    guarded_template(world)
    assert world.conform("recipes", "recipes-tools") == (
        1, (f"recipes (non-code): {nc}\n  in line\nrecipes-tools (code): {outer}\n{ABSENT}"
            "1 thing to bring into line.\n"), "")
    says(nc, "SESSION=code")
    assert world.conform("recipes", "recipes-tools") == (
        1, (f"recipes (non-code): {nc}\n{ABSENT}recipes-tools (code): {outer}\n{ABSENT}"
            "2 things to bring into line.\n"), "")


def test_conform_finds_the_templates_guard_in_line_and_another_one_older(world):
    nc, outer, _checkout = pair_in_line(world)
    guarded_template(world)
    says(nc, "SESSION=code")
    root = shlex.quote(world.mail)
    write(nc, {".claude/settings.json": settings(root, GUARD, env={"A": "b"})})
    write(outer, {".claude/settings.json": settings(root, OLD_GUARD)})
    assert world.conform("recipes", "recipes-tools") == (
        1, (f"recipes (non-code): {nc}\n  in line\nrecipes-tools (code): {outer}\n{OLDER}"
            "1 thing to bring into line.\n"), "")


def test_conform_asks_for_no_guard_while_the_template_has_none(world):
    nc, _outer, _checkout = pair_in_line(world)
    says(nc, "SESSION=code")
    write_tree(world.template, {f"{half}/.claude/settings.json": settings("{{MAIL_ROOT_SHELL}}")
                                for half in ("code", "non-code")})
    assert world.conform("recipes", "recipes-tools")[0] == 0


def test_conform_says_when_a_settings_file_is_not_one_the_guard_can_be_put_in(world):
    _nc, outer, _checkout = pair_in_line(world)
    guarded_template(world)
    write(outer, {".claude/settings.json": "[1, 2]\n"})
    code, out, _err = world.conform("recipes", "recipes-tools")
    assert code == 1
    assert ("  missing: a .claude/settings.json the script guard can be put in (it is not a JSON object)\n") in out


def test_conform_asks_a_feeler_on_the_mac_for_the_guard_and_a_cowork_feeler_for_nothing(world):
    folder = feeler_in_line(world)
    guarded_template(world)
    assert world.conform("agents") == (0, f"agents (feeler): {folder}\n  in line\nThe feeler is in line.\n", "")
    says(folder, "SESSION=code")
    write(folder, {".claude/settings.json": settings(shlex.quote(world.mail))})
    assert world.conform("agents") == (1, f"agents (feeler): {folder}\n{ABSENT}1 thing to bring into line.\n", "")
    write(folder, {".claude/settings.json": settings(shlex.quote(world.mail), GUARD)})
    assert world.conform("agents") == (0, f"agents (feeler): {folder}\n  in line\nThe feeler is in line.\n", "")


def test_conform_asks_no_conductor_for_the_guard(world):
    folder = world.conductor("maestro")
    claw = world.project("maestro-tools", "code", sister="maestro")
    guarded_template(world)
    write(claw, {".claude/settings.json": settings(shlex.quote(world.mail))})
    write(folder, {".claude/settings.json": settings(shlex.quote(world.mail))})
    code, out, _err = world.conform("maestro", "maestro-tools")
    conductor_part = out.split("maestro-tools (code)")[0]
    assert conductor_part.startswith(f"maestro (conductor): {folder}\n") and "script guard" not in conductor_part
    assert "script guard" in out.split("maestro-tools (code)")[1]
    assert code == 1


def test_conform_asks_for_no_guard_when_the_templates_settings_are_not_an_object(world):
    pair_in_line(world)
    write_tree(world.template, {"code/.claude/settings.json": "[]\n"})
    code, out, _err = world.conform("recipes", "recipes-tools")
    assert code == 0 and "script guard" not in out
