"""The script guard in a project's .claude/settings.json: lobster-tools' script-guard as a PreToolUse hook for Bash,
found, judged against the template's and put in, keeping everything else (PLAN.md, "The script guard in every
project on the Mac", Settled 178). The settings here are invented."""

import json

import pytest

from bernstein import hook

GUARD = {"matcher": "Bash", "hooks": [{"type": "command", "command": "$HOME/l/script-guard"}]}
START = {"hooks": [{"type": "command", "command": "\"$HOME/l/lobster-mail\" start --project x --root /m"}]}
TEMPLATE = json.dumps({"hooks": {"SessionStart": [START], "PreToolUse": [GUARD]}})
OWN = {"env": {"HETZNER": "gpu-1 é"}, "permissions": {"allow": ["Bash(ls:*)"]},
       "hooks": {"SessionStart": [START], "PostToolUse": [{"matcher": "Edit", "hooks": [{"type": "command",
                                                                                          "command": "fmt"}]}]}}


def text(data):
    return json.dumps(data, indent=4) + "\n"


def test_the_guard_is_found_in_the_templates_file_and_a_file_without_one_gives_none():
    assert hook.guard_of(TEMPLATE) == GUARD
    assert hook.guard_of(text(OWN)) is None
    assert hook.guard_of(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": "/usr/local/bin/not-the-guard"}]}]}})) is None


@pytest.mark.parametrize("command", ["$HOME/l/script-guard", "/opt/script-guard --strict", "script-guard",
                                     '"$HOME/x y/script-guard"'])
def test_any_command_that_runs_a_script_guard_is_a_guard(command):
    entry = {"matcher": "Bash", "hooks": [{"type": "command", "command": command}]}
    assert hook.guard_of(json.dumps({"hooks": {"PreToolUse": [entry]}})) == entry


def test_a_project_has_the_templates_guard_an_older_one_or_none_and_the_template_may_have_none():
    with_it = dict(OWN, hooks=dict(OWN["hooks"], PreToolUse=[GUARD]))
    older = dict(OWN, hooks=dict(OWN["hooks"], PreToolUse=[
        {"matcher": "Bash", "hooks": [{"type": "command", "command": "/old/place/script-guard"}]}]))
    assert hook.guard_state(text(with_it), TEMPLATE) == "right"
    assert hook.guard_state(text(older), TEMPLATE) == "older"
    assert hook.guard_state(text(OWN), TEMPLATE) == "absent"
    assert hook.guard_state(text(OWN), json.dumps({"hooks": {"SessionStart": [START]}})) == "none"


@pytest.mark.parametrize("settings", ["not json\n", "[1, 2]\n", '{"hooks": [1]}\n', '{"hooks": {"PreToolUse": {}}}\n'])
def test_a_file_the_guard_cannot_be_put_in_is_said_to_be_so(settings):
    with pytest.raises(hook.NotSettings):
        hook.guard_state(settings, TEMPLATE)


def test_the_guard_is_added_beside_every_other_hook_and_setting_and_nothing_else_changes():
    added = hook.with_guard(text(OWN), TEMPLATE)
    after = json.loads(added)
    assert after["hooks"].pop("PreToolUse") == [GUARD]
    assert after == OWN
    assert added.endswith("}\n") and "é" in added and added.startswith('{\n  "env": {')
    assert hook.guard_state(added, TEMPLATE) == "right"


def test_a_template_that_names_the_mail_hook_outside_its_hooks_has_none_to_put_in_beside_a_projects_settings():
    assert hook.with_mail("{}", '{"command": "lobster-mail start --project x --root /m"}') is None


OLD = {"type": "command", "command": "/old/script-guard"}
CHECK = {"type": "command", "command": "/own/check", "timeout": 5}


@pytest.mark.parametrize("entry, after", [
    ({"matcher": "Bash", "hooks": [OLD, CHECK]}, [GUARD, {"matcher": "Bash", "hooks": [CHECK]}]),
    ({"matcher": "Bash|Edit", "hooks": [CHECK, OLD]}, [GUARD, {"matcher": "Bash|Edit", "hooks": [CHECK]}])])
def test_a_projects_own_command_in_the_same_entry_as_an_older_guard_is_kept_as_it_was(entry, after):
    settings = json.dumps({"hooks": {"PreToolUse": [entry]}})
    assert hook.guard_state(settings, TEMPLATE) == "older"
    changed = hook.with_guard(settings, TEMPLATE)
    assert json.loads(changed) == {"hooks": {"PreToolUse": after}} and hook.guard_state(changed, TEMPLATE) == "right"


def test_the_templates_guard_with_a_projects_own_command_beside_it_is_right_and_with_another_matcher_is_not():
    both = GUARD["hooks"] + [CHECK]
    assert hook.guard_state(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": both}]}}), TEMPLATE) == "right"
    assert hook.guard_state(json.dumps({"hooks": {"PreToolUse": [{"matcher": "Edit", "hooks": both}]}}), TEMPLATE) == "older"


def test_the_guard_is_added_after_other_pre_tool_use_hooks_and_an_older_one_is_replaced_where_it_was():
    other = {"matcher": "Edit", "hooks": [{"type": "command", "command": "check-edit"}]}
    old = {"matcher": "Bash", "hooks": [{"type": "command", "command": "/old/script-guard"}]}
    assert json.loads(hook.with_guard(json.dumps({"hooks": {"PreToolUse": [other]}}), TEMPLATE)) == {
        "hooks": {"PreToolUse": [other, GUARD]}}
    assert json.loads(hook.with_guard(json.dumps({"hooks": {"PreToolUse": [old, other]}}), TEMPLATE)) == {
        "hooks": {"PreToolUse": [GUARD, other]}}
    assert json.loads(hook.with_guard("{}", TEMPLATE)) == {"hooks": {"PreToolUse": [GUARD]}}
