"""The size of a project's PLAN.md and DIARY.md against the limits lobster-tools' own settings file gives (Settled 218).
Sizes only: neither file is ever opened."""

import os
import re

# each file, and the setting in lobster-tools' file that holds its limit in bytes
SETTINGS = {"PLAN.md": "PLAN_MD_WARN", "DIARY.md": "DIARY_MD_WARN"}
DEFAULT = 100000
NUMBER = re.compile(r"[0-9]+(?:[,_][0-9]+)*")       # as lobster-tools reads its sizes


class LimitRefused(Exception):
    """A limit that is not a whole number of bytes, or a settings file that cannot be read."""


def limits(text):
    """{file: its limit} from the text of lobster-tools' settings file. Only the two lines are read: what the others
    say is lobster-tools' to judge."""
    found = {}
    for line in text.splitlines():
        key, equals, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not equals or key not in SETTINGS.values():
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        number = int(re.sub("[,_]", "", value)) if NUMBER.fullmatch(value) else 0
        if number < 1:
            raise LimitRefused(f'{key} is "{value}": give a whole number of bytes, such as {DEFAULT}')
        found[key] = number
    return {name: found.get(setting, DEFAULT) for name, setting in SETTINGS.items()}


def read_limits(path):
    """The limits from the settings file at path; the defaults where there is none."""
    try:
        with open(path, encoding="utf-8") as f:
            return limits(f.read())
    except FileNotFoundError:
        return limits("")
    except UnicodeDecodeError:
        raise LimitRefused("it is not plain UTF-8 text: save it again as UTF-8")
    except OSError as why:
        raise LimitRefused(f"it cannot be read ({why.strerror}): check its permissions")


def measure(folder):
    """{file: its size in bytes}, None for one that is not there."""
    paths = {name: os.path.join(folder, name) for name in SETTINGS}
    return {name: os.path.getsize(path) if os.path.isfile(path) else None for name, path in paths.items()}


def over(folder, limit):
    """The files of a project's folder over their limits, PLAN.md first: [{file, bytes, limit, setting}]."""
    return [{"file": name, "bytes": size, "limit": limit[name], "setting": SETTINGS[name]}
            for name, size in measure(folder).items() if size is not None and size > limit[name]]


def said(found):
    """One file over its limit, in words."""
    return f"{found['file']} is {found['bytes']:,} bytes, over the {found['limit']:,} of {found['setting']}"


def largest_first(projects):
    """Projects with something over, the one with the largest file first and by name where two are as large, each
    with its own files largest first: [{project, folder, files}]."""
    ordered = [dict(p, files=sorted(p["files"], key=lambda f: -f["bytes"])) for p in projects if p["files"]]
    return sorted(ordered, key=lambda p: (-p["files"][0]["bytes"], p["project"]))
