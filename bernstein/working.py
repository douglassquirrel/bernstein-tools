"""What makes a session that uses no tokens still count as working (Request 100, PLAN.md "Idle or working in the background", slice 2).

A session is idle only if it uses no tokens, nothing under it is moving and it has declared nothing still in time; in doubt it is working.
`moving` says whether the jobs under a session move. This module adds the rest: a job's own description (the words the session gave when it
started the job, found in its transcript beside the call, shown on the page as text and nothing else of a transcript), helper agents that are
writing (their transcripts, in `<session>/subagents/` and, a workflow's, at any depth under `<session>/subagents/workflows/`,
written lately), a declared end that is still in time (`lobster-mail status "running:
..." --until TIME`), a wait on the server or a place in the card's queue; and the verdict that joins them.

Everything only reads. No word of a transcript leaves here but a job's description, cut to WORDS characters.
"""

import datetime
import glob
import json
import os
import re

from bernstein.context import CUT_SHORT, reply_ends

TRANSCRIPT_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
WORDS = 160             # characters of a description kept
BLOCK = 1 << 20         # read a transcript from its end, this much at a time
LOOK_BACK = 64 * BLOCK  # and no further back than this: a job that old has no call to be found
QUOTES = ("'\\''", "'\"'\"'")       # how a shell writes a single quote inside single quotes
UNTIL = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$")
JOURNAL = "journal.jsonl"           # a workflow's own log beside its helpers' records: no helper (Request 125)


def command_of(line):
    """The command a job's shell was given, from the process listing's line for the shell (`... && eval 'COMMAND' < /dev/null && pwd -P ...`), a
    single quote inside it read back as the shell wrote it; None where the line holds no eval of a quoted command."""
    if not isinstance(line, str) or "eval '" not in line:
        return None
    text, at, found = line, line.index("eval '") + len("eval '"), []
    while at < len(text):
        quote = next((q for q in QUOTES if text.startswith(q, at)), None)
        if quote is not None:
            found.append("'")
            at += len(quote)
        elif text[at] == "'":
            return "".join(found)
        else:
            found.append(text[at])
            at += 1
    return None


