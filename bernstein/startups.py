"""The start-up of a session, read from its transcript (Request 148; PLAN.md, "Request 148").

`read` gives a session's fixed load (the size of its first request, before it has read anything of its work), its start-up (the size of the request
that sent the answer to its Start, or closed it where no answer is seen; for a session with no Start, of the first that ended its turn) and what it read between the two. A session told to
carry on ends its first turn hundreds of requests into its work, so the end of a turn says nothing of the start-up of one that a Start opened. Where
the end of the start-up cannot be told there is no figure, and `why` says so: never another figure in its place. A size is in tokens for a request (its
input, cache creation and cache read) and in bytes for a thing read, as the session was given it. `lines` says a row in words. Only a file is read, no
further than the end of the start-up; the app documents none of its shape, so whatever does not fit is passed over.
"""

import glob
import json
import os
import re

from bernstein import claude_accounts
from bernstein.context import TRANSCRIPT_ID, stamp
from bernstein.doing import cut
from bernstein.tokens import figures_of, lines_of

SLUG = 40           # characters of a subject that lobster-mail keeps in a message's id
SAID = 10           # things read that the text names
WHAT = 100          # characters of a thing's name in the text
COMMAND = 200       # characters of a command in --json
FAR = 16 << 20      # characters of a transcript that are read: of 911 real start-ups the longest took 6.5 million bytes
NO_SIZE = ("image", "tool_reference")       # parts of a result whose size the transcript does not hold


def start_waits(name):
    """The line in which lobster-mail lists the Start that waits for a project, with its id."""
    return re.compile(rf"^(\d{{4}}-\d\d-\d\d-\d{{4}}-bernstein-{re.escape(('start-' + name)[:SLUG].rstrip('-'))}(?:-\d+)?)  ", re.MULTILINE)


def start_answered(name):
    """The id of a project's answer to its Start, with the minute it was sent."""
    return re.compile(rf"(\d{{4}}-\d\d-\d\d-\d{{4}})-{re.escape(name)}-{re.escape(('re-start-' + name)[:SLUG].rstrip('-'))}(-\d+)?(?![a-z0-9-])")


def start_shown(name):
    """The line that names a Start by its id where the message itself is printed, as `lobster-mail ack` does."""
    return re.compile(start_waits(name).pattern.replace("^(", "^Id: (", 1)[:-2] + "$", re.MULTILINE)


def bytes_of(text):
    return len(text.encode("utf-8", errors="replace"))


def text_of(content):
    """The words of a message or a result, which is text or a list of parts; None where it holds none and has a part of no known size."""
    if isinstance(content, str):
        return content
    parts = [part for part in content if isinstance(part, dict)] if isinstance(content, list) else []
    texts = [part["text"] for part in parts if isinstance(part.get("text"), str)]
    unsized = not isinstance(content, list) or any(part.get("type") in NO_SIZE for part in parts)
    return None if unsized and not texts else "".join(texts)


def short(path, folder, home):
    """A path as it is said: from the project's folder, else from the home folder, else whole."""
    for base, sign in ((folder, ""), (home, "~/")):
        if path.startswith(base.rstrip(os.sep) + os.sep):
            return sign + path[len(base.rstrip(os.sep)) + 1:]
    return path


def first_line(command):
    """A command's first line, cut to COMMAND characters: what follows can be the words of a mail or a diary."""
    lines = command.strip().splitlines() if isinstance(command, str) else []
    return cut(lines[0], COMMAND) if lines else None


def lines_read(row):
    """Which lines of a file a Read gave, {"from", "to", "of"}, or None where the app did not keep it."""
    result = row.get("toolUseResult")
    file = result.get("file") if isinstance(result, dict) else None
    counts = [file.get(key) for key in ("startLine", "numLines", "totalLines")] if isinstance(file, dict) else [None]
    if any(isinstance(n, bool) or not isinstance(n, int) for n in counts):
        return None
    first, many, total = counts
    return {"from": first, "to": first + many - 1, "of": total}


