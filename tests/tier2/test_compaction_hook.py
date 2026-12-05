"""The compaction hook in every project on the Mac (PLAN.md, "The compaction hook in every project on the Mac", Settled
188): conduct start puts it in, and conform asks for it, from the template's .claude/settings.json. The hook, the guard
and the settings here are invented; nothing of the real template is."""

import json
import os
import shlex

import pytest
from conftest import write_tree
from test_conform import feeler_in_line, pair_in_line, write
from test_script_guard import GUARD, says, start_hook

COMPACT = {"matcher": "compact", "hooks": [{"type": "command", "command": "$HOME/l/session-check compacted"}]}
OLD_COMPACT = {"matcher": "compact", "hooks": [{"type": "command", "command": "/old/place/session-check compacted"}]}
REL = ".claude/settings.json"
STAMP = "2026-10-18-0940"
KEPT = f"_to_delete/before-compact-{STAMP}/.claude/settings.json"
OWN = {"env": {"HETZNER_HOST": "gpu-1 é"}, "permissions": {"allow": ["Bash(ls:*)"]}}


def settings(root, guard=None, compact=None, **more):
    """A settings file's text: the lobster-mail start hook for root, then the compaction hook and the guard if given."""
    hooks = {"SessionStart": [start_hook(root)] + ([compact] if compact else [])}
    if guard is not None:
        hooks["PreToolUse"] = [guard]
    return json.dumps(dict(more, hooks=hooks), indent=4) + "\n"


def template(world, compact=COMPACT):
    """The template's .claude/settings.json in each half: the mail hook, the compaction hook (if given) and, for the
    two halves of a pair, the guard."""
    write_tree(world.template, {f"{half}/.claude/settings.json": settings(
        "{{MAIL_ROOT_SHELL}}", GUARD if half != "feeler" else None, compact) for half in ("code", "non-code", "feeler")})


def ours(world, **kw):
    """A project's settings with the mail hook for this mail root, the guard, and anything more."""
    return settings(shlex.quote(world.mail), GUARD, **kw)


def calls(world, verb):
    return [c for c in world.calls() if c["args"][:1] == [verb] or c["prog"] == verb]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def a_claw(world, text="own"):
    """The lone claw word-tools, nobody on duty, the template with the hook; its settings file holds the mail hook, the
    guard and settings of its own ("own"), the given text, or nothing (None). Its folder and the file's path."""
    folder = world.project("word-tools", "code", sister="")
    template(world)
    if text == "own":
        text = ours(world, **OWN)
    if text is not None:
        write(folder, {REL: text})
    world.duty({"word-tools": None})
    return folder, os.path.join(folder, REL)


def a_feeler(world, text, session="code"):
    folder = os.path.join(world.non_code, "agents")
    conf = "KIND=feeler\nSELF=agents\nSISTER=\nMODEL=opus\nEFFORT=high\n" + (f"SESSION={session}\n" if session else "")
    write_tree(folder, {"lobster.conf": conf, "START-HERE.txt": "Start agents.\n"})
    template(world)
    if text is not None:
        write(folder, {REL: text})
    world.duty({"agents": None})
    return folder, os.path.join(folder, REL)


def a_ganglion(world, text, session="code"):
    nc = world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    template(world)
    if session:
        says(nc, f"SESSION={session}")
    if text is not None:
        write(nc, {REL: text})
    world.duty({"recipes": None, "recipes-tools": None})
    return nc, os.path.join(nc, REL)


# --- conduct start ---

def test_the_dry_run_says_the_hook_would_be_added_and_changes_nothing(world):
    folder, path = a_claw(world)
    before = read(path)
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert (f"Would add the compaction hook to {path}, keeping the file as it is in {os.path.join(folder, KEPT)}\n"
            "Would open:\n") in out
    assert read(path) == before and not os.path.exists(os.path.join(folder, "_to_delete"))
    assert calls(world, "send") == [] and calls(world, "open") == []


