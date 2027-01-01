"""The standing check's rules: what is wrong with a project expected at work, how long it has been so, and what is to be done (PLAN.md, "The
standing check", Settled 253; Request 137). Everything here is worked out from what conduct read; nothing is read, run or written.

A project's facts are {"sessions": those alive in its folder, "watching": whether a mail watch of its own runs (None: not known), "unread":
[{"from", "subject", "sent", "urgent"}], "gathering": until when its mail watch gathers mail, or None, "pace", "handover": {"when", "says"} of one that waits, or None, "start": when a Start that waits unread was sent, or
None, "damped": whether its pace is relaxed on purpose, the rods being in, "asks": whether it waits for Squirrel's answer, "work": what its sessions run of their own, {"jobs": [{"seconds", "what"}], "helpers": how
many helper agents are writing}, or None where the processes could not be read}. A spell is one fault for as long as every look sees it: {"since", "acted": when it was rung
or set right, "told": when bernstein was told, "what"}.
"""

import datetime
import json

from bernstein import dayletter, filling
from bernstein.atwork import stamp, when_of


def minutes(n):
    return datetime.timedelta(minutes=n)


KINDS = ("gone", "pace", "asleep", "held", "blind")
IS = {"gone": "gone", "pace": "at the relaxed pace", "asleep": "asleep", "held": "held up", "blind": "out of sight"}
HEADS = {"gone": "GONE", "pace": "WRONG PACE", "asleep": "ASLEEP", "held": "HELD UP", "blind": "OUT OF SIGHT"}
GRACE = {"gone": minutes(3)}        # a restart has no session for a moment, between the old one and the next
SHORT = minutes(2)                  # the others': between two watches a session is idle with none
UNREAD = minutes(5)                 # mail an idle session has not read
HELD = minutes(20)                  # mail a busy one has not
DAMPED = minutes(60)                # mail that is not urgent, of a project at the relaxed pace while the rods are in: it is to read its mail seldom
WAKES = minutes(60)                 # a command of an idle session's own: its end wakes the session, but one this old may never end
STARTING = minutes(10)              # a Start that waits unread, while Squirrel opens the session
RING_WAIT = minutes(5)              # after a ring, before bernstein is told
GAP = minutes(5)                    # between two looks: more, and the Mac slept or nobody looked
HOUR, TIMES = minutes(60), 3        # so many rings, and settings of a pace, in an hour


def plural(n, one):
    return f"{n} {one}{'' if n == 1 else 's'}"


# --- what is wrong ---

