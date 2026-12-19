"""What conduct watch finds stuck on a task's path (PLAN.md, "`conduct watch`", Settled 200): the events of the sessions
alive in a project's folder, of bernstein's new mail, of a stale duty and of the card, and what has been said already.

Everything here only reads, but for the one state file conduct watch keeps. An event is a dict: its key (what makes it the
same event at the next look), project, kind, what (the words after the project), since (a UTC stamp) and needs (the
sources it is read from, so that it is kept, not dropped, while one of them cannot be read).
"""

import datetime
import glob
import json
import os

from bernstein import tokenbudget
from bernstein.context import BLOCK, TRANSCRIPT_ID, newest_reply, stamp

WAITS_AT = {"AskUserQuestion": "at a question", "ExitPlanMode": "to accept a plan"}
NOTHING_KNOWN = {"found": False, "text": None, "tool": None, "when": None}


def at(when):
    """A datetime as lobster-mail's UTC stamp."""
    return f"{when.astimezone(datetime.timezone.utc):%Y-%m-%dT%H:%M:%SZ}"


def reply_end(transcripts, transcript_id, block=BLOCK):
    """How the newest reply in the transcript of that name ends: found (whether there is one transcript of that name),
    text (its last text, when its last part is text), tool (the tool it calls, when its last part is a call) and when."""
    if not isinstance(transcript_id, str) or not TRANSCRIPT_ID.fullmatch(transcript_id):
        return dict(NOTHING_KNOWN)
    paths = glob.glob(os.path.join(glob.escape(transcripts), "*", transcript_id + ".jsonl"))
    if len(paths) != 1:
        return dict(NOTHING_KNOWN)
    try:
        row = newest_reply(paths[0], block)
    except OSError:
        return dict(NOTHING_KNOWN)
    found = {"found": True, "text": None, "tool": None, "when": None}
    message = row.get("message") if row is not None else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, list) or not content or not isinstance(content[-1], dict):
        return found
    last = content[-1]
    if last.get("type") == "text" and isinstance(last.get("text"), str):
        found["text"] = last["text"]
    elif last.get("type") == "tool_use" and isinstance(last.get("name"), str):
        found["tool"] = last["name"]
    found["when"] = stamp(row.get("timestamp"))
    return found


def asked_of(end):
    """{"asked", "tool"} for a reply_end: whether the reply ends in a question (None when no reply was read) and the tool
    it ends in a call of, when it does."""
    read = end["when"] is not None or end["text"] is not None or end["tool"] is not None
    asked = None if not read else (end["text"] is not None and end["text"].rstrip().endswith("?"))
    return {"asked": asked, "tool": end["tool"]}


def event(key, project, kind, what, since, needs):
    return {"key": key, "project": project, "kind": kind, "what": what, "since": since, "needs": list(needs)}


def called(session):
    name = session.get("name")
    return "a session with no name" if name is None else "its session " + json.dumps(name, ensure_ascii=False)


def session_events(project, sessions, ends, now):
    """(the events of the sessions alive in a project's folder, the idle sessions whose transcript was not found). ends
    gives reply_end for a session's id, and is asked only of a session waiting or idle."""
    events, missing = [], []
    for session in sessions:
        if session.get("status") not in ("waiting", "idle"):
            continue
        sid = session.get("id")
        end = ends(sid)
        if session["status"] == "waiting":
            tool = end["tool"]
            how = WAITS_AT.get(tool) or (f"to approve a call of {tool}" if tool else "")
            events.append(event(f"waiting|{project}|{sid}|{end['when']}", project, "waiting",
                                f"{called(session)} is waiting for Squirrel" + (f" {how}" if how else ""),
                                end["when"] or at(now), ["live"]))
        elif not end["found"]:
            missing.append(session)
        elif end["text"] is not None and end["text"].rstrip().endswith("?"):
            events.append(event(f"asked|{project}|{sid}|{end['when']}", project, "asked",
                                f"{called(session)} is idle, and its last reply ends with a question",
                                end["when"] or at(now), ["live"]))
    return events, missing