def test_start_adds_the_hook_after_the_start_hook_keeps_everything_else_and_the_file_as_it_was(world):
    folder, path = a_claw(world)
    before = read(path)
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    after = json.loads(read(path))
    assert after["hooks"]["SessionStart"] == [start_hook(shlex.quote(world.mail)), COMPACT]
    after["hooks"]["SessionStart"].pop()
    assert after == json.loads(before)
    assert read(os.path.join(folder, KEPT)) == before
    assert out.startswith(f"Added the compaction hook to {path} (the file as it was is in "
                          f"{os.path.join(folder, KEPT)}).\nSent the Start message to word-tools.\n")
    assert ("bernstein added lobster-tools' compaction hook (a SessionStart hook running session-check compacted) to\n"
            ".claude/settings.json just before this session started, keeping every other setting in it. The file as "
            f"it was is\n{KEPT}. Say so in the diary, and commit it with your next commit.\n\n"
            ) in calls(world, "send")[0]["stdin"]
    code, out, err = world.conduct("start", "--again", "word-tools")          # and the next start finds it right
    assert (code, err) == (0, "") and "compaction" not in out and "compaction" not in calls(world, "send")[1]["stdin"]
    assert sorted(os.listdir(os.path.join(folder, "_to_delete"))) == [f"before-compact-{STAMP}"]


def test_an_older_hook_is_brought_up_to_date_where_it_was(world):
    _folder, path = a_claw(world, None)
    write(_folder, {REL: ours(world, compact=OLD_COMPACT)})
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert f"Would bring the compaction hook in {path} up to date, keeping the file as it is in " in out
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    assert json.loads(read(path))["hooks"]["SessionStart"] == [start_hook(shlex.quote(world.mail)), COMPACT]
    assert f"Brought the compaction hook in {path} up to date (the file as it was is in " in out
    assert ("bernstein brought lobster-tools' compaction hook (a SessionStart hook running session-check compacted) in\n"
            ".claude/settings.json up to date just before this session started") in calls(world, "send")[0]["stdin"]


def test_a_start_that_adds_the_guard_and_the_hook_keeps_the_file_before_each(world):
    folder, path = a_claw(world, settings("ROOT", **OWN).replace("ROOT", shlex.quote(world.mail)))
    before = read(path)
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    after = json.loads(read(path))
    assert after["hooks"]["PreToolUse"] == [GUARD] and after["hooks"]["SessionStart"][1:] == [COMPACT]
    assert after["env"] == OWN["env"]
    guarded = read(os.path.join(folder, f"_to_delete/before-compact-{STAMP}/{REL}"))
    assert read(os.path.join(folder, f"_to_delete/before-guard-{STAMP}/{REL}")) == before
    assert json.loads(guarded)["hooks"]["PreToolUse"] == [GUARD] and "compacted" not in guarded
    assert f"Added the script guard to {path}" in out and f"Added the compaction hook to {path}" in out
    body = calls(world, "send")[0]["stdin"]
    assert "added lobster-tools' script guard" in body and "added lobster-tools' compaction hook" in body
    code, out, err = world.conduct("start", "--dry-run", "--again", "word-tools")
    assert (code, err) == (0, "") and "compaction" not in out and "guard" not in out


def test_the_dry_run_of_both_names_the_guards_kept_file_and_the_hooks(world):
    folder, path = a_claw(world, settings("ROOT").replace("ROOT", shlex.quote(world.mail)))
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert (f"Would add the script guard to {path}, keeping the file as it is in "
            f"{os.path.join(folder, '_to_delete', f'before-guard-{STAMP}', REL)}\n"
            f"Would add the compaction hook to {path}, keeping the file as it is in {os.path.join(folder, KEPT)}\n"
            ) in out
    assert not os.path.exists(os.path.join(folder, "_to_delete"))


def test_a_tools_project_with_no_settings_file_is_given_the_templates_whole_file_once(world):
    _folder, path = a_claw(world, None)
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "") and "compaction" not in out
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    assert read(path) == ours(world, compact=COMPACT)
    assert "compaction" not in out and "compaction" not in calls(world, "send")[0]["stdin"]


def test_with_no_settings_file_and_a_template_without_the_guard_the_hook_brings_the_templates_file(world):
    _folder, path = a_claw(world, None)
    write_tree(world.template, {"code/.claude/settings.json": settings("{{MAIL_ROOT_SHELL}}", compact=COMPACT)})
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert (f"Would put the template's .claude/settings.json, with the compaction hook, in {path}, which is not "
            "there.\n") in out
    assert not os.path.exists(path)
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    assert read(path) == settings(shlex.quote(world.mail), compact=COMPACT)
    assert (f"Put the template's .claude/settings.json, with the compaction hook, in {path} (there was no such "
            "file).\n") in out
    assert ("bernstein put the template's .claude/settings.json, with lobster-tools' compaction hook (a SessionStart\n"
            "hook running session-check compacted), in this project just before this session started: there was no "
            "such file. Say so in the diary,\nand commit it with your next commit.\n\n") in calls(world, "send")[0]["stdin"]


