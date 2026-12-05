"""The script guard in every project on the Mac (PLAN.md, "The script guard in every project on the Mac", Settled
178): conform asks for it, and conduct start puts it in, from the template's .claude/settings.json. The guard and the
hooks here are invented; nothing of the real template is."""

import json
import os
import shlex

import pytest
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


def test_conform_asks_no_feeler_for_the_guard_on_the_mac_or_in_claude_cowork(world):
    folder = feeler_in_line(world)
    guarded_template(world)
    in_line = (0, f"agents (feeler): {folder}\n  in line\nThe feeler is in line.\n", "")
    assert world.conform("agents") == in_line
    says(folder, "SESSION=code")                                              # Settled 179
    write(folder, {".claude/settings.json": settings(shlex.quote(world.mail))})
    assert world.conform("agents") == in_line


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


# --- conduct start ---

REL = ".claude/settings.json"
KEPT = "_to_delete/before-guard-2026-10-18-0940/.claude/settings.json"
OWN = {"env": {"HETZNER_HOST": "gpu-1 é"}, "permissions": {"allow": ["Bash(ls:*)"]}}


def calls(world, verb):
    return [c for c in world.calls() if c["args"][:1] == [verb] or c["prog"] == verb]


def a_claw(world, text="own"):
    """The lone claw word-tools, nobody on duty, a guarded template; its settings file holds the mail hook and settings
    of its own without the guard ("own"), the given text, or nothing (None). Its folder and the file's path."""
    folder = world.project("word-tools", "code", sister="")
    guarded_template(world)
    if text == "own":
        text = settings(shlex.quote(world.mail), **OWN)
    if text is not None:
        write(folder, {REL: text})
    world.duty({"word-tools": None})
    return folder, os.path.join(folder, REL)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def test_the_dry_run_says_the_guard_would_be_added_and_changes_nothing(world):
    folder, path = a_claw(world)
    before = read(path)
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert (f"Would add the script guard to {path}, keeping the file as it is in {os.path.join(folder, KEPT)}\n"
            "The template's code/.claude/settings.json has no compaction hook: none would be added.\n"  # Settled 188
            "Would open:\n") in out
    assert read(path) == before and not os.path.exists(os.path.join(folder, "_to_delete"))
    assert calls(world, "send") == [] and calls(world, "open") == []


def test_start_adds_the_guard_beside_every_other_hook_and_setting_and_keeps_the_file_as_it_was(world):
    folder, path = a_claw(world)
    before = read(path)
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    after = json.loads(read(path))
    assert after["hooks"].pop("PreToolUse") == [GUARD]
    assert after == json.loads(before)
    assert read(os.path.join(folder, KEPT)) == before
    assert out.startswith(f"Added the script guard to {path} (the file as it was is in {os.path.join(folder, KEPT)}).\n"
                          "The template's code/.claude/settings.json has no compaction hook: none was added.\n"
                          "Sent the Start message to word-tools.\n")
    assert ("bernstein added lobster-tools' script guard (a PreToolUse hook for Bash) to .claude/settings.json just\n"
            f"before this session started, keeping every other setting in it. The file as it was is\n{KEPT}. "
            "Say so in the diary, and commit it with your next commit.\n\n") in calls(world, "send")[0]["stdin"]
    code, out, err = world.conduct("start", "--again", "word-tools")          # and the next start finds it right
    assert (code, err) == (0, "") and "guard" not in out and "guard" not in calls(world, "send")[1]["stdin"]


def test_an_older_guard_is_brought_up_to_date_where_it_was(world):
    _folder, path = a_claw(world, settings("ROOT", OLD_GUARD).replace("ROOT", shlex.quote(world.mail)))
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert f"Would bring the script guard in {path} up to date, keeping the file as it is in " in out
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    assert json.loads(read(path))["hooks"]["PreToolUse"] == [GUARD]
    assert f"Brought the script guard in {path} up to date (the file as it was is in " in out
    assert "bernstein brought lobster-tools' script guard (a PreToolUse hook for Bash) in .claude/settings.json up to\n" \
           "date just before this session started" in calls(world, "send")[0]["stdin"]


