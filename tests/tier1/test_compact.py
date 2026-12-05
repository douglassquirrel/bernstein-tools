"""The compaction hook in a project's .claude/settings.json: lobster-tools' session-check compacted as a SessionStart
hook, found, judged against the template's and put in, keeping everything else, the lobster-mail start hook above all
(PLAN.md, "The compaction hook in every project on the Mac", Settled 188). The settings here are invented."""

import json

import pytest

from bernstein import hook

COMPACT = {"matcher": "compact", "hooks": [{"type": "command", "command": "$HOME/l/session-check compacted --x"}]}
START = {"matcher": "startup|resume|clear",
         "hooks": [{"type": "command", "command": "\"$HOME/l/lobster-mail\" start --project x --root /m"}]}
GUARD = {"matcher": "Bash", "hooks": [{"type": "command", "command": "$HOME/l/script-guard"}]}
TEMPLATE = json.dumps({"hooks": {"SessionStart": [START, COMPACT], "PreToolUse": [GUARD]}})
OWN = {"env": {"HETZNER": "gpu-1 é"}, "permissions": {"allow": ["Bash(ls:*)"]},
       "hooks": {"SessionStart": [START], "PreToolUse": [GUARD],
                 "PostToolUse": [{"matcher": "Edit", "hooks": [{"type": "command", "command": "fmt"}]}]}}


def text(data):
    return json.dumps(data, indent=4) + "\n"


def test_the_compaction_hook_is_found_in_the_templates_file_and_a_file_without_one_gives_none():
    assert hook.compact_of(TEMPLATE) == COMPACT
    assert hook.compact_of(text(OWN)) is None
    assert hook.compact_of(json.dumps({"hooks": {"SessionStart": [{"matcher": "compact", "hooks": [
        {"type": "command", "command": "$HOME/l/session-check start"}]}]}})) is None


@pytest.mark.parametrize("command", ["$HOME/l/session-check compacted", "/opt/session-check compacted --as x",
                                     "session-check compacted", '"$HOME/x y/session-check" compacted'])
def test_any_command_that_runs_session_check_compacted_is_the_compaction_hook(command):
    entry = {"matcher": "compact", "hooks": [{"type": "command", "command": command}]}
    assert hook.compact_of(json.dumps({"hooks": {"SessionStart": [START, entry]}})) == entry


@pytest.mark.parametrize("command", ["$HOME/l/not-session-check compacted", "$HOME/l/session-check compactedly",
                                     "$HOME/l/session-check start compacted-later"])
def test_a_command_that_only_looks_like_it_is_not_the_compaction_hook(command):
    entry = {"matcher": "compact", "hooks": [{"type": "command", "command": command}]}
    assert hook.compact_of(json.dumps({"hooks": {"SessionStart": [entry]}})) is None


def test_the_entry_is_told_apart_by_its_command_never_by_its_matcher():
    start_with_compact = dict(START, matcher="startup|resume|clear|compact")
    assert hook.compact_of(json.dumps({"hooks": {"SessionStart": [start_with_compact]}})) is None


def test_a_project_has_the_templates_hook_an_older_one_or_none_and_the_template_may_have_none():
    with_it = dict(OWN, hooks=dict(OWN["hooks"], SessionStart=[START, COMPACT]))
    older = dict(OWN, hooks=dict(OWN["hooks"], SessionStart=[START, {"matcher": "compact", "hooks": [
        {"type": "command", "command": "/old/place/session-check compacted"}]}]))
    assert hook.compact_state(text(with_it), TEMPLATE) == "right"
    assert hook.compact_state(text(older), TEMPLATE) == "older"
    assert hook.compact_state(text(OWN), TEMPLATE) == "absent"
    assert hook.compact_state(text(OWN), json.dumps({"hooks": {"SessionStart": [START]}})) == "none"


@pytest.mark.parametrize("settings, why", [("not json\n", "it is not valid JSON"), ("[1, 2]\n", "it is not a JSON object"),
                                           ('{"hooks": [1]}\n', "its hooks are not an object"),
                                           ('{"hooks": {"SessionStart": {}}}\n', "its SessionStart hooks are not a list")])
def test_a_file_the_hook_cannot_be_put_in_is_said_to_be_so(settings, why):
    with pytest.raises(hook.NotSettings, match=why):
        hook.compact_state(settings, TEMPLATE)


def test_the_hook_is_added_after_the_start_hook_and_nothing_else_changes():
    added = hook.with_compact(text(OWN), TEMPLATE)
    after = json.loads(added)
    assert after["hooks"]["SessionStart"] == [START, COMPACT]
    after["hooks"]["SessionStart"] = [START]
    assert after == OWN
    assert added.endswith("}\n") and "é" in added and added.startswith('{\n  "env": {')
    assert hook.compact_state(added, TEMPLATE) == "right"


def test_an_older_hook_is_replaced_where_it_was_and_a_file_with_no_session_start_hooks_gets_one():
    other = {"matcher": "resume", "hooks": [{"type": "command", "command": "say-hello"}]}
    old = {"matcher": "compact", "hooks": [{"type": "command", "command": "/old/session-check compacted"}]}
    assert json.loads(hook.with_compact(json.dumps({"hooks": {"SessionStart": [old, START, other]}}), TEMPLATE)) == {
        "hooks": {"SessionStart": [COMPACT, START, other]}}
    assert json.loads(hook.with_compact("{}", TEMPLATE)) == {"hooks": {"SessionStart": [COMPACT]}}
    assert json.loads(hook.with_compact(json.dumps({"hooks": {"PreToolUse": [GUARD]}}), TEMPLATE)) == {
        "hooks": {"PreToolUse": [GUARD], "SessionStart": [COMPACT]}}
