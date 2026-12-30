"""The lobster-mail start hook in a project's .claude/settings.json, by which a Claude Code session reads
its mail when it starts (PLAN.md, "A ganglion on the Mac: SESSION=code", step 5).

conform asks every pair for it. conduct start puts the template's file in a non-code project or a feeler whose
session is a Claude Code one and whose file lacks the hook, or puts the template's hooks in beside what the file holds
(with_mail), keeping the file as it was in the project's _to_delete/.

The same file holds lobster-tools' script guard, a PreToolUse hook for Bash (PLAN.md, "The script guard in every
project on the Mac"): guard_of, guard_state and with_guard find it, judge it against the template's and put it in.
And lobster-tools' compaction hook, a SessionStart hook running session-check compacted (PLAN.md, "The compaction
hook in every project on the Mac"): compact_of, compact_state and with_compact do the same for it.
"""

import json
import os
import re
import shlex

from bernstein import replacing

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


LOCAL = os.path.join(".claude", "settings.local.json")


def turned_off(folder):
    """The settings file of a project, as its path in the folder, whose "disableAllHooks" turns off every hook there, or None. Claude Code goes by
    settings.local.json before settings.json; a file that cannot be read, or is no settings, says nothing to it either."""
    for rel in (LOCAL, REL):
        try:
            with open(os.path.join(folder, rel), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and "disableAllHooks" in data:
            return rel if data["disableAllHooks"] is True else None
    return None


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
    return os.path.join(replacing.free(os.path.join(folder, "_to_delete", f"before-{what}-{stamp}")), REL)


def put(folder, text, kept=None):
    """Write the settings file whole (replacing.replace_all). With kept, a copy of the file that is there goes to that path first; without,
    there must be no file, and nothing is ever written over."""
    replacing.replace_all([replacing.Change(os.path.join(folder, REL), text.encode("utf-8"), kept)])


# The script guard (PLAN.md, "The script guard in every project on the Mac", Settled 178): lobster-tools'
# script-guard as a PreToolUse hook for Bash. Its text is always the template's; nothing of it is written here.

GUARD_WORD = re.compile(r'(?:^|[/\s"\'])script-guard(?=$|[\s"\'])')


# The compaction hook (PLAN.md, "The compaction hook in every project on the Mac", Settled 188): lobster-tools'
# session-check compacted as a SessionStart hook. Told apart by its command, never by its matcher, so that the
# lobster-mail start hook's entry is never taken for it. Its text too is always the template's.

COMPACT_WORD = re.compile(r'(?:^|[/\s"\'])session-check["\']?\s+compacted(?=$|[\s"\'])')


class NotSettings(Exception):
    """A settings file a hook cannot be put in: not JSON, not an object, or hooks not in Claude Code's form."""


def parted(entry, word):
    """(the hooks of one entry whose command the pattern word finds, its others); two empty lists where it is no entry."""
    hooks = entry.get("hooks") if isinstance(entry, dict) else None
    found = [isinstance(h, dict) and isinstance(h.get("command"), str) and bool(word.search(h["command"])) for h in hooks] if isinstance(hooks, list) else []
    return [h for h, ours in zip(hooks or [], found) if ours], [h for h, ours in zip(hooks or [], found) if not ours]


def runs(entry, word):
    """Whether one hook entry runs a command that the pattern word finds."""
    return bool(parted(entry, word)[0])


def holds(entry, wanted, word):
    """Whether an entry runs the wanted one's command just as that does, whatever the project runs beside it in the same entry."""
    return runs(entry, word) and parted(entry, word)[0] == parted(wanted, word)[0] and dict(entry, hooks=None) == dict(wanted, hooks=None)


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
    """"right" (the project's file runs the template's command as the template does), "older" (another such command), "absent", or "none"
    (the template has none, so there is nothing to put in). NotSettings for a file it cannot be put in."""
    wanted = first_of(template_text, event, word)
    _data, entries = entries_of(text, event)
    if wanted is None:
        return "none"
    if any(holds(entry, wanted, word) for entry in entries or []):
        return "right"
    return "older" if any(runs(entry, word) for entry in entries or []) else "absent"


def with_entry(text, template_text, event, word):
    """The settings file's text with the template's entry put in: an older one replaced where it was, or the
    template's appended to the event's list (made if there is none). What the project runs in the older one's entry
    beside it keeps an entry of its own there, with its matcher. Every other key and value is kept; the text
    is written as JSON with a two-space indent and a newline at the end."""
    wanted = first_of(template_text, event, word)
    data, entries = entries_of(text, event)
    entries = list(entries or [])
    at = next((i for i, entry in enumerate(entries) if runs(entry, word)), None)
    if at is None:
        entries.append(wanted)
    else:
        own = parted(entries[at], word)[1]
        entries[at:at + 1] = [wanted] + ([dict(entries[at], hooks=own)] if own else [])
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


# The lobster-mail start hook itself, where a settings file without it holds settings of the project's own.

MAIL_WORD = re.compile(r'(?:^|[/\s"\'])lobster-mail["\']?\s+start(?=\s)')


def with_allowed(text, template_text):
    """The settings file's text with the template's permissions.allow lines that it lacks, by which a session may run lobster-mail unasked; as it is where
    its permissions are not in Claude Code's form."""
    data, permissions = json.loads(text), json.loads(template_text).get("permissions")
    wanted = permissions.get("allow") if isinstance(permissions, dict) else None
    own = data.get("permissions", {})
    allowed = own.get("allow", []) if isinstance(own, dict) else None
    if not wanted or not isinstance(wanted, list) or not isinstance(allowed, list):
        return text
    data["permissions"] = dict(own, allow=allowed + [line for line in wanted if line not in allowed])
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def with_others(text, template_text):
    """The settings file's text with the template's hooks that are none of the three known here and that it has not, each after the event's own."""
    data, theirs = json.loads(text), json.loads(template_text)["hooks"]
    for event, entries in theirs.items():
        own = data["hooks"].get(event, [])
        if isinstance(entries, list) and isinstance(own, list):
            others = [entry for entry in entries if entry not in own and not any(runs(entry, word) for word in (MAIL_WORD, GUARD_WORD, COMPACT_WORD))]
            if others:
                data["hooks"][event] = own + others
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def allow_added(before, after):
    """The permissions.allow lines of a settings file's text that the text before it had not."""
    had, now = (allowed_in(json.loads(text)) for text in (before, after))
    return [line for line in now if line not in had]


def allowed_in(data):
    """The permissions.allow lines of a settings object; none where they are not in Claude Code's form."""
    own = data.get("permissions")
    lines = own.get("allow") if isinstance(own, dict) else None
    return lines if isinstance(lines, list) else []


def with_mail(text, template_text):
    """The settings file's text with every hook of the template's that it lacks or has in older words, the lobster-mail start hook first, beside what it
    holds; None where they cannot be put in: nothing in a text that is NotSettings is in force, and a template may name the mail hook in no entry."""
    try:
        if first_of(template_text, "SessionStart", MAIL_WORD) is None:
            return None
        text = with_entry(text, template_text, "SessionStart", MAIL_WORD)
        for state_in, put_in in ((guard_state, with_guard), (compact_state, with_compact)):
            if state_in(text, template_text) in ("absent", "older"):
                text = put_in(text, template_text)
        return with_allowed(with_others(text, template_text), template_text)
    except NotSettings:
        return None


def compact_of(text):
    """The first SessionStart entry of a settings file's text that runs session-check compacted, or None."""
    return first_of(text, "SessionStart", COMPACT_WORD)


def compact_state(text, template_text):
    """state_of for the compaction hook."""
    return state_of(text, template_text, "SessionStart", COMPACT_WORD)


def with_compact(text, template_text):
    """with_entry for the compaction hook."""
    return with_entry(text, template_text, "SessionStart", COMPACT_WORD)