def test_a_tools_project_with_no_settings_file_is_given_the_templates_whole_file(world):
    _folder, path = a_claw(world, None)
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert f"Would put the template's .claude/settings.json, with the script guard, in {path}, which is not there.\n" in out
    assert not os.path.exists(path)
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    assert read(path) == settings(shlex.quote(world.mail), GUARD)
    assert f"Put the template's .claude/settings.json, with the script guard, in {path} (there was no such file).\n" in out
    assert "there was no such file. Say so in the diary" in calls(world, "send")[0]["stdin"]


def test_while_the_template_has_no_guard_none_is_added_and_the_start_says_so(world):
    _folder, path = a_claw(world)
    write_tree(world.template, {"code/.claude/settings.json": settings("{{MAIL_ROOT_SHELL}}")})
    before = read(path)
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert "The template's code/.claude/settings.json has no script guard: none would be added.\n" in out
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    assert "The template's code/.claude/settings.json has no script guard: none was added.\n" in out
    assert read(path) == before and "guard" not in calls(world, "send")[0]["stdin"]
    os.remove(os.path.join(world.template, "code", REL))                    # nor when it has no such file at all
    code, out, err = world.conduct("start", "--again", "word-tools")
    assert (code, err) == (0, "") and "has no script guard: none was added" in out and read(path) == before


@pytest.mark.parametrize("text, why", [("not json\n", "it is not valid JSON"), ("[1]\n", "it is not a JSON object"),
                                       ('{"hooks": {"PreToolUse": {}}}\n', "its PreToolUse hooks are not a list")])
def test_a_settings_file_the_guard_cannot_be_put_in_stops_the_start_and_is_left_alone(world, text, why):
    folder, path = a_claw(world, text)
    for argv in (("start", "word-tools"), ("start", "--dry-run", "word-tools")):
        assert world.conduct(*argv) == (
            3, "", (f"conduct: {path} is not a settings file the script guard can be put in ({why}): it is left "
                    "alone; correct it or move it away, then start again: nothing was sent or opened\n"))
    assert read(path) == text and not os.path.exists(os.path.join(folder, "_to_delete"))
    assert calls(world, "send") == [] and calls(world, "open") == []


@pytest.mark.parametrize("what", ["folder", "link"])
def test_a_settings_file_that_is_a_folder_or_a_link_stops_the_start_and_is_left_alone(world, what):
    _folder, path = a_claw(world, None)
    elsewhere = os.path.join(world.home, "elsewhere.json")
    write_tree(world.home, {"elsewhere.json": "{}\n"})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if what == "folder":
        os.makedirs(path)
    else:
        os.symlink(elsewhere, path)
    assert world.conduct("start", "word-tools") == (
        3, "", (f"conduct: {path} is a {what}, not a file: it is left alone, and the script guard cannot be put in "
                "it: nothing was sent or opened\n"))
    assert read(elsewhere) == "{}\n" and calls(world, "send") == []


def a_ganglion_on_the_mac(world, text):
    nc = world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    guarded_template(world)
    says(nc, "SESSION=code")
    if text is not None:
        write(nc, {REL: text})
    world.duty({"recipes": None, "recipes-tools": None})
    return nc, os.path.join(nc, REL)


def test_a_ganglion_on_the_mac_with_its_mail_hook_is_given_the_guard_too(world):
    _nc, path = a_ganglion_on_the_mac(world, settings(shlex.quote(world.mail), **OWN))
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "")
    assert json.loads(read(path))["hooks"]["PreToolUse"] == [GUARD] and json.loads(read(path))["env"] == OWN["env"]
    assert f"Added the script guard to {path}" in out


def test_a_ganglion_on_the_mac_given_the_templates_whole_file_for_its_mail_hook_needs_nothing_more(world):
    _nc, path = a_ganglion_on_the_mac(world, None)
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "")
    assert read(path) == settings(shlex.quote(world.mail), GUARD)
    assert "Put the lobster-mail start hook in" in out and "guard" not in out
    assert "guard" not in calls(world, "send")[0]["stdin"]


