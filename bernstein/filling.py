"""How full a session's context window is, and when bernstein is told of it (Request 158; PLAN.md, "Request 158").

`conduct check` asks `session-check context` for the figure of each session of a project expected at work; what is made of it is here. Pure: nothing is
read, sent or kept here. What is kept of a session between two looks is {"seen": when it was looked at, "told": None or {"when", "percent"} of what was
last said, "lost": None or {"since", "told"} while its figure is not known}.
"""

import datetime

from bernstein import succession
from bernstein.atwork import stamp, when_of

STEP = 10                                   # percentage points between two levels
URGENT = 80                                 # percent: LOBSTER-RULES.md has a session hand over from here whatever is left
AGAIN = datetime.timedelta(minutes=30)      # between two mails of a session from URGENT on that has reached no further level
DIP = 5                                     # points a figure may fall without a level being said twice; a compaction takes more
LOST = datetime.timedelta(minutes=10)       # a session that has just begun has no figure yet


def level(percent, warn):
    """The highest level reached: the warning, or one of those each STEP above it that are under 100; None under the warning."""
    return max((at for at in range(warn, max(100, warn + 1), STEP) if at <= percent), default=None)


def counted(there, since):
    """Those of a project's sessions whose windows are looked at. there: [(a session alive, when it began, or None, whether a mail watch of its own runs, or
    None where that is not known)]; since: when its mail duty was taken, or None. Of several, an older one has been followed by the newest, and may still be
    open: it counts only where it watches the mail itself, or may, where the duty is from before the newest began, or where it is not known which is the
    newest. All that began last count, a conversation and its copy among them."""
    sessions, began = [session for session, _when, _watching in there], [when for _session, when, _watching in there]
    if len(there) < 2 or None in began or (since is not None and since < max(began)):
        return sessions
    return [session for session, when, watching in there if when == max(began) or watching is not False]


def seen(before, percent, now, gap):
    """What is kept of a session after this look. Where the figure has fallen by more than a dip, as after a compaction, what was last said falls to it, so
    that the levels are said again. gap: whether so long has gone by since the last look that every wait begins again."""
    said, lost = (before["told"], before["lost"]) if before else (None, None)
    if percent is None:
        if lost is None or (gap and not lost["told"]):
            lost = {"since": stamp(now), "told": False}
        return {"seen": stamp(now), "told": said, "lost": lost}
    if said and percent < said["percent"] - DIP:
        said = dict(said, percent=percent)
    return {"seen": stamp(now), "told": said, "lost": None}


def due(entry, percent, warn, now, busy=False):
    """What bernstein is to be told of a session now: the level its window has reached, "lost" where the figure has not been known for LOST, or None. busy:
    whether it is at work for certain: the warning level alone is then not said (Request 164), and is due once it no longer is."""
    if percent is None:
        return "lost" if not entry["lost"]["told"] and now - when_of(entry["lost"]["since"]) >= LOST else None
    if busy and percent < min(warn + STEP, URGENT):
        return None
    reached, said = level(percent, warn), entry["told"]
    if reached is None or said is None:
        return reached
    pressing = percent >= URGENT and (said["percent"] < URGENT or now - when_of(said["when"]) >= AGAIN)
    return reached if pressing or reached > (level(said["percent"], warn) or 0) else None


def told(entry, percent, now):
    """What is kept of a session once bernstein has been told."""
    if percent is None:
        return dict(entry, lost=dict(entry["lost"], told=True))
    return dict(entry, told={"when": stamp(now), "percent": percent})


def check(kept):
    """KeyError, TypeError or ValueError where what is kept of the sessions, {id: what `seen` gives}, is not of that shape."""
    for entry in kept.values():
        when_of(entry["seen"])
        if entry["told"] is not None:
            when_of(entry["told"]["when"])
            entry["told"]["percent"] + 0
        if entry["lost"] is not None:
            when_of(entry["lost"]["since"])
            entry["lost"]["told"]


# --- what is said ---

def growth_words(grown):
    """How fast a session grows, from growth.read's figures, or None where its transcript cannot be read."""
    if grown is None or grown["rate"] is None:
        return f"how fast it grows is not known ({grown['why'] if grown else 'its transcript cannot be read'})"
    if grown["rate"] <= 0:
        return f"it has not grown over its last {grown['replies']} replies"
    return f"it grows by {grown['rate']:,} tokens a reply over its last {grown['replies']}"


def doing_words(doing, since, now):
    """What a session does, and since when (a stamp, or None)."""
    return f"{doing}, since when is not known" if since is None else f"{doing} since {succession.said(since, now)}"


def reached_words(figure, grown, doing, since, now):
    """What bernstein is told of a window that is filling; figure: session-check's."""
    return (f"{figure['percent']}% of its context window, {figure['tokens']:,} of {figure['window']:,} tokens; {growth_words(grown)}; "
            f"{doing_words(doing, since, now)}; it has not handed over.")


def lost_words(since, why, now):
    return f"how full its context window is has not been known since {succession.said(since, now)}: {why}."


def mail_words(ones, warn):
    """The subject for one, for several, and the last line, of the mail that says these windows are filling (overstarts.message)."""
    unless = " (not while it is busy)" if warn < URGENT else ""
    last = (f"Each is said once at {warn}%{unless} and at each {STEP} above it; from {URGENT}% it is urgent, and said again every {AGAIN.seconds // 60} minutes until "
            "the session has handed over or ended.")
    return f"Window at {ones[0]['percent']}%: {{}}", "{} windows are filling", last


LOST_MAIL = ("Window not known: {}", "{} windows are not known", "It may be full. Each is said once for as long as it lasts.")


def line_words(windows):
    """What a project's line ends with: how full the window of each of its sessions is."""
    said = ["window not known" if one["percent"] is None else f"{one['percent']}%" for one in windows]
    return f", {' and '.join(said)}" if said else ""