def backwards(path, block=BLOCK, limit=None):
    """The lines of a file as bytes, the last first, reading no more than limit bytes from its end."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        low = f.tell()
        stop, rest = max(0, low - (LOOK_BACK if limit is None else limit)), b""
        while low > stop:
            start = max(stop, low - block)
            f.seek(start)
            parts = (f.read(low - start) + rest).split(b"\n")
            low, rest = start, parts[0]
            yield from reversed(parts[1:])
        if low == 0 and rest:
            yield rest


def one_line(text):
    """A description as one line, cut to WORDS characters (with an ellipsis where it was cut)."""
    said = " ".join(text.split())
    return said if len(said) <= WORDS else said[:WORDS] + "…"


def description_of(transcripts, transcript_id, job_line):
    """The description the session gave the call that started the job whose shell has that line in the process listing: the newest Bash call
    in its transcript that ran in the background with that command. None when there is none, it gave no description, or the transcript
    cannot be found (or is there twice) or read."""
    if (not isinstance(transcripts, str) or not transcripts or not isinstance(transcript_id, str)
            or not TRANSCRIPT_ID.fullmatch(transcript_id)):
        return None
    command = command_of(job_line)
    paths = glob.glob(os.path.join(glob.escape(transcripts), "*", transcript_id + ".jsonl"))
    if command is None or len(paths) != 1:
        return None
    wanted = " ".join(command.split())
    try:
        for line in backwards(paths[0]):
            if b'"run_in_background"' not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            message = row.get("message") if isinstance(row, dict) else None
            content = message.get("content") if isinstance(message, dict) else None
            for part in reversed(content) if isinstance(content, list) else []:
                inputs = part.get("input") if isinstance(part, dict) and part.get("name") == "Bash" else None
                if (isinstance(inputs, dict) and inputs.get("run_in_background") is True and isinstance(inputs.get("command"), str)
                        and " ".join(inputs["command"].split()) == wanted):
                    said = inputs.get("description")
                    return one_line(said) if isinstance(said, str) and said.strip() else None
    except OSError:
        return None
    return None


def helper_records(transcripts, session):
    """[(path, whether it is a workflow's)] of the helper agents' transcripts of the sessions whose folder matches session (an id, or "*" for
    every one): `<session>/subagents/*.jsonl`, and every `*.jsonl` at any depth under `<session>/subagents/workflows/` but a workflow's own
    `journal.jsonl` (Request 125)."""
    beside = os.path.join(glob.escape(transcripts), "*", session, "subagents")
    ordinary = [(path, False) for path in glob.glob(os.path.join(beside, "*.jsonl"))]
    flows = [(path, True) for path in glob.glob(os.path.join(beside, "workflows", "**", "*.jsonl"), recursive=True)
             if os.path.basename(path) != JOURNAL]
    return ordinary + flows


def written_within(path, now, minutes):
    """Whether a file was written within the last `minutes`; False where it cannot be looked at (gone while looking)."""
    try:
        return now.timestamp() - os.path.getmtime(path) <= minutes * 60
    except OSError:
        return False


def helpers_writing(transcripts, transcript_id, now, minutes, apart=False):
    """How many helper agents of the session have written their transcript within the last `minutes`, a workflow's helpers included; with
    apart, (that many, how many of them are a workflow's). 0 where there is no folder of them, or no such session."""
    if (not isinstance(transcripts, str) or not transcripts or not isinstance(transcript_id, str)
            or not TRANSCRIPT_ID.fullmatch(transcript_id)):
        return (0, 0) if apart else 0
    writing = [flow for path, flow in helper_records(transcripts, glob.escape(transcript_id)) if written_within(path, now, minutes)]
    return (len(writing), sum(writing)) if apart else len(writing)


HELPER_BLOCK = 1 << 16      # a helper's transcript is read from its end this much at a time: its last lines are short, and a session may have had a hundred
HANDS_OVER = ("SubagentHandback", "StructuredOutput")       # the tools by which a helper, or a workflow's, gives its report: the answer to one is its last line


def parts_of(row):
    """The parts of a transcript's line that are objects; its text as one part where it is only text."""
    message = row.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []


def helper_over(path):
    """Whether a helper agent's transcript has come to its end: a reply that ends its turn, its report given and taken, or its session's word that it was
    stopped. False for any other, and for one that cannot be read or whose last line is half written: it may be at work, however long it writes nothing."""
    answered, called = set(), False
    try:
        for line in backwards(path, HELPER_BLOCK):
            if not line.strip():
                continue
            row = json.loads(line)
            kind = row.get("type") if isinstance(row, dict) else None
            if kind not in ("user", "assistant"):
                continue
            parts = parts_of(row)
            if kind == "assistant":
                if any(part.get("name") in HANDS_OVER and part.get("id") in answered for part in parts):
                    return True
                if not answered:
                    return not called and reply_ends(row)
                called = True
                continue
            if called:
                return False
            if not answered and any(str(part.get("text")).startswith(CUT_SHORT) for part in parts):
                return True
            taken = {part.get("tool_use_id") for part in parts if part.get("type") == "tool_result" and not part.get("is_error")}
            if not taken:
                return False
            answered |= taken
    except (OSError, ValueError):
        return False
    return False


def helpers_unfinished(transcripts, transcript_id):
    """How many helper agents of the session are at work by helper_over, a workflow's included: what counts before a session is ended, where helpers_writing
    is not enough (one that composes a long answer, or waits for the web, writes nothing for minutes). 0 where there is none, or no such session."""
    if (not isinstance(transcripts, str) or not transcripts or not isinstance(transcript_id, str)
            or not TRANSCRIPT_ID.fullmatch(transcript_id)):
        return 0
    return sum(not helper_over(path) for path, _flow in helper_records(transcripts, glob.escape(transcript_id)))


def declared(reported, now):
    """What a session has declared with `lobster-mail status "running: WHAT" --until TIME`: {"what", "until", "passed"} (passed once the time is
    before now), or None where the status is not a "running" one with an end in lobster-mail's UTC form. Without an end it does not count."""
    if not isinstance(reported, dict) or not isinstance(reported.get("status"), str) or not isinstance(reported.get("until"), str):
        return None
    status, until = reported["status"].strip(), reported["until"]
    if not status.lower().startswith("running") or not UNTIL.match(until):
        return None
    try:
        ends = datetime.datetime.strptime(until, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None
    return {"what": status.partition(":")[2].strip(), "until": until, "passed": ends < now}


def verdict(jobs, whats, helpers, said, waits, places, workflow_helpers=0):
    """Whether a session that uses no tokens is working in the background, and what it says of it. jobs: the verdicts of its jobs as `moving.said`
    gives them, each with "seconds" (how long it has run); whats: {job number: description or None}; helpers: how many helper agents are writing;
    said: `declared`'s answer; waits: its waits on the server; places: its places in the card's queue (the last two may be None, not known).
    {"background", "kinds" (in order: job, helpers, declared, server, card), "label" (the words of the first counted job that has a description,
    else a declaration's), "seconds" (how long that job has run), "still_minutes" and "stilled" (only where jobs that moved and stopped are all
    there is), "declared" (even when its time has passed, which does not count), "helpers", "workflow_helpers" (how many of helpers are a
    workflow's, Request 125)}. A job counts while it moves, while it is not
    yet known to, and once it has moved and stopped; one never seen to move does not."""
    counted = [one for one in jobs if one["moving"] is not False or one["still_minutes"] is not None]
    kinds = [kind for kind, there in (("job", counted), ("helpers", helpers), ("declared", said and not said["passed"]),
                                      ("server", waits), ("card", places)) if there]
    ranked = sorted(counted, key=lambda one: one["moving"] is False)       # a job that moves says its words before one that has stopped
    chosen = next((one for one in ranked if whats.get(one["pid"])), ranked[0] if ranked else None)
    label = whats.get(chosen["pid"]) if chosen else None
    if label is None and "declared" in kinds and said["what"]:
        label = said["what"]
    only_still = kinds == ["job"] and all(one["moving"] is False for one in counted)
    return {"background": bool(kinds), "kinds": kinds, "label": label, "seconds": chosen["seconds"] if chosen else None,
            "still_minutes": min(one["still_minutes"] for one in counted) if only_still else None,
            "stilled": only_still and all(one["stilled"] for one in counted), "declared": said, "helpers": helpers,
            "workflow_helpers": workflow_helpers}


def sessions_with_helpers(transcripts, now, minutes, apart=False):
    """{session id: how many helper agents have written their transcript within the last `minutes`, a workflow's included} for every session
    that has any, whoever it is: the folder of the helpers is named for its session; with apart, {session id: (that many, how many of them
    are a workflow's)}. {} where there is none, or no such folder."""
    if not isinstance(transcripts, str) or not transcripts:
        return {}
    found = {}
    root = os.path.join(transcripts, "")
    for path, flow in helper_records(transcripts, "*"):
        ident = os.path.relpath(path, root).split(os.sep)[1]          # <folder>/<session id>/subagents/...
        if TRANSCRIPT_ID.fullmatch(ident) and written_within(path, now, minutes):
            every, flows = found.get(ident, (0, 0))
            found[ident] = (every + 1, flows + flow)
    return found if apart else {ident: every for ident, (every, _flows) in found.items()}
