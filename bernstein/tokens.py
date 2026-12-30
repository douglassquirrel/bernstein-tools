"""conduct tokens (PLAN.md, "`conduct tokens`", Settled 209): a project's token use and its estimated cost over a period,
from its transcripts.

Everything here only reads: Claude Code's transcripts (APP_TRANSCRIPTS) and a prices file. A reply is written to a
transcript as one line for each of its parts, every line repeating its `usage`, and a resumed session may copy earlier
replies into a new transcript: so a reply is counted once, by its message id, across every transcript of a project.
"""

import datetime
import glob
import json
import math
import os
import re
from types import SimpleNamespace

UTC = datetime.timezone.utc
KINDS = ("input", "cache_read", "cache_write_5m", "cache_write_1h", "output")       # the order they are said in
PRICE_KINDS = ("input", "output", "cache_read", "cache_write_5m", "cache_write_1h")  # the order a prices line gives
USAGE = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")
NOT_A_LETTER_OR_DIGIT = re.compile(r"[^A-Za-z0-9]")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class PricesRefused(ValueError):
    """A prices file that is not the shape expected; the message names the line."""


def parse_time(text):
    """A time given as YYYY-MM-DDTHH:MMZ, YYYY-MM-DDTHH:MM:SSZ or YYYY-MM-DD (midnight), in UTC; ValueError otherwise."""
    for form in ("%Y-%m-%dT%H:%MZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(text, form).replace(tzinfo=UTC)
        except (ValueError, TypeError):
            continue
    raise ValueError(f"not a time: {text!r}")


def transcript_time(text):
    """A transcript's timestamp as a time in UTC, or None when it is not one."""
    if not isinstance(text, str):
        return None
    for form in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            return datetime.datetime.strptime(text, form).replace(tzinfo=UTC)
        except ValueError:
            continue
    return None


def folder_name(path):
    """The name Claude Code gives the folder of transcripts of sessions started in path."""
    return NOT_A_LETTER_OR_DIGIT.sub("-", path)


def first_cwd(path):
    """The first working folder a transcript records, or None."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and isinstance(row.get("cwd"), str):
                    return row["cwd"]
    except OSError:
        return None
    return None


def inside(path, folder):
    """Whether path is folder or a folder inside it, each as the file system has it."""
    path, folder = os.path.realpath(path), os.path.realpath(folder)
    return path == folder or path.startswith(folder.rstrip(os.sep) + os.sep)


def folders_kept(store, folder):
    """The folders of the store that may hold transcripts of sessions started in folder or inside it: by their names alone, so that another project's
    may be among them. OSError when the store cannot be read."""
    prefixes = {folder_name(folder), folder_name(os.path.realpath(folder))}
    return [os.path.join(store, name) for name in os.listdir(store) if any(name.startswith(prefix) for prefix in prefixes)]


def shut_out(store, folder, since):
    """The transcripts, and the folders of them, that may hold a reply of folder's sessions since a time (None: ever) and may not be read: whose they are
    cannot be told, so that one may be given for two projects. OSError when the store cannot be read."""
    found, cutoff = [], float("-inf") if since is None else since.timestamp()
    for kept in folders_kept(store, folder):
        for here, _folders, names in os.walk(kept, onerror=lambda why: found.append(why.filename)):
            for path in (os.path.join(here, name) for name in names if name.endswith(".jsonl")):
                try:
                    if os.path.getmtime(path) >= cutoff and not os.access(path, os.R_OK):
                        found.append(path)
                except OSError:                     # gone since it was listed
                    continue
    return sorted(found)


def and_more(paths):
    """The first of these, and how many more there are."""
    return paths[0] + (f" and {len(paths) - 1} more" if len(paths) > 1 else "")


def transcripts_of(store, folder):
    """(sessions, helpers): the transcripts of the sessions started in folder or a folder inside it, and those of their
    helper agents, each sorted. OSError when the store cannot be read."""
    # a workflow's helpers lie a folder deeper than the others, one folder a workflow (Settled 240)
    deeper = os.path.join("subagents", "workflows", "**", "*.jsonl")
    sessions, helpers = [], []
    for kept in folders_kept(store, folder):
        for path in sorted(glob.glob(os.path.join(glob.escape(kept), "*.jsonl"))):
            cwd = first_cwd(path)
            if cwd is None or not inside(cwd, folder):
                continue
            sessions.append(path)
            beside = glob.escape(path[:-len(".jsonl")])
            helpers.extend(glob.glob(os.path.join(beside, "subagents", "*.jsonl")))
            helpers.extend(glob.glob(os.path.join(beside, deeper), recursive=True))
    return sorted(sessions), sorted(helpers)


WORKFLOWS = os.sep + os.path.join("subagents", "workflows") + os.sep


def workflow_of(path):
    """The workflow a helper's transcript belongs to, as (its session's folder, the workflow's folder name); None for a
    transcript that is not a workflow helper's."""
    before, found, after = path.partition(WORKFLOWS)
    if not found:
        return None
    return before, after.split(os.sep)[0] if os.sep in after else ""


def figures_of(usage):
    """{kind: tokens} from a reply's usage, or None when it is not the shape expected."""
    if not isinstance(usage, dict):
        return None
    counts = [usage.get(key) for key in USAGE]
    if any(isinstance(n, bool) or not isinstance(n, int) or n < 0 for n in counts):
        return None
    given, read, written, output = counts
    split = usage.get("cache_creation")
    hour = split.get("ephemeral_1h_input_tokens") if isinstance(split, dict) else None
    five = split.get("ephemeral_5m_input_tokens") if isinstance(split, dict) else None
    if (isinstance(hour, int) and isinstance(five, int) and not isinstance(hour, bool) and not isinstance(five, bool)
            and hour >= 0 and five >= 0 and hour + five == written):
        five_minute, one_hour = five, hour
    else:
        five_minute, one_hour = written, 0
    return {"input": given, "cache_read": read, "cache_write_5m": five_minute, "cache_write_1h": one_hour,
            "output": output}


def nothing():
    return dict.fromkeys(KINDS, 0)


def lines_of(path):
    """(number, row) for each line of a transcript: row is the line's JSON, or None for a line that is not JSON. A file
    that cannot be opened gives one None."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            for number, line in enumerate(f, start=1):
                if line.strip():
                    try:
                        yield number, json.loads(line)
                    except ValueError:
                        yield number, None
    except OSError:
        yield 0, None


def reply_of(row):
    """(model, time, figures) of a reply line; None for a line that is not a reply or is a synthetic one; "odd" for a
    reply not the shape expected, with its time or None."""
    if not isinstance(row, dict) or row.get("type") != "assistant":
        return None
    message, when = row.get("message"), transcript_time(row.get("timestamp"))
    model = message.get("model") if isinstance(message, dict) else None
    if model == "<synthetic>":
        return None
    figures = figures_of(message.get("usage")) if isinstance(message, dict) else None
    if figures is None or when is None or not isinstance(model, str):
        return "odd", when
    return model, when, figures


def gather(sessions, helpers):
    """Every reply of these transcripts, read once: .replies {its id: (model, when, figures, the last transcript that holds it)},
    .holders {its id: every transcript that does}, .began {path: the first time in it, or None}, .unread {path: lines that are
    not JSON}, .odd [(path, time or None)] of the replies not the shape expected. A transcript is ("session" or "helper", path)."""
    g = SimpleNamespace(replies={}, holders={}, began={}, unread={}, odd=[])
    for which, paths in (("session", sessions), ("helper", helpers)):
        for path in paths:
            g.began[path] = None
            for number, row in lines_of(path):
                if row is None:
                    g.unread[path] = g.unread.get(path, 0) + 1
                    continue
                if g.began[path] is None and isinstance(row, dict):
                    g.began[path] = transcript_time(row.get("timestamp"))
                found = reply_of(row)
                if found is None:
                    continue
                if found[0] == "odd":
                    g.odd.append((path, found[1]))
                    continue
                model, when, figures = found
                message = row["message"]
                key = message.get("id") or row.get("requestId") or (path, number)
                g.replies[key] = (model, when, figures, (which, path))
                g.holders.setdefault(key, {})[which, path] = True
    return g


def in_period(when, start, end):
    return (start is None or when >= start) and (end is None or when < end)


def count(sessions, helpers, start, end):
    """What the replies in [start, end) of these transcripts add up to (start or end None: open on that side)."""
    return add_up(gather(sessions, helpers), start, end)


def add_up(g, start, end):
    """What the gathered replies in [start, end) add up to, a workflow's helpers apart too."""
    earliest = min((when.replace(microsecond=0) for _, when, _, _ in g.replies.values()), default=None)
    total, by_model, counted = nothing(), {}, set()
    apart, apart_by_model, runs, apart_helpers = nothing(), {}, set(), set()
    for model, when, figures, source in g.replies.values():
        if not in_period(when, start, end):
            continue
        counted.add(source)
        add(total, by_model, model, figures)
        run = workflow_of(source[1]) if source[0] == "helper" else None
        if run is not None:
            runs.add(run)
            apart_helpers.add(source[1])
            add(apart, apart_by_model, model, figures)
    workflows = SimpleNamespace(runs=len(runs), helpers=len(apart_helpers), tokens=apart, by_model=apart_by_model,
                                replies=sum(m["replies"] for m in apart_by_model.values()))
    return SimpleNamespace(replies=sum(m["replies"] for m in by_model.values()), tokens=total, by_model=by_model,
                           sessions=sum(1 for which, _ in counted if which == "session"),
                           helpers=sum(1 for which, _ in counted if which == "helper"), workflows=workflows,
                           earliest=earliest, unread_lines=sum(g.unread.values()),
                           odd_replies=sum(1 for _, when in g.odd if when is None or in_period(when, start, end)))


def add(total, by_model, model, figures):
    """One reply's figures added to a total and to its model's."""
    mine = by_model.setdefault(model, {"replies": 0, "tokens": nothing()})
    mine["replies"] += 1
    for kind in KINDS:
        mine["tokens"][kind] += figures[kind]
        total[kind] += figures[kind]


SUBAGENTS = os.sep + "subagents" + os.sep
ASKED_LIMIT = 200


def top_of(path):
    """The transcript of the session that a transcript belongs to, without its .jsonl: its own, or for a helper's that of the session
    that started it."""
    return path.rpartition(SUBAGENTS)[0] or path[:-len(".jsonl")]


def session_of(path):
    """The id of the session a transcript belongs to."""
    return os.path.basename(top_of(path))


def owner_of(g, key):
    """The transcript a reply is counted under when sessions are said apart: of those that hold it, a helper's before a session's,
    then the one that began first (a resumed session copies an earlier one's replies, so the copy began later)."""
    never = datetime.datetime.max.replace(tzinfo=UTC)
    return min(g.holders[key], key=lambda one: (one[0] != "helper", g.began[one[1]] or never, one[1]))


def only(g, ident):
    """The gathered replies of one session and its helper agents alone, by owner_of, and what could not be read of theirs."""
    replies = {}
    for key, (model, when, figures, _) in g.replies.items():
        owner = owner_of(g, key)
        if session_of(owner[1]) == ident:
            replies[key] = (model, when, figures, owner)
    return SimpleNamespace(replies=replies, holders={key: {reply[3]: True} for key, reply in replies.items()}, began=g.began,
                           unread={path: n for path, n in g.unread.items() if session_of(path) == ident},
                           odd=[one for one in g.odd if session_of(one[0]) == ident])


def by_session(g, start, end):
    """[each session with a reply in [start, end), its own or a helper agent's], in the order of the first of them: .ident,
    .replies, .tokens and .by_model of its own replies, .first and .last of those, .began_before and .went_on_after (it has
    replies outside the period), and .helpers, the same of each helper agent with .path and .workflow (its name or None)."""
    found = {}
    for key, (model, when, figures, _) in g.replies.items():
        owner = owner_of(g, key)
        one = found.setdefault(owner, figures_apart(owner))
        if start is not None and when < start:
            one.began_before = True
        elif end is not None and when >= end:
            one.went_on_after = True
        else:
            one.replies += 1
            add(one.tokens, one.by_model, model, figures)
            one.first = when if one.first is None else min(one.first, when)
            one.last = when if one.last is None else max(one.last, when)
    sessions = {}
    for (which, path), one in found.items():
        top = top_of(path)
        if top not in sessions:
            sessions[top] = figures_apart(("session", top + ".jsonl"))
        if which == "session":
            one.helpers = sessions[top].helpers
            sessions[top] = one
        elif one.replies:
            sessions[top].helpers.append(one)
    listed = [one for one in sessions.values() if one.replies or one.helpers]
    for one in listed:
        one.helpers.sort(key=lambda helper: (helper.first, helper.path))
    return sorted(listed, key=lambda one: (min(x.first for x in (one, *one.helpers) if x.replies), one.path))


def figures_apart(source):
    """A session's or a helper agent's figures before any reply is added."""
    which, path = source
    run = workflow_of(path) if which == "helper" else None
    return SimpleNamespace(ident=os.path.basename(path)[:-len(".jsonl")], path=path, workflow=run[1] if run else None, replies=0,
                           tokens=nothing(), by_model={}, first=None, last=None, began_before=False, went_on_after=False, helpers=[])


def asked_of(path):
    """What a helper agent was asked: the `description` in the .meta.json beside its transcript, on one line, cut at
    ASKED_LIMIT characters; None where none is recorded. Nothing else of that file is ever used."""
    try:
        with open(path[:-len(".jsonl")] + ".meta.json", encoding="utf-8", errors="replace") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        return None
    said = meta.get("description") if isinstance(meta, dict) else None
    if not isinstance(said, str):
        return None
    line = "".join(c for c in " ".join(said.split()) if c.isprintable())
    return (line if len(line) <= ASKED_LIMIT else line[:ASKED_LIMIT - 1] + "…") or None


def sessions_named(given, sessions):
    """The ids of the sessions, by their transcripts, that an id names: the one it is, else all that begin so."""
    idents = list(dict.fromkeys(session_of(path) for path in sessions))
    whole = [ident for ident in idents if ident.lower() == given.lower()]
    return whole or [ident for ident in idents if ident.lower().startswith(given.lower())]


def read_prices(text):
    """The prices a prices file gives: .date (YYYY-MM-DD) and .models {model: {kind: dollars per million tokens}}."""
    date, models = None, {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("DATE="):
            value = line[len("DATE="):].strip()
            try:
                if not DATE.fullmatch(value):
                    raise ValueError
                datetime.date.fromisoformat(value)
            except ValueError:
                raise PricesRefused(f"line {number}: DATE must be YYYY-MM-DD")
            date = value
            continue
        model, *parts = line.split()
        if model in models:
            raise PricesRefused(f"line {number}: {model} is priced twice")
        price = {}
        for part in parts:
            kind, equals, value = part.partition("=")
            if not equals:
                raise PricesRefused(f"line {number}: {part} is not KIND=PRICE")
            if kind not in PRICE_KINDS:
                raise PricesRefused(f"line {number}: {kind} is not a kind of token ({', '.join(PRICE_KINDS)})")
            try:
                dollars_per_million = float(value)
                if not math.isfinite(dollars_per_million) or dollars_per_million < 0:
                    raise ValueError
            except ValueError:
                raise PricesRefused(f"line {number}: {part} is not a price in dollars per million tokens")
            price[kind] = dollars_per_million
        if set(price) != set(PRICE_KINDS):
            raise PricesRefused(f"line {number}: {model} needs {', '.join(PRICE_KINDS[:-1])} and {PRICE_KINDS[-1]}")
        models[model] = price
    if date is None:
        raise PricesRefused("no DATE= line")
    return SimpleNamespace(date=date, models=models)


def priced(tokens, price):
    return sum(tokens[kind] * price[kind] for kind in KINDS) / 1_000_000


def dollars(by_model, prices):
    """(dollars for the models that have a price, [the models that have none])."""
    total, unpriced = 0.0, []
    for model, mine in by_model.items():
        if model in prices.models:
            total += priced(mine["tokens"], prices.models[model])
        else:
            unpriced.append(model)
    return total, sorted(unpriced)


def timeline(sessions, helpers, since):
    """Every reply since a time, as (time, model, figures) in time order, each counted once as count counts it (by its
    message id). A transcript last changed before `since` cannot hold a later reply, so it is not opened: what a week of
    readings costs is the reading of the week's transcripts, not all of them."""
    cutoff = since.timestamp()
    replies = {}
    for path in list(sessions) + list(helpers):
        try:
            if os.path.getmtime(path) < cutoff:
                continue
        except OSError:
            continue
        for number, row in lines_of(path):
            found = None if row is None else reply_of(row)
            if found is None or found[0] == "odd":
                continue
            model, when, figures = found
            message = row["message"]
            replies[message.get("id") or row.get("requestId") or (path, number)] = (when, model, figures)
    return sorted((reply for reply in replies.values() if reply[0] >= since), key=lambda reply: reply[0])
