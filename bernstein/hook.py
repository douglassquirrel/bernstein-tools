"""The lobster-mail start hook in a project's .claude/settings.json, by which a Claude Code session reads
its mail when it starts (PLAN.md, "A ganglion on the Mac: SESSION=code", step 5).

conform asks every pair for it. conduct start puts the template's file in a non-code project or a feeler whose
session is a Claude Code one and whose file lacks the hook, keeping the file it replaces in the project's _to_delete/.

The same file holds lobster-tools' script guard, a PreToolUse hook for Bash (PLAN.md, "The script guard in every
project on the Mac"): guard_of, guard_state and with_guard find it, judge it against the template's and put it in.
And lobster-tools' compaction hook, a SessionStart hook running session-check compacted (PLAN.md, "The compaction
hook in every project on the Mac"): compact_of, compact_state and with_compact do the same for it.
"""

import json
import os
import re
import shlex

REL = os.path.join(".claude", "settings.json")


def has_root(text, root):
    """Whether a hook's JSON text passes this mail root to --root, as one shell word."""
    word = json.dumps(shlex.quote(root), ensure_ascii=False)[1:-1]
    return re.search(rf' --root {re.escape(word)}(?=[\s"])', text) is not None


def has_start(text):
    """Whether a settings file's text runs lobster-mail start for the project."""
    return "lobster-mail" in text and " start --project" in text.replace('\\"', "")


def right(text, root):
    """Whether a settings file's text has the lobster-mail start hook for this mail root, whatever else it holds."""
    return has_start(text) and has_root(text, root)


class NotAFile(Exception):
    """A project's .claude/settings.json is a folder or a link; the message says which."""


def state(folder, root):
    """"missing", "right" or "wrong" for the settings file in a project's folder. NotAFile for a folder or a
    link, which is never read or replaced; OSError if the file cannot be read."""
    path = os.path.join(folder, REL)
    if os.path.islink(path):
        raise NotAFile("link")
    if not os.path.lexists(path):
        return "missing"
    if not os.path.isfile(path):
        raise NotAFile("folder")
    with open(path, encoding="utf-8", errors="replace") as f:
        return "right" if right(f.read(), root) else "wrong"


def kept_place(folder, stamp, what="hook"):
    """Where a settings file that is replaced goes: a folder in the project's _to_delete/ that is not there yet,
    before-hook-<stamp> (or before-guard-<stamp> for the script guard, before-compact-<stamp> for the compaction
    hook)."""
    base = os.path.join(folder, "_to_delete", f"before-{what}-{stamp}")
    kept, n = base, 1
    while os.path.lexists(kept):
        n += 1
        kept = f"{base}-{n}"
    return os.path.join(kept, REL)


def put(folder, text, kept=None):
    """Write the settings file. With kept, the file that is there is moved to that path first (its folders
    are made); without, there must be no file, and nothing is ever written over."""
    path = os.path.join(folder, REL)
    if kept:
        os.makedirs(os.path.dirname(kept))
        os.replace(path, kept)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "x", encoding="utf-8", newline="") as f:
        f.write(text)


# The script guard (PLAN.md, "The script guard in every project on the Mac", Settled 178): lobster-tools'
# script-guard as a PreToolUse hook for Bash. Its text is always the template's; nothing of it is written here.

GUARD_WORD = re.compile(r'(?:^|[/\s"\'])script-guard(?=$|[\s"\'])')


# The compaction hook (PLAN.md, "The compaction hook in every project on the Mac", Settled 188): lobster-tools'
# session-check compacted as a SessionStart hook. Told apart by its command, never by its matcher, so that the
# lobster-mail start hook's entry is never taken for it. Its text too is always the template's.

COMPACT_WORD = re.compile(r'(?:^|[/\s"\'])session-check["\']?\s+compacted(?=$|[\s"\'])')


class NotSettings(Exception):
    """A settings file a hook cannot be put in: not JSON, not an object, or hooks not in Claude Code's form."""


def runs(entry, word):
    """Whether one hook entry runs a command that the pattern word finds."""
    hooks = entry.get("hooks") if isinstance(entry, dict) else None
    return isinstance(hooks, list) and any(
        isinstance(h, dict) and isinstance(h.get("command"), str) and word.search(h["command"]) for h in hooks)


def entries_of(text, event):
    """(the settings as an object, its list of entries for the hook event, or None when it has none). NotSettings
    for a file a hook cannot be put in."""
    try:
        data = json.loads(text)
    except ValueError:
        raise NotSettings("it is not valid JSON")
    if not isinstance(data, dict):
        raise NotSettings("it is not a JSON object")
    hooks = data.get("hooks", {})
    if not isinstance(hooks, dict):
        raise NotSettings("its hooks are not an object")
    entries = hooks.get(event)
    if entries is not None and not isinstance(entries, list):
        raise NotSettings(f"its {event} hooks are not a list")
    return data, entries


def first_of(text, event, word):
    """The first entry for the event in a settings file's text that runs a command the pattern finds, or None."""
    _data, entries = entries_of(text, event)
    return next((entry for entry in entries or [] if runs(entry, word)), None)


def state_of(text, template_text, event, word):
    """"right" (the project's file has the template's entry), "older" (another such entry), "absent", or "none"
    (the template has none, so there is nothing to put in). NotSettings for a file it cannot be put in."""
    wanted = first_of(template_text, event, word)
    _data, entries = entries_of(text, event)
    if wanted is None:
        return "none"
    if wanted in (entries or []):
        return "right"
    return "older" if any(runs(entry, word) for entry in entries or []) else "absent"


def with_entry(text, template_text, event, word):
    """The settings file's text with the template's entry put in: an older one replaced where it was, or the
    template's appended to the event's list (made if there is none). Every other key and value is kept; the text
    is written as JSON with a two-space indent and a newline at the end."""
    wanted = first_of(template_text, event, word)
    data, entries = entries_of(text, event)
    entries = list(entries or [])
    at = next((i for i, entry in enumerate(entries) if runs(entry, word)), None)
    if at is None:
        entries.append(wanted)
    else:
        entries[at] = wanted
    data.setdefault("hooks", {})[event] = entries
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def guard_of(text):
    """The first PreToolUse entry of a settings file's text that runs a script-guard, or None."""
    return first_of(text, "PreToolUse", GUARD_WORD)


def guard_state(text, template_text):
    """state_of for the script guard."""
    return state_of(text, template_text, "PreToolUse", GUARD_WORD)


def with_guard(text, template_text):
    """with_entry for the script guard."""
    return with_entry(text, template_text, "PreToolUse", GUARD_WORD)


def compact_of(text):
    """The first SessionStart entry of a settings file's text that runs session-check compacted, or None."""
    return first_of(text, "SessionStart", COMPACT_WORD)


def compact_state(text, template_text):
    """state_of for the compaction hook."""
    return state_of(text, template_text, "SessionStart", COMPACT_WORD)


def with_compact(text, template_text):
    """with_entry for the compaction hook."""
    return with_entry(text, template_text, "SessionStart", COMPACT_WORD)
