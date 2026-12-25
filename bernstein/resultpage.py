"""podium's page By result (Request 11, PLAN.md): who works for which result, and who waits for the user, from what `conduct status --json`
says and from the file NEEDS_ORDER names, in which a line `== NAME` is a result's heading and the mailbox names under it, down to the next
such line, serve that result. Nothing is guessed from a project's name or words, and an entry is the very one the page Now shows."""

from bernstein import awake, nowpage
from bernstein.podium import e, old_line

NO_HEADING = 'the order file has no line that starts with "== " and names a result'
NOT_PLACED = "Not placed"


def nothing(why):
    """What `results_of` gives where there is no file to read, and why."""
    return {"results": [], "twice": [], "refused": [], "why": why}


def results_of(text):
    """The results in the text of the order file: {"results": [(name, [mailbox, ...])] in the file's order, "twice": the mailboxes under two
    headings (they are under the first alone), "refused": the lines that begin with == and are no heading, "why": why there is no result, or
    None}. The names under a refused line, and those above every heading, serve none."""
    served, first, twice, refused, current = {}, {}, [], [], None
    for line in awake.lines_of(text):
        if line.startswith(awake.HEADING):
            title = line[len(awake.HEADING):]
            current = title.strip() if title.startswith(" ") else None      # "== " alone was stripped to "==": nothing names it
            if current is None:
                refused.append(line)
            else:
                served.setdefault(current, [])
        elif current is not None:
            if line not in first:
                first[line] = current
                served[current].append(line)
            elif first[line] != current and line not in twice:
                twice.append(line)
    return {"results": list(served.items()), "twice": twice, "refused": refused, "why": None if served else NO_HEADING}


def foot(plan):
    """What is wrong in the order file, each in a line."""
    serves = {name: title for title, names in plan["results"] for name in names}
    said = []
    if plan["twice"]:
        said.append("Under two headings in the order file, shown under the first: " + ", ".join(f"{n} ({serves[n]})" for n in plan["twice"]) + ".")
    if plan["refused"]:
        lines = ", ".join(f'"{line}"' for line in plan["refused"])
        said.append(f'Not a heading in the order file: {lines} (a heading is "== " and the result\'s name). The names under it are not placed.')
    return "".join(f'<p class="foot">{e(line)}</p>' for line in said)


def result_html(title, members, by_name, now):
    """One result: its name, how many of its projects need the user, and their entries."""
    needing = sum(1 for s in members if s["group"] == "needs")
    kind = "count g-needs" if needing else "count"
    return (f'<section class="grp result" data-result="{e(title)}"><h2 class="result">{e(title)} '
            f'<span class="{kind}">{needing} {"needs" if needing == 1 else "need"} you</span></h2><ul class="sessions">'
            + "".join(nowpage.entry_html(s, by_name, now) for s in members) + "</ul></section>")


def by_result(rows, by_name, now, plan, order, old, unread):
    """The page's parts: who needs the user now, each result in the file's order, then those the file does not place."""
    groups = nowpage.grouped(rows, now, order)
    entries = [s for _key, _title, members in groups for s in members]        # in Now's order, which holds within a result too
    serves = {name: title for title, names in plan["results"] for name in names}
    needing = [s for s in entries if s["group"] == "needs"]
    parts = []
    if needing:
        parts.append('<section class="grp" data-group="needs">' + nowpage.heading("needs", "Needs you now", needing, None, old) + '<ul class="sessions">'
                     + "".join(nowpage.entry_html(s, by_name, now, serves.get(s["row"]["mailbox"], NOT_PLACED.lower())) for s in needing) + "</ul></section>")
    elif not unread:
        parts.append('<p class="empty">Nobody needs you now.</p>')
    for title, _names in plan["results"]:
        members = [s for s in entries if serves.get(s["row"]["mailbox"]) == title]
        parts.append(result_html(title, members, by_name, now) if members
                     else f'<p class="noresult">{e(title)}: {"not known" if unread else "no session"}</p>')
    rest = [s for s in entries if s["row"]["mailbox"] not in serves]
    return parts + ([result_html(NOT_PLACED, rest, by_name, now)] if rest else [])


def result_view(rows, now, plan, top=None, token="", usage=None, error=None, order=None, old=None):
    """The page's view. plan: what `results_of` made of the order file (Panel.results); order, old, top, usage: as now_view's. Where the plan
    has no result, a line says why and the groups of Now follow."""
    if error:
        return f'<div class="now" data-needs="0"><p class="error">{e(error)}</p></div>'
    rows = [r for r in rows if isinstance(r, dict)]
    by_name = nowpage.by_mailbox(rows)
    if plan["results"]:
        parts = by_result(rows, by_name, now, plan, order, old, nowpage.listing_unread(top))
    else:
        parts = [f'<p class="ordered">{e("Not by result: " + plan["why"] + ". As on Now:")}</p>',
                 *nowpage.groups_html(nowpage.grouped(rows, now, order), by_name, now, None, old)]
    return (f'<div class="now" data-needs="{nowpage.needs_count(rows, now)}">' + old_line(old, now) + "".join(parts) + foot(plan)
            + nowpage.foot(rows, top, usage, token, now) + "</div>")