def context_events(project, sessions, figure_of, warn):
    """The context events of the sessions alive in a project's folder (Settled 202): one for each session whose figure
    has reached warn, at the highest of warn and each 10 more below 100 it has reached. figure_of gives {percent, when}
    for a session's id, or None."""
    events = []
    for session in sessions:
        sid = session.get("id")
        figure = figure_of(sid)
        if figure is None or figure["percent"] < warn:
            continue
        level = max(n for n in range(warn, 100, 10) if n <= figure["percent"])
        found = event(f"context|{project}|{sid}|{level}", project, "context",
                      f"{called(session)} is at {figure['percent']}% of its context window", figure["when"], ["live"])
        found["percent"] = figure["percent"]
        events.append(found)
    return events


def budget_events(project, sessions, measures_of, startup_budget, request_budget):
    """The budget events of the sessions alive in a project's folder (Request 90, D): for each session over its start-up
    budget one, at the level it has reached (over, or over by 20%, each said once), and for each over its request budget
    one. measures_of gives a session's figure with the five measures, or None; a session whose measures are not known is
    never said to be over."""
    events = []
    for session in sessions:
        sid = session.get("id")
        figure = measures_of(sid)
        found = tokenbudget.verdict(figure, startup_budget, request_budget)
        said = tokenbudget.marks(figure, found)
        levels = ([("startup20" if found["startup_over_by_20"] else "startup")] if found and found["startup_over"] else []
                  ) + (["request"] if found and found["request_over"] else [])
        for level, mark in zip(levels, said):
            events.append(event(f"budget|{project}|{sid}|{level}", project, "budget", f"{called(session)}: {mark}",
                                figure["as_of"], ["live"]))
    return events


def question_events(project, sessions, ends, now, wait):
    """conduct watch --problems' question-waiting events (Settled 207): a session at a question, a plan or an approval, or
    idle on a question, whose newest reply is more than wait minutes old; once per wait, by the session and that reply."""
    events = []
    for session in sessions:
        if session.get("status") not in ("waiting", "idle"):
            continue
        end = ends(session.get("id"))
        when = sent_at(end["when"])
        if when is None or now - when <= datetime.timedelta(minutes=wait):
            continue
        if session["status"] == "waiting":
            tool = end["tool"]
            how = WAITS_AT.get(tool) or (f"to approve a call of {tool}" if tool else "")
            what = f"has waited {minutes(now, when)} minutes for Squirrel" + (f" {how}" if how else "")
        elif end["found"] and end["text"] is not None and end["text"].rstrip().endswith("?"):
            what = f"has waited {minutes(now, when)} minutes on the question its last reply ends with"
        else:
            what = None                                   # idle, and not on a question
        if what is not None:
            events.append(event(f"question-waiting|{project}|{session.get('id')}|{end['when']}", project,
                                "question-waiting", f"{called(session)} {what}", end["when"], ["live"]))
    return events


def mail_events(projects, messages):
    """The events of bernstein's new mail, as `lobster-mail check --json` lists it: one for each message from a named
    project. ValueError when the listing is not the shape expected."""
    if not isinstance(messages, list) or not all(
            isinstance(m, dict) and all(isinstance(m.get(k), str) for k in ("id", "from", "subject", "date"))
            for m in messages):
        raise ValueError("not the expected listing")
    return [event(f"mail|{m['from']}|{m['id']}", m["from"], "mail",
                  "mail to bernstein: " + json.dumps(m["subject"], ensure_ascii=False), m["date"], ["mail"])
            for m in messages if m["from"] in projects]


def stale_event(project, beat):
    """A session alive in the project's folder whose duty is stale (Settled 205: kind not-watching)."""
    return event(f"stale|{project}|{beat}", project, "not-watching",
                 f"its session is alive but not watching mail (its duty is stale, last beat {beat})", beat, ["duty", "live"])


