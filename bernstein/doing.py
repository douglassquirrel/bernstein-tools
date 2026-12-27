"""What a session at work is working on (Request 111, PLAN.md question 162, Settled 234).

A card under Working used to say "working" and no more. This reads a few words from the turn under way, in the session's own transcript, from its
end and no further back than that turn: a status the session reported about work (when it is of this turn), else its plan's step under way (or, with
none under way, the task: the plan's `intro`), else the description of its newest call, held steady for a minute so that the words do not change at every
refresh. A plan counts only if it was made or moved on in this turn; the app's `update_plan` calls are read as the app writes them (a full call with
`items`, then short ones: `advance`, `done`, `start`), the plan being worked out by playing them in order from the newest full call, which may be in an
earlier turn but is looked for no further back than `look_back` bytes. A keep-warm turn says nothing. A helper agent's lines are not the session's.

Only text leaves here: the words, the task, the step, the newest call's `description` and the reported status, each as one line cut with an ellipsis.
No command line, no path, nothing a call was given but its description, and a call with no description gives nothing. Nothing is written; no word
of a transcript is kept anywhere. The app documents none of the plan's shape: whatever does not fit it falls to the next source, never an error.
Cost: one block of the transcript's end (1 MiB) in the usual case, read as bytes and only the lines that can matter parsed; a plan moved on by a short
call reads back to the plan's own call, at most `look_back` (8 MiB).
"""

import datetime
import glob
import json
import os

from bernstein import working
from bernstein.context import TRANSCRIPT_ID, keep_warm_prompt, stamp

PLAN_TOOL = "mcp__ccd_turn__update_plan"
WORDS = 90          # characters of what a card says
WHOLE = 400         # characters of anything said on the hover
STEADY = 60         # seconds: a call's description is shown once it is this old (the first of the turn until one is)
LOOK_BACK = 8 << 20
BLOCK = 1 << 20
NOT_WORK = ("waiting", "dormant", "idle", "handed")      # a reported status that starts so is about waiting, not about work


def backwards(path, block, limit):
    """The lines of the file as bytes, the last first, reading no more than limit bytes from its end."""
    return working.backwards(path, block, limit)


def cut(text, limit):
    """The words as one line, cut to limit characters with an ellipsis."""
    said = " ".join(str(text).split())
    return said if len(said) <= limit else said[:limit] + "…"


def row_of(line):
    try:
        row = json.loads(line)
    except ValueError:
        return None
    return row if isinstance(row, dict) else None


def parts_of(row):
    """The tool calls of an assistant line that is the session's own: [(name, input)], newest part first."""
    message = row.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if row.get("type") != "assistant" or row.get("isSidechain") or not isinstance(content, list):
        return []
    return [(part.get("name"), part.get("input")) for part in reversed(content)
            if isinstance(part, dict) and part.get("type") == "tool_use" and isinstance(part.get("input"), dict)]


def items_of(inputs):
    """The steps of a full plan call as [{"content", "status"}], or None when the call is not one."""
    items = inputs.get("items")
    if not isinstance(items, list) or not items or not all(isinstance(i, dict) and isinstance(i.get("content"), str) for i in items):
        return None
    return [{"content": i["content"], "status": i["status"] if isinstance(i.get("status"), str) else "pending"} for i in items]


def moves(inputs):
    """Whether a plan call is a short one that says something: advance, done (numbers), start (a number)."""
    done = inputs.get("done")
    return (inputs.get("advance") is True or (isinstance(done, list) and any(isinstance(n, int) and not isinstance(n, bool) for n in done))
            or (isinstance(inputs.get("start"), int) and not isinstance(inputs.get("start"), bool)))


def number(n, items):
    return isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= len(items)


def move(items, short):
    """The steps after a short call: advance finishes the step under way and starts the next that waits; done finishes the steps numbered;
    start puts the step numbered under way (and any other under way back to waiting). Numbers that name no step are passed over."""
    if short.get("advance") is True:
        for step in items:
            if step["status"] == "in_progress":
                step["status"] = "completed"
        for step in items:
            if step["status"] == "pending":
                step["status"] = "in_progress"
                break
    if isinstance(short.get("done"), list):
        for n in short["done"]:
            if number(n, items):
                items[n - 1]["status"] = "completed"
    if number(short.get("start"), items):
        for step in items:
            if step["status"] == "in_progress":
                step["status"] = "pending"
        items[short["start"] - 1]["status"] = "in_progress"
    return items


