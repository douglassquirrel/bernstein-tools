"""podium's Now page (Request 94, PLAN.md "`podium` in four linked pages", Settled 220): the sessions alive on the Mac, each once,
in four groups, from what `conduct status --json` says of each row. Podium works nothing out here but which group a session is
in and how long it has waited: whether a reply asks, what a session runs of its own and whom it waits for are conduct's.

Everything that comes from outside (a session's name, the words of a status) goes on the page as text, never as markup.
"""

import re
import urllib.parse

from bernstein import awake as awake_page
from bernstein import background, fuel, loadword, podium, succession
from bernstein.podium import as_of, e, old_line, span, stamp

GROUPS = (("needs", "Needs you"), ("new", "New for you"), ("project", "Waiting on a project"), ("working", "Working"), ("idle", "Idle"))
WAITS_AT = {"AskUserQuestion": "at a question", "ExitPlanMode": "to accept a plan"}
GROUP_SAYS = re.compile(r"^\s*waiting for [^:]{1,100}:\s*(?=\S)", re.IGNORECASE)     # what the group already says
SHOWN = 3           # projects named in the foot's line about what is wrong elsewhere, before "and N more"


# The context thermometer (Request 101): the fill's colours, light form and dark, by the figure.
THERM_STOPS = ((0, "#3D7BFF"),           # blue: nearly empty
               (35, "#B4BCCB"),          # silver: the neutral middle (no green)
               (55, "#FFC21A"),          # amber
               (79, "#FF7A1A"))          # orange: the last figure before the warning
THERM_RED = "#E5252A"                    # from the warning on
THERM_RED_FROM = 80
THERM_MARKS = (50, 80)                   # where the handover rule applies


def context_percent(row):
    """The share of the context window in use, as conduct gives it (`context.percent`), or None when there is none or it is not a whole
    number that is not negative. It may be over 100."""
    found = row.get("context")
    percent = found.get("percent") if isinstance(found, dict) else None
    return percent if podium.count(percent) else None


def blend(one, other, part):
    """Two #RRGGBB colours mixed, part of the way (0 to 1) from the first to the second."""
    channels = [round(int(one[i:i + 2], 16) + (int(other[i:i + 2], 16) - int(one[i:i + 2], 16)) * part) for i in (1, 3, 5)]
    return "#" + "".join(f"{c:02X}" for c in channels)


def fill_colours(percent):
    """The one colour of the whole filled part for a figure, as (light form, dark form; the bar's empty track is dark in both, so the
    two are the same): through blue, silver and amber towards orange as it fills, each stretch an even blend of its two ends, and red
    from 80%. Bright, separate hues, so that no two figures a few steps apart look alike."""
    if percent >= THERM_RED_FROM:
        return THERM_RED, THERM_RED
    for (low, one), (high, other) in zip(THERM_STOPS, THERM_STOPS[1:]):
        if percent <= high:
            colour = blend(one, other, (percent - low) / (high - low))
            return colour, colour
    return THERM_STOPS[-1][1], THERM_STOPS[-1][1]


def thermometer(row):
    """The bar along a box's bottom edge: filled from the left by the figure (never longer than its track), the one colour of that
    figure, two marks across it, and a label that says the figure once. Nothing where there is no figure."""
    percent = context_percent(row)
    if percent is None:
        return ""
    light, dark = fill_colours(percent)
    marks = "".join(f'<i class="mark" style="left:{at}%"></i>' for at in THERM_MARKS)
    return (f'<span class="thermrow"><span class="therm" role="img" aria-label="{percent}% of context">'
            f'<span class="track" style="--p:{min(percent, 100)}%;--t:{light};--td:{dark}"><span class="fill"></span>{marks}</span></span>'
            f'{figure(row)}</span>')


def figure(row):
    """The figure for the eye ("57%"), at every level, red from 80%; hidden from a screen reader, which the bar tells."""
    percent = context_percent(row)
    if percent is None:
        return ""
    kind = "pct hot" if percent >= THERM_RED_FROM else "pct"
    return f'<span class="{kind}" aria-hidden="true">{percent}%</span>'


