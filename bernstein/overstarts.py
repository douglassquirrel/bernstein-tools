"""Which sessions started over a token budget, and what bernstein is told of them (Request 148, step 3; PLAN.md, "Request 148").

`conduct check` judges each session once, when its start-up is over, against FIXED_LOAD_BUDGET and STARTUP_BUDGET. Pure: nothing is read, sent or kept
here. What is kept between two looks is {session's id: when it was judged}; that of a session which has gone is forgotten after a week.
"""

import datetime

from bernstein import startups, tokenbudget
from bernstein.atwork import when_of

KEPT = datetime.timedelta(days=7)


def judge(row, fixed_budget, startup_budget):
    """Whether a session whose start-up is startups.read's row began over a budget; None while its start-up is not over, or is not known."""
    if row["startup"] is None:
        return None
    return tokenbudget.over(row["fixed_load"], fixed_budget) or tokenbudget.over(row["startup"], startup_budget)


def held(size, budget):
    """A size against its budget, in words."""
    if size is None:
        return "not known"
    return f"{size:,} tokens (no budget)" if not budget else f"{size:,} of {budget:,} tokens" + (", OVER" if tokenbudget.over(size, budget) else "")


def words(row, fixed_budget, startup_budget):
    """Both figures against their budgets, how the start-up is known, and the three largest things read on the way."""
    things = startups.largest(row["read"])
    return (f"fixed load {held(row['fixed_load'], fixed_budget)}; start-up {held(row['startup'], startup_budget)}, at request {row['request']}, "
            f"{startups.RULES[row['rule']]}." + (f" Largest read on the way, in bytes: {things}." if things else ""))


STARTED = ("Started over budget: {}", "{} sessions started over budget", "Each session is said once. `conduct startup PROJECT` says all that it read.")


def message(told, now, words=STARTED):
    """(subject, body) of one mail of a look; told: [{"project", "session": its name, "words"}]; words: the subject for one, for several, the last line."""
    one, several, last = words
    subject = one.format(told[0]["project"]) if len(told) == 1 else several.format(len(told))
    return subject, (f"From conduct check, {now:%Y-%m-%dT%H:%MZ}. Nothing was done to any session.\n\n"
                     + "".join(f"- {each['project']}, session \"{each['session']}\": {each['words']}\n" for each in told) + f"\n{last}\n")


def still_kept(judged, alive, now):
    """What is kept of the sessions judged: those alive, and those judged less than a week ago."""
    return {ident: when for ident, when in judged.items() if ident in alive or now - when_of(when) < KEPT}