def read(path, block, look_back):
    """What the transcript's turn under way holds, read from the end: (when the turn began or None, the session's calls with a description as
    [(time, words)] oldest first, its plan calls as [(inputs, of this turn)] oldest first) — or None for a keep-warm turn."""
    calls, plans, start, past = [], [], None, False
    for line in backwards(path, block, look_back):
        if not past:
            if b'"user"' in line and b"tool_result" not in line:
                row = row_of(line)
                if row is not None and row.get("type") == "user" and not row.get("isSidechain"):
                    if keep_warm_prompt(row):
                        return None
                    start, past = stamp(row.get("timestamp")), True
                    if not any(here for _inputs, here in plans) or any(items_of(i) is not None for i, _here in plans):
                        break           # nothing moved a plan in this turn, or the newest full call is already in hand
                    continue
            if b"tool_use" in line and (b'"description"' in line or b"update_plan" in line):
                row = row_of(line)
                for name, inputs in parts_of(row) if row else []:
                    if name == PLAN_TOOL and (items_of(inputs) is not None or moves(inputs)):
                        plans.append((inputs, True))
                    elif isinstance(inputs.get("description"), str) and inputs["description"].strip():
                        calls.append((stamp(row.get("timestamp")), inputs["description"]))
        elif b"update_plan" in line and b"tool_use" in line:
            row = row_of(line)
            for name, inputs in parts_of(row) if row else []:
                if name == PLAN_TOOL and (items_of(inputs) is not None or moves(inputs)):
                    plans.append((inputs, False))
            if any(items_of(i) is not None for i, _here in plans):
                break
    return start, calls[::-1], plans[::-1]


def turn_began(path):
    """When the turn under way in the transcript at path began, or None where that cannot be told."""
    try:
        found = read(path, BLOCK, LOOK_BACK)
    except OSError:
        return None
    return found and found[0]


def plan_of(plans):
    """(the task, the steps) the plan calls come to, or None: nothing counts that was not made or moved on in this turn."""
    if not any(here for _inputs, here in plans):
        return None
    at = max((k for k, (inputs, _here) in enumerate(plans) if items_of(inputs) is not None), default=None)
    if at is None:
        return None
    items = items_of(plans[at][0])
    for inputs, _here in plans[at + 1:]:
        full = items_of(inputs)
        items = full if full is not None else move(items, inputs)
    intro = plans[at][0].get("intro")
    return (intro if isinstance(intro, str) and intro.strip() else None), items


def reported_words(reported, start):
    """A status the session reported that is about work and of this turn: its words, or None."""
    if not isinstance(reported, dict) or not isinstance(reported.get("status"), str) or not reported["status"].strip():
        return None
    names = reported.get("waiting_for")
    if isinstance(names, list) and names:
        return None
    said, when = reported["status"].strip(), stamp(reported.get("set"))
    if said.lower().startswith(NOT_WORK) or start is None or when is None or when < start:
        return None
    return said


def steady(calls, now):
    """The words of the newest call that is a minute old, else of the first call of the turn (so that a turn that has just begun does not change
    at every refresh); None with no calls."""
    if not calls:
        return None
    old = [words for when, words in calls
           if when is None or (now - datetime.datetime.strptime(when, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)).total_seconds() >= STEADY]
    return old[-1] if old else calls[0][1]


def of(transcripts, transcript_id, reported, now, block=BLOCK, look_back=LOOK_BACK):
    """What the session whose transcript has that id is working on, or None: {"words" (one line, cut to WORDS), "kind" ("reported", "plan" or
    "call"), "task", "step" and "of" (the step under way and the steps in all), "step_words", "call" (the newest call's description) and
    "reported", each cut to WHOLE or None}. The transcript is found as the app keeps it, `<transcripts>/*/<id>.jsonl`."""
    if (not isinstance(transcripts, str) or not transcripts or not isinstance(transcript_id, str)
            or not TRANSCRIPT_ID.fullmatch(transcript_id)):
        return None
    paths = glob.glob(os.path.join(glob.escape(transcripts), "*", transcript_id + ".jsonl"))
    if len(paths) != 1:
        return None
    try:
        found = read(paths[0], block, look_back)
    except OSError:
        return None
    if found is None:
        return None
    start, calls, plans = found
    plan, said = plan_of(plans), reported_words(reported, start)
    task = step_words = step = total = None
    if plan is not None:
        task, items = plan
        total = len(items)
        under = next((k for k, item in enumerate(items) if item["status"] == "in_progress"), None)
        step, step_words = (None, None) if under is None else (under + 1, items[under]["content"])
    words = {"reported": said, "plan": step_words or task, "call": steady(calls, now)}
    for kind in ("reported", "plan", "call"):
        if words[kind]:
            newest = calls[-1][1] if calls else None
            return {"words": cut(words[kind], WORDS), "kind": kind, "task": cut(task, WHOLE) if task else None, "step": step, "of": total,
                    "step_words": cut(step_words, WHOLE) if step_words else None, "call": cut(newest, WHOLE) if newest else None,
                    "reported": cut(said, WHOLE) if said else None}
    return None
