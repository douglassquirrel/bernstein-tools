"""Whether the rods are in: every project expected at work set to the relaxed mail pace on purpose, to save the allowance (PLAN.md, Settled 265).

`conduct rods in` and `conduct rods out` write it, and `conduct check` goes by it, for a pace that was set on purpose is not one to set right. It
is {"in", "since": when they went in or out, or None, "set": the projects that `in` set to relaxed, which `out` sets to normal again}.
"""

import json

from bernstein import keeping
from bernstein.atwork import stamp, when_of

WAIT = 5            # seconds a run waits for its turn at the file
OUT = {"in": False, "since": None, "set": []}


class NotKept(Exception):
    """Whether the rods are in could not be written; its text says why."""


def load(path):
    """(what is kept, None), or (None, why it cannot be read). No file: the rods are out."""
    unread = f"{path} is not what conduct rods keeps"
    try:
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
        when_of(kept["since"])
    except FileNotFoundError:
        return OUT, None
    except OSError as why:
        return None, f"{path} cannot be read ({why.strerror})"
    except (ValueError, KeyError, TypeError):
        return None, unread
    if not (isinstance(kept.get("in"), bool) and isinstance(kept.get("set"), list) and all(isinstance(name, str) for name in kept["set"])):
        return None, unread
    return kept, None


def went_in(kept, names, now):
    """What is kept once `in` has set these projects: from the first time on, with those it set then."""
    return {"in": True, "since": kept["since"] if kept["in"] else stamp(now), "set": sorted({*kept["set"], *names})}


def went_out(now):
    return {"in": False, "since": stamp(now), "set": []}


def keep(path, change):
    """Read what is kept, change it with change(kept) and write it whole, in one turn at the file; what is kept then."""
    try:
        with keeping.locked(path, wait=WAIT) as held:
            if not held:
                raise NotKept(f"another run holds {path}")
            kept, why = load(path)
            if why:
                raise NotKept(why)
            after = change(kept)
            keeping.write_whole(path, json.dumps(after, indent=1, ensure_ascii=False) + "\n")
            return after
    except OSError as why:
        raise NotKept(f"{path} cannot be written ({why.strerror})")
