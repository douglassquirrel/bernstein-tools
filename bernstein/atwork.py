"""Who is expected at work: the list `conduct check` keeps (PLAN.md, "The standing check", Settled 253; Request 137).

Nobody writes the list by hand. A look puts on it each project it sees alive and on duty; conduct's own verbs take a project off as they send its
Stop, Finish, Dormant or Dream; a handover that says "Carry on now: no" takes it off too. A record is {"on", "since", "why", "opening"}: since is
when it went on or off, and opening says that a restart was asked for, so that the old session's handover does not take it off.
"""

import datetime
import json
import re

from bernstein import keeping

STAMP = "%Y-%m-%dT%H:%M:%SZ"
SEEN = "its session was up and on duty"
DORMANT = "its session says it is dormant"
COWORK = "it runs in Claude Cowork"
WAIT = 5            # seconds a verb waits for its turn at the file, which nobody holds for more than a moment
# A handover's own word. Quoted, it is about handovers and not this one's.
CARRY_ON = re.compile(r"(?<![\"'“])carry on now:[\s*]*(yes|no)\b", re.IGNORECASE)


class ListRefused(ValueError):
    """The list cannot be read or written; the message says why."""


def stamp(when):
    return when.strftime(STAMP)


def when_of(text):
    """A stamp as a time in UTC. ValueError or TypeError for anything else."""
    return datetime.datetime.strptime(text, STAMP).replace(tzinfo=datetime.timezone.utc)


def carry_on(text):
    """"yes" or "no" as a handover's text says "Carry on now", or None where it does not, or says both."""
    said = {word.lower() for word in CARRY_ON.findall(text)}
    return said.pop() if len(said) == 1 else None


def put_on(records, name, why, now, opening=False):
    return {**records, name: {"on": True, "since": stamp(now), "why": why, "opening": opening}}


def taken_off(records, name, why, now):
    return {**records, name: {"on": False, "since": stamp(now), "why": why, "opening": False}}


def settle(records, seen, now):
    """The list after one look. seen: {project: {"alive": how many sessions, "since": when its duty began, or None, "dormant", "cowork",
    "handover": {"when", "says"} of one that waits, or None, "started": when its newest session began, or None}}. A project that was not seen stays as it is."""
    after = dict(records)
    for name, one in seen.items():
        record = after.get(name)
        at_work = bool(one["alive"]) and one["since"] is not None and not one["dormant"] and not one["cowork"]
        if record is None:
            if at_work:
                after = put_on(after, name, SEEN, now)
        elif record["on"]:
            why = reason_to_go(record, one)
            if why:
                after = taken_off(after, name, why, now)
            elif record["opening"] and at_work and one["since"] > when_of(record["since"]):
                after[name] = {**record, "opening": False}
        elif one["dormant"]:
            after[name] = {**record, "why": DORMANT}
        elif at_work and (record["why"] == DORMANT or is_next(record, one)):
            after = put_on(after, name, SEEN, now)
    return after


def is_next(record, one):
    """Whether the session on duty came after the project was taken off. The duty's own start does not always tell: a session that takes up a duty
    nobody gave back keeps the start it had."""
    off = when_of(record["since"])
    return one["since"] > off or (one["started"] is not None and one["started"] > off)


def reason_to_go(record, one):
    """Why a project on the list is expected no longer, or None."""
    if one["cowork"]:
        return COWORK
    if one["dormant"]:
        return DORMANT
    handover = one["handover"]
    if handover and handover["says"] == "no" and not record["opening"] and handover["when"] > when_of(record["since"]):
        return f"its handover of {handover['when']:%H:%M}Z says \"Carry on now: no\""
    return None


def is_record(record):
    try:
        when_of(record["since"])
        return isinstance(record["on"], bool) and isinstance(record["opening"], bool) and isinstance(record["why"], str)
    except (KeyError, TypeError, ValueError):
        return False


def load(path):
    """({project: record}, None), or (None, why the list cannot be read). No file is an empty list."""
    unread = f"{path} is not the list conduct check keeps"
    try:
        with open(path, encoding="utf-8") as f:
            records = json.load(f)["projects"]
    except FileNotFoundError:
        return {}, None
    except OSError as why:
        return None, f"{path} cannot be read ({why.strerror})"
    except (ValueError, KeyError, TypeError):
        return None, unread
    if not isinstance(records, dict) or not all(is_record(record) for record in records.values()):
        return None, unread
    return records, None


def keep(path, change):
    """Read the list, change it with change(records) and write it, in one turn at the file; the list as it is then. ListRefused when that
    cannot be done: a list that cannot be read is never written over."""
    try:
        with keeping.locked(path, wait=WAIT) as held:
            if not held:
                raise ListRefused(f"another run holds {path}")
            records, why = load(path)
            if why:
                raise ListRefused(why)
            after = change(records)
            if after != records:
                keeping.write_whole(path, json.dumps({"projects": after}, indent=1, sort_keys=True, ensure_ascii=False) + "\n")
            return after
    except OSError as why:
        raise ListRefused(f"{path} cannot be written ({why.strerror})")
