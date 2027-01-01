"""The day's letter of `conduct check`: what bernstein is told once a day of sessions that started over budget or grow fast, where CHECK_LETTER gives a time
(Request 164; PLAN.md, "Request 164"). Pure: nothing is read, sent or kept here. What is kept for it between two looks is a list, the oldest first, of
{"project", "session": its name, "what": a key of SHORT, "words": what its mail would say, "seen": when a look saw it}.
"""

import datetime
import re

from bernstein.atwork import stamp, when_of

SHORT = {"started over budget": "started over budget", "is growing fast": "growing fast"}      # what may be kept, and how the subject has it
LAST = "Each is said once. `conduct startup PROJECT` and `conduct growth PROJECT` say all that a project's newest session read."


def time_of(value):
    """(the time of day in UTC that CHECK_LETTER gives, None), (None, None) where it is empty, or (None, why it is no time). It is not refused with the other
    settings: that would stop every command, and with them the letters."""
    if not value:
        return None, None
    if re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]Z?", value):
        return datetime.time(int(value[:2]), int(value[3:5])), None
    return None, f"CHECK_LETTER is {value}, which is no time of day in UTC, such as 06:00Z: what would wait for the day's letter goes at once"


def entry(one, what, now):
    """What is kept of a session: one is {"project", "session", "words"}."""
    return {"project": one["project"], "session": one["session"], "what": what, "words": one["words"], "seen": stamp(now)}


def goes(kept, at):
    """When what is kept is to go: the first set time after the oldest was seen."""
    seen = min(when_of(one["seen"]) for one in kept)
    that_day = datetime.datetime.combine(seen.date(), at, tzinfo=seen.tzinfo)
    return that_day if that_day > seen else that_day + datetime.timedelta(days=1)


def due(kept, at, now):
    """Whether the letter goes now; with no time set, whatever was kept goes at once."""
    return bool(kept) and (at is None or goes(kept, at) <= now)


def counted(kept):
    """How many there are of each, in words."""
    numbers = {what: sum(one["what"] == what for one in kept) for what in SHORT}
    return ", ".join(f"{numbers[what]} {short}" for what, short in SHORT.items() if numbers[what])


def line(one):
    return f"seen {when_of(one['seen']):%Y-%m-%dT%H:%MZ}: {one['project']}, session \"{one['session']}\", {one['what']}: {one['words']}"


def message(kept, now, why=None):
    """(subject, body) of the letter; why: what is wrong with the setting, for the last line."""
    return f"The day's letter: {counted(kept)}", (
        f"From conduct check, {now:%Y-%m-%dT%H:%MZ}. Nothing was done to any session.\n\n"
        + "".join(f"- {line(one)}\n" for one in kept) + f"\n{with_why(LAST, why)}\n")


def with_why(last, why):
    """The last line of a mail, followed by what is wrong with the setting, if anything is."""
    return f"{last} {why}." if why else last


def check(kept):
    """KeyError, TypeError or ValueError where what is kept is not of that shape."""
    if not isinstance(kept, list):
        raise TypeError
    for one in kept:
        when_of(one["seen"])
        if one["what"] not in SHORT or not all(isinstance(one[key], str) for key in ("project", "session", "words")):
            raise ValueError("not what is kept for the day's letter")