def sent_at(text):
    """A message's Date as a datetime in UTC, or None when it is not lobster-mail's stamp."""
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


def unread_events(project, messages, pace, warn, now):
    """The events of a watched project's new mail, as `lobster-mail check --json` lists it (Settled 205): each message
    unread for more than the limit by the mailbox's pace (warn minutes at normal or no pace, half at eager, none at
    relaxed). ValueError when the listing is not the shape expected."""
    if not isinstance(messages, list) or not all(
            isinstance(m, dict) and all(isinstance(m.get(k), str) for k in ("id", "from", "subject", "date"))
            for m in messages):
        raise ValueError("not the expected listing")
    if pace == "relaxed":
        return []
    limit = datetime.timedelta(minutes=warn / 2 if pace == "eager" else warn)
    events = []
    for m in messages:
        when = sent_at(m["date"])
        if when is None or now - when <= limit:
            continue
        events.append(event(f"unread|{project}|{m['id']}", project, "unread",
                            f"mail waits unread for {minutes(now, when)} minutes: "
                            f"{json.dumps(m['subject'], ensure_ascii=False)} from {m['from']}",
                            m["date"], ["duty", f"mailbox:{project}"]))
    return events


def from_epoch(value):
    """card's seconds since 1970 as a datetime in UTC, or None when it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return datetime.datetime.fromtimestamp(value, datetime.timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def number(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def size_of(job):
    """A job's size in seconds as card counts it: its size, else its limit (a job queued before sizes were kept); None
    when neither is a number."""
    size = number(job.get("size"))
    return size if size is not None else number(job.get("limit"))


def said_short(job):
    """What the card says of a job: short (True), long (False), or nothing (None)."""
    return job.get("short") if isinstance(job.get("short"), bool) else None


def read_queue(printed):
    """The card's queue from what `server-card status --json` printed: the job running (its size, whether it can be
    stopped), those waiting (when each was added, its size, why it is held for the long-jobs window, if it is), when the
    jobs ended, the reservation, and whether the window is open. ValueError when it is not the shape expected."""
    found = json.loads(printed)
    if (not isinstance(found, dict) or not isinstance(found.get("waiting"), list)
            or not isinstance(found.get("running"), (dict, type(None)))
            or not all(isinstance(entry, dict) for entry in found["waiting"])):
        raise ValueError("not the expected queue")
    running = found["running"]
    held = found.get("reservation")
    window = found.get("long_window")
    ended = [from_epoch(entry.get("ended")) for entry in found.get("ended") or [] if isinstance(entry, dict)]
    return {"running": dict({k: running.get(k) for k in ("id", "who", "name")}, size=size_of(running),
                            stoppable=running.get("stoppable") is True, short=said_short(running),
                            limit=number(running.get("limit")), started=from_epoch(running.get("started")))
            if running else None,
            "waiting": [{"id": e.get("id"), "who": e.get("who"), "name": e.get("name"), "added": from_epoch(e.get("added")),
                         "size": size_of(e), "short": said_short(e), "held": e.get("held") or None}
                        for e in found["waiting"]],
            "ended": [when for when in ended if when is not None],
            "reservation": {"who": held.get("who"), "until": from_epoch(held.get("until"))}
            if isinstance(held, dict) else None,
            "window_open": isinstance(window, dict) and window.get("open") is True,
            "short_seconds": number(found.get("short"))}


def minutes(now, since):
    return int((now - since).total_seconds() // 60)


def card_events(projects, queue, now, wait, short, over_limit=False):
    """The card's events (Settled 201): a short job of a named project waiting more than wait minutes behind a running
    long job that can be stopped, outside the long-jobs window (card would have stopped it); and nothing running while
    jobs not held for the window wait, for more than wait minutes since the later of the last job's end and the
    earliest of those jobs' start. A job is short when the card says so (Settled 204); else when its size is at most
    the card's SHORT, or, from a card that gives none, short minutes (CARD_SHORT)."""
    events, limit, running = [], datetime.timedelta(minutes=wait), queue["running"]
    def is_short(job):
        if job["short"] is not None:                       # the card's own word (Settled 204)
            return job["short"]
        line = queue["short_seconds"] if queue["short_seconds"] is not None else short * 60
        return job["size"] is not None and job["size"] <= line
    in_the_way = (running is not None and (running["short"] is not None or running["size"] is not None)
                  and not is_short(running)
                  and running["stoppable"] and not queue["window_open"])
    for job in queue["waiting"] if in_the_way else []:
        if job["who"] in projects and is_short(job) and job["added"] is not None and now - job["added"] > limit:
            events.append(event(f"card-job|{job['who']}|{job['id']}", job["who"], "card job",
                                f"card job {job['id']} {json.dumps(job['name'], ensure_ascii=False)} (short) has waited "
                                f"{minutes(now, job['added'])} minutes behind job {running['id']} ({running['who']}), a "
                                "long job that can be stopped and has not given way", at(job["added"]), ["card"]))
    free = [job for job in queue["waiting"] if not job["held"]]
    starts = [job["added"] for job in free if job["added"] is not None]
    if running is None and starts:
        since = max(queue["ended"] + [min(starts)])
        if now - since > limit:
            count = len(free)
            what = (f"nothing has run for {minutes(now, since)} minutes while {count} "
                    + ("job waits" if count == 1 else "jobs wait"))
            held = queue["reservation"]
            if held:
                what += f"; reserved by {held['who']}" + (f" until {at(held['until'])}" if held["until"] else "")
            events.append(event(f"card-stuck|{at(since)}", "card", "card stuck", what, at(since), ["card"]))
    if over_limit and running is not None and running["limit"] is not None and running["started"] is not None:
        ends = running["started"] + datetime.timedelta(seconds=running["limit"])         # card ends it there itself
        if now - ends > datetime.timedelta(minutes=1):
            events.append(event(f"card-over|{running['id']}", "card", "card job over its limit",
                                f"job {running['id']} {json.dumps(running['name'], ensure_ascii=False)} ({running['who']}) is "
                                f"still running {minutes(now, ends)} minutes past its limit", at(ends), ["card"]))
    return events


