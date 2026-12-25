"""What a session reads, against the token budgets (Request 90, D).

PLAN.md ("Template and session budgets", "Request 148") is the specification. A session's measures come from `session-check context
--measures` (bernstein/context.py): the latest request and what was read in all; and from its transcript's beginning
(bernstein/startups.py): the fixed load and the start-up. What session-check calls the start-up is the first request that ended its turn, which for
a session told to carry on is far into its work: it is kept as `first_turn` and held against nothing. FIXED_LOAD_BUDGET, STARTUP_BUDGET and
REQUEST_BUDGET, settings, are what they are held against; a budget of 0 is none. Pure functions: nothing is read, stopped or sent.
"""

NAMED = 10      # things read at the start-up that a figure carries, the largest


def with_start_up(figure, row):
    """session-check's figure with the start-up that startups.read gives (row, or None where the transcript cannot be read) in place of its own; as it is
    where it has no measures. `start` says how it is known and what was read on the way, without the words of any command."""
    if not figure or "startup" not in figure:
        return figure
    startup = row["startup"] if row else None
    start = {"why": "its transcript cannot be read"}
    if row:
        things = row["read"]
        start = {key: row[key] for key in ("request", "rule", "why", "compacted", "hook", "read_bytes")}
        start.update(read_count=None if things is None else len(things), read=None if things is None else [
            {key: one[key] for key in ("kind", "what", "bytes", "lines")} for one in things[:NAMED]])
    return dict(figure, first_turn=figure["startup"], fixed_load=row["fixed_load"] if row else None, startup=startup,
                growth=None if startup is None else figure["latest"] - startup, start=start)


def over(size, budget):
    return bool(budget) and size is not None and size > budget


def verdict(figure, startup_budget, request_budget, fixed_budget=0):
    """Where a session stands against the budgets, or None when its figure has no measures (not known: never marked).
    A size is over above its budget, never at it, nor where the budget is 0; the start-up is over by 20% from a fifth more."""
    if not figure or "startup" not in figure:
        return None
    startup = figure["startup"]
    return {"fixed": fixed_budget, "startup": startup_budget, "request": request_budget,
            "fixed_over": over(figure.get("fixed_load"), fixed_budget), "startup_over": over(startup, startup_budget),
            "startup_over_by_20": bool(startup_budget) and startup is not None and startup * 5 >= startup_budget * 6,
            "request_over": over(figure["latest"], request_budget)}


def marks(figure, found):
    """The marks, in capitals, with the figure and the budget: the fixed load, the start-up, the request. Empty when nothing
    is over (or there is no verdict)."""
    said = []
    if found and found.get("fixed_over"):
        said.append(f"FIXED LOAD OVER BUDGET: {figure['fixed_load']:,} of {found['fixed']:,} tokens")
    if found and found["startup_over"]:
        said.append(f"START-UP OVER BUDGET: {figure['startup']:,} of {found['startup']:,} tokens"
                    + (", OVER BY 20%" if found["startup_over_by_20"] else ""))
    if found and found["request_over"]:
        said.append(f"REQUEST OVER BUDGET: {figure['latest']:,} of {found['request']:,} tokens")
    return said


def facts(figure):
    """The measures as one line: the fixed load where it is known, the start-up, the latest request, the growth since the start-up (signed: it falls
    after a compaction) and what was read in all."""
    startup, growth, fixed = figure["startup"], figure["growth"], figure.get("fixed_load")
    requests, why = figure["requests"], (figure.get("start") or {}).get("why")
    unknown = f"not known ({why})" if why else "not known yet"
    return (f"{'' if fixed is None else f'fixed load {fixed:,}, '}start-up {unknown if startup is None else format(startup, ',')}, "
            f"latest {figure['latest']:,}, growth {'not known' if growth is None else ('+' if growth > 0 else '') + format(growth, ',')}, "
            f"read {figure['read']:,} in {requests:,} request{'' if requests == 1 else 's'}")