def test_a_feeler_on_the_mac_is_never_given_the_guard_and_nothing_is_said(world):
    folder = os.path.join(world.non_code, "agents")
    own = settings(shlex.quote(world.mail), **OWN)
    write_tree(folder, {"lobster.conf": "KIND=feeler\nSELF=agents\nSISTER=\nMODEL=opus\nEFFORT=high\nSESSION=code\n",
                        "START-HERE.txt": "Start agents.\n", REL: own})
    guarded_template(world)
    world.duty({"agents": None})
    code, out, err = world.conduct("start", "agents")                        # Settled 179
    assert (code, err) == (0, "") and "guard" not in out and read(os.path.join(folder, REL)) == own
    assert "guard" not in calls(world, "send")[0]["stdin"]


@pytest.mark.parametrize("kind", ["non-code", "feeler"])
def test_a_cowork_ganglion_or_feeler_is_never_given_the_guard_and_nothing_is_said(world, kind):
    if kind == "non-code":
        folder = world.project("recipes", "non-code")
        world.project("recipes-tools", "code")
        name, boxes = "recipes", {"recipes": None, "recipes-tools": None}
    else:
        folder = os.path.join(world.non_code, "recipes")
        write_tree(folder, {"lobster.conf": "KIND=feeler\nSELF=recipes\nSISTER=\nMODEL=opus\nEFFORT=high\n",
                            "START-HERE.txt": "Start.\n"})
        name, boxes = "recipes", {"recipes": None}
    guarded_template(world)
    own = settings(shlex.quote(world.mail), **OWN)
    write(folder, {REL: own})
    world.duty(boxes)
    code, out, err = world.conduct("start", name)
    assert (code, err) == (0, "") and "guard" not in out and read(os.path.join(folder, REL)) == own


def test_a_settings_file_that_cannot_be_read_stops_the_start_and_is_left_alone(world):
    folder, path = a_claw(world)
    os.chmod(path, 0)
    try:
        assert world.conduct("start", "word-tools") == (
            3, "", (f"conduct: {path} cannot be read (Permission denied): check its permissions; nothing was sent "
                    "or opened\n"))
    finally:
        os.chmod(path, 0o644)
    assert not os.path.exists(os.path.join(folder, "_to_delete")) and calls(world, "send") == []


def test_a_guard_that_cannot_be_written_stops_the_start_and_the_file_is_where_it_was(world):
    folder, path = a_claw(world)
    before = read(path)
    write(folder, {"_to_delete": "a file, so nothing can be kept in it\n"})
    code, out, err = world.conduct("start", "word-tools")
    assert (code, out) == (4, "")
    assert err == (f"conduct: the script guard could not be put in {path} (Not a directory): nothing was sent or "
                   "opened\n")
    assert read(path) == before and calls(world, "send") == [] and calls(world, "open") == []


def test_a_template_whose_settings_cannot_be_filled_in_stops_the_start(world):
    _folder, path = a_claw(world)
    before = read(path)
    write_tree(world.template, {"code/.claude/settings.json": '{"a": {{NAME}}}\n'})
    code, out, err = world.conduct("start", "word-tools")
    assert (code, out) == (4, "")
    assert err.startswith("conduct: the template cannot be read: ") and "not valid JSON" in err
    assert calls(world, "send") == [] and read(path) == before


def test_ticket_settings_that_cannot_be_read_stop_the_start_before_the_guard_is_touched(world):
    folder, path = a_claw(world)
    before = read(path)
    write_tree(folder, {"backlog/config.yml": "task_prefix: WO\n"})
    config = os.path.join(folder, "backlog", "config.yml")
    os.chmod(config, 0)
    try:
        code, out, err = world.conduct("start", "word-tools")
    finally:
        os.chmod(config, 0o644)
    assert (code, out) == (3, "")
    assert err == (f"conduct: {config} cannot be read (Permission denied), so the prefix of word-tools's tickets is "
                   "not known: check its permissions\n")
    assert read(path) == before and calls(world, "send") == []


def test_a_templates_settings_that_are_not_an_object_give_no_guard(world):
    _folder, path = a_claw(world)
    before = read(path)
    write_tree(world.template, {"code/.claude/settings.json": "[]\n"})
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "") and "has no script guard: none was added" in out and read(path) == before