def merge(said, events, named, unread):
    """(the events not said before, oldest first, the state to keep). said is the state kept: {key: {project, needs}}. A
    key not true now is dropped, but for one of a project not watched now or one that needs a source unread now."""
    new, after = [], {}
    for found in events:
        if found["key"] in after:
            continue
        after[found["key"]] = {"project": found["project"], "needs": list(found["needs"])}
        if found["key"] not in said:
            new.append(found)
    for key, kept in said.items():
        if key not in after and (kept["project"] not in named or set(kept["needs"]) & set(unread)):
            after[key] = kept
    return sorted(new, key=lambda found: found["since"]), after


def line(found):
    return f"{found['project']}: {found['what']} (since {found['since']})"


def load(path):
    """(the state kept, None), or ({}, why) when the file is there and cannot be used."""
    try:
        with open(path, encoding="utf-8") as f:
            kept = json.load(f)
    except FileNotFoundError:
        return {}, None
    except OSError as why:
        return {}, f"{path} cannot be read ({why.strerror})"
    except ValueError:
        kept = None
    said = kept.get("said") if isinstance(kept, dict) else None
    if not isinstance(said, dict) or not all(
            isinstance(v, dict) and isinstance(v.get("project"), str) and isinstance(v.get("needs"), list)
            and all(isinstance(n, str) for n in v["needs"]) for v in said.values()):
        return {}, f"{path} is not the expected JSON"
    return said, None


def save(path, said):
    """Write the state whole, through a file beside it and a rename. OSError when it cannot be."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    beside = path + ".new"
    with open(beside, "w", encoding="utf-8") as f:
        json.dump({"said": said}, f, indent=1, ensure_ascii=False)
        f.write("\n")
    os.replace(beside, path)