def test_while_the_template_has_no_hook_none_is_added_and_the_start_says_so(world):
    _folder, path = a_claw(world)
    template(world, compact=None)
    before = read(path)
    code, out, err = world.conduct("start", "--dry-run", "word-tools")
    assert (code, err) == (0, "")
    assert "The template's code/.claude/settings.json has no compaction hook: none would be added.\n" in out
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    assert "The template's code/.claude/settings.json has no compaction hook: none was added.\n" in out
    assert read(path) == before and "compaction" not in calls(world, "send")[0]["stdin"]
    os.remove(os.path.join(world.template, "code", REL))                    # nor when it has no such file at all
    code, out, err = world.conduct("start", "--again", "word-tools")
    assert (code, err) == (0, "") and "has no compaction hook: none was added" in out and read(path) == before


def test_a_templates_settings_that_are_not_an_object_give_no_hook(world):
    _folder, path = a_claw(world)
    before = read(path)
    write_tree(world.template, {"code/.claude/settings.json": "[]\n"})
    code, out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "") and "has no compaction hook: none was added" in out and read(path) == before


def test_a_hook_of_the_projects_own_and_its_other_hooks_are_kept_as_they_were(world):
    own_start = {"matcher": "resume", "hooks": [{"type": "command", "command": "say-hello"}]}
    post = {"matcher": "Edit", "hooks": [{"type": "command", "command": "fmt"}]}
    folder, path = a_claw(world, None)
    data = json.loads(ours(world))
    data["hooks"]["SessionStart"].append(own_start)
    data["hooks"]["PostToolUse"] = [post]
    write(folder, {REL: json.dumps(data)})
    code, _out, err = world.conduct("start", "word-tools")
    assert (code, err) == (0, "")
    after = json.loads(read(path))
    assert after["hooks"]["SessionStart"] == [start_hook(shlex.quote(world.mail)), own_start, COMPACT]
    assert after["hooks"]["PostToolUse"] == [post] and after["hooks"]["PreToolUse"] == [GUARD]


def test_a_settings_file_the_hook_cannot_be_put_in_stops_the_start_and_is_left_alone(world):
    text = '{"hooks": {"SessionStart": {}, "PreToolUse": []}}\n'
    folder, path = a_claw(world, text)
    write_tree(world.template, {"code/.claude/settings.json": settings("{{MAIL_ROOT_SHELL}}", compact=COMPACT)})
    for argv in (("start", "word-tools"), ("start", "--dry-run", "word-tools")):
        assert world.conduct(*argv) == (
            3, "", (f"conduct: {path} is not a settings file the compaction hook can be put in (its SessionStart hooks "
                    "are not a list): it is left alone; correct it or move it away, then start again: nothing was sent "
                    "or opened\n"))
    assert read(path) == text and not os.path.exists(os.path.join(folder, "_to_delete"))
    assert calls(world, "send") == [] and calls(world, "open") == []


def test_a_hook_that_cannot_be_written_stops_the_start_and_the_file_is_where_it_was(world):
    folder, path = a_claw(world)
    before = read(path)
    write(folder, {"_to_delete": "a file, so nothing can be kept in it\n"})
    code, out, err = world.conduct("start", "word-tools")
    assert (code, out) == (4, "")
    assert err == (f"conduct: the compaction hook could not be put in {path} (Not a directory): nothing was sent or "
                   "opened\n")
    assert read(path) == before and calls(world, "send") == [] and calls(world, "open") == []


def test_a_ganglion_on_the_mac_with_its_mail_hook_is_given_the_hook_too(world):
    _nc, path = a_ganglion(world, ours(world, **OWN))
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "")
    after = json.loads(read(path))
    assert after["hooks"]["SessionStart"][1:] == [COMPACT] and after["env"] == OWN["env"]
    assert f"Added the compaction hook to {path}" in out


def test_a_ganglion_on_the_mac_given_the_templates_whole_file_for_its_mail_hook_needs_nothing_more(world):
    _nc, path = a_ganglion(world, None)
    code, out, err = world.conduct("start", "recipes")
    assert (code, err) == (0, "")
    assert read(path) == ours(world, compact=COMPACT)
    assert "compaction" not in out and "compaction" not in calls(world, "send")[0]["stdin"]


