"""What a session reads, against the token budgets (Request 90, D).

PLAN.md ("Template and session budgets") is the specification. A session's measures come from `session-check context
--measures` (bernstein/context.py): the start-up (the first request that ended its turn), the latest request, the growth
between them and what was read in all. STARTUP_BUDGET and REQUEST_BUDGET, settings, are what they are held against. Pure
functions: nothing is read, stopped or sent.
"""


def verdict(figure, startup_budget, request_budget):
    """Where a session stands against the budgets, or None when its figure has no measures (not known: never marked).
    The start-up is over above its budget and over by 20% from a fifth more; a request is over above its budget; a
    start-up or a request exactly at its budget is not over."""
    if not figure or "startup" not in figure:
        return None
    startup = figure["startup"]
    return {"startup": startup_budget, "request": request_budget,
            "startup_over": startup is not None and startup > startup_budget,
            "startup_over_by_20": startup is not None and startup * 5 >= startup_budget * 6,
            "request_over": figure["latest"] > request_budget}


def marks(figure, found):
    """The marks, in capitals, with the figure and the budget: start-up first, then the request. Empty when nothing
    is over (or there is no verdict)."""
    said = []
    if found and found["startup_over"]:
        said.append(f"START-UP OVER BUDGET: {figure['startup']:,} of {found['startup']:,} tokens"
                    + (", OVER BY 20%" if found["startup_over_by_20"] else ""))
    if found and found["request_over"]:
        said.append(f"REQUEST OVER BUDGET: {figure['latest']:,} of {found['request']:,} tokens")
    return said


def facts(figure):
    """The measures as one line: the start-up, the latest request, the growth (signed: it falls after a compaction)
    and what was read in all."""
    startup, growth = figure["startup"], figure["growth"]
    requests = figure["requests"]
    return (f"start-up {'not known yet' if startup is None else format(startup, ',')}, "
            f"latest {figure['latest']:,}, growth {'not known' if growth is None else ('+' if growth > 0 else '') + format(growth, ',')}, "
            f"read {figure['read']:,} in {requests:,} request{'' if requests == 1 else 's'}")
