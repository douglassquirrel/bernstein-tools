"""How full a Claude Code session's context window is, and the newest reply of a session's transcript.

PLAN.md ("The context figure from `session-check context`", Settled 210) is the specification. The figure is
lobster-tools' to work out: `session-check context` reads the transcript and says it as one line of JSON, and
`Figures` here runs it, as a program with its arguments as data, and passes its answer on. What is read here is the
newest reply's content (`newest_reply`: the model, the effort, the time and the end of the reply, which that command does
not give) and the id of a desktop session's transcript from the app's store of sessions. Everything only reads. The files
are the app's, not ours: whatever is missing or not the shape expected gives None ("not known"), never an error and never
a figure worked out some other way.
"""

import datetime
import glob
import json
import os
import re
import subprocess
import time
from collections import namedtuple

BLOCK = 1 << 20     # a transcript can be many megabytes, and the newest reply is near its end
LIMIT = 10          # seconds: session-check answers at once, so one that has not by then is not going to

SESSION_ID = re.compile(r"local_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
TRANSCRIPT_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
WHOLE = ("tokens", "window", "percent")      # whole numbers in session-check's answer
FIGURE = WHOLE + ("as_of", "warn")           # what is passed on of it, in this order
MEASURES = ("requests", "startup", "latest", "growth", "read")     # `--measures` (Request 90, C), after the figure
NOT_THE_SHAPE = "did not print the expected JSON"
KEEP_WARM = "Keep-warm check"     # what a timer's prompt starts with (bernstein's notice of 19 December 2026)
REACH = 4 << 20     # bytes: how far back from a reply to look for the prompt that began its turn


def cli_id_of(store, session_id):
    """The id of the transcript of a Claude Code session on the desktop: the store's entry for the session names it. None
    when the entry is not there, is there twice, or does not name one. Whether the transcript is there is for
    `session-check context` to find."""
    if not isinstance(session_id, str) or not SESSION_ID.fullmatch(session_id):
        return None
    entries = glob.glob(os.path.join(glob.escape(store), "*", "*", session_id + ".json"))
    if len(entries) != 1:
        return None
    try:
        with open(entries[0], encoding="utf-8") as f:
            name = json.load(f)["cliSessionId"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return name if isinstance(name, str) and TRANSCRIPT_ID.fullmatch(name) else None


def whole(value):
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def figure_of(found):
    """The figure in what `session-check context --json` printed, or in what is kept of it (keptfigures): the keys conduct status --json gives and
    no other, or None where it is not of the shape expected."""
    if (not isinstance(found, dict) or not all(whole(found.get(key)) for key in WHOLE) or found["window"] < 1
            or not isinstance(found.get("as_of"), str) or not isinstance(found.get("warn"), bool)):
        return None
    given = [key for key in MEASURES if key in found]
    if given and (len(given) != len(MEASURES) or not measures_fit(found)):
        return None
    return {key: found[key] for key in FIGURE + tuple(given)}


def figure_from(code, text):
    """(the figure, why not) from what `session-check context --json` exited with and printed. Exit 0 and 1 are both an
    answer (1 is only "at or over --warn"); exit 3 is "cannot be told", quietly. The figure is the five things
    conduct status --json gives, whatever else was printed with them; why not is None, or what is said when there is none."""
    if code == 3:
        return None, None
    if code not in (0, 1):
        return None, f"failed (exit {code})"
    try:
        found = json.loads(text)
    except ValueError:
        return None, NOT_THE_SHAPE
    figure = figure_of(found)
    return (figure, None) if figure is not None else (None, NOT_THE_SHAPE)


def measures_fit(found):
    """Whether the five measures are each of the kind `session-check context --measures` gives: the number of requests
    and the tokens read whole numbers, the start-up and the latest request whole or null (nothing yet ended its turn),
    and the growth, which is negative after a compaction, a whole number or null."""
    def number(value):
        return isinstance(value, int) and not isinstance(value, bool)

    return (whole(found["requests"]) and whole(found["read"]) and whole(found["latest"])
            and (found["startup"] is None or whole(found["startup"]))
            and (found["growth"] is None or number(found["growth"])))


class Figures:
    """The context figures of sessions, each from one run of `session-check context` (the setting SESSION_CHECK), for a
    window and a warning level. why is the first reason a run gave no answer at all (not the plain "cannot be told"),
    for the caller to say once."""

    def __init__(self, command, env, window, warn, run=subprocess.run):
        self.command, self.env, self.window, self.warn, self.run = command, env, window, warn, run
        self.why = None

    def of(self, transcript_id, env=None):
        """The figure of the session whose transcript has this id, or None when it cannot be told. env: that of its Claude account."""
        if not isinstance(transcript_id, str) or not TRANSCRIPT_ID.fullmatch(transcript_id):
            return None             # a name that is not an id is never given to a program
        argv = [self.command, "context", "--json", "--measures", "--transcript", transcript_id, "--window", str(self.window),
                "--warn", str(self.warn)]
        try:
            done = self.run(argv, env=env or self.env, capture_output=True, text=True, check=False, timeout=LIMIT,
                            stdin=subprocess.DEVNULL)
        except FileNotFoundError:
            reason = f"{self.command} was not found"
        except OSError as error:
            reason = f"{self.command} could not be run ({error.strerror})"
        except subprocess.TimeoutExpired:
            reason = f"{self.command} context gave no answer in {LIMIT} seconds"
        else:
            figure, why = figure_from(done.returncode, done.stdout)
            if why is None:
                return figure
            reason = f"{self.command} context {why}"
        if self.why is None:
            self.why = reason
        return None


def lines_from_the_end(path, block=BLOCK):
    """The lines of a file as bytes, the last first, reading a block at a time from its end."""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        at, tail = f.tell(), b""
        while at > 0:
            size = min(block, at)
            at -= size
            f.seek(at)
            lines = (f.read(size) + tail).split(b"\n")
            tail = lines[0]         # perhaps only the end of a line that begins in an earlier block
            yield from reversed(lines[1:])
        yield tail


def keep_warm_prompt(row):
    """Whether a transcript's line is a prompt a session's timer gives it (Request 94): a user line whose text starts
    with the words KEEP_WARM. Its text is a string, or a list of parts the first of which is text."""
    content = row.get("message", {}).get("content") if isinstance(row.get("message"), dict) else None
    if isinstance(content, list) and content and isinstance(content[0], dict):
        content = content[0].get("text")
    return isinstance(content, str) and content.startswith(KEEP_WARM)


def newest_reply(path, block=BLOCK, reach=REACH):
    """The newest reply in a transcript that is not a sub-agent's and not the answer to a keep-warm prompt, as the line
    holds it, or None (Request 94: a timer makes each open session answer "warm" every 30 minutes, which must neither
    hide its last real reply nor make it look newer). Read from the end: a reply is the answer to the user line before it
    that is not a tool's result, and a turn made of a keep-warm prompt and what follows is passed over whole. A reply
    whose turn began more than reach bytes back is taken as real: a keep-warm turn is short. A line that is not JSON
    is passed over: the app may be half-way through writing the last one."""
    found, back = None, 0
    for line in lines_from_the_end(path, block):
        if found is not None:
            back += len(line) + 1
            if back > reach:
                return found
        if b"assistant" in line and b'"assistant"' in line:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("type") == "assistant" and not row.get("isSidechain") \
                    and found is None:
                found = row
        elif b'"user"' in line and b"tool_result" not in line:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("type") == "user" and not row.get("isSidechain"):
                if keep_warm_prompt(row):
                    found, back = None, 0
                elif found is not None:
                    return found
    return found


def last_reply(path, block=BLOCK):
    """The last reply in a transcript that is not a sub-agent's, as the line holds it, keep-warm turns included, or None."""
    for line in lines_from_the_end(path, block):
        if b"assistant" in line and b'"assistant"' in line:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and row.get("type") == "assistant" and not row.get("isSidechain"):
                return row
    return None


def turn_of(transcripts, transcript_id, block=BLOCK):
    """Whether the newest reply of the transcript of that name answers a keep-warm prompt, and which reply is the newest real one
    (Request 107): {"passed_over": bool, "real": the real reply's uuid or None}. The rule is `newest_reply`'s: the last reply of
    all is passed over when it is not the newest real one. None when there is not one transcript of that name or it cannot be read."""
    if not isinstance(transcript_id, str) or not TRANSCRIPT_ID.fullmatch(transcript_id):
        return None
    found = glob.glob(os.path.join(glob.escape(transcripts), "*", transcript_id + ".jsonl"))
    if len(found) != 1:
        return None
    try:
        last, real = last_reply(found[0], block), newest_reply(found[0], block)
    except OSError:
        return None
    uuid = real.get("uuid") if real is not None else None
    return {"passed_over": last is not None and real != last, "real": uuid if isinstance(uuid, str) else None}


ENDS = ("end_turn", "stop_sequence")          # the stop reasons of a reply after which nothing more comes until somebody writes


QUEUE_BACK = 1 << 22        # bytes from the end of a transcript in which a message that waits in the session's queue is looked for
# the whole of the line that is written last of a turn that was stopped by hand; of a helper, by its session
CUT_SHORT = ("[Request interrupted by user]", "[Request interrupted by user for tool use]")
COMMAND_OUTPUT = re.compile(r"<local-command-(stdout|stderr)>.*</local-command-\1>", re.DOTALL)
NEVER_TAKEN_UP = 60         # seconds with nothing written after which a message still in the queue, or a notice that no request follows, is taken for let lie:
                            # claude took either up within a second in every transcript of 26 December 2026, or never. An act that cannot be taken back asks more:
                            # LastLook.silent


def reply_ends(row):
    """Whether a line of the talk is a reply after which nothing more comes until somebody writes."""
    message = row.get("message")
    return row["type"] == "assistant" and isinstance(message, dict) and message.get("stop_reason") in ENDS


def first_text(row):
    """The text of a line of the talk, or that of its first part that has one; "" where there is none."""
    message = row.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    texts = [part.get("text") for part in content if isinstance(part, dict)] if isinstance(content, list) else [content]
    return next((text for text in texts if isinstance(text, str)), "").lstrip()


# whether the last turn of a session is over (None: not known); whether only the silence says so, since a message or a notice lies there that claude has not
# taken up: conduct stop then watches the silence itself; and how many messages wait in the queue
LastLook = namedtuple("LastLook", "over silent waits")


class LastTurn:
    """Whether the last turn of a session is over, from its lines given one by one from the end: over is None until a line says so."""

    def __init__(self, quiet):
        self.quiet = quiet              # whether nothing has been written for NEVER_TAKEN_UP seconds, as a function
        self.over = None
        self.seen = False               # whether a line of the talk has been given at all
        self.requested = False          # whether claude made a request after the line that comes next
        self.own_command = False        # whether what a command of claude's own printed was passed over last, and
        self.compacted = False          # whether that was /compact
        self.passed = 0                 # how many notices were passed over
        self.reminder = False           # whether the line that comes next stands directly before a notice that was
        self.shown = False              # whether, before those, the transcript has a line of a request: without one a missing request says nothing

    def request(self):
        """A line of a request that claude made."""
        if self.over:
            self.shown = True
        else:
            self.requested = True

    def talk(self, row):
        """A line of the talk. What a command of claude's own writes (/cost, say: its name, then what it printed) is no turn, and is passed over; so is a
        notice that claude has let lie, with the one reminder written directly before it. What somebody wrote is no end where a request followed it."""
        text, self.seen = first_text(row).rstrip() if row["type"] == "user" else "", True
        before_notice, self.reminder = self.reminder, False
        if row["type"] == "user" and self.requested:
            self.over = False
        elif COMMAND_OUTPUT.fullmatch(text):
            self.own_command = True
        elif self.own_command and text.startswith(("<command-name>", "<local-command-caveat>")):
            self.compacted = self.compacted or text.startswith("<command-name>/compact<")
        elif self.never_taken_up(row):
            self.passed, self.reminder = self.passed + 1, True
        elif not (before_notice and row.get("isMeta") and text.startswith("<system-reminder>")):
            self.over = bool(reply_ends(row) or text in CUT_SHORT or (self.compacted and row.get("isCompactSummary")))

    def never_taken_up(self, row):
        """Whether a line is the notice that a task has ended, and claude has let it lie: after a helper's end a second one may open that it never answers."""
        origin = row.get("origin")
        return isinstance(origin, dict) and origin.get("kind") == "task-notification" and self.quiet()


def turn_over(transcripts, transcript_id, block=BLOCK):
    """last_turn's first word: whether the turn is over, by the Mac's clock where only the silence says so. None where that is not known."""
    return last_turn(transcripts, transcript_id, block).over


def last_turn(transcripts, transcript_id, block=BLOCK):
    """The LastLook at the session with that transcript. Its turn is over where its last line of the talk itself, not a sub-agent's, says so (LastTurn), and no
    message waits in its queue, which would begin the next at once: an `enqueue` line is written for each that comes, and a `dequeue` or a `remove` when it
    is given to the session, whose own line follows a `dequeue`. One that has waited for NEVER_TAKEN_UP seconds with nothing written begins none. Not known:
    not one transcript of that name, none that can be read, no such line, or a notice let lie in a transcript that shows no request at all."""
    unknown, goes_on = LastLook(None, False, 0), LastLook(False, False, 0)
    if not isinstance(transcript_id, str) or not TRANSCRIPT_ID.fullmatch(transcript_id):
        return unknown
    found = glob.glob(os.path.join(glob.escape(transcripts), "*", transcript_id + ".jsonl"))
    if len(found) != 1:
        return unknown
    turn, last, waiting, most, back = LastTurn(lambda: time.time() - os.path.getmtime(found[0]) > NEVER_TAKEN_UP), True, 0, 0, 0
    try:
        for line in lines_from_the_end(found[0], block):
            back += len(line) + 1
            if turn.over and back > QUEUE_BACK:
                break
            wanted = (b'"queue-operation"', b'"api-request"', *((b'"user"', b'"assistant"') if not turn.over else ()))
            if not line.strip() or not (last or any(kind in line for kind in wanted)):
                continue
            last = False
            try:
                row = json.loads(line)
            except ValueError:              # half written: something is going on
                return goes_on
            kind = row.get("type") if isinstance(row, dict) else None
            if kind == "queue-operation":
                what = row.get("operation")
                waiting += {"enqueue": 1, "dequeue": -1, "remove": -1}.get(what, 0)
                most = max(most, waiting)
                if waiting > 0 and not turn.quiet() or what == "dequeue" and not turn.seen:         # given out, and its own line is yet to come
                    return goes_on
            elif kind == "api-request":
                turn.request()
            elif kind in ("user", "assistant") and not turn.over and not row.get("isSidechain"):
                turn.talk(row)
                if turn.over is False:
                    return goes_on
    except OSError:
        return unknown
    if turn.over is None or turn.passed and not turn.shown:
        return unknown
    return LastLook(True, bool(turn.passed or most), most)


NO_MODEL = "<synthetic>"        # what stands for the model in a reply that is claude's own, an error for the most part


def stamp(when):
    """A transcript's time as lobster-mail's UTC stamp, to the second, or None when it is not one."""
    if not isinstance(when, str):
        return None
    for form in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return f"{datetime.datetime.strptime(when, form):%Y-%m-%dT%H:%M:%SZ}"
        except ValueError:
            continue
    return None


def reply_of(transcripts, transcript_id, block=BLOCK):
    """The model, the effort and the time of the newest reply in the transcript of that name: what a session
    alive on the Mac is running on, and when it last answered. The name is the session's id as `claude
    agents --json` gives it. Each is None when it cannot be told: no such transcript (or two), no reply yet,
    or a reply that does not hold it as text."""
    known = {"model": None, "effort": None, "last_reply": None}
    if not isinstance(transcript_id, str) or not TRANSCRIPT_ID.fullmatch(transcript_id):
        return known
    found = glob.glob(os.path.join(glob.escape(transcripts), "*", transcript_id + ".jsonl"))
    if len(found) != 1:
        return known
    try:
        row = newest_reply(found[0], block)
    except OSError:
        return known
    if row is None:
        return known
    message = row.get("message")
    model = message.get("model") if isinstance(message, dict) else None
    effort = row.get("effort")
    return {"model": model if isinstance(model, str) else None,
            "effort": effort if isinstance(effort, str) else None, "last_reply": stamp(row.get("timestamp"))}