def test_a_feeler_on_the_mac_is_given_the_hook_from_the_feelers_template_and_no_guard(world):
    folder, path = a_feeler(world, settings(shlex.quote(world.mail), **OWN))
    code, out, err = world.conduct("start", "--dry-run", "agents")
    assert (code, err) == (0, "")
    assert f"Would add the compaction hook to {path}, keeping the file as it is in {os.path.join(folder, KEPT)}\n" in out
    code, out, err = world.conduct("start", "agents")
    assert (code, err) == (0, "")
    assert json.loads(read(path)) == json.loads(settings(shlex.quote(world.mail), compact=COMPACT, **OWN))
    assert f"Added the compaction hook to {path}" in out and "guard" not in out
    assert "added lobster-tools' compaction hook" in calls(world, "send")[0]["stdin"]


def test_a_feeler_on_the_mac_with_no_settings_file_is_given_the_templates_whole_file_for_its_mail_hook(world):
    _folder, path = a_feeler(world, None)
    code, out, err = world.conduct("start", "agents")
    assert (code, err) == (0, "")
    assert read(path) == settings(shlex.quote(world.mail), compact=COMPACT)
    assert "Put the lobster-mail start hook in" in out and "compaction" not in out


def test_a_feeler_on_the_mac_says_when_the_feelers_template_has_no_hook(world):
    _folder, path = a_feeler(world, settings(shlex.quote(world.mail)))
    template(world, compact=None)
    before = read(path)
    code, out, err = world.conduct("start", "agents")
    assert (code, err) == (0, "")
    assert "The template's feeler/.claude/settings.json has no compaction hook: none was added.\n" in out
    assert read(path) == before


@pytest.mark.parametrize("kind", ["non-code", "feeler"])
def test_a_cowork_ganglion_or_feeler_is_never_given_the_hook_and_nothing_is_said(world, kind):
    maker = a_ganglion if kind == "non-code" else a_feeler
    folder, path = maker(world, None, session=None)
    own = settings(shlex.quote(world.mail), **OWN)
    write(folder, {REL: own})
    code, out, err = world.conduct("start", "recipes" if kind == "non-code" else "agents")
    assert (code, err) == (0, "") and "compaction" not in out and read(path) == own
    assert "compaction" not in calls(world, "send")[0]["stdin"]


# --- conform ---

ABSENT = ("  missing: the compaction hook (a SessionStart hook running session-check compacted) in "
          ".claude/settings.json\n")
OLDER = "  missing: the template's current compaction hook in .claude/settings.json\n"


def unguarded_template(world, compact=COMPACT):
    """The template's .claude/settings.json in each half with the mail hook and the compaction hook, and no guard, so
    that conform's words here are the compaction hook's alone."""
    write_tree(world.template, {f"{half}/.claude/settings.json": settings("{{MAIL_ROOT_SHELL}}", compact=compact)
                                for half in ("code", "non-code", "feeler")})


def test_conform_asks_every_tools_project_and_a_ganglion_on_the_mac_for_the_hook(world):
    nc, outer, _checkout = pair_in_line(world)
    unguarded_template(world)
    assert world.conform("recipes", "recipes-tools") == (
        1, (f"recipes (non-code): {nc}\n  in line\nrecipes-tools (code): {outer}\n{ABSENT}"
            "1 thing to bring into line.\n"), "")
    says(nc, "SESSION=code")
    assert world.conform("recipes", "recipes-tools") == (
        1, (f"recipes (non-code): {nc}\n{ABSENT}recipes-tools (code): {outer}\n{ABSENT}"
            "2 things to bring into line.\n"), "")


def test_conform_finds_the_templates_hook_in_line_and_another_one_older(world):
    nc, outer, _checkout = pair_in_line(world)
    unguarded_template(world)
    says(nc, "SESSION=code")
    root = shlex.quote(world.mail)
    write(nc, {REL: settings(root, compact=COMPACT, env={"A": "b"})})
    write(outer, {REL: settings(root, compact=OLD_COMPACT)})
    assert world.conform("recipes", "recipes-tools") == (
        1, (f"recipes (non-code): {nc}\n  in line\nrecipes-tools (code): {outer}\n{OLDER}"
            "1 thing to bring into line.\n"), "")