def unread_words(unread, now, longer_than, counted_from):
    """What is said of the mail unread for longer than that, counted from no earlier than counted_from; None when there is none."""
    old = [m for m in unread if now - max(m["sent"], counted_from) > longer_than]
    if not old:
        return None
    first = min(old, key=lambda m: m["sent"])
    age = int((now - first["sent"]).total_seconds() // 60)
    return (f"{plural(len(old), 'message')} unread, {'the oldest ' if len(old) > 1 else ''}for {age} minutes "
            f"({json.dumps(first['subject'], ensure_ascii=False)} from {first['from']})")


def starting(one, now):
    return one["start"] is not None and now - one["start"] < STARTING


def present(one):
    """The sessions that are the project's now: none once it has handed over, though the old one may still be open."""
    return [] if one["handover"] else one["sessions"]


def job_words(job):
    age = "a time that is not known" if job["seconds"] is None else plural(int(job["seconds"] // 60), "minute")
    return f"{json.dumps(job['what'], ensure_ascii=False) if job['what'] else 'with no description'}, for {age}"


def work_words(jobs, helpers):
    """What sessions run of their own, in words; "" for nothing."""
    said = [f"{'a command' if len(jobs) == 1 else f'{len(jobs)} commands'} of its own running ({'; '.join(map(job_words, jobs))})"] if jobs else []
    said += [f"{'a helper agent' if helpers == 1 else f'{helpers} helper agents'} at work"] if helpers else []
    return " and ".join(said)


def will_wake(one):
    """What runs whose end will wake an idle session, in words; "" for nothing, or where it is not known. A command as old as WAKES, or of an age that is
    not known, does not count: it may never end, and would hide a session that sleeps."""
    if one["work"] is None:
        return ""
    jobs = [job for job in one["work"]["jobs"] if job["seconds"] is not None and job["seconds"] < WAKES.total_seconds()]
    return work_words(jobs, one["work"]["helpers"])


def gone_words(one):
    said = "no session is alive in its folder"
    if one["handover"]:
        says = one["handover"]["says"]
        said = f"it handed over at {one['handover']['when']:%H:%M}Z" + (f" (\"Carry on now: {says}\")" if says else "") + (
            " and no session has taken over")
        still = work_words(one["work"]["jobs"], one["work"]["helpers"]) if one["sessions"] and one["work"] else ""
        said += f"; its old session is still alive, with {still}" if still else ""
    return said + (f"; its Start of {one['start']:%H:%M}Z waits unread" if one["start"] else "")


UNKNOWN = "in a state that is not known"
CANNOT_TELL = "claude lists it as busy, and its transcript cannot tell whether its turn is over"


def doing(one):
    """What its sessions are doing, in a word or two: "idle" only when every one is, CANNOT_TELL where one may be busy or not, and UNKNOWN for a state
    that we have no name for."""
    states = [CANNOT_TELL if session["status"] == "busy" and session.get("unsure") else session["status"] for session in present(one)]
    if "busy" in states:
        return "busy"
    if "waiting" in states:
        return "at a question to Squirrel"
    if CANNOT_TELL in states:
        return CANNOT_TELL
    return "idle" if all(state == "idle" for state in states) else UNKNOWN


def app_says(ones):
    """What the app calls the states that we have no name for, in brackets."""
    named = sorted({session["status"] for one in ones for session in present(one) if session["status"] not in ("busy", "waiting", "idle", None)})
    return f"(the app says {', '.join(json.dumps(name, ensure_ascii=False) for name in named)})" if named else "(the app gives none)"


def all_unknown(ones):
    """Why nobody can be said to be awake, where of two projects or more with a session no one's state is known: it is then the app's listing that
    has changed, and not one session; else None."""
    there = [one for one in ones if present(one)]
    if len(there) < 2 or any(doing(one) != UNKNOWN for one in there):
        return None
    return f"no session is in a state that is known {app_says(there)}, so who is awake is not known"


def awake(one, wrong):
    """Whether a project is awake: True, False where no session is there or something is wrong with it, None where its state is not known."""
    return False if wrong or not present(one) else None if doing(one) in (UNKNOWN, CANNOT_TELL) else True


NOT_KNOWN = "not known"             # damped, where conduct cannot read whether the rods are in


def pressing(message):
    """Whether a message is rung for at any pace: an urgent one, or the Start of a session that may have broken off before it read it."""
    return message["urgent"] or message["from"] == "bernstein" and message["subject"].startswith("Start: ")


def damped(one):
    """Whether it is at the relaxed pace on purpose, the rods being in: it keeps no mail watch then, and is not to be woken for every message."""
    return bool(one.get("damped"))


def left_unread(one, now):
    """The mail that counts as unread: while its watch gathers mail, to hand it over all at once, only what is urgent, which is never gathered."""
    gathering = one["gathering"] is not None and one["gathering"] >= now
    return [m for m in one["unread"] if m["urgent"] or not gathering]


def judge(one, now, counted_from):
    """{kind: the words} for what is wrong with a project at this look."""
    unread = left_unread(one, now)
    if damped(one):
        unread = [m for m in unread if pressing(m) or now - max(m["sent"], counted_from) > DAMPED]
    if not present(one):
        return {} if starting(one, now) else {"gone": gone_words(one)}
    found = {"pace": "its mail pace is relaxed"} if one["pace"] == "relaxed" and not damped(one) else {}
    if doing(one) == "idle" and one["work"] is not None and not will_wake(one):
        wrong = ["no mail watch running"] if one["watching"] is False and not damped(one) else []
        mail = unread_words(unread, now, UNREAD, counted_from)
        wrong += [mail] if mail else []
        if wrong:
            found["asleep"] = "idle, with " + " and ".join(wrong)
        return found
    mail = unread_words(unread, now, HELD, counted_from)
    if mail:
        runs = will_wake(one) or "what it runs of its own not known"
        found["held"] = f"{doing(one)}, with " + (f"{runs} and {mail}" if doing(one) == "idle" else mail)
    return found


def well(one, now):
    """What is said of a project with nothing wrong."""
    if not present(one):
        return f"starting (its Start of {one['start']:%H:%M}Z waits for its session to open)" if one["start"] else "not there yet"
    if doing(one) == UNKNOWN:
        return f"{UNKNOWN} {app_says([one])}"
    if doing(one) != "idle":
        return doing(one)
    if damped(one) and not one["watching"] and not will_wake(one):
        return "idle at the relaxed pace; whether the rods are in is not known" if one["damped"] == NOT_KNOWN else "idle at the relaxed pace, the rods in"
    return {True: "idle, its mail watch running", False: f"idle, with {will_wake(one) or 'no mail watch running'}"}.get(
        one["watching"], "idle; whether its mail watch runs is not known")


# --- how long it has been so ---

def is_gap(last, now):
    """Whether so long has gone by since the last look (or the clock has gone back) that what it saw says nothing of now."""
    return last is None or not datetime.timedelta(0) <= now - when_of(last) <= GAP


def advance(spells, faults, unsure, now, gap):
    """The spells after a look. faults: {project: {kind: words}} of those expected; unsure: {project: the kinds that could not be seen}, whose
    spells stand. After a gap every wait begins again; what bernstein was told stays told."""
    after = {}
    for name in sorted({*faults, *unsure}):
        old, kept = spells.get(name, {}), {}
        for kind, what in faults.get(name, {}).items():
            before = old.get(kind)
            if before is None:
                kept[kind] = {"since": stamp(now), "acted": None, "told": None, "what": what}
            elif gap:
                kept[kind] = {**before, "since": stamp(now), "acted": before["acted"] and stamp(now), "what": what}
            else:
                kept[kind] = {**before, "what": what}
        kept.update({kind: old[kind] for kind in unsure.get(name, ()) if kind in old and kind not in kept})
        if kept:
            after[name] = kept
    return after


def acts_at(kind, spell):
    return when_of(spell["since"]) + GRACE.get(kind, SHORT)


# --- what is to be done ---

def recent(times, now):
    return [when for when in times if now - when_of(when) <= HOUR]


def unringable(one):
    """Why the session of an idle project may not be rung, or None."""
    there = present(one)
    if len(there) > 1:
        return f"{len(there)} sessions are alive in its folder"
    if one.get("astray"):
        return "its session is on another Claude account than the project"
    return "it waits for Squirrel's answer" if one["asks"] else None


def plan(name, spells, one, rings, paces, now):
    """What is to be done about a project's spells, in order: [{"project", "kind", "do": wait, pace, ring or tell, "words", "since", "when"}].
    when is the time a wait ends. one: its facts, or None where only bernstein can be told. rings and paces: when it was rung and its pace set."""
    steps = []

    def step(do, kind, words):
        steps.append({"project": name, "kind": kind, "do": do, "words": words, "since": when_of(spells[kind]["since"]),
                      "when": acts_at(kind, spells[kind])})
    pacing = False
    for kind in KINDS:
        spell = spells.get(kind)
        if spell is None or spell["told"]:
            continue
        lasting, what = now >= acts_at(kind, spell), spell["what"]
        if not lasting and not (kind == "asleep" and pacing):
            step("wait", kind, what)
        elif kind == "pace":
            if spell["acted"]:
                step("tell", kind, f"{what} again, though it was set to normal at {when_of(spell['acted']):%H:%M}Z")
            elif len(recent(paces, now)) >= TIMES:
                step("tell", kind, f"{what} again, though it was set to normal {TIMES} times in the last hour")
            else:
                pacing = True
                step("pace", kind, what)
        elif kind == "asleep":
            asleep_step(step, spell, what, one, rings, now)
        else:
            step("tell", kind, what)
    return steps


def asleep_step(step, spell, what, one, rings, now):
    """The one step for a session asleep: a ring, a word to bernstein, or none while a ring is given time."""
    if spell["acted"]:
        since = now - when_of(spell["acted"])
        if since >= RING_WAIT:
            step("tell", "asleep", f"{what}, {int(since.total_seconds() // 60)} minutes after it was rung")
    elif unringable(one):
        step("tell", "asleep", f"{what}; it was not rung: {unringable(one)}")
    elif len(recent(rings, now)) >= TIMES:
        step("tell", "asleep", f"{what}; it was rung {TIMES} times in the last hour already")
    else:
        step("ring", "asleep", what)


# --- what is said ---

def is_wrong(step):
    """"soups is gone", or for something the check itself cannot read "the check is blind"."""
    return f"{step['project']} is {IS[step['kind']]}" if step["project"] else "the check is blind"


def message(tells, now):
    """(subject, body) of the one message that tells bernstein what is new at this look."""
    subject = is_wrong(tells[0]) if len(tells) == 1 else f"{len(tells)} things need you"
    lines = []
    for step in tells:
        lead = is_wrong(step)
        lines.append(f"- {lead if step['project'] else lead.capitalize()}, since {step['since']:%H:%M}Z: {step['words']}.\n")
    return f"Factory check: {subject}", (
        f"From conduct check, {now:%Y-%m-%dT%H:%MZ}. It starts, stops and archives nothing; this is what it could not mend.\n\n"
        + "".join(lines) + "\nEach is said once for as long as it lasts. `conduct check --dry-run` says how everything is now; `conduct check --out "
        "PROJECT` takes one off the list of who is expected at work.\n")


# --- what is kept from one look to the next ---

def state_of(text):
    """What a look kept, from the text of its file: {"looked", "counted_from", "spells", "rings", "paces", "starts": when each session's start was
    judged, by its id, "growth": {its id: {"size": of its transcript when it was read, or None, "seen", "fast": None or {"since", "rate"}}}, "windows": {its
    id: what filling.seen gives}, "letter": [what dayletter.entry gives] (none of the four in a file from before Requests 148, 150, 158 and 164)}; of no
    look yet when text is None.
    ValueError when it is not that."""
    if text is None:
        return {"looked": None, "counted_from": None, "spells": {}, "rings": {}, "paces": {}, "starts": {}, "growth": {}, "windows": {}, "letter": []}
    kept = json.loads(text)
    try:
        kept.setdefault("starts", {})
        kept.setdefault("growth", {})
        kept.setdefault("windows", {})
        filling.check(kept["windows"])
        dayletter.check(kept.setdefault("letter", []))
        times = [kept["looked"], kept["counted_from"]] + [when for key in ("rings", "paces") for each in kept[key].values() for when in each]
        times += [*kept["starts"].values(), *(one["seen"] for one in kept["growth"].values()),
                  *(one["fast"]["since"] for one in kept["growth"].values() if one["fast"])]
        for spells in kept["spells"].values():
            for spell in spells.values():
                times += [spell["since"]] + [spell[key] for key in ("acted", "told") if spell[key] is not None]
                spell["what"] + ""
        for when in times:
            when_of(when)
        if any(one["size"] is not None and not isinstance(one["size"], int) for one in kept["growth"].values()):
            raise TypeError
    except (KeyError, TypeError, AttributeError):
        raise ValueError("not what a look keeps")
    return kept