def minutes_since(when, now):
    """Whole minutes from a UTC stamp to now, or None when it is not one or is in the future."""
    found = stamp(when)
    return None if found is None or found > now else int((now - found).total_seconds() // 60)


def text_of(live, key):
    return live.get(key) if isinstance(live.get(key), str) else None


def session_of(row, now):
    """One live session for the Now page, from a row, or None when the row has none on the Mac: its group, since when it has
    waited (needs and project groups), the words it gives, whom else it waits for and what it runs of its own."""
    live = row.get("live")
    if row.get("runs_in") != "code" or not isinstance(live, dict):
        return None
    waiting = [n for n in (row.get("waiting_for") or []) if isinstance(n, str)]
    user, others = "user" in waiting, [n for n in waiting if n != "user"]
    reported = row.get("reported") if isinstance(row.get("reported"), dict) else {}
    words = text_of(reported, "status") if waiting else None
    last, status = text_of(live, "last_reply"), live.get("status")
    said_since = text_of(row, "waiting_since")
    record = row.get("session") if isinstance(row.get("session"), dict) else {}
    app = record.get("summary") if (isinstance(record.get("summary"), dict) and record["summary"].get("newest") is True
                                    and record["summary"].get("passed_over") is not True) else {}      # Request 107: not about a keep-warm turn
    wanted = text_of(app, "needs_action") or ""
    app_asks = bool(app) and (app.get("asks_user") is True or (app.get("category") == "blocked" and wanted != ""))     # Request 102
    if status == "waiting" or (status == "idle" and (live.get("asked") is True or user or (app_asks and not others))):
        group = "needs"
        begun = [w for w in ((said_since if user else None), last) if stamp(w)]
        since = min(begun, key=stamp) if begun else None
        if status == "waiting":
            tool = text_of(live, "tool")
            why = ("waiting " + (WAITS_AT.get(tool) or (f"to approve a call of {tool}" if tool else "for you")))
        elif app_asks and wanted:
            why = wanted
        else:
            why = "its last reply ends in a question" if live.get("asked") is True else "waiting for you"
    elif status == "idle" and others:
        group, why, since = "project", "waiting for " + ", ".join(others), said_since or last
    elif status == "idle" and stamp(last) and stamp(record.get("focused")) and stamp(last) > stamp(record["focused"]):
        group, since = "new", last     # a real reply he has not opened since (Request 102)
        why = text_of(app, "detail") or "has a reply for you"
    elif status == "busy":
        group, why, since = "working", "working", None
    elif background_of(live) is not None:
        group, why, since = "working", "in the background", None        # Request 100: no tokens, but something is being done
    else:
        group, why, since = "idle", "idle", last
    return {"row": row, "group": group, "since": since, "words": words if words and group != "idle" else None,
            "why": why, "others": others, "last": last, "live": live,
            "background": background_of(live) if status != "busy" else None, "doing": doing_of(live, group)}


def doing_of(live, group):
    """What conduct says a session at work is working on (`live.doing`, Request 111) when it is a card under Working and says it as words, or None."""
    found = live.get("doing")
    ok = group == "working" and live.get("status") == "busy" and isinstance(found, dict)
    return found if ok and isinstance(found.get("words"), str) and found["words"].strip() else None


def doing_title(found):
    """The rest of what a session at work is working on, for the hover: what it reported, the task, the step and its place in the plan, and its
    newest call, each only where conduct gave it (plain text; the page escapes it)."""
    lines = []
    for key, label in (("reported", "It reported: "), ("task", "Task: ")):
        if isinstance(found.get(key), str) and found[key].strip():
            lines.append(label + found[key])
    if podium.count(found.get("step")) and podium.count(found.get("of")) and isinstance(found.get("step_words"), str) and found["step_words"].strip():
        lines.append(f"Step {found['step']} of {found['of']}: {found['step_words']}")
    if isinstance(found.get("call"), str) and found["call"].strip():
        lines.append("Newest call: " + found["call"])
    return "\n".join(lines)


def background_of(live):
    """What conduct says a session is doing in the background (`live.working`) when it says it is doing something, or None."""
    found = live.get("working")
    return found if isinstance(found, dict) and found.get("background") is True else None


def helper_words(found, writing=""):
    """"2 helper agents{writing}, 1 of them in a workflow", "a helper agent{writing}, in a workflow" for one, and as before where none is a
    workflow's or conduct gave no count of them (Request 125)."""
    helpers = found.get("helpers") if podium.count(found.get("helpers")) else 0
    flows = found.get("workflow_helpers") if podium.count(found.get("workflow_helpers")) else 0
    said = ("a helper agent" if helpers == 1 else f"{helpers} helper agents") + writing
    if not flows:
        return said
    return said + (", in a workflow" if helpers == 1 else f", {flows} of them in a workflow")


def work_words(found):
    """The job's own description, or where there is none what else the session is working at, as plain words."""
    if isinstance(found.get("label"), str) and found["label"].strip():
        return found["label"]
    kinds = found.get("kinds") if isinstance(found.get("kinds"), list) else []
    return {"job": "a job of its own", "helpers": helper_words(found),
            "declared": "a declared end", "server": "waiting on the server", "card": "waiting for the card"}.get(kinds[0] if kinds else None,
                                                                                                                   "working")


def work_time(found, now):
    """How long the job has run, or for a declared end when it is to end: " · 1 h 24 min", " · until 11:00 UTC", or ""."""
    seconds = found.get("seconds")
    if podium.count(seconds):
        return f" · {span(seconds // 60)}"
    said = found.get("declared") if isinstance(found.get("declared"), dict) else {}
    ends = stamp(said.get("until"))
    return f" · until {podium.clock(ends, now)}" if ends and "declared" in (found.get("kinds") or []) else ""


def work_still(found):
    """" · has not moved for 12 min" where jobs that moved and stopped are all there is and the limit has been reached, or ""."""
    minutes = found.get("still_minutes")
    return f" · has not moved for {span(minutes)}" if found.get("stilled") is True and podium.count(minutes) else ""


def background_said(found, now):
    """What a session working in the background says of it, as plain words (not yet escaped): the job's own description, how long, and
    that it has stopped moving once it has."""
    return work_words(found) + work_time(found, now) + work_still(found)


def passed_said(live, now):
    """A declared end that has passed, in a sentence, or ""."""
    found = live.get("working") if isinstance(live.get("working"), dict) else {}
    said = found.get("declared") if isinstance(found.get("declared"), dict) else {}
    ends = stamp(said.get("until"))
    return f"its declared end ({podium.clock(ends, now)}) has passed" if ends and said.get("passed") is True else ""


def work_small(found, now):
    """What else it is working at, apart from the words given: helper agents, a declared end, waits on the server and the card."""
    kinds = found.get("kinds") if isinstance(found.get("kinds"), list) else []
    said = found.get("declared") if isinstance(found.get("declared"), dict) else {}
    ends = stamp(said.get("until"))
    small = []
    for kind in kinds[1:]:
        if kind == "helpers":
            small.append(helper_words(found, " writing"))
        elif kind == "declared" and ends:
            small.append(f"declared: {said.get('what') or 'running'} until {podium.clock(ends, now)}")
        elif kind == "server":
            small.append("waits on the server")
        elif kind == "card":
            small.append("waits for the card")
    return small


def open_for(row, live, now):
    """The way to a session: the app's own link when the app has it, for a background session the claude.ai/code link conduct
    kept, and where that is not known, the words that say so in place of a button. Only a link of those two shapes is ever used."""
    link = podium.open_link(row, now)
    if link or live.get("kind") != "background":
        return link
    found = live.get("link")
    if isinstance(found, str) and background.LINK.fullmatch(found):
        return f'<a class="open" href="{e(found)}" title="Open it on claude.ai/code">Open</a>'
    return '<span class="nolink">link not known</span>'


def own_jobs_said(live):
    jobs = live.get("own_jobs")
    if not isinstance(jobs, dict) or not isinstance(jobs.get("count"), int) or jobs["count"] < 1:
        return ""
    seconds = jobs.get("seconds")
    length = f" for {span(seconds // 60)}" if isinstance(seconds, int) and not isinstance(seconds, bool) else ""
    if jobs["count"] == 1:
        return f"a job of its own{length}"
    return f"{jobs['count']} jobs of its own" + (f", the oldest{length}" if length else "")


def project_link(name, by_name, now):
    """A project waited for, as a small link inside the sentence: its session opened in the app where one is alive (and has a
    link), a Start where none is alive, and the name alone where it has no mailbox, cannot be started or has no link to open."""
    row = by_name.get(name)
    plain = f'<i class="to">{e(name)}</i>'
    if row is None:
        return plain
    if isinstance(row.get("live"), dict):
        link = link_of(row, row["live"])
        return f'<a class="to" href="{e(link)}" title="Open its newest session in the Claude app">{e(name)}</a>' if link else plain
    if row.get("kind") is not None and not row.get("refused"):
        note = podium.noted(podium.button_note(row, "start")) or f' title="Start {e(name)}"'
        return f'<button type="button" class="act to" data-verb="start" data-project="{e(name)}"{note}>{e(name)}</button>'
    return plain


def said_span(found, said):
    """What a card says after the name: one line cut with an ellipsis, with the rest of what it is working on on the hover, where conduct said it."""
    if found["doing"] and found["group"] == "working" and not found["background"]:
        return f'<span class="said doing" title="{e(doing_title(found["doing"]))}">{said}</span>'
    return f'<span class="said">{said}</span>'


def session_html(found, by_name, now, under=""):
    """One live session as an entry of the whole page; under: markup that comes right under its sentence."""
    row, live = found["row"], found["live"]
    waited = minutes_since(found["since"], now)
    group = found["group"]
    links = ", ".join(project_link(n, by_name, now) for n in found["others"])
    if group in ("needs", "project"):
        said = e(GROUP_SAYS.sub("", found["words"]) if found["words"] else "")
        if group == "project":       # one sentence: whom it waits for, the words, how long (Request 97)
            said = "waiting for " + links + (f": {said}" if said else "")
        else:
            said = said or e(found["why"])
            said += f" · also waiting for {links}" if links else ""
        said += f" · {span(waited)}" if waited is not None else ""
        said += e(set_words(found, now))
    elif group == "new":
        said = e(found["why"]) + (f" · {span(waited)}" if waited is not None else "")
    elif group == "working" and found["background"]:
        said = "in the background: " + e(background_said(found["background"], now))
    elif group == "working":
        said = e(found["doing"]["words"]) if found["doing"] else "working"
    else:
        replied = minutes_since(found["last"], now)
        said = "idle" + (f" {span(replied)}" if replied is not None else "")
    small = ""
    if group == "working" and found["words"]:
        small = f'<span class="small">{e(found["words"])}</span>'
    extra = []
    if found["background"]:
        if group == "working":
            extra.extend(work_small(found["background"], now))
        else:        # a session that needs him, or waits for a project, or has a reply for him: its job in small
            extra.append("in the background: " + background_said(found["background"], now))
    elif group in ("idle", "new") and own_jobs_said(live):
        extra.append(own_jobs_said(live))
    if group == "idle" and passed_said(live, now):
        extra.append(passed_said(live, now))
    count = live.get("count")
    if isinstance(count, int) and not isinstance(count, bool) and count > 1:
        extra.append(f"{count} sessions in this folder")
    more = "".join(f'<span class="small">{e(x)}</span>' for x in extra)
    link = open_for(row, live, now)
    bar = thermometer(row)
    marks = (" bg" if group == "working" and found["background"] else "") + (" therm-on" if bar else "")
    return (f'<li class="sess g-{group}{marks}" data-project="{e(row["mailbox"])}"><div class="head">'
            f'<span class="name">{e(row["mailbox"])}</span>{said_span(found, said)}{ONLY if only_him(found) else ""}{link}</div>{under}{small}{more}{bar}</li>')


def foot(rows, top, usage, token, now):
    parts = []
    listing = top.get("live_listing") if isinstance(top, dict) else None
    unread = listing_unread(top)
    if not unread:
        none = sum(1 for r in rows if r.get("runs_in") == "code" and r.get("live") is None)
        parts.append(f"{none} {'project has' if none == 1 else 'projects have'} no session open")
    server = top.get("server") if isinstance(top, dict) else None
    up = server.get("up") if isinstance(server, dict) else None
    if isinstance(up, dict) and up.get("state") in ("up", "not answering"):
        parts.append("server " + up["state"])
    newest = usage.get("newest") if isinstance(usage, dict) else None
    ends = newest.get("resets_in_hours") if isinstance(newest, dict) else None
    if (isinstance(newest, dict) and isinstance(newest.get("weekly"), (int, float))
            and isinstance(ends, (int, float)) and not isinstance(ends, bool) and ends > 0):      # a week that has ended has no figure
        parts.append(f"{newest['weekly']}% of the week used")
    html = f'<p class="foot">{e("; ".join(parts))}</p>' if parts else ""
    wrong = []
    if unread:
        wrong.append(f"the listing of live sessions could not be read ({listing.get('why') or 'no reason given'})")
    named = [f"{r['mailbox']}: {r['live_note']}" for r in rows if isinstance(r.get("live_note"), str) and r["live_note"]]
    wrong.extend(named[:SHOWN])
    if len(named) > SHOWN:
        wrong.append(f"and {len(named) - SHOWN} more")
    if wrong:
        html += (f'<p class="wrong">{e("; ".join(wrong))} '
                 f'<a href="/projects?t={e(urllib.parse.quote(token, safe=""))}">Projects</a></p>')
    return html


ONLY = '<span class="only">only you</span>'        # on what podium knows for certain that only he can do (Request 140)
FORM_WAITS = "its Start waits for you to press send in the app's form"


def only_him(found):
    """Whether only he can end this wait, where that is known for certain: a session at an approval or question box."""
    return found["group"] == "needs" and found["live"].get("status") == "waiting"


def set_words(found, now):
    """" · said at 09:12Z": when the status whose words a session that needs him shows was set, for it is only what it last said; or ""."""
    if found["group"] != "needs" or not found["words"]:
        return ""
    when = found["row"]["reported"].get("set")
    return "" if stamp(when) is None else f" · said at {succession.said(when, now)}"


def unopened(row):
    """A Start whose session has not come, as an entry of Needs you, or None: conduct's `start_waiting`, and no session alive."""
    waits = row.get("start_waiting")
    if not isinstance(waits, dict) or stamp(waits.get("sent")) is None or isinstance(row.get("live"), dict):
        return None
    link = waits.get("link")
    return {"row": row, "group": "needs", "since": waits["sent"], "form": True,
            "link": link if isinstance(link, str) and link.startswith("claude://") else None}


def form_html(found, now, strip, under=""):
    """The entry of a Start whose session has not come: on the strip the whole of it is the link, on Now there is Open."""
    name, link = e(found["row"]["mailbox"]), found["link"]
    waited = f" · {span(minutes_since(found['since'], now))}"
    if strip:
        inside = (f'<span class="name">{name}</span><span class="line"><span class="words">{e(FORM_WAITS)}</span>'
                  f'<span class="when">{e(waited)}</span></span>')
        entry = f'<a class="slink" href="{e(link)}">{inside}</a>' if link else f'<span class="slink" title="link not known">{inside}</span>'
        return f'<li class="sl g-needs" data-project="{name}">{entry}{ONLY}</li>'
    opens = f'<a class="open" href="{e(link)}">Open</a>' if link else ""
    return (f'<li class="sess g-needs" data-project="{name}"><div class="head"><span class="name">{name}</span>'
            f'<span class="said">{e(FORM_WAITS + waited)}</span>{ONLY}{opens}</div>{under}</li>')


def in_needs_order(members, now, order):
    """Needs you in his order: bernstein, then the file's, then the rest; the longest wait first within one place, one not known last."""
    places = {}
    for name in ["bernstein", *(order["names"] or [])] if order and order["names"] is not None else []:
        places.setdefault(name, len(places))
    return sorted(members, key=lambda s: (places.get(s["row"]["mailbox"], len(places)), stamp(s["since"]) is None, stamp(s["since"]) or now))


def order_line(order):
    return f'<p class="ordered">{e("In order of the longest wait: " + order["why"] + ".")}</p>' if order and order["names"] is None else ""


def needs_count(rows, now):
    """How many sessions need you: the number the tab's title starts with."""
    rows = [r for r in rows if isinstance(r, dict)]
    return (sum(1 for s in (session_of(r, now) for r in rows) if s is not None and s["group"] == "needs")
            + sum(1 for r in rows if unopened(r)))


def grouped(rows, now, order):
    """The entries of Now: [(group, its title, its members)], the groups that hold any, in their order and each in its own; the Starts whose
    session has not come are under Needs you, which goes by `order` (Panel.needs_order)."""
    found = [s for s in (session_of(r, now) for r in rows) if s is not None]
    made = []
    for key, title in GROUPS:
        members = [s for s in found if s["group"] == key]
        if key == "needs":
            members = in_needs_order(members + [u for u in map(unopened, rows) if u], now, order)
        if key == "working":                         # sessions using tokens first, then those working in the background
            members.sort(key=lambda s: s["background"] is not None)
        if key in ("new", "project"):                # the longest wait first; one whose time is not known last
            members.sort(key=lambda s: (stamp(s["since"]) is None, stamp(s["since"]) or now))
        if members:
            made.append((key, title, members))
    return made


def sessions_in(groups):
    """The mailboxes with a session alive in what `grouped` gave: a Start whose session has not come is not one."""
    return {s["row"]["mailbox"] for _key, _title, members in groups for s in members if not s.get("form")}


def heading(key, title, members, order, old):
    """A group's heading: Needs you says beside its count when an old picture is from (Request 144), and under it how it is ordered."""
    beside = f' <span class="small">as of {as_of(old)}</span>' if old and key == "needs" else ""
    return f'<h2 class="g-{key}">{title} ({len(members)}){beside}</h2>' + (order_line(order) if key == "needs" else "")


def by_mailbox(rows):
    """The rows by their mailbox."""
    return {r["mailbox"]: r for r in rows if isinstance(r.get("mailbox"), str)}


def listing_unread(top):
    """Whether conduct says that the listing of live sessions could not be read: then no session on the page does not mean that there is none."""
    listing = top.get("live_listing") if isinstance(top, dict) else None
    return isinstance(listing, dict) and listing.get("read") is False


def entry_html(found, by_name, now, place=None):
    """One entry of `grouped` as the whole page shows it; place: a few words in small under it (the result it serves, on By result)."""
    under = f'<span class="small res">{e(place)}</span>' if place else ""
    return form_html(found, now, False, under) if found.get("form") else session_html(found, by_name, now, under)


def groups_html(groups, by_name, now, order=None, old=None):
    """What `grouped` gave as the sections of the whole page, each with its heading."""
    return [f'<section class="grp" data-group="{key}">' + heading(key, title, members, order, old)
            + '<ul class="sessions">' + "".join(entry_html(s, by_name, now) for s in members) + "</ul></section>"
            for key, title, members in groups]


def now_view(rows, now, top=None, token="", usage=None, error=None, awake=None, order=None, old=None):
    """The Now page's view: the groups of sessions, then the foot. The root says how many need you, for the tab's title.
    awake: what is known of the standing check (Panel.awake), or None: trouble above the groups, a quiet line in the foot.
    order: the order of Needs you (Panel.needs_order), or None: the longest wait first and nothing said of it.
    old: how old the rows are, and why (Panel.shown), or None when they are new: said first."""
    if error:
        return f'<div class="now" data-needs="0"><p class="error">{e(error)}</p></div>'
    rows = [r for r in rows if isinstance(r, dict)]
    by_name = by_mailbox(rows)
    groups = grouped(rows, now, order)
    needs = sum(len(members) for key, _title, members in groups if key == "needs")
    parts = groups_html(groups, by_name, now, order, old)
    if not sessions_in(groups) and not listing_unread(top):
        parts.append('<p class="empty">No session is open.</p>')
    narrow = (f'<p class="stripline"><a class="stripopen" href="{e("/?t=" + urllib.parse.quote(token, safe="") + "&strip=1")}" '
              f'target="podium-strip">Strip</a></p>') if token else ""
    above, below = awake_parts(awake, now)
    return (f'<div class="now" data-needs="{needs}">' + old_line(old, now) + above + "".join(parts) + below + foot(rows, top, usage, token, now) + narrow
            + "</div>")


def awake_parts(told, now, strip=False):
    """(what stands above the groups, what stands below them) of the standing check: trouble above, all well below."""
    if told is None:
        return "", ""
    trouble, html = awake_page.block(told, now, strip)
    return (html, "") if trouble else ("", html)


def link_of(row, live):
    """The address an entry of the strip goes to, or None: the app's own link for the session, and for a background session
    the claude.ai/code one conduct kept. Only a link of those two shapes is ever used."""
    found = row.get("session")
    link = found.get("link") if isinstance(found, dict) else None
    if isinstance(link, str) and podium.OPEN_LINK.fullmatch(link):
        return link
    kept = live.get("link") if live.get("kind") == "background" else None
    return kept if isinstance(kept, str) and background.LINK.fullmatch(kept) else None


def strip_words(found, now):
    """What an entry of the strip says after the name: a few words, and apart from them how long (the style cuts the words to one
    line and never the time). Whom a session waits for is named in the words."""
    group, waited = found["group"], minutes_since(found["since"], now)
    if group == "working" and found["background"]:
        return ("in the background: " + work_words(found["background"]) + work_still(found["background"]),
                work_time(found["background"], now))
    if group == "working":
        return (found["doing"]["words"] if found["doing"] else "working"), ""
    if group == "idle":
        replied = minutes_since(found["last"], now)
        return "idle", (f" {span(replied)}" if replied is not None else "")
    said = (GROUP_SAYS.sub("", found["words"]) if found["words"] else "") or (found["why"] if group in ("needs", "new") else "")
    if group == "project":
        said = "waiting for " + ", ".join(found["others"]) + (f": {said}" if said else "")
    return said, (f" · {span(waited)}" if waited is not None else "") + set_words(found, now)


SQUARE = ('<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false">'
          '<rect x="3" y="3" width="10" height="10" rx="1.5" fill="currentColor"/></svg>')
ARROW = ('<svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" focusable="false">'
         '<path d="M13 8a5 5 0 1 1-1.6-3.7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/>'
         '<path d="M13 2.5v3.3H9.7" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')
STOP_ASKS = ("Its session is rung if it is not watching its mail and asked to hand over, and is then ended: podium waits up to "
            f"{podium.STOP_WAIT // 60} minutes for the handover.")
RESTART_ASKS = ("Its session is asked to hand over, then a new one is started and a form opens in the app for you to send: "
                "this can take many minutes.")
ASK_ASKS = "It will hand over and open its next session; a form will then open for you to set the model and press send."
AT_A_QUESTION = "It waits at a question to you: it will see this only once you have answered it."
STRIP_VERBS = {"stop": ("Shut down", "Shutting down", SQUARE, STOP_ASKS),
               "restart": ("Restart", "Restarting", ARROW, RESTART_ASKS),
               podium.ASK: ("Restart", "Restarting", ARROW, ASK_ASKS)}


def under_it(live, verb, now):
    """What runs under a session, as the question before a Shut down or a Restart says it (Request 104), from what conduct said
    (`live.working`) and nothing worked out: the jobs, helper agents and declared end, or that nothing does, or that it is mid-turn, or that
    it is not known."""
    found = live.get("working")
    if not isinstance(found, dict):
        return "What is running under it is not known."
    if found.get("background") is True:
        return "Running under it: " + "; ".join([background_said(found, now)] + work_small(found, now)) + f". {STRIP_VERBS[verb][1]} ends them."
    return "It is in the middle of a turn." if live.get("status") == "busy" else "Nothing is running under it."


ASK_CUT = 240       # characters of a status line or a job the question gives; the whole is on the card and on the Projects page


def asks_more(row):
    """The lines the question gives besides what runs under the session (Request 116, part 2): the session's own status line, as
    lobster-mail holds it for the mailbox ("It reported: ..."), and the jobs it holds on the server's card, in the Projects page's words
    ("It holds: job 241 on the card; job 244 2nd in the queue"); each only where conduct gave it and it is understood. Plain text, the
    status line cut at ASK_CUT characters."""
    lines = []
    row = row if isinstance(row, dict) else {}
    reported = row.get("reported") if isinstance(row.get("reported"), dict) else {}
    words = " ".join((text_of(reported, "status") or "").split())
    if words:
        lines.append("It reported: " + (words if len(words) <= ASK_CUT else words[:ASK_CUT] + "…"))
    held = [f"job {found['job']} " + ("on the card" if found["place"] == 0 else f"{podium.ordinal(found['place'])} in the queue")
            for found in (row.get("card_places") if isinstance(row.get("card_places"), list) else [])
            if isinstance(found, dict) and podium.an_int(found.get("job")) and podium.an_int(found.get("place")) and found["place"] >= 0]
    if held:
        lines.append("It holds: " + "; ".join(held))
    return lines


def ask_html(name, live, verb, now, row=None):
    """The question for one verb on one entry: hidden until its symbol is pressed (the page's script shows it), and made again at every
    refresh from the same listing as the entry, so that what runs under the session is what is true when it is sent."""
    word, _ing, _symbol, what = STRIP_VERBS[verb]
    mine = f'data-verb="{verb}" data-project="{e(name)}"'
    first = [AT_A_QUESTION] if verb == podium.ASK and live.get("status") == "waiting" else []
    more = "".join(f'<p class="askrun">{e(line)}</p>' for line in first + asks_more(row))
    return (f'<div class="ask" {mine} role="group" aria-label="{word} {e(name)}?" hidden>'
            f'<p class="asktext">{word} {e(name)}? {what}</p>{more}<p class="askrun">{e(under_it(live, verb, now))}</p>'
            f'<div class="askbuttons"><button type="button" class="askgo" {mine}>{word}</button>'
            f'<button type="button" class="askno">Cancel</button></div></div>')


def symbols_html(name, verbs):
    buttons = "".join(f'<button type="button" class="sact" data-verb="{v}" data-project="{e(name)}" '
                      f'aria-label="{STRIP_VERBS[v][0]} {e(name)}" title="{STRIP_VERBS[v][0]} {e(name)}">{STRIP_VERBS[v][2]}</button>'
                      for v in verbs)
    return f'<span class="sacts">{buttons}</span>'


def cancel_html(name):
    """Cancel (Request 116): under an action that is under way and has not handed over, to take it back; no question, it runs conduct cancel."""
    return f'<button type="button" class="scancel" data-verb="cancel" data-project="{e(name)}">Cancel</button>'


CARD_STOP = "asked to stop, waiting for its handover"
SENT_WORDS = re.compile(r"^asked to stop(?: and rung \([^)]*\))?, " + re.escape(podium.WAITING_FOR) + "$")


def says_html(said, now):
    """What an action under way, or just ended, says on its entry (Request 104, 106). An action under way says little on the card: "asked to
    stop, waiting for its handover · 2 min" (the minutes since it was sent, from a minute on), the whole sentence, the ring and the limit,
    on the hover; what has ended, and what is wrong, in full."""
    full, short, waited = said.get("text") or "", said.get("text") or "", None
    if not said.get("done"):
        short = CARD_STOP if SENT_WORDS.match(full) else full
        waited = minutes_since(said.get("since"), now)
    hover = f' title="{e(full)}"' if short != full else ""
    return (f'<p class="says{" failed" if said.get("failed") else ""}" role="status"{hover}>{e(short)}'
            + (f" · {span(waited)}" if waited else "") + "</p>")


def strip_entry(found, now, says=None):
    """One session as one entry of the strip: the whole entry is the link, the words wrap onto as many lines as they need and nothing is
    cut, so there is no hover text but "link not known" where the app's link is not known. Its group's class gives it its colour.
    Beside the link, not inside it, are the symbols for Shut down and Restart where conduct would accept them and no action is under
    way, each with its question; and what an action says (Request 104)."""
    row, name = found["row"], found["row"]["mailbox"]
    link = link_of(row, found["live"])
    words, when = strip_words(found, now)
    bar = thermometer(row)
    hover = (f'class="words doing" title="{e(doing_title(found["doing"]))}"' if found["doing"] and found["group"] == "working"
             and not found["background"] else 'class="words"')           # Request 111: the rest of what it is working on, on the hover
    inside = (f'<span class="name">{e(name)}</span><span class="line"><span {hover}>{e(words)}</span>'
              + (f'<span class="when">{e(when)}</span>' if when else "") + "</span>")
    entry = (f'<a class="slink" href="{e(link)}">{inside}</a>' if link
             else f'<span class="slink" title="link not known">{inside}</span>') + bar      # the bar is the card's bottom edge, not the link's
    said = (says or {}).get(name)
    if only_him(found):
        entry += ONLY
    verbs = [] if said and not said.get("done") else podium.strip_verbs(row)
    if verbs:
        entry += symbols_html(name, verbs) + "".join(ask_html(name, found["live"], v, now, row) for v in verbs)
    if said:
        entry += says_html(said, now)
    if podium.cancellable(said):
        entry += cancel_html(name)
    marks = (" bg" if found["group"] == "working" and found["background"] else "") + (" therm-on" if bar else "")
    return f'<li class="sl g-{found["group"]}{marks}" data-project="{e(name)}">{entry}</li>'


def said_apart(says, shown):
    """The foot of the strip: what actions say whose entry is not there, the session having gone (the usual end of a Shut down), so that
    their words are not lost with it."""
    items = []
    for name in sorted(n for n in says if n not in shown):
        said = says[name]
        gone = " Its session has gone: the whole output is in Activity." if said.get("failed") else " Its session has gone."
        items.append(f'<li class="said{" failed" if said.get("failed") else ""}" data-project="{e(name)}">'
                     f'{e(name)}: {e(said.get("text") or "")}.{gone}</li>')
    if not items:
        return ""
    return f'<section class="grp" data-group="said"><h2 class="g-said">Just now</h2><ul>{"".join(items)}</ul></section>'


def strip_view(rows, now, token="", error=None, says=None, usage=None, awake=None, order=None, old=None, load=None):
    """The Now page for a window about 180 points wide (Request 97): the same groups, an entry for each session, and nothing else.
    The token is the Fuel block's link to Fuel and server (the page's one link to the whole of Now is made with the page).
    says: what the actions podium has sent say, by project (Request 104). usage: what conduct usage said (a dict), or why it could not
    (text), or None when podium is not to say; the Fuel block (Requests 109 and 110) is the first thing in what is returned, above every
    group, whatever they hold, and an error, and ends in `fuel.MARK` so that the page can lift it above its own lines.
    awake, order, old: as now_view's. load: the load word (Panel.load_word), which stands first of all (Request 145)."""
    block = loadword.html(load) + fuel.html(usage, now, token)
    lead = block + fuel.MARK if block else ""
    if error:
        return lead + f'<div class="strip" data-needs="0"><p class="error">{e(error)}</p></div>'
    rows = [r for r in rows if isinstance(r, dict)]
    groups = grouped(rows, now, order)
    parts = [f'<section class="grp" data-group="{key}">' + heading(key, title, members, order, old)
             + "<ul>" + "".join(form_html(s, now, True) if s.get("form") else strip_entry(s, now, says) for s in members) + "</ul></section>"
             for key, title, members in groups]
    if not sessions_in(groups):
        parts.append('<p class="empty">No session is open.</p>')
    parts.append(said_apart(says or {}, sessions_in(groups)))
    needs = needs_count(rows, now)
    above, below = awake_parts(awake, now, strip=True)
    return lead + f'<div class="strip" data-needs="{needs}">' + old_line(old, now) + above + "".join(parts) + below + "</div>"