class Reading:
    """What one transcript has told so far, a line at a time, until `done`."""

    def __init__(self, name, folder, home):
        self.folder, self.home = folder, home
        self.waits, self.answers = (start_waits(name), start_shown(name)), start_answered(name)
        self.began = None
        self.sizes = []             # of each request, in order; None where its usage is not of the shape expected
        self.times = []             # of each request, in order; None where it has none
        self.numbers = {}           # a request's message id: its number, from 1
        self.calls = {}             # a call's id: (the number of the request that made it, the tool, its input)
        self.items = []             # (the number of the request that a thing read went into, the thing)
        self.hook = None
        self.start = None           # the id of the Start that waited for the session, the newest of them
        self.ended = self.answered = self.closed = None       # the number of the request that did it
        self.undated = False        # an answer was seen, and the transcript gives no time to tell its age by
        self.cut = False            # the start-up was not over where the reading stopped
        self.compacted = None       # the number of the first request after a compaction

    @property
    def done(self):
        return self.undated or self.answered is not None or self.closed is not None or (self.ended is not None and self.start is None)

    def take(self, row):
        if not isinstance(row, dict) or row.get("isSidechain"):
            return
        self.began = self.began or stamp(row.get("timestamp"))
        kind = row.get("type")
        if kind == "attachment" and isinstance(row.get("attachment"), dict):
            self.attachment(row["attachment"])
        elif kind == "system" and row.get("subtype") == "compact_boundary" and self.compacted is None:
            self.compacted = len(self.sizes) + 1
        elif kind in ("assistant", "user") and isinstance(row.get("message"), dict):
            (self.reply if kind == "assistant" else self.given)(row, row["message"])

    def reply(self, row, message):
        """A line of a request's reply. One reply has a line for each of its parts, with other lines between them, and each repeats its usage."""
        ident = message.get("id")
        if message.get("model") == "<synthetic>" or not isinstance(ident, str):
            return
        if ident not in self.numbers:
            found = figures_of(message.get("usage"))
            self.sizes.append(None if found is None else sum(n for kind, n in found.items() if kind != "output"))
            self.numbers[ident] = len(self.sizes)
            self.times.append(stamp(row.get("timestamp")))
        if message.get("stop_reason") == "end_turn" and self.ended is None:
            self.ended = self.numbers[ident]
        content = message.get("content")
        for part in content if isinstance(content, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                inputs = part.get("input")
                self.calls[str(part.get("id"))] = (self.numbers[ident], part.get("name"), inputs if isinstance(inputs, dict) else {})

    def given(self, row, message):
        """A line of what the session was given: a message, or the results of calls."""
        content = message.get("content")
        for part in content if isinstance(content, list) else [{"type": "text", "text": content}]:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_result":
                self.result(row, part)
            elif isinstance(part.get("text"), str):
                self.item("message", "a message that came in", part["text"])

    def result(self, row, part):
        text = text_of(part.get("content"))
        number, tool, inputs = self.calls.get(str(part.get("tool_use_id")), (len(self.sizes), None, {}))
        if tool == "Read" and isinstance(inputs.get("file_path"), str):
            self.item("file", short(inputs["file_path"], self.folder, self.home), text, lines=lines_read(row))
        elif tool == "Bash":
            said = inputs.get("description")
            self.item("command", " ".join(said.split()) if isinstance(said, str) and said.strip() else "no description", text,
                      command=first_line(inputs.get("command")))
        else:
            self.item("tool", tool if isinstance(tool, str) else "a tool's result", text)
        self.look(text or "", number)

    def listed(self, text):
        """The Start that waits for the session, where what it was given lists or prints one: the newest."""
        for form in self.waits:
            for found in form.finditer(text):
                self.start = max(self.start or "", found.group(1))

    def look(self, text, number):
        """Whether a result of request `number` shows that it answered its Start, or closed it: a session that shows only the end of what lobster-mail
        printed can have answered unseen, and it closes a Start after it has answered. An answer counts though no list showed the Start: nobody
        answers one that they did not have."""
        if self.ended is None:
            self.listed(text)
        answers = [found.group(1) for found in self.answers.finditer(text)]
        if answers and self.began is None:
            self.undated = True
        elif answers and max(answers) >= f"{self.began[:10]}-{self.began[11:13]}{self.began[14:16]}":
            self.answered = number
        elif self.start is not None and re.search(rf"(?:\bDone |/done/){re.escape(self.start)}(?![a-z0-9-])", text):
            self.closed = number

    def attachment(self, attached):
        kind = attached.get("type")
        if kind == "hook_success":
            given, whole = (value if isinstance(value, str) else "" for value in (attached.get("content"), attached.get("stdout")))
            if self.sizes or attached.get("hookEvent") != "SessionStart":
                self.item("hook", str(attached.get("hookEvent")), given)
                return
            before = self.hook or {"bytes": 0, "whole_bytes": 0}
            self.hook = {"bytes": before["bytes"] + bytes_of(given), "whole_bytes": before["whole_bytes"] + bytes_of(whole.strip() or given)}
            self.listed(whole)
            self.listed(given)
        elif kind == "nested_memory" and isinstance(attached.get("content"), dict):       # a folder's own CLAUDE.md, put in with the first file read there
            self.item("file", short(str(attached.get("path")), self.folder, self.home), text_of(attached["content"].get("content")))
        elif kind == "queued_command":
            self.item("message", "a message that came in", text_of(attached.get("prompt")))

    def item(self, kind, what, text, lines=None, command=None):
        """One thing read: it goes into the next request. What stood in the first is the fixed load."""
        if self.sizes:
            self.items.append((len(self.sizes) + 1, {"kind": kind, "what": what, "bytes": None if text is None else bytes_of(text), "lines": lines,
                                                     "command": command}))

    def things(self, number):
        """What went into the requests after the first, up to request `number`, the largest first; what has no size stands last."""
        return sorted((thing for into, thing in self.items if into <= number), key=lambda one: -1 if one["bytes"] is None else one["bytes"], reverse=True)

    def row(self):
        """The figures, as conduct startup --json gives them."""
        number, rule = (self.answered, "answered")
        if self.answered is None:
            number, rule = (self.ended, "first turn") if self.start is None else (self.closed, "closed")
        why = None
        if not self.sizes:
            why = "it has made no request yet"
        elif self.undated:
            why = "its transcript gives no time, so whether an answer to a Start is its own cannot be told"
        elif number is None and self.cut:
            why = "it was not over in the first part of its transcript, further than any start-up goes"
        elif number is None:
            why = "it has not answered its Start yet" if self.start is not None else "its first turn has not ended yet"
        elif self.sizes[number - 1] is None:
            why = "the transcript does not give the size of that request"
        found = {"began": self.began, "fixed_load": self.sizes[0] if self.sizes else None, "startup": None, "request": None, "rule": None, "why": why, "over_at": None,
                 "compacted": False, "hook": self.hook, "read_bytes": None, "read": None}
        if why is None:
            things = self.things(number)
            found.update(startup=self.sizes[number - 1], request=number, rule=rule, over_at=self.times[number - 1], read=things, read_bytes=sum(one["bytes"] or 0 for one in things),
                         compacted=self.compacted is not None and self.compacted <= number)
        return found


def began(path):
    """The first time a transcript gives, or None where it gives none or cannot be read."""
    for _number, row in lines_of(path):
        when = stamp(row.get("timestamp")) if isinstance(row, dict) else None
        if when is not None:
            return when
    return None


def read(path, name, folder, home):
    """The start-up of the session of project `name`, in `folder`, whose transcript is at `path`. OSError where it cannot be read."""
    return reading(path, name, folder, home).row()


def reading(path, name, folder, home):
    """What the transcript at `path` tells of a start-up, read as far as it goes."""
    found, far = Reading(name, folder, home), 0
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            far += len(line)
            if far > FAR:
                found.cut = True
                break
            try:
                row = json.loads(line)
            except ValueError:
                continue            # blank, or half written
            found.take(row)
            if found.done:
                break
    return found


RULES = {"answered": "which answered its Start", "closed": "which closed its Start (no answer to it was seen)",
         "first turn": "the first to end its turn (it had no Start)"}


class Starts:
    """The start-ups of sessions by their transcripts' ids; one that is over is read once, since it does not change afterwards."""

    def __init__(self, store_of, home):
        """store_of(id) gives the folder of transcripts that the session with that id has its own in."""
        self.store_of, self.home, self.known = store_of, home, {}

    def of(self, ident, name, folder):
        """The row of the session of project `name` in `folder` whose transcript has this id, or None where there is not one transcript that can be read."""
        if ident in self.known:
            return self.known[ident]
        if not isinstance(ident, str) or not TRANSCRIPT_ID.fullmatch(ident):
            return None
        found = glob.glob(os.path.join(glob.escape(self.store_of(ident)), "*", ident + ".jsonl"))
        try:
            row = read(found[0], name, folder, self.home) if len(found) == 1 else None
        except OSError:
            return None
        if row is not None and row["startup"] is not None:
            self.known[ident] = row
        return row


def largest(things, many=3, limit=60):
    """The largest of the things read, in a few words; None where there are none with a size."""
    said = [f"{one['bytes']:,} {one['kind']}: {cut(one['what'], limit)}" for one in (things or [])[:many] if one["bytes"]]
    return "; ".join(said) or None


def tokens_said(size):
    return "not known" if size is None else f"{size:,}"


def thing_said(one, wide):
    where = one["lines"]
    part = f", lines {where['from']:,} to {where['to']:,} of {where['of']:,}" if where and where["to"] - where["from"] + 1 < where["of"] else ""
    size = "?" if one["bytes"] is None else format(one["bytes"], ",")
    return f"    {size.rjust(wide)}  {one['kind']}: {cut(one['what'], WHAT)}{part}"


def read_said(things, size, lead):
    """The things read, a line each, the SAID largest and the rest added up, under a line that begins with lead."""
    unsized = sum(1 for one in things if one["bytes"] is None)
    said = [f"  {lead}, {size:,} bytes, largest first" + (f" (the size of {unsized} is not recorded)" if unsized else "") + ":"]
    wide = max(len(format(one["bytes"] or 0, ",")) for one in things)
    said += [thing_said(one, wide) for one in things[:SAID]]
    rest = things[SAID:]
    return said + ([f"    and {len(rest):,} more, {sum(one['bytes'] or 0 for one in rest):,} bytes (--json has them)"] if rest else [])


def lines(row):
    """A project's row in words, a line each."""
    name = claude_accounts.headed(row)
    if row["note"] is not None:
        return [f"{name}: {row['note']}"]
    how = f"not known: {row['why']}" if row["why"] else f"{row['startup']:,}, at request {row['request']}, {RULES[row['rule']]}"
    began = "at a time not known" if row["began"] is None else row["began"][:16] + "Z"
    said = [f"{name}: fixed load {tokens_said(row['fixed_load'])}; start-up {how}; session {row['session'][:8]}, began {began}"]
    if row["compacted"]:
        said.append("  its conversation was compacted on the way: the start-up is its size after that")
    hook = row["hook"]
    if hook is None:
        said.append("  no output of a start hook")
    elif hook["bytes"] < hook["whole_bytes"]:
        said.append(f"  the start hook gave it {hook['bytes']:,} of its {hook['whole_bytes']:,} bytes; the app kept the rest back (in the fixed load)")
    else:
        said.append(f"  the start hook gave it {hook['bytes']:,} bytes (in the fixed load)")
    things = row["read"]
    if things:
        said += read_said(things, row["read_bytes"], "read on the way")
    elif things is not None:
        said.append("  read nothing on the way")
    return said
