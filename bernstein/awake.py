"""What podium shows of the standing check (PLAN.md, "The standing check", Settled 253; Request 137, part 6): the last look `conduct check` kept,
as one quiet line when everyone expected at work is awake, and otherwise as who is not, the most important first. A check that has stopped, or has
never looked, is said as plainly as a project that is gone: it must not look like a quiet factory. Only text is made here; nothing is read or run.
"""

import datetime

from bernstein import factorycheck, succession
from bernstein.atwork import when_of
from bernstein.podium import e, span

DONE = {"told": "bernstein was told", "asleep": "it was rung", "pace": "it was set to normal"}
OWN = "nobody was told: this is yours to look at"        # bernstein is never mailed about itself
STOPPED = "The check of who is awake has stopped"
NOT_RUN = "CHECK_EVERY is 0, so podium does not run the check"


HEADING = "=="      # begins a line of the order file that names a result (Request 11): no project's name


def lines_of(text):
    """The lines of an order file that say something: empty ones and those that begin with # do not."""
    return [line.strip() for line in text.splitlines() if line.strip() and not line.strip().startswith("#")]


def order_of(text):
    """The project names of an order file: one a line, highest first."""
    return [line for line in lines_of(text) if not line.startswith(HEADING)]


def in_order(rows, order):
    """bernstein first, then as the order has them, then the rest by name."""
    places = {name: place for place, name in enumerate(["bernstein", *order])}
    return sorted(rows, key=lambda row: (places.get(row["project"], len(places)), row["project"]))


WHILE_WAITING = datetime.timedelta(minutes=2)          # a look may be made while the page waits for conduct, and is then later than the page's time


def since_words(when, now):
    return span(max(0, int((now - when_of(when)).total_seconds() // 60)))


def looked_words(when, now):
    ago = since_words(when, now)
    return "looked just now" if ago == span(0) else f"looked {ago} ago"


def rods_words(look, now):
    """That the rods are in, and since when, before what else is said; "" where they are out, or for a look from before conduct kept it."""
    return f"Rods in since {succession.said(look['rods_in'], now)}" if look and look.get("rods_in") else ""


def row_html(row, now, strip):
    """One project that is not awake: its fault, for how long and, on Now, what it is and what was done."""
    fault = next((fault for fault in row["faults"] if fault["lasting"]), None)
    if fault is None:
        return f'<li><span class="name">{e(row["project"])}</span> {e(row["says"])}</li>'
    lead = f'<span class="name">{e(row["project"])}</span> {e(factorycheck.IS[fault["kind"]])} · {since_words(fault["since"], now)}'
    if strip:
        return f"<li>{lead}</li>"
    told = OWN if row["project"] == "bernstein" else DONE["told"]
    done = told if fault["told"] else DONE.get(fault["kind"]) if fault["acted"] else None
    return f'<li>{lead} <span class="small">{e(fault["what"])}{f"; {done}" if done else ""}</span></li>'


def stopped_words(told, look, now):
    """What is wrong with the check itself, as sentences; "" when it looked just now and saw everything."""
    said = ""
    if look is None:
        said = f"Nobody looks whether those expected at work are awake: {NOT_RUN}." if told["every"] == 0 else (
            "Nobody has looked yet whether those expected at work are awake.")
    elif now - when_of(look["looked"]) < -WHILE_WAITING:
        said = f"{STOPPED}: its last look is of a time still to come, {succession.said(look['looked'], now)}." + (
            f" {NOT_RUN}." if told["every"] == 0 else "")
    elif not now - when_of(look["looked"]) <= factorycheck.GAP:
        said = f"{STOPPED}: it last looked {since_words(look['looked'], now)} ago." + (f" {NOT_RUN}." if told["every"] == 0 else "")
    if told["why"]:
        said += f" The last try: {told['why']}."
    if look and look["blind"]:
        said += f" It cannot see everything: {'; '.join(look['blind'])}."
    return said.strip()


def block(told, now, strip=False):
    """(whether anything is wrong, the html) for what Panel.awake gives: {"look": the last look, None, or anything that is no look, "why": why the
    last try failed, "every": CHECK_EVERY, "order"}."""
    try:
        return made(told, now, strip)
    except (KeyError, TypeError, ValueError, AttributeError):
        return True, '<section class="grp" data-group="awake"><p class="wrong">The last look at who is awake cannot be read.</p></section>'


def made(told, now, strip):
    look = told["look"]
    wrong = stopped_words(told, look, now)
    rods = rods_words(look, now)
    rows = in_order([row for row in look["projects"] if row["awake"] is not True], told["order"]) if look else []
    if not wrong and not rows:
        count = look["expected"]
        said = f"{count} expected at work, all awake" if count else "nobody is expected at work"
        return False, f'<p class="foot awake">{f"{rods} · " if rods else ""}{said} · {looked_words(look["looked"], now)}</p>'
    html = (f'<p class="wrong">{e(wrong)}</p>' if wrong else "") + (f'<p class="small">{rods}</p>' if rods else "")
    if rows:
        html += f'<h2 class="g-needs">At work: {look["awake"]} of {look["expected"]} awake</h2>'
        html += "" if strip or wrong else f'<p class="small">{looked_words(look["looked"], now)}</p>'
        html += "<ul>" + "".join(row_html(row, now, strip) for row in rows) + "</ul>"
    return True, f'<section class="grp" data-group="awake">{html}</section>'