def test_conform_asks_for_no_hook_while_the_template_has_none(world):
    nc, _outer, _checkout = pair_in_line(world)
    says(nc, "SESSION=code")
    unguarded_template(world, compact=None)
    assert world.conform("recipes", "recipes-tools")[0] == 0
    write_tree(world.template, {"code/.claude/settings.json": "[]\n"})
    code, out, _err = world.conform("recipes", "recipes-tools")
    assert code == 0 and "compaction" not in out


def test_conform_says_when_a_settings_file_is_not_one_the_hook_can_be_put_in(world):
    _nc, outer, _checkout = pair_in_line(world)
    unguarded_template(world)
    write(outer, {REL: '{"hooks": {"SessionStart": {}}}\n'})
    code, out, _err = world.conform("recipes", "recipes-tools")
    assert code == 1
    assert ("  missing: a .claude/settings.json the compaction hook can be put in (its SessionStart hooks are not a "
            "list)\n") in out


def test_conform_asks_a_feeler_on_the_mac_for_the_hook_and_a_cowork_feeler_for_none(world):
    folder = feeler_in_line(world)
    unguarded_template(world)
    in_line = (0, f"agents (feeler): {folder}\n  in line\nThe feeler is in line.\n", "")
    assert world.conform("agents") == in_line
    says(folder, "SESSION=code")
    write(folder, {REL: settings(shlex.quote(world.mail))})
    code, out, err = world.conform("agents")
    assert (code, err) == (1, "") and out.startswith(f"agents (feeler): {folder}\n{ABSENT}")
    write(folder, {REL: settings(shlex.quote(world.mail), compact=COMPACT)})
    assert world.conform("agents") == in_line


def test_conform_asks_no_conductor_for_the_hook(world):
    folder = world.conductor("maestro")
    claw = world.project("maestro-tools", "code", sister="maestro")
    unguarded_template(world)
    write(claw, {REL: settings(shlex.quote(world.mail))})
    write(folder, {REL: settings(shlex.quote(world.mail))})
    code, out, _err = world.conform("maestro", "maestro-tools")
    conductor_part, claw_part = out.split("maestro-tools (code)")
    assert conductor_part.startswith(f"maestro (conductor): {folder}\n") and "compaction" not in conductor_part
    assert "compaction hook" in claw_part and code == 1


# --- refusals where the compaction hook is the first to look at the file ---

def a_claw_without_the_guard(world, text="own"):
    """A claw whose template has the compaction hook and no guard, so that no step before this one reads its file."""
    folder, path = a_claw(world, text)
    write_tree(world.template, {"code/.claude/settings.json": settings("{{MAIL_ROOT_SHELL}}", compact=COMPACT)})
    return folder, path


@pytest.mark.parametrize("what", ["folder", "link"])
def test_a_settings_file_that_is_a_folder_or_a_link_stops_the_start_and_is_left_alone(world, what):
    _folder, path = a_claw_without_the_guard(world, None)
    elsewhere = os.path.join(world.home, "elsewhere.json")
    write_tree(world.home, {"elsewhere.json": "{}\n"})
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if what == "folder":
        os.makedirs(path)
    else:
        os.symlink(elsewhere, path)
    for argv in (("start", "word-tools"), ("start", "--dry-run", "word-tools")):
        assert world.conduct(*argv) == (
            3, "", (f"conduct: {path} is a {what}, not a file: it is left alone, and the compaction hook cannot be put "
                    "in it: nothing was sent or opened\n"))
    assert read(elsewhere) == "{}\n" and calls(world, "send") == [] and calls(world, "open") == []


def test_a_settings_file_that_cannot_be_read_stops_the_start_and_is_left_alone(world):
    folder, path = a_claw_without_the_guard(world)
    os.chmod(path, 0)
    try:
        assert world.conduct("start", "word-tools") == (
            3, "", (f"conduct: {path} cannot be read (Permission denied): check its permissions; nothing was sent "
                    "or opened\n"))
    finally:
        os.chmod(path, 0o644)
    assert not os.path.exists(os.path.join(folder, "_to_delete")) and calls(world, "send") == []


def test_a_feelers_template_settings_that_cannot_be_filled_in_stop_the_start(world):
    _folder, path = a_feeler(world, settings(shlex.quote(world.mail)))
    before = read(path)
    write_tree(world.template, {"feeler/.claude/settings.json": '{"a": {{NAME}}}\n'})
    code, out, err = world.conduct("start", "agents")
    assert (code, out) == (4, "")
    assert err.startswith("conduct: the template cannot be read: ") and "not valid JSON" in err
    assert calls(world, "send") == [] and read(path) == before
