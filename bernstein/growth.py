"""How fast a session grows (Request 150; PLAN.md, "Request 150"): the tokens its conversation gained for each of its last replies, and what it read in
them. A conversation is read again at every reply, so one that swells fast makes each later reply dearer.

The stretch is the last so many replies, counted from the one that ended the start-up at the earliest, which has a figure of its own
(bernstein/startups.py), and begun again after a compaction. The transcript is read from its end, no further back than the stretch goes. Where there
are fewer replies there is no figure yet, and `why` says so. Only a file is read, and whatever does not fit its shape is passed over.
"""

import json

from bernstein import claude_accounts, startups
from bernstein.atwork import when_of
from bernstein.context import lines_from_the_end


def reply_id(row):
    """The id of the reply that a line of the session's own is part of, or None."""
    message = row.get("message")
    if row.get("type") != "assistant" or row.get("isSidechain") or not isinstance(message, dict) or message.get("model") == "<synthetic>":
        return None
    return message.get("id") if isinstance(message.get("id"), str) else None


def last_rows(path, stretch, first):
    """(the lines of the last `stretch` replies and of the one before them, oldest first, whether a compaction is what they begin after). Nothing from
    before the reply whose id is `first`, which ended the start-up, is among them."""
    rows, seen, bound = [], set(), False
    for line in lines_from_the_end(path):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict):
            continue
        if row.get("type") == "system" and row.get("subtype") == "compact_boundary":
            return rows[::-1], True
        ident = reply_id(row)
        if ident is not None and ident not in seen:
            if bound or len(seen) > stretch:
                break
            seen.add(ident)
            bound = ident == first
        rows.append(row)
    return rows[::-1], False


def read(path, name, folder, home, stretch):
    """The growth of the session of project `name`, in `folder`, whose transcript is at `path`: {"replies": how many the stretch has, "rate": tokens for
    each, "from" and "to": its sizes, "newest": when it last replied, "read_bytes" and "read": what it read in the stretch, "why": why there is no
    rate}. OSError where the transcript cannot be read."""
    found = dict.fromkeys(("replies", "rate", "from", "to", "newest", "read_bytes", "read", "why"))
    beginning = startups.reading(path, name, folder, home)
    start = beginning.row()
    if start["request"] is None:
        return dict(found, why=f"the end of its start-up is not known: {start['why']}")
    rows, compacted = last_rows(path, stretch, next(ident for ident, number in beginning.numbers.items() if number == start["request"]))
    seen = startups.Reading(name, folder, home)
    for row in rows:
        seen.take(row)
    replies = max(0, len(seen.sizes) - 1)
    found.update(replies=replies, newest=seen.times[-1] if seen.times else None)
    if replies < stretch:
        return dict(found, why=f"{replies} replies since its {'conversation was compacted' if compacted else 'start-up'}, of {stretch}")
    first, last = seen.sizes[0], seen.sizes[-1]
    if first is None or last is None:
        return dict(found, why="the transcript does not give the size of a reply")
    things = seen.things(len(seen.sizes))
    return dict(found, rate=round((last - first) / stretch), read=things, read_bytes=sum(one["bytes"] or 0 for one in things), **{"from": first, "to": last})


def over(found, budget):
    """Whether a session grew by more than the budget for each reply; never where the budget is 0, or there is no figure."""
    return bool(budget) and found["rate"] is not None and found["to"] - found["from"] > budget * found["replies"]


TOLD = ("Growing fast: {}", "{} sessions are growing fast", "Each is said once for each spell. `conduct growth PROJECT` says all that it read.")


def words(found, budget):
    """What bernstein is told of a session over the budget."""
    things = startups.largest(found["read"])
    return (f"{found['rate']:,} tokens a reply over its last {found['replies']}, more than the {budget:,} of GROWTH_BUDGET: from {found['from']:,} to "
            f"{found['to']:,}." + (f" Largest read in that stretch, in bytes: {things}." if things else ""))


def growing(text):
    """{a session's id: {"since", "rate"}} of those in a fast spell, from the text of what conduct check keeps; {} for anything else."""
    try:
        kept = json.loads(text)["growth"]
        return {ident: {"since": one["fast"]["since"] + "", "rate": one["fast"]["rate"]} for ident, one in kept.items() if one["fast"]}
    except (ValueError, KeyError, TypeError, AttributeError):
        return {}


def marks(growing):
    """[what a line says, in capitals, of a session in a fast spell], or [] for none, or for what is not of the shape."""
    try:
        return [f"GROWING FAST since {when_of(growing['since']):%H:%M}Z: {growing['rate']:,} tokens a reply"] if growing else []
    except (KeyError, TypeError, ValueError):
        return []


def in_order(rows):
    """The rows, the fastest first, then those with no figure yet, then those that could not be seen."""
    return sorted(rows, key=lambda row: (row["note"] is not None, row.get("rate") is None, -(row.get("rate") or 0)))


def lines(row, budget):
    """A project's row in words, a line each."""
    name = claude_accounts.headed(row)
    if row["note"] is not None:
        return [f"{name}: {row['note']}"]
    if row["rate"] is None:
        return [f"{name}: no figure yet: {row['why']}; session {row['session'][:8]}"]
    mark = f", OVER the {budget:,} of GROWTH_BUDGET" if row["over"] else ""
    newest = "at a time not known" if row["newest"] is None else row["newest"][:16] + "Z"
    said = [f"{name}: {row['rate']:,} a reply{mark}: from {row['from']:,} to {row['to']:,}; session {row['session'][:8]}, newest reply {newest}"]
    return said + (startups.read_said(row["read"], row["read_bytes"], "read in that stretch") if row["read"] else ["  read nothing in that stretch"])
