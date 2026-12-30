"""One setting of Claude Code's own at the top level of a project's .claude/settings.json (bernstein's Request 163): set or taken out in the file's text,
so that every other byte stays as it is. set-conf does the rest: who is on duty, the kept copy, the facts.

Only what LIMITS names can be set: never hooks, permissions, env or a model by this way.
"""

import json
import os
import re
from collections import namedtuple

from bernstein.hook import NotSettings

LOCAL = os.path.join(".claude", "settings.local.json")

# The settings that can be set, each a whole number with its bounds, as Claude Code's documentation gives them (read 30 December 2026)
LIMITS = {"bashOutputMaxChars": (4_000, 128_000)}

# text: the whole file's. was, now: the setting as it stood and stands, `"name": value`, or None where it is not there.
Change = namedtuple("Change", "text was now")
# One setting at the top level: its name, and where its name begins, and its value begins and ends.
Member = namedtuple("Member", "name start value end")

SPACE = re.compile(r"[ \t\r\n]*")


def value_of(name, given):
    """The value given for a setting, or None for an empty one, which takes it out. ValueError, in words, for any other than it may have."""
    least, most = LIMITS[name]
    if given == "":
        return None
    if re.fullmatch(r"[1-9][0-9]{0,8}", given) and least <= int(given) <= most:
        return int(given)
    raise ValueError(f"{name} is a whole number from {least} to {most}, or empty to take it out, not {given}")


def past_space(text, at):
    return SPACE.match(text, at).end()


def members(text):
    """(where the object's inside begins, its Members in their order) of a text that is known to be a JSON object."""
    read = json.JSONDecoder().raw_decode
    inside = text.index("{") + 1
    found, at = [], past_space(text, inside)
    while text[at] != "}":
        name, end = read(text, at)
        value = past_space(text, past_space(text, end) + 1)            # past the colon
        _value, end = read(text, value)
        found.append(Member(name, at, value, end))
        at = past_space(text, end)
        if text[at] == ",":
            at = past_space(text, at + 1)
    return inside, found


def change(text, name, value):
    """The Change that gives a settings file's text the setting with this value (None: without it), or None where it is so already. NotSettings where the
    text is no settings file, or names it twice."""
    try:
        data = json.loads(text)
    except ValueError:
        raise NotSettings("it is not valid JSON")
    if not isinstance(data, dict):
        raise NotSettings("it is not a JSON object")
    found = edited(text, name, value)
    if found is not None and json.loads(found.text) != {**{key: kept for key, kept in data.items() if key != name}, **({} if value is None else {name: value})}:
        raise TooMuch()
    return found


class TooMuch(Exception):
    """The new text says something else than the old one with the one setting changed: it is never to be written."""


def edited(text, name, value):
    """change, of a text that is known to be a JSON object."""
    inside, found = members(text)
    ours = [n for n, member in enumerate(found) if member.name == name]
    if len(ours) > 1:
        raise NotSettings(f"it names {name} twice")
    now = None if value is None else f'"{name}": {value}'
    if not ours:
        return None if value is None else Change(with_first(text, inside, found, now), None, now)
    member = found[ours[0]]
    was = f'"{name}": {text[member.value:member.end]}'
    if value is None:
        return Change(without(text, found, ours[0]), was, None)
    return None if was == now else Change(text[:member.value] + str(value) + text[member.end:], was, now)


def with_first(text, inside, found, now):
    """The text with a setting put before all others, so that no other line changes."""
    if not found:
        return text[:inside] + f"\n  {now}\n" + text[past_space(text, inside):]
    before = text[inside:found[0].start]                               # what sets the first one off: a new line and its indent, or nothing
    return text[:inside] + before + now + "," + (before or " ") + text[found[0].start:]


def without(text, found, at):
    """The text without one of its settings, and without the comma that was for it."""
    if len(found) == 1:
        return text[:text.index("{") + 1] + text[past_space(text, found[at].end):]
    if at + 1 < len(found):
        return text[:found[at].start] + text[found[at + 1].start:]
    return text[:found[at - 1].end] + text[found[at].end:]


def goes_before(folder, name):
    """The line that says that the project's settings.local.json, by which Claude Code goes first, sets it too, or that this is not known; "" where it
    does not, or there is no such file."""
    path = os.path.join(folder, LOCAL)
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return ""
    except (OSError, ValueError) as why:
        return (f"BEWARE: {path} cannot be read ({getattr(why, 'strerror', None) or 'it is not valid JSON'}), so whether it sets {name} too, by which Claude "
                "Code would go, is not known.\n")
    return f"BEWARE: {path} sets {name} too, and Claude Code goes by that one.\n" if isinstance(data, dict) and name in data else ""
