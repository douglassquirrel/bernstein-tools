"""podium: a control panel for lobster sessions, a local web page that only ever calls conduct.

PLAN.md ("The control panel, podium") is the specification. It serves on 127.0.0.1 only, only while
its Terminal command runs, and every request needs the token in the link it prints. Exit codes: 0
stopped, 2 bad arguments or settings, 4 it could not start serving.
"""

import argparse
import contextlib
import datetime
import errno
import hmac
import html
import http.server
import json
import os
import re
import secrets
import shlex
import signal
import subprocess
import threading
import urllib.parse

from bernstein import apart, background, fuel, growth, loadword, tokenbudget, watches
from bernstein.conduct import day
from bernstein.conduct import session_name as started_name
from bernstein.live import app_record, in_background
from bernstein.prints import NOT_ALL_PRINTED
from bernstein.ranks import MODELS, lower, rank
from bernstein.settings import Parser, SettingsRefused, check_port, settings_of
from bernstein.usage import drawn_early_said, rate_note
from bernstein.usage import span as length_said

TONES = {"running": "ok", "dormant": "sleep", "quiet": "warn", "stale": "alert", "handed-over": "off", "off": "off"}


def ago(minutes):
    """How long ago a session last checked in, from the listing's whole minutes."""
    if not isinstance(minutes, int) or isinstance(minutes, bool) or minutes < 0:
        return "at an unknown time"
    if minutes == 0:
        return "just now"
    if minutes < 60:
        return f"{minutes} min ago"
    if minutes < 1440:
        hours, rest = divmod(minutes, 60)
        return f"{hours} h {rest} min ago" if rest else f"{hours} h ago"
    return f"{minutes // 1440} d ago"


def stamp(text):
    """lobster-mail's UTC stamp as a time, or None when the text is not one."""
    try:
        when = datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None
    return when.replace(tzinfo=datetime.timezone.utc)


def clock(when, now):
    """A time of day in UTC, with the day when it is not today's."""
    text = f"{when:%H:%M} UTC"
    return text if when.date() == now.date() else f"{text} on {day(when)}"


# Where the duty and the listing of live sessions disagree, conduct's sentence (live_note) becomes the
# badge: (conduct's sentence, the badge's words, its tone, what he can do, said on hover).
LIVE_BADGES = (
    ("no session alive, though its duty is fresh: a watch has outlived its session", "a watch with no session",
     "alert", ("Its duty is fresh but no session is alive in its folder: a watch has outlived its session, or the "
               "session was opened in another folder.")),
    ("no session alive: it ended without a handover", "ended without a handover", "alert",
     "No session is alive in its folder: conduct reset {name} clears its duty, and Start then starts it afresh."),
    ("alive, not watching mail", "alive, not watching mail", "warn",
     ("Its session is alive but its mail watch has stopped: it reads mail only when you next type to it, so "
      "speak to it in the app.")),
    ("alive after its handover: not archived", "alive after its handover: not archived", "warn",
     "It has handed over and its session is still open: archive it in the app."),
    ("alive, not on duty", "alive, not on duty", "warn",
     ("A session is alive in its folder and has not taken the duty: it may be starting. If it is not, speak to "
      "it in the app.")),
)
SEVERAL = re.compile(r"[0-9]+ sessions alive in its folder")


def live_note(row):
    """conduct's sentence for the row, in its parts, or [] when it gives none."""
    note = row.get("live_note")
    return note.split("; ") if isinstance(note, str) else []


def live_badge(row):
    """(words, tone, what to do) where conduct says the duty and the listing of live sessions disagree, in
    a sentence podium knows; None otherwise. podium works none of it out: it words what conduct says."""
    for part in live_note(row):
        for sentence, words, tone, hint in LIVE_BADGES:
            if part == sentence:
                if sentence == "alive, not watching mail" and row.get("state") == "dormant":
                    words = "dormant, not watching mail"
                if astray(row):
                    hint = ("Its session is on another Claude account than the project, where podium offers no verb: conduct stop {name} --dry-run, in "
                            "Terminal, says how to go on.")
                return words, tone, said_there(row, hint).replace("{name}", str(row["mailbox"]))
    return None


THERE = (("Start then starts it afresh", "conduct start {name} --background then starts it afresh"),
         ("it reads mail only when you next type to it, so speak to it in the app", "it reads mail only at its next turn, so speak to it {how}"),
         ("archive it in the app", "a Stop ends one in the background"), ("speak to it in the app", "speak to it {how}"))


def said_there(row, hint):
    """A hint in the words that are true of a project on a further Claude account, whose sessions the app does not show or open."""
    if account_of(row):
        for here, there in THERE:
            hint = hint.replace(here, there)
        hint = hint.replace("{how}", "by its link" if way_to(row)[0] else "where it was opened")
    return hint


def badge(row, now):
    """(words, tone) for a row's state. Where the duty and the listing of live sessions disagree, that is
    the badge. Otherwise a running session's own report takes it, until its finish time passes: after that
    it is overdue, not trusted."""
    disagreement = live_badge(row)
    if disagreement:
        return disagreement[0], disagreement[1]
    state = row["state"]
    said = row.get("reported")
    if state != "running" or not said:
        return state.replace("-", " "), TONES.get(state, "off")
    status = str(said.get("status", ""))
    until = said.get("until")
    if not until:
        return status, "busy"
    when = stamp(until)
    if when is None:
        return f"{status} until {until}", "busy"
    if when < now:
        return f"{status}, overdue since {clock(when, now)}", "warn"
    return f"{status} until {clock(when, now)}", "busy"


def joined(names):
    """Names as a sentence says them: "a", "a and b", "a, b and c"."""
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def groups(rows):
    """The rows as the page lays them out, each mailbox on one full line only: a card per non-code project
    with, under it, its home claw when no other non-code project names that one and any claw that has no
    mailbox, and a label for each other project it names; then "Claws", by name: every other tools project,
    saying who uses it; then mailboxes whose project cannot be read, then bernstein's own, then a card per
    conductor with its claw under it."""
    by_name = {r["mailbox"]: r for r in rows}
    ganglia = [r for r in rows if r["kind"] == "non-code"]

    def users(name):
        return [g["mailbox"] for g in ganglia if name in g["claws"]]

    cards, claws, unstartable, conductors, bernstein, on_a_card = [], [], [], [], None, set()
    for r in rows:
        if r["kind"] == "conductor":
            conductors.append((r, [(by_name.get(name, {"mailbox": name, "missing": True}), "claw")
                                   for name in r["claws"]]))
        elif r["mailbox"] == "bernstein":
            bernstein = r
        elif r["kind"] == "non-code":
            full, labels = [], []
            for name in r["claws"]:
                what = "home claw" if name == r["sister"] else "claw"
                found = by_name.get(name)
                if found is None:
                    full.append(({"mailbox": name, "missing": True}, what))
                elif what == "home claw" and found["kind"] == "code" and found["serves"] == [r["mailbox"]]:
                    full.append((found, what))
                    on_a_card.add(name)
                else:
                    labels.append((found, what))
            cards.append((r, full, labels))
        elif r["kind"] is None:
            unstartable.append(r)
    served_by_a_conductor = {name for r in rows if r["kind"] == "conductor" for name in r["claws"]}
    for r in sorted(rows, key=lambda r: r["mailbox"]):
        if (r["kind"] in (None, "non-code", "conductor") or r["mailbox"] == "bernstein"
                or r["mailbox"] in on_a_card or r["mailbox"] in served_by_a_conductor):
            continue
        homes = [g["mailbox"] for g in ganglia if r["mailbox"] in g["claws"] and g["sister"] == r["mailbox"]]
        others = [name for name in users(r["mailbox"]) if name not in homes]
        said = ", ".join(([f"home claw of {joined(homes)}"] if homes else [])
                         + ([f"used by {joined(others)}"] if others else []))
        claws.append((r, said or r["kind"]))
    return {"cards": cards, "claws": claws, "unstartable": unstartable, "bernstein": bernstein,
            "conductors": conductors}


SESSIONS = {"mac": "Claude Code", "device": "Claude Cowork"}


def session_name(holder):
    """The duty's holder as the page says it: lobster-mail's two usual session names are the two ways a session
    runs (`mac`: Claude Code on the Mac; `device`: a Claude Cowork session, in the app's virtual machine)."""
    return SESSIONS.get(holder, str(holder))


ASK = "ask-restart"                 # the verb of the conductor's Restart (Request 136): podium asks, its own session restarts itself
LABELS = {"start": "Start", "stop": "Stop", "dormant": "Dormant", "dream": "Dream", "wake": "Wake"}
ASLEEP = ("dormant", "quiet", "stale")


def buttons(row):
    """The verbs a row offers, from its state. conduct still decides when one is pressed."""
    if row["mailbox"] == "bernstein" or row.get("missing") or row.get("kind") == "conductor" or beyond(row):
        return []           # conduct has nothing to do to the session that runs it, and refuses, or neither rings nor ends, one that is beyond it
    state = row["state"]
    if state == "running":
        return ["stop", "dormant", "dream"]
    if state in ASLEEP:
        return ["wake"]
    start = ["start"] if row["kind"] is not None and not row["refused"] and not account_of(row) else []        # a form opens on the first account
    return start + (["stop"] if ends_only(row) else [])


def strip_verbs(row):
    """The verbs the strip offers on an entry (Request 104), in the order of their symbols: Stop where the Projects page offers it, and Restart
    where conduct offers it. None on a dormant one; on a conductor's only what asks its own session to restart itself (Request 136), where conduct
    offers it. A conduct so old that it gives no `offers` restarts whatever is running, but refuses a feeler."""
    said = row.get("offers")
    if row.get("kind") == "conductor":
        asks = said.get("ask_restart") if isinstance(said, dict) else None
        return [ASK] if isinstance(asks, dict) and asks.get("ok") is True else []
    if isinstance(said, dict):          # what `conduct status --json` says each verb would do (Request 105): drawn as it is, never worked out here
        return [verb for verb in ("stop", "restart") if isinstance(said.get(verb), dict) and said[verb].get("ok") is True]
    try:
        offered = buttons(row)
    except KeyError:
        return []
    if "stop" not in offered:
        return []
    return ["stop", "restart"] if row.get("state") == "running" and row.get("kind") != "feeler" else ["stop"]


def background_alone(row):
    """The one session alive in the row's folder, when it is a background one, or None: conduct stop ends it."""
    found = alive(row)
    return found if found is not None and found.get("kind") == "background" and found.get("count") == 1 else None


def ends_only(row):
    """Whether a Stop would send nothing and only end a background session: the project has handed over already."""
    return row["state"] == "handed-over" and background_alone(row) is not None


WAKE_WAITS = ("This session is not watching mail (a Claude Cowork session, or one whose watch has stopped): it wakes "
              "when you next type to it.")
SOME_WAKES_WAIT = ("Some of these sessions are not watching mail (a Claude Cowork session, or one whose watch has "
                   "stopped): each of those wakes when you next type to it.")


def watching(row):
    """Whether a session that is asleep will be given a turn by a Wake: only a Claude Code session on the Mac
    whose duty is fresh, which is what its quiet watch keeps it. Any other reads the Wake at its next turn."""
    duty = row.get("duty")
    return isinstance(duty, dict) and duty.get("holder") == "mac" and not duty.get("stale")


def noted(note):
    """A button's note, for its hover and for the dialog it opens."""
    return f' data-note="{e(note)}" title="{e(note)}"' if note else ""


def buttons_for_all(rows):
    """The verbs offered for every session at once: bernstein's own and a conductor's are never among them, nor one on another Claude account than its
    project's."""
    own = [r for r in rows if r["mailbox"] != "bernstein" and r["kind"] != "conductor" and not beyond(r)]
    states = {r["state"] for r in own}
    over = any(ends_only(r) for r in own)
    return (["stop", "dormant", "dream"] if "running" in states else ["stop"] if over else []) + (
        ["wake"] if states.intersection(ASLEEP) else [])


OPEN_LINK = re.compile(r"claude://claude\.ai/(epitaxy/local_[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
                       r"|cowork/session_[A-Za-z0-9]{8,64})")


def account_of(found):
    """The further Claude account that a row's project, or its live session, is on; None for the first, of which nothing is said (Request 155)."""
    name = found.get("account") if isinstance(found, dict) else None
    return name if isinstance(name, str) and name else None


def astray(row):
    """Whether a session of the project is on another Claude account than the project, where conduct can neither ring nor end it: as conduct says, and
    where it does not, as the one session it gives shows."""
    return row.get("astray") is True or (isinstance(row.get("live"), dict) and account_of(row["live"]) != account_of(row))


def beyond(row):
    """Whether no verb of conduct's works on the project's session: it is astray, or nothing can be done on the project's account."""
    return astray(row) or bool(row.get("account_unusable"))


def account_html(row):
    """The account of a row's project, to stand beside its name; nothing for the first."""
    name = account_of(row)
    return f' <span class="kind">account {e(name)}</span>' if name else ""


def accounts_said(top):
    """A sentence for each further Claude account whose sessions could not be seen for certain, from what conduct status printed. It is no fault of the
    answer (unread_said), which is as good as ever for every other project: an account may be signed out for days."""
    listed = top.get("accounts") if isinstance(top, dict) else None
    return [f"the listing of live sessions on the Claude account {one['account']} could not be read ({one['why']})"
            for one in (listed if isinstance(listed, list) else []) if account_of(one) and isinstance(one.get("why"), str)]


def row_unread(row, top):
    """Whether it is not known if a session of this row's project is alive: its own account's listing was not read."""
    return bool(row.get("live_unread")) or (unread_said(top) is not None and not account_of(row))


BESIDE = ' target="_blank" rel="noopener noreferrer"'       # a page of the web opens beside podium's, never in its place
IN_BACKGROUND = "A session in the background, which the Claude app does not show: opens it on claude.ai/code"
SIGNED_IN = "signed in to the Claude account "


def way_to(row):
    """(the address of the row's session, or None; what else its link says in the tag): the app's own link, and for a background session that the app
    has not, the claude.ai/code one conduct kept. Only a link of those two shapes is ever put on a page, whatever the listing says."""
    link = app_record(row).get("link")
    if isinstance(link, str) and OPEN_LINK.fullmatch(link):
        return link, ""
    kept = (in_background(row) or {}).get("link")
    if isinstance(kept, str) and background.LINK.fullmatch(kept):
        account = account_of(row["live"])
        return kept, f'{BESIDE} title="{e(IN_BACKGROUND + (f", where you must be {SIGNED_IN}{account}" if account else ""))}"'
    return None, ""


def open_link(row, now):
    """The button that opens the project's session: its newest in the desktop app, when conduct found one, or the background one that is alive,
    where words say so when its link is not known."""
    link, web = way_to(row)
    if web:
        return f'<a class="open" href="{e(link)}"{web}>Open on claude.ai</a>'
    if link is None:
        return '<span class="nolink">link not known</span>' if in_background(row) else ""
    found = app_record(row)
    when = stamp(found.get("last_activity"))
    account = account_of(row.get("live"))
    title = ("Open its newest session in the Claude app" + (f", {SIGNED_IN}{account}" if account else "")
             + (f" (last active {clock(when, now)})" if when else ""))
    return f'<a class="open" href="{e(link)}" title="{e(title)}">Open</a>' + newer_link(found.get("newer"), now)


def newer_link(newer, now):
    """A second link, to a newer session of the project's folder that has not the project's name, when conduct says there is one."""
    link = newer.get("link") if isinstance(newer, dict) else None
    if not isinstance(link, str) or not OPEN_LINK.fullmatch(link):
        return ""
    when = stamp(newer.get("last_activity"))
    title = ("A newer session in its folder, with another title: it may have just begun, or be a chat of your own"
             + (f" (last active {clock(when, now)})" if when else ""))
    return f' <a class="open" href="{e(link)}" title="{e(title)}">Open the newer one</a>'


def e(text):
    """Anything from outside, as text for the page: never markup."""
    return html.escape(str(text), quote=True)


def count(value):
    """A whole number that is not negative, and not true or false."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def context_item(row, now):
    """How full the context window of the row's session is, as one of the row's facts: a small bar that
    fills with the percentage and the bare figure beside it, with the detail in the title. Nothing for a
    row with no session in the desktop app and no figure (a session started in the background has a figure
    and no record there); "context not known", and no bar, when conduct could not tell or when what it says
    is not the shape it gives. The mark at the warning level is conduct's to give (warn), never worked out
    here. The bar is never longer than its outline; the figure says the real percentage."""
    found = row.get("context")
    shaped = (isinstance(found, dict) and count(found.get("percent")) and count(found.get("tokens"))
              and count(found.get("window")) and found["window"] > 0 and isinstance(found.get("warn"), bool))
    if not shaped:
        return '<li class="context unknown">context not known</li>' if isinstance(row.get("session"), dict) else ""
    when = stamp(found.get("as_of"))
    said = f"{found['percent']}% of context"
    title = (f"{said}: {found['tokens']:,} tokens in use" + (f" at {clock(when, now)}" if when else "")
             + f", of a window of {found['window']:,} (the setting CONTEXT_WINDOW)")
    if found["warn"]:
        title += "; at or over the warning level (the setting CONTEXT_WARN)"
    marked = "context warn" if found["warn"] else "context"
    # the figure beside the bar is for the eye; a screen reader is told once, by the bar's label
    return (f'<li class="{marked}" title="{e(title)}"><svg class="bar" viewBox="0 0 100 8" '
            f'preserveAspectRatio="none" role="img" aria-label="{e(said)}"><rect class="fill" '
            f'width="{min(found["percent"], 100)}" height="8"/></svg>'
            f'<span aria-hidden="true">{found["percent"]}%</span></li>')


def tokens_item(row):
    """What the row's session has read (Request 90, D), as one of the row's facts: its start-up and its latest request,
    in tokens, and, in capitals, what is over its budget. The verdict is conduct's (the figure's `budget`), never worked
    out here. Nothing when the figure has no measures, or they are not the shape conduct gives."""
    found = row.get("context")
    if not isinstance(found, dict) or "startup" not in found:
        return ""
    budget, grown = found.get("budget"), found.get("growth")
    if not ((found["startup"] is None or count(found["startup"]))
            and all(count(found.get(key)) for key in ("requests", "latest", "read"))
            and (grown is None or (isinstance(grown, int) and not isinstance(grown, bool)))
            and (found.get("fixed_load") is None or count(found["fixed_load"])) and isinstance(found.get("start", {}), dict)
            and isinstance(budget, dict) and count(budget.get("startup")) and count(budget.get("request"))
            and all(isinstance(budget.get(key), bool) for key in ("startup_over", "startup_over_by_20", "request_over"))):
        return ""
    if not (count(budget.get("fixed")) and count(found.get("fixed_load"))):
        budget = dict(budget, fixed_over=False)         # a conduct that knows no fixed load, or a session whose own is not known
    over = ["FIXED LOAD OVER BUDGET"] if budget.get("fixed_over") is True else []
    if budget["startup_over"]:
        over.append("START-UP OVER BUDGET" + (", OVER BY 20%" if budget["startup_over_by_20"] else ""))
    if budget["request_over"]:
        over.append("REQUEST OVER BUDGET")
    start = "start-up not known yet" if found["startup"] is None else f"{found['startup']:,} start-up"
    fast = growth.marks(found.get("growing"))
    over += ["GROWING FAST"] if fast else []
    marks = tokenbudget.marks(found, budget) + fast
    title = tokenbudget.facts(found) + ("; " + "; ".join(marks) if marks else "")
    return (f'<li class="{"tokens over" if over else "tokens"}" title="{e(title)}">'
            + e(" · ".join([start, f"{found['latest']:,} latest"] + over)) + "</li>")


def span(minutes):
    """A length of time in whole minutes, as the page says it."""
    if minutes == 0:
        return "under a minute"
    return ago(minutes)[: -len(" ago")]


def wait_items(row, now):
    """Each wait on the card or the server conduct found for the row's project (PLAN.md, "Waits on the card or the
    server, step 1", Settled 191): "waiting for card (job 241, since 09:12 UTC)", with what is known of the job and
    the time. Nothing when there is none, the listing was unread, or conduct says nothing of waits."""
    items = []
    for found in row.get("server_waits") or []:
        if not isinstance(found, dict) or not isinstance(found.get("what"), str):
            continue
        parts = []
        job = found.get("job")
        if isinstance(job, int) and not isinstance(job, bool):
            parts.append(f"job {job}")
        when = stamp(found.get("since"))
        if when:
            parts.append(f"since {clock(when, now)}")
        said = f"waiting for {found['what']}" + (f" ({', '.join(parts)})" if parts else "")
        items.append(f'<li class="wait">{e(said)}</li>')
    return items


def ordinal(n):
    """1st, 2nd, 3rd, 4th, ... 11th, 12th, 13th, ... 21st."""
    if n % 100 in (11, 12, 13):
        return f"{n}th"
    return f"{n}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th') }"


def an_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def place_items(row):
    """The row's jobs in the card's queue (PLAN.md, "The server's state and the card's queue, steps 2 and 3"): "on the
    card (job 241)", "2nd in the queue (job 244)"; nothing for a place that is not a whole number."""
    items = []
    for found in row.get("card_places") or []:
        if not isinstance(found, dict) or not an_int(found.get("job")) or not an_int(found.get("place")):
            continue
        where = "on the card" if found["place"] == 0 else f"{ordinal(found['place'])} in the queue"
        items.append(f'<li class="wait">{e(where)} (job {found["job"]})</li>')
    return items


def server_line(found, now, idle_warn=60):
    """The line at the top of the page about the rented server, from conduct status --json --server's `server` (Settled
    194): up since when and at what cost, or not answering and what AWS last said, or not set up; the card's queue or
    how long it has been idle, marked in words at or past idle_warn minutes; and when it was asked. Nothing when
    conduct was not asked about the server."""
    if not isinstance(found, dict):
        return ""
    if not found.get("set_up"):
        return '<p class="server">server: not set up (SERVER_TOOLS, SERVER_SETTINGS)</p>'
    asked = stamp(found.get("asked"))
    tail = f"; asked {clock(asked, now)}" if asked else ""
    up = found.get("up")
    if not isinstance(up, dict):
        return f'<p class="server">{e("server: not known (" + str(found.get("up_why")) + ")" + tail)}</p>'
    name = up.get("server") if isinstance(up.get("server"), str) else "?"
    said, marked = f"server {name}: ", False
    state = found.get("state") if isinstance(found.get("state"), dict) else None
    read = stamp(state.get("read")) if state else None
    if up.get("state") == "up":
        since, cost = None, None
        if state and state.get("state") == "running" and stamp(state.get("since")):
            since, cost = stamp(state["since"]), state.get("cost")
        elif asked and an_int(up.get("up_seconds")):
            since = asked - datetime.timedelta(seconds=up["up_seconds"])
        said += "up"
        if since:
            said += f" since {clock(since, now)} ({span(int((now - since).total_seconds() // 60))}"
            if isinstance(cost, (int, float)) and not isinstance(cost, bool) and read:
                said += f", {cost:.2f} {state.get('currency') or ''} at {clock(read, now)}".replace("  ", " ")
            said += ")"
        queue = found.get("queue")
        if not isinstance(queue, dict):
            said += f"; card: not known ({found.get('queue_why')})"
        elif queue.get("running") or queue.get("waiting"):
            parts = []
            running = queue.get("running")
            if isinstance(running, dict):
                parts.append(f"job {running.get('id')} for {running.get('who')}")
            if queue.get("waiting"):
                parts.append(f"{len(queue['waiting'])} waiting")
            said += "; card: " + ", ".join(parts)
        else:
            idle = stamp(queue.get("idle_since"))
            minutes = int((now - idle).total_seconds() // 60) if idle and idle <= now else None
            marked = minutes is not None and minutes >= idle_warn
            said += "; card idle" + (f" {span(minutes)}" if minutes is not None else "") + (
                " while the server is up" if marked else "")
    elif up.get("state") == "not answering":
        said += "not answering (stopped, starting or unreachable)"
        if state and read and isinstance(state.get("state"), str):
            said += f"; AWS said {state['state']} at {clock(read, now)}"
    elif up.get("state") == "not set up":
        said += "not set up" + (f" ({up['why']})" if isinstance(up.get("why"), str) else "")
    else:
        said += str(up.get("state"))
    if marked:
        return (f'<p class="server long" title="the card idle for {idle_warn} minutes or more while the server is up '
                f'(the setting SERVER_IDLE_WARN)">{e(said + tail)}</p>')
    return f'<p class="server">{e(said + tail)}</p>'


def alive(row):
    """The session conduct says is alive in the row's folder, or None."""
    return row.get("live") if isinstance(row.get("live"), dict) else None


def named(found):
    """A live session in a sentence: its name and its status, or what is not known of them."""
    name = found.get("name") if isinstance(found.get("name"), str) else "a session with no name"
    status = found.get("status") if isinstance(found.get("status"), str) else "status not known"
    return f"{name}, {status}"


def live_items(row, now, idle_warn=60, unread=False):
    """What the session alive in the row's folder is doing, as facts of the row, from conduct's `live`:
    working, or idle and for how long since its newest reply (marked "long idle" at or past idle_warn
    minutes); since when it has been alive; its name, when it is not the one conduct start gives for that
    day; and how many sessions are there, when more than one. Before them, a sentence of conduct's that
    podium has no badge for. With the listing unread, a project that runs on the Mac says the live state
    is not known, so that a blank is never read as "not alive". Nothing for any other row."""
    items = []
    known = {sentence for sentence, _words, _tone, _hint in LIVE_BADGES}
    if any(part not in known and not SEVERAL.fullmatch(part) for part in live_note(row)):
        items.append(f'<li class="live">{e(row["live_note"])}</li>')
    found = alive(row)
    if found is None:
        if unread and row.get("runs_in") == "code":
            items.append('<li class="live unknown">live state not known</li>')
        return items
    status = found.get("status")
    if status == "busy":
        items.append('<li class="live">working</li>')
    elif status == "idle":
        replied = stamp(found.get("last_reply"))
        minutes = int((now - replied).total_seconds() // 60) if replied and replied <= now else None
        if minutes is None:
            items.append('<li class="live">idle</li>')
        elif minutes >= idle_warn:
            items.append(f'<li class="live long" title="idle for {idle_warn} minutes or more (the setting '
                         f'IDLE_WARN)">long idle: {span(minutes)}</li>')
        else:
            items.append(f'<li class="live">idle {span(minutes)}</li>')
    else:
        items.append(f'<li class="live">{e(status) if isinstance(status, str) else "status not known"}</li>')
    began = stamp(found.get("started"))
    if began:
        items.append(f'<li class="live">since {clock(began, now)}</li>')
    name = found.get("name")
    if isinstance(name, str) and (began is None or name != started_name(row["mailbox"], began)):
        items.append(f'<li class="live">named {e(name)}</li>')
    if count(found.get("count")) and found["count"] > 1:
        names = found.get("names")
        each = ": " + ", ".join(names) if isinstance(names, list) and names and all(
            isinstance(n, str) for n in names) else ""
        items.append('<li class="live several" title="More than one session is alive in this project&#x27;s '
                     f'folder: archive the ones you do not want, in the app">{found["count"]} sessions{e(each)}</li>')
    return items


def in_use_item(row):
    """The model and effort the live session is really running on, beside what the project asks for: said
    only when one of them differs, and marked "lower than asked" when it is the lower. A model whose id has
    none of the four words is shown and never marked."""
    found = alive(row)
    asked_model, asked_effort = row.get("model"), row.get("effort")
    if found is None or not isinstance(asked_model, str) or not isinstance(asked_effort, str):
        return ""
    model = found.get("model") if isinstance(found.get("model"), str) else None
    effort = found.get("effort") if isinstance(found.get("effort"), str) else None
    model_ranks = (rank(model, MODELS), rank(asked_model, MODELS)) if model else (None, None)
    same_model = model is None or model.lower() == asked_model.lower() or (
        None not in model_ranks and model_ranks[0] == model_ranks[1])
    same_effort = effort is None or effort.lower() == asked_effort.lower()
    if same_model and same_effort:
        return ""
    said = "in use: " + (", ".join(part for part in (model, effort) if part) if model else f"effort {effort}")
    if not lower(model, effort, asked_model, asked_effort):
        return f'<li class="live">{e(said)}</li>'
    return (f'<li class="live lower" title="lower than the project asks for ({e(asked_model)}, {e(asked_effort)})">'
            f"{e(said)} (lower than asked)</li>")


def button_note(row, verb):
    """What a button says on hover and in its dialog, from what is really alive: a Start where a session is
    already alive in the folder with nobody on duty, and a Wake for a session that is not watching mail."""
    found = alive(row)
    if verb == "start" and found is not None and not row.get("duty"):
        return (f"A session is already alive in this project's folder ({named(found)}): a Start is refused. "
                "Speak to that session in the app, or archive it there, first.")
    if verb == "stop" and background_alone(row) is not None:
        if ends_only(row):
            return (f"Its session has handed over: Stop sends nothing and only ends its background session ({named(found)}). "
                    "The conversation is kept.")
        return (f"Its session is a background one ({named(found)}): Stop ends it once it has handed over, and may take two "
                "minutes. The conversation is kept.")
    if verb == "wake" and not watching(row):
        if found is not None:
            return (f"Its session is alive ({named(found)}) but not watching mail: it reads the Wake only when "
                    "you next type to it.")
        if any(part.startswith("no session alive") for part in live_note(row)):
            return said_there(row, "No session is alive in this project's folder, so nothing would read a Wake: conduct reset {name} clears its duty, "
                                   "and Start then starts it afresh.").replace("{name}", str(row["mailbox"]))
        return WAKE_WAITS
    return ""


def label_html(row, what, now):
    """A project a card names but does not draw in full: its name, what it is to the card and its state, in the
    words and tone of its own badge, as a link to its one full line on the page. A screen reader is told the
    three as the link's name."""
    words, tone = badge(row, now)
    return (f'<a class="label" href="#claw-{e(row["mailbox"])}" aria-label="{e(row["mailbox"])}, {e(what)}, '
            f'{e(words)}">{e(row["mailbox"])} <span class="kind">{e(what)}</span> '
            f'<span class="badge {tone}">{e(words)}</span></a>')


def labels_html(labels, now):
    """A card's row of labels; nothing when it has none."""
    if not labels:
        return ""
    return '<div class="labels">' + "".join(label_html(r, what, now) for r, what in labels) + "</div>"


CHECK_MINUTES = 10      # how long a new session is waited for after a Start
LINE_MINUTES = 30       # how long "no session has appeared" stays on the project's line
STARTED = {"right": "started right", "waiting": "started", "wrong": "started wrong", "none": "started wrong"}


def start_checks(starts, rows, top, now):
    """What became of each Start podium sent and remembers, from what conduct status --json says is alive:
    one check for each that can be checked, in the order they were sent. starts is {project: {"at": when
    the Start was sent, "entry": its place in what podium has run, "right": what was said once a new
    session was seen in the project's folder}}; a Start seen to be right is marked so in it, and stays so.

    A check is {"project", "entry", "state", "said", "line"}: state is right (a session that started
    after the Start is alive in the project's folder), wrong (one is alive in a folder that is no listed
    mailbox's, and none in the project's), waiting (neither, in the first CHECK_MINUTES) or none (neither,
    after them); line says whether the project's line says it too. Nothing is checked when conduct did not
    read the listing of live sessions, nor for a project that is not listed or does not run on the Mac."""
    listing = top.get("live_listing") if isinstance(top, dict) else None
    if not isinstance(listing, dict) or listing.get("read") is not True:
        return []
    by_name = {r["mailbox"]: r for r in rows}
    found = []
    for project, start in sorted(starts.items(), key=lambda item: item[1]["entry"]):
        row = by_name.get(project)
        if row is None or row.get("runs_in") != "code":
            continue
        age = now - start["at"]
        here = alive(row)
        began = stamp(here.get("started")) if here and not account_of(here) else None       # podium's Starts are on the first account
        if start["right"] is None and began is not None and began >= start["at"]:
            name = here.get("name") if isinstance(here.get("name"), str) else "a session with no name"
            on = ", ".join(here[key] for key in ("model", "effort") if isinstance(here.get(key), str)
                           and (key == "model" or isinstance(here.get("model"), str)))
            start["right"] = f"Started, in the right folder: {name}." + (f" It is running on {on}." if on else "")
        if start["right"] is not None:
            found.append({"project": project, "entry": start["entry"], "state": "right", "said": start["right"],
                          "line": age <= datetime.timedelta(minutes=CHECK_MINUTES)})
            continue
        strays = []
        for session in top.get("live_elsewhere") or []:
            if not isinstance(session, dict) or not isinstance(session.get("folder"), str) or account_of(session):
                continue
            opened = stamp(session.get("started"))
            if opened is not None and opened >= start["at"] and session["folder"] not in strays:
                strays.append(session["folder"])
        if strays:
            found.append({"project": project, "entry": start["entry"], "state": "wrong", "line": True,
                          "said": (f"A session that started after this Start is alive in {joined(strays)}, which "
                                   "is no project's folder, and none is in this project's folder: it may have "
                                   "opened in the wrong folder. If so, stop that session in the app, press Start "
                                   "again, and before you send the first line change the form's folder to another "
                                   "and back.")})
        elif age <= datetime.timedelta(minutes=CHECK_MINUTES):
            found.append({"project": project, "entry": start["entry"], "state": "waiting", "line": True,
                          "said": "No new session in this project's folder yet: in the app, confirm the folder "
                                  "and send the first line."})
        else:
            found.append({"project": project, "entry": start["entry"], "state": "none",
                          "said": "No session has appeared: was the first line sent?",
                          "line": age <= datetime.timedelta(minutes=LINE_MINUTES)})
    open_still = [c["project"] for c in found if c["state"] != "right"]
    for c in found:
        others = [name for name in open_still if name != c["project"]]
        if c["state"] == "wrong" and others:
            c["said"] += f" A Start of {joined(others)} is waited for too: it may be that one's."
    return found


def check_html(found):
    """A check as a paragraph, for the project's line and for the Start's run in the Activity."""
    return f'<p class="{STARTED[found["state"]]}">{e(found["said"])}</p>'


def ask_restart_html(row, now, said):
    """(the Restart button of a conductor's line on the Projects page, its question and what the action says): the strip's own, with the
    word in place of the symbol (Request 136). Nothing on any other line."""
    if row.get("kind") != "conductor":
        return "", ""
    from bernstein import nowpage  # here and not above: nowpage uses what this module defines
    name, under_way = row["mailbox"], bool(said) and not said.get("done")
    offered = [] if under_way else strip_verbs(row)
    live = row.get("live") if isinstance(row.get("live"), dict) else {}
    button = "".join(f'<button type="button" class="sact worded" data-verb="{verb}" data-project="{e(name)}">Restart</button>' for verb in offered)
    return button, "".join(nowpage.ask_html(name, live, verb, now, row) for verb in offered) + (nowpage.says_html(said, now) if said else "")


def row_html(row, now, label=None, claw=False, anchor=False, unread=False, idle_warn=60, check=None, acted=None):
    """One mailbox's line on the page. label is what the row is to the card it sits in; anchor, whether a
    label elsewhere on the page points to it; unread, whether conduct could not read the listing of live
    sessions; idle_warn, the minutes at which an idle session is marked; check, what became of the Start
    podium last sent it, when the line is to say so; acted, what podium's own action on a conductor says."""
    mark = f' id="claw-{e(row["mailbox"])}"' if anchor else ""
    start = f'<div class="row claw"{mark}>' if claw else f'<div class="row"{mark}>'
    kind = label or row.get("kind")
    who = f'<div class="who"><span class="name">{e(row["mailbox"])}</span>'
    who += (f' <span class="kind">{e(kind)}</span>' if kind else "") + account_html(row) + "</div>"
    if row.get("missing"):
        return f'{start}{who}<span class="badge off">no mailbox</span></div>'
    words, tone = badge(row, now)
    duty = row.get("duty")
    facts = []      # only what is not the usual: nobody on duty, normal pace and no mail go unsaid
    if duty:
        facts.append(f"<li>{e(session_name(duty.get('holder')))}, {ago(duty.get('minutes'))}</li>")
    facts.extend(live_items(row, now, idle_warn, unread))
    facts.extend(wait_items(row, now))
    facts.extend(place_items(row))
    if row["pace"] != "normal":
        facts.append(f"<li>pace {e(row['pace'])}</li>")
    if row["new"]:
        facts.append(f'<li class="new">{e(row["new"])} new</li>')
    if row["open"]:
        facts.append(f"<li>{e(row['open'])} open</li>")
    if row.get("model"):
        facts.append(f"<li>{e(row['model'])}, {e(row['effort'])}</li>")
    if in_use_item(row):
        facts.append(in_use_item(row))
    if context_item(row, now):
        facts.append(context_item(row, now))
        if tokens_item(row):
            facts.append(tokens_item(row))
    said = row.get("reported")
    if said and row["state"] != "running":
        facts.append("<li>reporting " + e('"' + str(said.get("status", "")) + '"') + "</li>")
    facts = f'<ul class="facts">{"".join(facts)}</ul>' if facts else ""
    refused = ""
    if row.get("refused") and row["mailbox"] != "bernstein":   # conduct never starts bernstein's own session
        refused = f'<p class="refused">Cannot start: {e(row["refused"])}</p>'
    acts = open_link(row, now) + "".join(
        f'<button type="button" class="act" data-verb="{verb}" data-project="{e(row["mailbox"])}"'
        f'{noted(button_note(row, verb))}>'
        f"{LABELS[verb]}</button>" for verb in buttons(row))
    restart, under = ask_restart_html(row, now, acted)
    acts += restart
    acts = f'<div class="acts">{acts}</div>' if acts else ""
    disagreement = live_badge(row)
    hint = f' title="{e(disagreement[2])}"' if disagreement else ""
    return (f'{start}{who}<span class="badge {tone}"{hint}>{e(words)}</span>'
            f"{facts}{acts}{under}{refused}{check_html(check) if check else ''}</div>")


def fuel_sessions(rows, now):
    """Each live session's context window and budgets, for the Fuel and server page: the same two facts a project's line has,
    from conduct's figure. Only a session with a figure is listed."""
    lines = []
    for r in rows:
        item = context_item(r, now)
        if alive(r) is None or not item or 'class="context unknown"' in item:
            continue
        lines.append(f'<div class="row fuel"><div class="who"><span class="name">{e(r["mailbox"])}</span></div>'
                     f'<ul class="facts">{item}{tokens_item(r)}</ul></div>')
    if not lines:
        return '<h2>Sessions</h2><p class="empty">No live session has a context figure.</p>'
    return '<h2>Sessions</h2><section class="card">' + "".join(lines) + "</section>"


def activity(entries, checks=()):
    """What podium has run since it started, newest first; nothing when it has run nothing. A Start that
    was checked says, under its reminder, what became of it."""
    if not entries:
        return ""
    checked = {found["entry"]: found for found in checks}
    runs = []
    for index, entry in reversed(list(enumerate(entries))):
        done = entry["exit"] is not None
        mark = f'exit {e(entry["exit"])}' if done else "not run"
        tone = "ok" if entry["exit"] == 0 else "alert"
        when = stamp(entry["time"])
        time = f"{when:%H:%M:%S} UTC" if when else e(entry["time"])
        trouble = f'<p class="refused">{e(entry["log_error"])}</p>' if entry.get("log_error") else ""
        # a Start that worked closes its box, so what only he can do in the app is said here
        remind = f'<p class="remind">{e(entry["reminder"])}</p>' if entry.get("reminder") else ""
        remind += check_html(checked[index]) if index in checked else ""
        runs.append(f'<div class="run"><p class="what"><span class="time">{time}</span> '
                    f'<code>{e(entry["command"])}</code> <span class="badge {tone}">{mark}</span></p>'
                    f'<pre>{e(entry["output"])}{e(entry["error"])}</pre>{remind}{trouble}</div>')
    return '<h2>Activity</h2><section class="card log">' + "".join(runs) + "</section>"


DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
PACE_CLASS = {"within the line": "within", "over the line": "over",
              "within the line, but the allowance runs out before the reset": "out",
              "over the line and the allowance runs out before the reset": "out"}


def when_said(text):
    """A time of conduct usage --json (YYYY-MM-DDTHH:MM:SSZ) as the strip says it: the day and the time, Mon 22:20Z."""
    got = stamp(text)
    return text if got is None else f"{DAYS[got.weekday()]} {got:%H:%M}Z"


def per_hour(rate):
    shown = ", ".join(f"{fam} ${x:.2f}" for fam, x in rate["by_family"].items())
    return f"${rate['total']:.2f} an hour" + (f" ({shown})" if shown else "")


def credits_said(projection):
    """When the allowance would run out at each rate that runs it out before the reset, and the credits then needed."""
    runs = [(label, projection[key]) for key, label in (("3h", "3 h"), ("24h", "24 h")) if projection[key]["runs_out"]]
    if not runs:
        return ""
    outs = ", ".join(f"{when_said(got['runs_out'])} at the {label} rate" for label, got in runs)
    dollars = sorted(got["credits_usd"] for _, got in runs)
    said = f"allowance out {outs}; about ${dollars[0]:.2f}" + ("" if len(dollars) == 1 or dollars[0] == dollars[-1]
                                                              else f" to ${dollars[-1]:.2f}") + " of credits needed to the reset"
    pounds = sorted(got["credits_currency"] for _, got in runs if got["credits_currency"] is not None)
    currency = runs[0][1]["currency"]
    if pounds:
        said += f" ({pounds[0]:.2f}" + ("" if len(pounds) == 1 or pounds[0] == pounds[-1] else f" to {pounds[-1]:.2f}") \
            + f" {currency})"
    elif currency:
        said += f" (the reading is in {currency}, which is not converted)"
    return said + "."


def spend_said(c, why):
    """The credits sentence of the strip (Settled 215): what is left, what was spent, the spend an hour and what it does to the
    credits, or why there is nothing to say."""
    if c is None:
        return f"Credits: {why}." if why else ""
    sym = "£" if c["currency"] == "GBP" else "$"
    left = c["left"]
    head = (f"Credits {sym}{left['credits']:.2f} left of {sym}{c['credits']:.2f}" if left["binding"] == "credits"
            else f"Room under the cap {sym}{left['cap_room']:.2f} of {sym}{c['cap']:.2f}")
    head += f", spent {sym}{c['spent']:.2f}"
    if c["estimate"]:
        head += f" (estimated {sym}{c['estimate']['spent']:.2f} spent now)"
    said, projection = [head + "."], c["projection"]
    if c.get("drawn_early"):
        said.append(drawn_early_said(c["weekly"]))
    if projection:
        headline = next(r for r in projection["rates"] if r["label"] == projection["headline"])
        said.append("Spend an hour: " + ", ".join(f"{r['label']} {sym}{r['rate']:.2f}" for r in projection["rates"])
                    + f"; {projection['words']}" + (f", out about {when_said(headline['runs_out'])}"
                                                    if headline["runs_out"] else "") + ".")
    else:
        said.append(f"Credits: {c['projection_why']}.")
    return " ".join(said)


FALLBACK_PACE = "Pace against the week's own reset (no click), conduct usage's own figures at list prices"
STATE_CLASS = {"on course": "within", "short": "within", "early": "over", "CLICK NOW": "out", "DEADLINE PASSED": "out"}


TIMES = {"the reset": "not before the reset", fuel.USED: "already used"}         # the source's words for a time, as a cell of the table has them
NOT_KNOWN = "not known"


def forecast_table(ahead):
    """quartermaster-tools' forecast on the Fuel page (Request 127), as a table (Squirrel's yes, question 196), in place of the list-price pace: its
    verdict, then a row for each bar, the bar named first. The per cent at the target has a column only where a bar has one."""
    when, bar = ahead["time"], ahead["bar"]
    verdict = (f'<p class="verdict"><strong>{e(ahead["state"])}</strong>' + (" against the target" if ahead["applies"] else "")
               + (f", by the {e(bar)} bar" if bar not in (None, fuel.MAIN_BAR) else "") + "</p>") if ahead["state"] else ""
    aimed = any(row["at_target"] is not None for row in ahead["rows"])
    reached = (ahead["meant"] or "100%") + " reached"

    def per_cent(value):
        return NOT_KNOWN if value is None else f"{fuel.g(value)}%"

    def cells(row):
        at = fuel.minute_of(row["lasts_to"])
        time = f"{DAYS[at.weekday()]} {at:%H:%M}Z" if at else TIMES.get(row["lasts_to"], row["lasts_to"]) or NOT_KNOWN
        cost = NOT_KNOWN if row["per_point"] is None else f"${row['per_point']:.2f}" + (" assumed" if row["assumed"] else "")
        return [per_cent(row["used"]), *([per_cent(row["at_target"])] if aimed else []), time, cost]

    def name(row):
        return ("Main bar" if row["name"] == fuel.MAIN_BAR else row["name"]) + (f" ({row['state']})" if row["state"] else "")
    head = ["Used", *(["At the target"] if aimed else []), reached[0].upper() + reached[1:], "Cost a point"]
    return (f"{verdict}<table class=\"bars\"><caption>{e('quartermaster-tools' + chr(39) + ' forecast')}"
            + (f", from the reading at {DAYS[when.weekday()]} {when:%H:%M}Z" if when else "") + "</caption><thead><tr><td></td>"
            + "".join(f'<th scope="col">{e(h)}</th>' for h in head) + "</tr></thead><tbody>"
            + "".join(f'<tr><th scope="row">{e(name(row))}</th>' + "".join(f"<td>{e(cell)}</td>" for cell in cells(row)) + "</tr>" for row in ahead["rows"])
            + "</tbody></table>")


def usage_strip(found, now):
    """The line under the time (Settled 214): what conduct usage --json says, as a sentence or two, marked in words as well
    as by its class; what it could not say, if it could not; and nothing when podium was not to ask (found is None).
    It never records a reading, and has no button that does."""
    if found is None:
        return ""
    if isinstance(found, str):
        return f'<p class="usage error">usage: {e(" ".join(found.split()))}</p>'
    newest = found.get("newest")
    if not isinstance(newest, dict):
        return ('<p class="usage none">no usage reading yet: bernstein records one when it reads the usage tool</p>')
    estimate, rates, line, projection = (found.get(k) for k in ("estimate", "rates", "budget_line", "projection"))
    over = newest["resets_in_hours"] <= 0          # the reading is of a week that has ended: it is no figure for now
    ends = f"resets in {length_said(newest['resets_in_hours'])}" if not over else "its week has ended"
    guess = ""
    if estimate:
        low, high = f"{estimate['low']:.1f}", f"{estimate['high']:.1f}"
        guess = f" (estimated now {low if low == high else f'{low} to {high}'}%)"
    said = ([f"{newest['weekly']}% at the last reading, but its week has ended."] if over
            else [f"Weekly {newest['weekly']}%, {ends}{guess}."])
    fable, ahead = fuel.fable_of(found), fuel.forecast_of(found)
    if fable and not ahead:                     # in the table otherwise
        said.append(f"Fable bar {fuel.g(fable['used'])}% used.")
    said.append(f"Last 3 h {per_hour(rates['3h'])}, last 24 h {per_hour(rates['24h'])}." if rates
                else "no dollar figures (no prices file, or no transcripts to count).")
    if line and not ahead:
        said.append(f"Budget line ${line['low']:.2f} to ${line['high']:.2f} an hour.")
    if rate_note(found):
        said.append(rate_note(found))
    goal = fuel.target_of(found, now)
    if goal:
        said.append(f"Target: {fuel.g(goal['percent'])}% used by {when_said(found['target']['reset'])}.")
    if fuel.source_note(found)[0]:
        said.append(fuel.source_note(found)[0])
    runs = ""
    if projection and not ahead:
        runs = credits_said(projection)
        said.append(f"{FALLBACK_PACE}: {found['pace']}" + (f"; {runs}" if runs else "."))
    elif found.get("projection_why") and not ahead:
        said.append(f"{found['projection_why']}: a new reading is needed.")
    elif not ahead:
        said.append("no projection yet (it needs two readings at least 2 points apart).")
    why = fuel.words_of(found.get("allowance_why"))
    if why and not ahead:
        said.append(f"quartermaster-tools' forecast is not shown: {why}.")
    if found.get("estimate_error") is not None:
        said.append(f"The last estimate was out by {abs(found['estimate_error']):.1f} points.")
    broken = len(found.get("bad_lines") or [])
    if broken:
        said.append(f"{broken} {'line' if broken == 1 else 'lines'} of the readings file could not be read.")
    spend = found.get("credits")
    paused = fuel.paused(newest) and not over
    sentence = f"{fuel.PAUSED}." if paused else spend_said(spend, found.get("credits_why"))
    first = bool(sentence) and newest["weekly"] == 100             # at 100% the allowance cannot move: the credits come first
    if sentence:
        said.insert(0, sentence) if first else said.append(sentence)
    if sentence or runs:
        said.append(fuel.switched_said(newest))
    taken = stamp(newest.get("time"))           # the page's own time less the reading's: an answer kept a while does not hold its age still
    age = (now - taken).total_seconds() / 3600 if taken else newest["age_hours"]
    said.append(f"Reading {length_said(age)} old" + (" (OLD)" if newest["stale"] else "") + ".")
    if why and ahead:                           # after every figure, since it may be long
        said.append(f"quartermaster-tools adds: {why.rstrip('.')}.")
    kind = STATE_CLASS.get(ahead["state"], "none") if ahead else PACE_CLASS.get(found.get("pace"), "none")
    if paused:
        kind = "out"
    elif first and spend and spend.get("projection"):
        kind = "within" if spend["projection"]["words"].startswith("credits last") else "out"
    line = e(" ".join(said))
    if not ahead:
        return f'<p class="usage pace-{kind}">{line}</p>'
    table, line = forecast_table(ahead), f"<p>{line}</p>"
    return f'<div class="usage forecast pace-{kind}">{line + table if first else table + line}</div>'


FRESH = 30          # seconds: an answer begun no longer ago than this is shown as new
OLD_MINUTES = 5     # from here on the line that says how old the picture is stands in red
UNANSWERED = "conduct status has not answered yet"


def as_of(old):
    """The time of an old picture ({"as_of", "why"}, Panel.shown), as every page says it; "" for none."""
    return f"{old['as_of']:%H:%M}Z" if old else ""


def old_line(old, now):
    """The line that says how old a picture is and why, first on every page that shows one; "" for a new one (Request 144)."""
    if not old:
        return ""
    minutes = max(0, int((now - old["as_of"]).total_seconds() // 60))
    age = f", {span(minutes)} ago" if minutes else ""
    return (f'<p class="oldpicture{" error" if minutes >= OLD_MINUTES else ""}">As of {as_of(old)}{age}: '
            f'{e(" ".join(old["why"].split()))}.</p>')


def unread_said(top):
    """That the listing of live sessions could not be read, and why, where what conduct status printed says so; else None. No session on a page does
    not mean then that there is none."""
    listing = top.get("live_listing") if isinstance(top, dict) else None
    if not isinstance(listing, dict) or listing.get("read") is not False:
        return None
    return f"the listing of live sessions could not be read ({listing.get('why') or 'no reason given'})"


def view(rows, now, error=None, entries=(), top=None, idle_warn=60, checks=(), server_idle_warn=60, usage=None, part="all", says=None, old=None, load=None):
    """The part of the page that is made again at every refresh: when, then the usage strip, then the cards or the
    error, then what podium has run. top is everything conduct status --json printed (for whether it read the listing
    of live sessions, and the server's line); idle_warn, the minutes at which an idle session is marked;
    checks, what became of the Starts podium sent (start_checks); server_idle_warn, the minutes at which an
    idle card is marked while the server is up; usage, what conduct usage --json said (a dict), or why it could not
    (text), or None when podium is not to say. part says what is made: "all" (the one page as it was), or one of the
    pages Request 94 made of it: "projects" (the cards and the all buttons), "fuel" (the usage strip, the server line and
    each live session's context and budgets) or "activity" (what podium has run). says: what podium's own actions say, by
    project, for a conductor's line (Request 136). old: how old rows is, and why (Panel.shown), or None when it is new.
    load: the load word (Panel.load_word), for Fuel and server."""
    asof = old_line(old, now) if old and part != "activity" else f'<p class="asof">As of {now:%H:%M:%S} UTC</p>'
    tail = activity(entries, checks) if part == "all" else ""
    wrong = f'<p class="error">{e(error)}</p>' if error else ""
    if part == "activity":
        return asof + old_line(old, now) + wrong + (activity(entries, checks) or '<h2>Activity</h2><p class="empty">Nothing has been run yet.</p>')
    parts = [asof + (loadword.html(load) if part == "fuel" else "") + (usage_strip(usage, now) if part in ("all", "fuel") else "")]
    if error:
        return parts[0] + wrong + tail
    if part in ("all", "fuel"):
        parts[0] += server_line(top.get("server") if isinstance(top, dict) else None, now, server_idle_warn)
    if not rows:
        return parts[0] + '<p class="empty">No mailboxes.</p>' + tail
    if part == "fuel":
        return parts[0] + fuel_sessions(rows, now)
    some_wait = any(r["state"] in ASLEEP and not watching(r) for r in rows
                    if r["mailbox"] != "bernstein" and r["kind"] != "conductor")
    lost = [r["mailbox"] for r in rows if r["mailbox"] != "bernstein" and r["kind"] != "conductor"
            and r["state"] in ASLEEP and not watching(r) and alive(r) is not None]
    one = len(lost) == 1
    passed = (f"{joined(lost)} {'is' if one else 'are'} alive but not watching mail: conduct passes a stale duty "
              f"over and sends {'it' if one else 'them'} nothing. Speak to {'it' if one else 'them'} in the app."
              ) if lost else ""
    for_all = "".join(f'<button type="button" class="act" data-verb="{verb}" data-all="1"'
                      f'{noted((SOME_WAKES_WAIT if some_wait else "") if verb == "wake" else passed)}>'
                      f"{LABELS[verb]} all</button>" for verb in buttons_for_all(rows))
    if for_all:
        parts.append(f'<div class="all">{for_all}</div>')
    found = groups(rows)
    pointed = {r["mailbox"] for _head, _claws, labels in found["cards"] for r, _what in labels}

    on_line = {found["project"]: found for found in checks if found["line"]}

    def line(r, label=None, claw=False):
        return row_html(r, now, label, claw, anchor=r["mailbox"] in pointed, unread=row_unread(r, top), idle_warn=idle_warn,
                        check=on_line.get(r["mailbox"]), acted=(says or {}).get(r["mailbox"]))

    for head, claws, labels in found["cards"]:
        parts.append('<section class="card">' + line(head)
                     + "".join(line(c, label, claw=True) for c, label in claws) + labels_html(labels, now)
                     + "</section>")
    for title, members in (("Claws", found["claws"]),
                           ("Cannot be started", [(r, None) for r in found["unstartable"]]),
                           ("bernstein", [(found["bernstein"], None)] if found["bernstein"] else [])):
        if members:
            parts.append(f'<h2>{title}</h2><section class="card">'
                         + "".join(line(r, said) for r, said in members) + "</section>")
    if found["conductors"]:
        parts.append("<h2>Conductor</h2>")
    for head, claws in found["conductors"]:
        parts.append('<section class="card">' + line(head)
                     + "".join(line(c, label, claw=True) for c, label in claws) + "</section>")
    return "".join(parts) + tail


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>%%TITLE%%</title>
<style>
:root {
  --bg: #F4F0EE; --card: #FFFFFF; --ink: #333333; --muted: #6E6661; --line: #DED5CE;
  --accent: #D15727; --small-accent: #A6451F; --fill: #A6451F; --tint: #F3D2C2; --on: #FFFFFF;
  --mistake: #A51E22; --mistake-text: #A51E22; --correct: #3B7A55; --gold: #A6904B;
  --muted-on: #5C534E; --link-on: #8A3512;
  --fuel-real: #0F4BB5; --fuel-even: #8E857F;
  --needs-tint: #FDEDC8; --needs-edge: #CC7A00; --needs-head: #7A4300;
  --project-tint: #E2E6FA; --project-edge: #4452B5; --project-head: #3340A0;
  --working-tint: #BBDDC8; --working-edge: #125A2E; --working-head: #125A2E;
  --background-tint: #DCEFE3; --background-edge: #5BAA7E;
  --idle-tint: #FFFFFF; --idle-edge: #9A8F88; --idle-head: #5C534E;
  --new-tint: #FFF5DD; --new-edge: #DDB46A; --new-head: #7A5A1E;
  --therm-track: #26211F; --therm-mark: #FFFFFF;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #211D1B; --card: #2B2623; --ink: #F4F0EE; --muted: #B8ADA5; --line: #4A413B;
    --small-accent: #F0A283; --tint: #5A3324; --mistake-text: #F2A0A3;
    --muted-on: #C4BAB2; --link-on: #FFC2A1;
    --fuel-real: #8CBBFF; --fuel-even: #7C726C;
    --needs-tint: #5C4614; --needs-edge: #F5BE55; --needs-head: #F5BE55;
    --project-tint: #2B3160; --project-edge: #A3AEF5; --project-head: #A3AEF5;
    --working-tint: #173222; --working-edge: #3C9A66; --working-head: #6CCB96;
    --background-tint: #24503A; --background-edge: #86D9AB;
    --idle-tint: #2B2623; --idle-edge: #6E625B; --idle-head: #B8ADA5;
    --new-tint: #3A3226; --new-edge: #B8975A; --new-head: #E3C589;
    --therm-track: #14110F; --therm-mark: #FFFFFF;
  }
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; background: var(--bg); color: var(--ink);
  font: 17px/1.35 "EB Garamond", Georgia, serif; font-size-adjust: 0.45; }
.page { max-width: 60rem; margin: 0 auto; padding: 14px 16px 32px; }
.top { display: flex; align-items: center; gap: 10px; }
.mark { flex: none; width: 30px; height: 30px; border-radius: 50%; background: var(--accent); color: var(--on);
  font-weight: 600; font-size: 19px; line-height: 30px; text-align: center; }
h1 { font-size: 26px; font-weight: 600; margin: 0; line-height: 1; }
.top button { margin-left: auto; }
h2, .asof { font-size: 13px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.1em;
  color: var(--small-accent); }
h2 { margin: 14px 0 5px; }
.asof { margin: 8px 0 12px; font-variant-numeric: tabular-nums; }
.oldpicture { margin: 8px 0 12px; font-size: 15px; color: var(--muted); font-variant-numeric: tabular-nums; }
.oldpicture.error { font-weight: 600; }
.asof::after { content: ""; display: block; width: 9rem; height: 3px; background: var(--accent); margin-top: 6px; }
.usage { margin: 0 0 12px; padding: 6px 10px; font-size: 15px; background: var(--card); border: 1px solid var(--line);
  border-left: 4px solid var(--muted); border-radius: 6px; overflow-wrap: anywhere; font-variant-numeric: tabular-nums; }
.usage.pace-over, .usage.pace-out { border-left-color: var(--mistake); font-weight: 600; }
.usage.pace-within { border-left-color: var(--correct); }
.usage.forecast { font-weight: 400; }
.usage.forecast p { margin: 0; }
.usage .verdict { font-size: 17px; }
.usage .verdict strong { font-weight: 700; }
table.bars { border-collapse: collapse; margin: 6px 0 8px; overflow-wrap: normal; }
table.bars caption { text-align: left; color: var(--muted); font-size: 14px; padding-bottom: 4px; }
table.bars th, table.bars td { text-align: left; font-weight: 400; padding: 3px 14px 3px 0; border-top: 1px solid var(--line); vertical-align: top; }
table.bars thead th, table.bars thead td { border-top: 0; color: var(--muted); font-size: 14px; }
table.bars tbody tr:first-child { font-weight: 600; } table.bars tbody tr:first-child * { font-weight: inherit; }
.usage.error { color: var(--mistake-text); border-left-color: var(--mistake); }
button, a.open { font: inherit; font-size: 15px; color: var(--small-accent); background: var(--card);
  border: 1px solid var(--line); border-radius: 999px; padding: 1px 11px; cursor: pointer; white-space: nowrap; }
a.open { text-decoration: none; color: var(--ink); }
button:hover:not(:disabled), a.open:hover { background: var(--fill); border-color: var(--fill); color: var(--on); }
button:focus-visible, a.open:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
button:disabled { opacity: 0.5; cursor: default; }
#act-go { background: var(--fill); border-color: var(--fill); color: var(--on); }
.lost, .error { background: var(--mistake); color: var(--on); border-radius: 6px; padding: 7px 12px;
  margin: 0 0 10px; white-space: pre-wrap; }
.empty { color: var(--muted); font-style: italic; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 6px; margin: 0 0 8px;
  overflow: hidden; }
.row { display: grid; grid-template-columns: minmax(9rem, 1fr) 11.5rem minmax(0, 1.5fr) 15.5rem;
  gap: 2px 12px; align-items: center; padding: 5px 12px; }
.row + .row { border-top: 1px solid var(--line); }
.row.claw .who { padding-left: 16px; }
.who { min-width: 0; }
.name { font-weight: 600; overflow-wrap: anywhere; }
.row.claw .name { font-weight: 500; }
.kind { color: var(--muted); font-style: italic; font-size: 15px; }
.badge { justify-self: start; font-size: 14px; font-weight: 600; line-height: 1.45; border-radius: 11px;
  padding: 0 9px; border: 1px solid var(--line); color: var(--muted); background: transparent; }
.badge.ok { background: var(--correct); border-color: var(--correct); color: var(--on); }
.badge.busy { background: var(--fill); border-color: var(--fill); color: var(--on); }
.badge.sleep { background: var(--ink); border-color: var(--ink); color: var(--bg); }
.badge.warn { border-color: var(--gold); border-width: 2px; color: var(--ink); }
.badge.alert { background: var(--mistake); border-color: var(--mistake); color: var(--on); }
.facts { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0 12px;
  color: var(--muted); font-size: 15px; font-variant-numeric: tabular-nums; grid-column: 3; }
.facts .new { color: var(--ink); font-weight: 600; }
.facts .context { display: inline-flex; align-items: center; gap: 6px; }
.facts .context .bar { width: 3.5rem; height: 0.5rem; flex: none; border: 1px solid var(--muted);
  border-radius: 4px; background: transparent; }
.facts .context .fill { fill: var(--muted); }
.facts .context.warn { color: var(--ink); font-weight: 600; border: 2px solid var(--gold); border-radius: 11px;
  padding: 0 7px; }
.facts .context.warn .bar { border-color: var(--mistake-text); }
.facts .context.warn .fill { fill: var(--mistake-text); }
.facts .context.unknown, .facts .live.unknown { font-style: italic; }
.facts .tokens.over { color: var(--mistake-text); font-weight: 600; border: 2px solid var(--mistake-text);
  border-radius: 11px; padding: 0 7px; }
.facts .wait { color: var(--ink); font-weight: 600; }
.facts .live.long, .facts .live.several, .facts .live.lower { color: var(--ink); font-weight: 600;
  border: 2px solid var(--gold); border-radius: 11px; padding: 0 7px; }
.labels { display: flex; flex-wrap: wrap; gap: 5px 8px; padding: 5px 12px 6px 28px;
  border-top: 1px solid var(--line); }
a.label { display: inline-flex; align-items: center; gap: 2px 6px; font-size: 15px; color: var(--ink);
  text-decoration: none; border: 1px solid var(--line); border-radius: 11px; padding: 1px 3px 1px 10px;
  flex-wrap: wrap; white-space: nowrap; max-width: 100%; }
a.label .badge { font-size: 13px; white-space: normal; }
a.label:hover { border-color: var(--fill); }
a.label:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.row:target { background: var(--tint); }
.refused { grid-column: 1 / -1; margin: 0; color: var(--mistake-text); font-size: 15px; overflow-wrap: anywhere; }
.acts, .all { display: flex; flex-wrap: wrap; gap: 5px; }
.acts { grid-column: 4; justify-content: flex-end; }
.all { margin: 0 0 10px; }
.log .run { padding: 6px 12px; }
.remind { margin: 4px 0 0; font-size: 15px; color: var(--muted); }
.started { grid-column: 1 / -1; margin: 4px 0 0; font-size: 15px; color: var(--muted); overflow-wrap: anywhere; }
.started.right { color: var(--ink); }
.started.right::before { content: "\\2713\\00a0"; color: var(--correct); font-weight: 600; }
.started.wrong { color: var(--mistake-text); font-weight: 600; border: 2px solid var(--mistake-text);
  border-radius: 6px; padding: 3px 8px; }
.log .run + .run { border-top: 1px solid var(--line); }
.what { margin: 0 0 3px; display: flex; flex-wrap: wrap; gap: 2px 10px; align-items: center; }
.time { color: var(--muted); font-size: 15px; font-variant-numeric: tabular-nums; }
code, pre { font: 12.5px/1.45 "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size-adjust: none; }
code { overflow-wrap: anywhere; }
pre { margin: 0; white-space: pre-wrap; overflow-wrap: anywhere; color: var(--muted); }
dialog { width: min(42rem, calc(100% - 32px)); max-height: calc(100% - 32px); overflow: auto; color: var(--ink);
  background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 16px 18px; }
dialog::backdrop { background: rgba(51, 51, 51, 0.5); }
dialog h2 { font-size: 22px; text-transform: none; letter-spacing: 0; color: var(--ink); margin: 0 0 10px; }
dialog label, dialog legend { display: block; font-size: 15px; color: var(--muted); margin: 0 0 3px; padding: 0; }
dialog fieldset { border: 0; padding: 0; margin: 0 0 10px; }
dialog .choice { display: flex; gap: 8px; align-items: baseline; color: var(--ink); font-size: 17px; margin: 0; }
dialog .field { margin: 0 0 10px; }
textarea, select, input[type="number"] { font: inherit; color: var(--ink); background: var(--bg);
  border: 1px solid var(--line); border-radius: 6px; padding: 3px 8px; }
input[type="radio"] { accent-color: var(--accent); }
textarea { width: 100%; min-height: 6rem; resize: vertical; }
input[type="number"] { width: 6rem; }
.shown { background: var(--bg); border: 1px solid var(--line); border-radius: 6px; padding: 8px 10px;
  margin: 0 0 10px; }
.shown code { display: block; color: var(--ink); margin: 0 0 5px; }
.note { margin: 0 0 10px; }
.progress { display: flex; align-items: center; gap: 10px; margin: 0 0 10px; font-variant-numeric: tabular-nums; }
.spin { flex: none; width: 16px; height: 16px; border-radius: 50%; border: 2px solid var(--line);
  border-top-color: var(--accent); animation: spin 0.9s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .spin { animation: none; } }
.buttons { display: flex; justify-content: flex-end; gap: 8px; margin-top: 12px; }
.buttons button { font-size: 17px; padding: 2px 16px; }
.pages { display: flex; flex-wrap: wrap; gap: 2px 16px; margin: 10px 0 0; font-size: 16px; }
.pages a { color: var(--small-accent); text-decoration: none; border-bottom: 2px solid transparent; }
.pages a[aria-current="page"] { color: var(--ink); font-weight: 600; border-bottom-color: var(--accent); }
html, body { overflow-x: hidden; }
main, .page { max-width: 100%; }
.now, .now * { overflow-wrap: anywhere; }
.sessions { list-style: none; margin: 0; padding: 0; }
.g-needs { --g-tint: var(--needs-tint); --g-edge: var(--needs-edge); --g-head: var(--needs-head); }
.g-project { --g-tint: var(--project-tint); --g-edge: var(--project-edge); --g-head: var(--project-head); }
.g-working { --g-tint: var(--working-tint); --g-edge: var(--working-edge); --g-head: var(--working-head); }
.g-working.bg { --g-tint: var(--background-tint); --g-edge: var(--background-edge); }
.g-idle { --g-tint: var(--idle-tint); --g-edge: var(--idle-edge); --g-head: var(--idle-head); }
.g-new { --g-tint: var(--new-tint); --g-edge: var(--new-edge); --g-head: var(--new-head); }
h2.g-needs, h2.g-project, h2.g-working, h2.g-idle { color: var(--g-head); }
h2.g-new { color: var(--g-head); }
.sess, body[data-strip="1"] .sl { background: var(--g-tint); border: 1px solid var(--line); border-left: 5px solid var(--g-edge); border-radius: 6px; color: var(--ink); }
.sess { margin: 0 0 6px; padding: 5px 10px; position: relative; }
.sess.therm-on { padding-bottom: 22px; }
.thermrow { position: absolute; left: 4px; right: 4px; bottom: 3px; height: 16px; padding-right: 38px; display: flex; align-items: center; }
.therm { position: relative; flex: 1; height: 7px; }
.therm .track { position: relative; display: block; height: 100%; overflow: hidden; border: 1px solid var(--ink); border-radius: 4px;
  background: var(--therm-track); }
.therm .fill { display: block; height: 100%; width: var(--p); background: var(--t); }
.therm .mark { position: absolute; top: 0; bottom: 0; width: 2px; margin-left: -1px; background: var(--therm-mark); box-shadow: 0 0 0 1px rgba(0, 0, 0, 0.55); }
@media (prefers-color-scheme: dark) { .therm .fill { background: var(--td); } }
.pct { position: absolute; right: 0; top: -1px; line-height: 16px; white-space: nowrap; color: var(--muted-on); font-size: 14px; font-weight: 600; }
.pct.hot { color: var(--mistake-text); }
.sess .head { display: flex; flex-wrap: wrap; gap: 0 10px; align-items: baseline; }
.sess .said { color: var(--muted-on); font-size: 15px; }
.sess .said.doing { flex: 1 1 8em; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }     /* Request 111: one line, cut */
body[data-strip="1"] .words.doing { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
a.to, button.to { font: inherit; color: var(--link-on); text-decoration: underline; background: none; border: 0; padding: 0; cursor: pointer; }
button.to:hover:not(:disabled) { background: none; color: var(--ink); }
.sess .said i.to { font-style: normal; }
.sess .small { display: block; color: var(--muted-on); font-size: 14px; }
.sess .head .open, .sess .head .nolink { margin-left: auto; }
.nolink { color: var(--muted); font-size: 14px; font-style: italic; }
.foot, .wrong { color: var(--muted); font-size: 15px; margin: 10px 0 0; }
.wrong, .wrong a { color: var(--mistake-text); }
section[data-group="awake"] ul { list-style: none; margin: 0; padding: 0; }                         /* the standing check, Request 137 */
section[data-group="awake"] li { padding: 3px 0; overflow-wrap: anywhere; }
section[data-group="awake"] li .name { font-weight: 600; }
section[data-group="awake"] .small { display: block; color: var(--muted); font-size: 14px; margin: 0; }
.row.fuel { grid-template-columns: minmax(0, 1fr); }
@media (max-width: 640px) {
  .row { grid-template-columns: 1fr auto; }
  .who { min-width: 9rem; }
  .facts, .acts { grid-column: 1 / -1; }
  .acts { justify-content: flex-start; padding-bottom: 2px; }
  .row.claw .who { padding-left: 12px; }
  .labels { padding-left: 24px; }
}
.stripline { margin: 8px 0 0; font-size: 15px; }
.stripline a { color: var(--small-accent); }
body[data-strip="1"] { font-size: 14px; line-height: 1.25; }
body[data-strip="1"] .page { padding: 4px 5px 10px; }
body[data-strip="1"] .more { margin: 0 0 2px; font-size: 12px; }
body[data-strip="1"] .whole { color: var(--small-accent); }
body[data-strip="1"] .lost, body[data-strip="1"] .error { padding: 4px 6px; font-size: 13px; }
body[data-strip="1"] .strip h2 { margin: 8px 0 3px; font-size: 11px; letter-spacing: 0.06em; }
body[data-strip="1"] .strip ul { list-style: none; margin: 0; padding: 0; }
body[data-strip="1"] .strip .sl { margin: 0 0 3px; }
body[data-strip="1"] .slink { display: block; text-decoration: none; overflow-wrap: anywhere; }
body[data-strip="1"] .sl.therm-on { padding-bottom: 22px; }
body[data-strip="1"] .sl:hover { border-color: var(--g-edge); }
body[data-strip="1"] .slink .name { display: block; font-weight: 600; }
body[data-strip="1"] .slink .line { display: block; color: var(--muted-on); font-size: 13px; }
body[data-strip="1"] .slink .words { color: var(--muted-on); }
body[data-strip="1"] .slink .when { white-space: nowrap; }
body[data-strip="1"] .empty { margin: 8px 0; color: var(--muted); }
body[data-strip="1"] .sl { position: relative; padding: 2px 5px; }
body[data-strip="1"] .sacts { position: absolute; top: 2px; right: 4px; display: flex; gap: 6px; }
.sact { display: inline-flex; align-items: center; justify-content: center; width: 22px; height: 22px; padding: 0; border-radius: 5px;
  color: var(--ink); background: var(--card); border: 1px solid var(--line); cursor: pointer; }
.sact:hover:not(:disabled) { color: var(--on); }
.sact:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
.scancel { margin: 3px 0 0; min-height: 22px; padding: 0 10px; font-size: 12px; color: var(--ink); background: var(--card);
  border: 1px solid var(--line); border-radius: 5px; cursor: pointer; }
.scancel:hover:not(:disabled) { color: var(--on); }
.scancel:disabled { cursor: default; opacity: 0.6; }
.scancel:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
.askgo:focus-visible, .askno:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
body[data-strip="1"] .slink .name { padding-right: 56px; min-height: 22px; }
body[data-strip="1"] .ask { margin: 2px 0 0; padding: 4px 5px; font-size: 13px; line-height: 1.25; color: var(--ink); background: var(--card);
  border: 1px solid var(--g-edge); border-radius: 6px; overflow-wrap: anywhere; }
.ask[hidden] { display: none; }
body[data-strip="1"] .ask p { margin: 0 0 3px; }
body[data-strip="1"] .ask .askrun { color: var(--muted-on); }
body[data-strip="1"] .ask .askproblem { color: var(--mistake-text); }
.row .ask, .row .says { grid-column: 1 / -1; margin: 4px 0 0; }
.row .ask { padding: 8px 10px; background: var(--bg); border: 1px solid var(--line); border-radius: 6px; }
.row .ask p { margin: 0 0 6px; }
.row .says { font-size: 15px; color: var(--muted-on); }
.row .says.failed, .row .askproblem { color: var(--mistake-text); }
.sact.worded { width: auto; height: auto; padding: 1px 11px; font-size: 15px; color: var(--small-accent); border-radius: 999px; }
.askbuttons { display: flex; flex-wrap: wrap; gap: 6px; }
.askgo { background: var(--fill); border-color: var(--fill); color: var(--on); }
body[data-strip="1"] .says { margin: 2px 0 0; padding: 0; font-size: 12px; color: var(--muted-on); overflow-wrap: anywhere; }
body[data-strip="1"] .says.failed, body[data-strip="1"] li.said.failed { color: var(--mistake-text); }
body[data-strip="1"] li.said { margin: 0 0 3px; padding: 2px 5px; font-size: 12px; color: var(--muted-on); overflow-wrap: anywhere; background: var(--g-tint);
  border: 1px solid var(--line); border-left: 5px solid var(--g-edge); border-radius: 6px; }
body[data-strip="1"] [data-group="said"] { --g-tint: var(--card); --g-edge: var(--muted); }
/* the Fuel block (Requests 109, 110, 112, 114): first on the strip; the per cent left the largest thing; quiet grey while it is under or on budget,
   red when over budget, stronger within a day or used up; the word and the colour come from one rule (fuel.py), and no size is under 12 px */
.fuel { --fuel-edge: var(--idle-edge); --fuel-fill: var(--muted-on); display: block; margin: 0 0 6px; padding: 3px 6px 4px; color: var(--ink);
  text-decoration: none; background: var(--card); border: 1px solid var(--line); border-left: 5px solid var(--fuel-edge); border-radius: 6px;
  font-size: 14px; line-height: 1.2; overflow-wrap: anywhere; }
.fuel:hover, .fuel:focus-visible { border-color: var(--fuel-edge); outline: none; }
.fuel:focus-visible { box-shadow: 0 0 0 2px var(--fuel-edge); }
.fuel-out { --fuel-edge: var(--mistake-text); --fuel-fill: var(--mistake-text); }
.fuel-soon, .fuel-used { --fuel-edge: var(--mistake-text); --fuel-fill: var(--mistake-text); border-width: 2px; border-left-width: 7px; }
/* the load word (Request 145): read by its words; the colour is only its edge */
.load { margin: 0 0 6px; padding: 3px 6px; font-size: 16px; font-weight: 700; letter-spacing: 0.04em; color: var(--ink); background: var(--card);
  border: 1px solid var(--line); border-left: 5px solid var(--idle-edge); border-radius: 6px; }
.load-raise { border-left-color: var(--working-edge); }
.load-reduce { border-left-color: var(--accent); }
.load-shed { border-left-color: var(--mistake-text); }
.load-none { color: var(--muted); font-weight: 400; letter-spacing: 0; }
.fpic { display: block; margin: 3px 0 0; }
.fpct { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 6px; }
.fnum { font-size: 32px; font-weight: 700; line-height: 1.05; }
.fleft, .fstate { font-size: 14px; }
.fstate { margin-left: auto; text-align: right; }
.fuel-out .fnum, .fuel-soon .fnum, .fuel-used .fnum, .fuel-out .fstate, .fuel-soon .fstate, .fuel-used .fstate { color: var(--mistake-text); font-weight: 700; }
.fsay { display: block; font-size: 14px; }
.only { font-size: 12px; font-weight: 600; white-space: nowrap; }
.ordered { margin: 0 0 4px; font-size: 12px; color: var(--muted-on); }
h2.result { font-size: 18px; text-transform: none; letter-spacing: 0; color: var(--ink); margin-top: 18px; }     /* By result, Request 11 */
.result .count { font-size: 14px; font-weight: 400; color: var(--muted); white-space: nowrap; margin-left: 6px; }
.result .count.g-needs { font-weight: 600; color: var(--g-head); }
.noresult { font-size: 16px; color: var(--muted); margin: 14px 0 0; }
.fsmall, .fnote { display: block; font-size: 12px; color: var(--muted-on); }
.fnote { margin-top: 1px; }
.fnote.strong { color: var(--mistake-text); font-weight: 600; }
.gbar { position: relative; display: block; height: 12px; margin: 5px 2px 3px; background: var(--line); border-radius: 3px; }
.gfill { position: absolute; left: 0; top: 0; bottom: 0; background: var(--fuel-fill); border-radius: 3px; }
.gbar.thin { height: 6px; margin-top: 3px; }
.gmark { position: absolute; top: -3px; bottom: -3px; width: 2px; margin-left: -1px; background: var(--ink); }
.cols { display: block; width: 100%; height: 30px; margin-top: 2px; }
.col { fill: var(--fuel-fill); opacity: 0.75; }
.col.over { fill: var(--mistake-text); opacity: 1; stroke: var(--ink); stroke-width: 1px; vector-effect: non-scaling-stroke; }
.cols .line { stroke: var(--ink); stroke-width: 1px; }
.dwrap { position: relative; display: block; margin-top: 2px; }
.down { display: block; width: 100%; height: 72px; }
.fuel .shade { fill: var(--fuel-real); fill-opacity: 0.25; stroke: none; }
.fuel .axis { stroke: var(--ink); stroke-width: 1px; }
.fuel .div { stroke: var(--line); stroke-width: 1px; }
.fuel .even { fill: none; stroke: var(--fuel-even); stroke-width: 1px; }
.fuel .even.faint { stroke-opacity: 0.5; stroke-dasharray: 1 3; }
.fuel .pace { fill: none; stroke: var(--fuel-even); stroke-width: 1px; }
.fuel .target { stroke: var(--ink); stroke-width: 1px; stroke-dasharray: 2 2; }
.ftarget { position: absolute; top: 0; width: 0; height: 0; margin-left: -4px; border-left: 4px solid transparent;
  border-right: 4px solid transparent; border-top: 6px solid var(--ink); }
.fuel .real { fill: none; stroke: var(--fuel-real); stroke-width: 3px; stroke-linejoin: round; }
.fuel .proj { fill: none; stroke: var(--fuel-real); stroke-width: 2px; stroke-dasharray: 5 3; }
.fuel .recent { fill: none; stroke: var(--fuel-real); stroke-width: 2px; stroke-dasharray: 1 3; stroke-linecap: round; }
.fnow { position: absolute; width: 9px; height: 9px; transform: translate(-50%, -50%); border-radius: 50%; background: var(--fuel-real);
  border: 1.5px solid var(--card); box-sizing: content-box; }
.tick { position: absolute; bottom: -2px; width: 2px; height: 9px; margin-left: -1px; background: var(--ink); }
.days { display: flex; }
.day { flex: 1 1 0; min-width: 0; text-align: center; font-size: 12px; color: var(--muted-on); }
.day.land { font-weight: 700; color: var(--ink); }
h2.g-said { color: var(--muted); }
.stripnote { margin: 0 0 4px; padding: 3px 6px; font-size: 12px; background: var(--card); border: 1px solid var(--line); border-radius: 6px; }
</style>
</head>
<body%%BODY%%>
<div class="page">
%%TOP%%%%NAV%%<p id="lost" class="lost" hidden></p>
<main id="view">%%VIEW%%</main>
</div>
<dialog id="act" aria-labelledby="act-title">
<h2 id="act-title"></h2>
<p id="act-waits" class="note" hidden></p>
<div id="act-options"></div>
<div id="act-shown" class="shown" hidden><code id="act-command"></code><pre id="act-output"></pre></div>
<p id="act-progress" class="progress" role="status" hidden><span class="spin"></span><span id="act-progress-text"></span></p>
<p id="act-note" class="note" hidden></p>
<p id="act-problem" class="error" hidden></p>
<div class="buttons"><button type="button" id="act-cancel">Cancel</button><button type="button" id="act-go">Send</button></div>
</dialog>
<script>
(function () {
  var token = new URLSearchParams(location.search).get("t") || "";
  var lost = document.getElementById("lost");
  var dialog = document.getElementById("act");
  var title = document.getElementById("act-title");
  var options = document.getElementById("act-options");
  var shown = document.getElementById("act-shown");
  var command = document.getElementById("act-command");
  var output = document.getElementById("act-output");
  var note = document.getElementById("act-note");
  var waits = document.getElementById("act-waits");
  var progress = document.getElementById("act-progress");
  var progressText = document.getElementById("act-progress-text");
  var ticking = null;    // the timer that counts the seconds while conduct runs
  var problem = document.getElementById("act-problem");
  var cancel = document.getElementById("act-cancel");
  var go = document.getElementById("act-go");
  var names = {start: "Start", stop: "Stop", dormant: "Dormant", wake: "Wake", dream: "Dream"};
  var asked = null;      // {verb, project} or {verb, all: true}: what the open dialog is about
  var step = "options";  // options, then done
  var asking = null;     // {verb, project}: the strip's question that is open. Kept by project, since every refresh makes the entries again
  var focusKey = null;   // which button had the focus before a refresh, put back after it
  var stripnote = document.getElementById("stripnote");

  function say(text) {
    if (stripnote) { stripnote.textContent = text; stripnote.hidden = !text; }
  }

  function focusOf() {
    var on = document.activeElement;
    var button = on && on.closest ? on.closest("button.sact, button.askgo, button.askno") : null;
    var holder = button ? button.closest("[data-project]") : null;
    return holder ? {cls: button.className, verb: holder.dataset.verb || "", project: holder.dataset.project} : null;
  }

  function reask() {
    // shows the open question again after the entries were made again, wherever its entry now is; drops it if the entry has gone
    if (asking) {
      var found = document.querySelector('.ask[data-project="' + CSS.escape(asking.project) + '"][data-verb="' + asking.verb + '"]');
      if (!found) {
        say(asking.project + ": its session has gone: nothing was sent.");
        asking = null;
      } else {
        found.hidden = false;
        if (asking.problem) { add(found, "p", asking.problem, {"class": "askproblem", role: "alert"}); }
      }
    }
    if (focusKey) {
      Array.prototype.forEach.call(document.querySelectorAll("#view button.sact, #view button.askgo, #view button.askno"), function (button) {
        var holder = button.closest("[data-project]");
        if (holder && button.className === focusKey.cls && holder.dataset.project === focusKey.project &&
            (holder.dataset.verb || "") === focusKey.verb) { button.focus(); }
      });
      focusKey = null;
    }
  }

  function closeAsk() {
    Array.prototype.forEach.call(document.querySelectorAll("#view .ask"), function (made) { made.hidden = true; });
    asking = null;
  }

  function refresh() {
    var named = document.body.dataset.page;
    focusKey = focusOf();
    return fetch("/view?t=" + encodeURIComponent(token) + (named ? "&page=" + encodeURIComponent(named) : "") + (document.body.dataset.strip ? "&strip=1" : ""), {cache: "no-store"}).then(function (answer) {
      if (!answer.ok) { throw new Error("it answered " + answer.status); }
      return answer.text();
    }).then(function (made) {
      document.getElementById("view").innerHTML = made;
      var slot = document.getElementById("fuelslot");        // the strip's Fuel block is first on the page, above podium's own lines
      if (slot) {
        while (slot.firstChild) { slot.removeChild(slot.firstChild); }
        var end = document.querySelector("#view [data-fuel-end]");
        while (end && end.parentNode.firstChild !== end) { slot.appendChild(end.parentNode.firstChild); }
        if (end) { end.parentNode.removeChild(end); }
      }
      reask();
      var marker = document.getElementById("needs");
      var needing = marker ? parseInt(marker.getAttribute("data-needs"), 10) : 0;
      var asof = marker ? marker.getAttribute("data-asof") : null;          // an old picture says so in the tab too
      document.title = (needing > 0 ? "(" + needing + ") " : "") + "podium" + (asof ? ", as of " + asof : "");
      lost.hidden = true;
    }).catch(function (why) {
      lost.textContent = "podium is not answering (" + why.message + "). Is its Terminal command still running?";
      lost.hidden = false;
    });
  }

  function post(path, body) {
    body.t = token;
    return fetch(path, {method: "POST", cache: "no-store", headers: {"Content-Type": "application/json"},
                        body: JSON.stringify(body)}).then(function (answer) {
      return answer.text().then(function (text) {
        var said;
        try { said = JSON.parse(text); } catch (notJson) { said = {error: text.trim() || "podium answered " + answer.status}; }
        return {ok: answer.ok, said: said};
      });
    }, function (why) {
      return {ok: false, said: {error: "podium is not answering (" + why.message + "). Is its Terminal command still running?"}};
    });
  }

  function add(parent, tag, text, attributes) {
    var made = document.createElement(tag);
    if (text) { made.textContent = text; }
    Object.keys(attributes || {}).forEach(function (name) { made.setAttribute(name, attributes[name]); });
    parent.appendChild(made);
    return made;
  }

  function field(labelText, id) {
    var holder = add(options, "div", "", {"class": "field"});
    add(holder, "label", labelText, {"for": id});
    return holder;
  }

  function choice(parent, name, value, text, checked) {
    var line = add(parent, "label", "", {"class": "choice"});
    var radio = add(line, "input", "", {type: "radio", name: name, value: value});
    radio.checked = checked;
    add(line, "span", text);
    return radio;
  }

  function minutesField(labelText) {
    return add(field(labelText, "act-minutes"), "input", "",
               {type: "number", id: "act-minutes", min: "5", max: "240", value: "60"});
  }

  function build(verb) {
    options.textContent = "";
    if (verb === "start") {
      add(field("A brief for the session (optional). It is sent word for word.", "act-brief"), "textarea", "",
          {id: "act-brief"});
      add(field("A name for the session in the app's list (optional; else the project and the day)", "act-name"),
          "input", "", {type: "text", id: "act-name", maxlength: "60"});
      var pace = add(field("Mail pace", "act-pace"), "select", "", {id: "act-pace"});
      add(pace, "option", "Leave as it is", {value: ""});
      ["eager", "normal", "relaxed"].forEach(function (level) { add(pace, "option", level, {value: level}); });
    } else if (verb === "stop") {
      var first = add(options, "fieldset", "");
      add(first, "legend", "Dream first?");
      choice(first, "act-dream", "no", "No: hand over and stop now", true);
      choice(first, "act-dream", "yes", "Yes: dream first, then hand over and stop", false);
      minutesField("Minutes to dream, if dreaming first (5 to 240)");
      add(field("Seconds to wait for the handover, if stopping now (optional, 1 to 600)", "act-wait"), "input", "",
          {type: "number", id: "act-wait", min: "1", max: "600"});
    } else if (verb === "dream") {
      minutesField("Minutes to dream (5 to 240)");
      var then = add(field("Afterwards", "act-then"), "select", "", {id: "act-then"});
      add(then, "option", "Go dormant", {value: "dormant"});
      add(then, "option", "Hand over and stop", {value: "stop"});
    }
  }

  function number(id) {
    var box = document.getElementById(id);
    if (!box || box.value.trim() === "") { return null; }
    return /^[0-9]+$/.test(box.value.trim()) ? parseInt(box.value.trim(), 10) : box.value;
  }

  function actionNow() {
    var action = {verb: asked.verb};
    if (asked.all) { action.all = true; } else { action.project = asked.project; }
    if (asked.verb === "start") {
      if (document.getElementById("act-brief").value !== "") { action.brief = document.getElementById("act-brief").value; }
      if (document.getElementById("act-pace").value !== "") { action.pace = document.getElementById("act-pace").value; }
      if (document.getElementById("act-name").value !== "") { action.name = document.getElementById("act-name").value; }
    } else if (asked.verb === "stop") {
      if (document.querySelector('input[name="act-dream"]:checked').value === "yes") {
        action.verb = "dream";
        action.then = "stop";
        action.minutes = number("act-minutes");
      } else if (number("act-wait") !== null) {
        action.wait = number("act-wait");
      }
    } else if (asked.verb === "dream") {
      action.minutes = number("act-minutes");
      action.then = document.getElementById("act-then").value;
    }
    if (action.minutes === null) { delete action.minutes; }
    return action;
  }

  function show(said) {
    command.textContent = said.command || "";
    output.textContent = (said.output || "") + (said.error || "");
    shown.hidden = false;
  }

  function trouble(text) {
    problem.textContent = text;
    problem.hidden = !text;
  }

  function working(what) {
    // what: words for what conduct is doing now, shown with the seconds so far; nothing when it has finished
    var began = Date.now();
    function tick() {
      var seconds = Math.floor((Date.now() - began) / 1000);
      progressText.textContent = what + "\u2026 " + seconds + " s";
    }
    if (ticking !== null) { clearInterval(ticking); ticking = null; }
    go.disabled = Boolean(what);
    cancel.disabled = Boolean(what);
    progress.hidden = !what;
    if (what) {
      tick();
      ticking = setInterval(tick, 1000);
    }
  }

  function send() {
    var action = actionNow();
    working("Sending: " + title.textContent +
            (action.wait ? " (it waits up to " + action.wait + " s for the handover)" : ""));
    trouble("");
    post("/run", {action: action}).then(function (got) {
      working("");
      if (!got.ok) {                     // podium refused it, or is busy: nothing was run, so it can be put right
        trouble(got.said.error || "podium refused that");
        return;
      }
      if (action.verb === "start" && got.said.exit === 0) { dialog.close(); return; }
      step = "done";
      options.hidden = true;
      go.hidden = true;
      cancel.textContent = "Close";
      show(got.said);
      if (got.said.exit === 0) {
        note.textContent = "Done." + (got.said.reminder ? " " + got.said.reminder : "");
        note.hidden = false;
      } else {
        trouble(got.said.exit === null ? "conduct did not finish." : "conduct failed (exit " + got.said.exit + ").");
      }
      if (got.said.log_error) { trouble((problem.textContent ? problem.textContent + " " : "") + got.said.log_error); }
    });
  }

  function open(verb, project, all, why) {
    asked = all ? {verb: verb, all: true} : {verb: verb, project: project};
    step = "options";
    title.textContent = names[verb] + " " + (all ? "every session but bernstein's" : project);
    build(verb);
    options.hidden = false;
    command.textContent = "";
    output.textContent = "";
    shown.hidden = true;
    note.hidden = true;
    waits.textContent = why || "";
    waits.hidden = !why;
    trouble("");
    working("");
    go.hidden = false;
    cancel.textContent = "Cancel";
    dialog.showModal();
  }

  document.getElementById("view").addEventListener("click", function (event) {
    var pressed = event.target.closest("button.act");
    if (pressed) {
      open(pressed.dataset.verb, pressed.dataset.project, pressed.dataset.all === "1", pressed.dataset.note);
    }
  });
  function askHere(verb, project) {
    // a symbol of the strip was pressed: its question is shown, with the focus on Cancel and not on what would be sent
    closeAsk();
    say("");
    asking = {verb: verb, project: project};
    reask();
    var shownAsk = document.querySelector('.ask[data-project="' + CSS.escape(project) + '"][data-verb="' + verb + '"] button.askno');
    if (shownAsk) { shownAsk.focus(); }
  }

  function sendAsk(pressed) {
    var sent = asking;
    var buttons = pressed.closest(".ask").querySelectorAll("button");
    Array.prototype.forEach.call(buttons, function (each) { each.disabled = true; });
    post("/strip", {action: {verb: asking.verb, project: asking.project}}).then(function (got) {
      if (!got.ok) {                    // refused, or busy with that project: nothing was started, the question stays with the reason
        asking = sent;
        asking.problem = got.said.error || "podium refused that";
        refresh();
        return;
      }
      asking = null;
      refresh();                        // the entry now says what is being done
    });
  }

  function cancelThat(button) {
    // Cancel (Request 116): no question, for it takes back what he has just pressed; conduct cancel ends the action and tells the session
    var project = button.dataset.project;
    button.disabled = true;
    post("/strip", {action: {verb: "cancel", project: button.dataset.project}}).then(function (got) {
      if (!got.ok) { say(project + ": " + (got.said.error || "podium refused that")); }
      refresh();
    });
  }

  document.getElementById("view").addEventListener("click", function (event) {
    var undo = event.target.closest("button.scancel");
    if (undo) { cancelThat(undo); return; }
    var symbol = event.target.closest("button.sact");
    if (symbol) { askHere(symbol.dataset.verb, symbol.dataset.project); return; }
    var sure = event.target.closest("button.askgo");
    if (sure && asking) { sendAsk(sure); return; }
    if (event.target.closest("button.askno")) {
      var was = asking;
      closeAsk();
      var back = was ? document.querySelector('button.sact[data-verb="' + was.verb + '"][data-project="' + CSS.escape(was.project) + '"]') : null;
      if (back) { back.focus(); }
    }
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && asking) { closeAsk(); }
  });
  go.addEventListener("click", function () { if (step === "options") { send(); } });
  cancel.addEventListener("click", function () { dialog.close(); });
  dialog.addEventListener("close", function () { refresh(); });
  var again = document.getElementById("refresh");
  if (again) { again.addEventListener("click", refresh); }
  document.getElementById("view").addEventListener("click", function (event) {
    var link = event.target.closest ? event.target.closest("a.stripopen") : null;
    if (!link) { return; }
    event.preventDefault();      // a window of its own, narrow and at the left edge of the screen, the same one each time
    window.open(link.href, "podium-strip", "popup=yes,width=184,height=" + screen.availHeight + ",left=" + (screen.availLeft || 0) + ",top=0");
  });
  setInterval(function () { if (!dialog.open) { refresh(); } }, 15000);
})();
</script>
</body>
</html>
"""


PAGES = (("now", "/", "Now"), ("results", "/results", "By result"), ("projects", "/projects", "Projects"), ("fuel", "/fuel", "Fuel and server"),
         ("activity", "/activity", "Activity"))


def nav(current, token):
    """The same links at the top of every page, each carrying the token, the page you are on marked."""
    carried = urllib.parse.quote(token, safe="")
    here = ' aria-current="page"'
    links = "".join(f'<a href="{path}?t={carried}"{here if name == current else ""}>{words}</a>'
                    for name, path, words in PAGES)
    return f'<nav class="pages" aria-label="podium pages">{links}</nav>\n'


TOP = '<header class="top"><span class="mark" aria-hidden="true">P</span><h1>podium</h1><button id="refresh" type="button">Refresh</button></header>\n'


def page(made, current=None, token="", needs=0, strip=False, old=None):
    """The whole page around a view. The view is made here, in Python; the page's script only fetches
    a new one and puts it in place. current names the page (Now, By result, Projects, Fuel and server, Activity), which gives
    the navigation, what the script fetches and, with needs, the count that starts the tab's title. strip (Request 97)
    is the page for a window about 180 points wide: no header and no navigation, and one small link to the whole page."""
    title = (f"({needs}) podium" if needs else "podium") + (f", as of {as_of(old)}" if old else "")
    body = f' data-page="{current}"' if current else ""
    top, links = TOP, nav(current, token) if current else ""
    if strip:
        body += ' data-strip="1"'
        lead, _mark, made = made.partition(fuel.MARK) if fuel.MARK in made else ("", "", made)      # the Fuel block goes above podium's own lines
        top, links = f'<div id="fuelslot">{lead}</div>\n', (
            f'<p class="more"><a class="whole" href="/?t={urllib.parse.quote(token, safe="")}">podium</a></p>\n'
            '<p id="stripnote" class="stripnote" role="status" hidden></p>\n')
    return (PAGE.replace("%%TITLE%%", title).replace("%%BODY%%", body).replace("%%TOP%%", top)
            .replace("%%NAV%%", links).replace("%%VIEW%%", made))


CONDUCT_SECONDS = 120           # 84 were seen with the Mac busy; no page waits so long (LOOK_WAIT)
LOOK_WAIT = 10                  # seconds a page waits for an answer before it shows the last good one
NO_ORDER = "no order file is set (NEEDS_ORDER)"
CHECK_SECONDS = 900             # conduct check rings one session after another, up to 90 seconds each
LOOKED = (0, 3, 4, 6)           # its exit codes when a look was made, or another is being made: what it says is in the look itself
SERVER_SECONDS = 20 + 45        # server-up's limit and server-card status's, which conduct gives them (server.py)


def ask_conduct(conduct, env, run=subprocess.run, server=False):
    """conduct status --json (with --server, when server is true), as (rows, the text it printed, None), or ([], None,
    why it failed). conduct is run as an argument list, never through a shell."""
    limit = CONDUCT_SECONDS + (SERVER_SECONDS if server else 0)
    try:
        done = run([conduct, "status", "--json", *(["--server"] if server else [])], env=env, capture_output=True,
                   text=True, check=False, timeout=limit)
    except subprocess.TimeoutExpired:
        return [], None, f"conduct status did not answer within {limit} seconds"
    except OSError as why:
        return [], None, f"{conduct} could not be run ({why.strerror})"
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip()
        return [], None, f"conduct status failed (exit {done.returncode})" + ("\n  " + detail if detail else "")
    try:
        rows = json.loads(done.stdout)["mailboxes"]
        if not all(isinstance(r["mailbox"], str) and isinstance(r["state"], str) for r in rows):
            raise TypeError("not rows")
    except (ValueError, KeyError, TypeError):
        return [], None, "conduct status --json did not print the expected JSON"
    return rows, done.stdout, None


USAGE_SECONDS = 120             # conduct usage reads the transcripts of a week


def ask_usage(conduct, env, run=subprocess.run):
    """conduct usage --json (Settled 214), as (what it said, None), or (None, why it could not say). Run as an argument
    list, never through a shell."""
    try:
        done = run([conduct, "usage", "--json"], env=env, capture_output=True, text=True, check=False,
                   timeout=USAGE_SECONDS)
    except subprocess.TimeoutExpired:
        return None, f"conduct usage did not answer within {USAGE_SECONDS} seconds"
    except OSError as why:
        return None, f"{conduct} could not be run ({why.strerror})"
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip()
        return None, f"conduct usage failed (exit {done.returncode})" + ("\n  " + detail if detail else "")
    try:
        found = json.loads(done.stdout)
        if not isinstance(found, dict):
            raise TypeError("not an object")
    except (ValueError, TypeError):
        return None, "conduct usage --json did not print the expected JSON"
    return found, None


def ask_source(source, env, run=subprocess.run):
    """SOURCE --json (the setting USAGE_SOURCE, Request 122): another project's command that works the usage figures out, asked in
    place of conduct usage --json; as (what it said, None), or (None, why it could not say) in one line. Run as an argument list,
    never through a shell."""
    named = f"the usage source {source}"
    try:
        done = run([source, "--json"], env=env, capture_output=True, text=True, check=False, timeout=USAGE_SECONDS)
    except subprocess.TimeoutExpired:
        return None, f"{named} did not answer within {USAGE_SECONDS} seconds"
    except OSError as why:
        return None, f"{named} could not be run ({why.strerror})"
    if done.returncode != 0:
        detail = " ".join((done.stderr or done.stdout).split())
        return None, f"{named} failed (exit {done.returncode})" + (" " + detail if detail else "")
    try:
        found = json.loads(done.stdout)
        if not isinstance(found, dict):
            raise TypeError("not an object")
    except (ValueError, TypeError):
        return None, f"{named} did not print the expected JSON"
    return found, None


def ask_figures(conduct, source, env, run, now, stale_hours):
    """The usage figures podium shows: conduct usage's with no source set; else the source's, unless it could not say or its
    figures (its as_of) are older than stale_hours, and then conduct usage's own with source_why and source_age (hours, or None)
    put in, so that the page says whose they are. (None, why) only when nothing could say."""
    if not source:
        return ask_usage(conduct, env, run)
    found, why = ask_source(source, env, run)
    age = None
    if why is None:
        made = fuel.when_of(found.get("as_of"))
        hours = None if made is None else (now - made).total_seconds() / 3600
        if hours is not None and hours > stale_hours:
            age, why = hours, f"the usage source's figures are {length_said(hours)} old"
    if why is None:
        return found, None
    own, own_why = ask_usage(conduct, env, run)
    if own_why:
        return None, f"{why}; and {own_why}"
    return dict(own, source_why=why, source_age=age), None


NO_TOKEN = (403, "text/plain",
            "podium: this address needs the token: open the link podium printed when it started\n")
BODY_LIMIT = 200000


class Look:
    """One run of conduct status, which whoever asks meanwhile waits for: `done` is set at its end, and then `answer` is what it gave or `fault` what
    went wrong inside podium; `began` and `seconds`, when it was begun and how long it took."""

    def __init__(self, began):
        self.began, self.seconds, self.done, self.answer, self.fault = began, None, threading.Event(), None, None

    def result(self):
        if self.fault is not None:
            raise self.fault
        return self.answer


def respond(method, target, token, fetch, now, entries=(), idle_warn=60, check=None, server_idle_warn=60,
            server_fallback=None, usage=None, says=None, awake=None, order=None, load=None, results=None):
    """(status, content type, body) for a request to look. Nothing is answered without the token; fetch,
    which asks conduct and gives (rows, raw, error) and, from Panel.shown, how old they are, is called only for an address that shows the listing. idle_warn is the minutes at
    which the page marks an idle session; check(rows, top, now) says what became of the Starts podium sent;
    usage(), when given, says (what conduct usage said, why it could not), for the strip on the page and the view; says(), when given, gives
    what the strip's own actions say, by project (Request 104), for the strip alone; awake(), when given, gives what is known of the standing
    check (Panel.awake), for Now and the strip; order(), when given, the order of Needs you (Panel.needs_order), for the same two and By result;
    load(), when given, the load word (Panel.load_word), for the strip and Fuel and server; results(), when given, what the order file says of the
    results (Panel.results), for By result."""
    parts = urllib.parse.urlsplit(target)
    given = urllib.parse.parse_qs(parts.query, keep_blank_values=True).get("t", [])
    if len(given) != 1 or not hmac.compare_digest(given[0].encode("utf-8"), token.encode("utf-8")):
        return NO_TOKEN
    if method != "GET":
        return 405, "text/plain", "podium: this address answers GET and nothing else\n"
    paths = {path: name for name, path, _words in PAGES}
    which, whole = None, parts.path in paths
    if whole:
        which = paths[parts.path]
    elif parts.path == "/view":
        named = urllib.parse.parse_qs(parts.query, keep_blank_values=True).get("page")
        if named is not None:
            which = named[0] if len(named) == 1 and named[0] in paths.values() else False
    elif parts.path != "/status":
        which = False
    narrow = urllib.parse.parse_qs(parts.query, keep_blank_values=True).get("strip")
    if which is False or (narrow is not None and (narrow != ["1"] or which != "now")):      # the strip is Now's and says 1
        return 404, "text/plain", "podium: there is nothing at this address\n"
    rows, raw, error, *aged = fetch()
    old = aged[0] if aged else None
    if parts.path == "/status":
        if error:
            return 502, "application/json", json.dumps({"error": error}) + "\n"
        if old:
            raw = json.dumps(dict(json.loads(raw), podium={"as_of": f"{old['as_of']:%Y-%m-%dT%H:%M:%SZ}", "why": old["why"]}), indent=1) + "\n"
        return 200, "application/json", raw
    try:
        top = json.loads(raw) if raw else None
    except ValueError:
        top = None
    if isinstance(top, dict) and "server" not in top and server_fallback is not None:
        top = dict(top, server=server_fallback)                    # "not set up", on the page only
    checks = check(rows, top, now) if check and not error else ()
    if old:                     # a session that came since is not in an old picture: only what was seen to be right is said
        checks = [found for found in checks if found["state"] == "right"]
    told, why = usage() if usage else (None, None)
    if which is None:           # /view with no page named: the whole view, as it was
        return 200, "text/html", view(rows, now, error, entries, top=top, idle_warn=idle_warn, checks=checks,
                                      server_idle_warn=server_idle_warn, usage=why or told, old=old)
    from bernstein import nowpage, resultpage  # not above: they use this module
    needs = 0 if error else nowpage.needs_count(rows, now)
    if which == "now" and narrow:
        made = nowpage.strip_view(rows, now, top=top, token=token, error=error, says=says() if says else None, usage=why or told,
                                  awake=awake() if awake else None, order=order() if order else None, old=old,
                                  load=load() if load else None)
    elif which == "now":
        made = nowpage.now_view(rows, now, top=top, token=token, usage=why or told, error=error, awake=awake() if awake else None,
                                order=order() if order else None, old=old)
    elif which == "results":
        made = resultpage.result_view(rows, now, results() if results else resultpage.nothing(NO_ORDER), top=top, token=token, usage=why or told,
                                      error=error, order=order() if order else None, old=old)
    else:
        made = view(rows, now, error, entries, top=top, idle_warn=idle_warn, checks=checks,
                    server_idle_warn=server_idle_warn, usage=why or told, part=which, says=says() if says and which == "projects" else None,
                    old=old, load=load() if load else None)
    marked = f' data-asof="{as_of(old)}"' if old else ""
    made += f'<span id="needs" data-needs="{needs}"{marked} hidden></span>'
    return 200, "text/html", page(made, which, token, needs, strip=bool(narrow), old=old) if whole else made


def act(target, body, token, panel):
    """(status, content type, body) for a request to act: POST /run with an action, which is run at once.
    The token is in the body, and nothing is done without it."""
    if len(body) > BODY_LIMIT:
        return 413, "text/plain", "podium: that is more than podium takes in one request\n"
    try:
        sent = json.loads(body.decode("utf-8"))
    except ValueError:
        sent = None
    given = sent.get("t") if isinstance(sent, dict) else None
    if not isinstance(given, str) or not hmac.compare_digest(given.encode("utf-8"), token.encode("utf-8")):
        return NO_TOKEN
    path = urllib.parse.urlsplit(target).path
    if path not in ("/run", "/strip"):
        return 404, "text/plain", "podium: there is nothing to send to at this address\n"
    code, said = (panel.send_later if path == "/strip" else panel.send)(sent.get("action"))
    return code, "application/json", json.dumps(said) + "\n"


def answer(method, target, body, token, panel, now):
    """The answer to any request: a POST acts, anything else looks. A fault of podium's own becomes a
    plain 500 instead of a traceback."""
    try:
        if method == "POST":
            return act(target, body, token, panel)
        return respond(method, target, token, getattr(panel, "shown", panel.listing), now, panel.entries,
                       idle_warn=getattr(panel, "idle_warn", 60), check=getattr(panel, "checks", None),
                       server_idle_warn=getattr(panel, "server_idle_warn", 60),
                       server_fallback=getattr(panel, "server_fallback", None),
                       usage=getattr(panel, "usage", None), says=getattr(panel, "says", None),
                       awake=getattr(panel, "awake", None), order=getattr(panel, "needs_order", None), load=getattr(panel, "load_word", None),
                       results=getattr(panel, "results", None))
    except Exception as fault:  # noqa: BLE001 - the last line of defence for a page someone is looking at
        return 500, "text/plain", (f"podium: something went wrong inside podium ({type(fault).__name__}: {fault}); "
                                   "try Refresh\n")


CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; "
       "base-uri 'none'; form-action 'none'; frame-ancestors 'none'")


def handler_for(token, panel, clock):
    """The request handler: every method goes through answer, and nothing is logged to the terminal."""
    class Handler(http.server.BaseHTTPRequestHandler):
        server_version = "podium"
        sys_version = ""
        timeout = 30

        def reply(self):
            try:
                length = max(0, int(self.headers.get("Content-Length") or 0))
            except ValueError:
                length = 0
            sent = self.rfile.read(min(length, BODY_LIMIT + 1)) if length else b""
            code, kind, body = answer(self.command, self.path, sent, token, panel, clock())
            data = body.encode("utf-8")
            self.send_response(code)
            for name, value in (("Content-Type", kind + "; charset=utf-8"), ("Content-Length", str(len(data))),
                                ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"),
                                ("Referrer-Policy", "no-referrer"), ("Content-Security-Policy", CSP)):
                self.send_header(name, value)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)

        do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = do_OPTIONS = do_PATCH = reply

        def log_message(self, format, *args):
            pass

    return Handler


class Server(http.server.ThreadingHTTPServer):
    """One thread per request, so a browser's idle connection cannot hold the page up."""
    daemon_threads = True

    def handle_error(self, request, client_address):
        """A connection the browser dropped is nothing to tell the terminal about."""


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def parser():
    p = Parser(prog="podium", description="A control panel for lobster sessions: a page on this machine only, "
               "served while this command runs, showing what conduct status shows.",
               epilog="podium [--port N] [--no-open]", formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--port", metavar="N", help="the port to serve on, 0 for any free one (setting PODIUM_PORT, "
                   "8417 unless set); if it is in use, a free one is used instead")
    p.add_argument("--no-open", action="store_true", help="do not open the page in the browser")
    return p


def conduct_beside():
    """The conduct command in the checkout this module is in."""
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "conduct")


def listen(port, handler, make_server):
    """(server, the port asked for if it was in use and another was taken). 127.0.0.1 only."""
    try:
        return make_server(("127.0.0.1", port), handler), None
    except OSError as why:
        if why.errno != errno.EADDRINUSE or port == 0:
            raise
    return make_server(("127.0.0.1", 0), handler), port


def begin_checking(loop, stop):
    """Run the standing check's loop in a thread that ends with podium; the thread."""
    thread = threading.Thread(target=loop, args=(stop,), daemon=True)
    thread.start()
    return thread


def main(argv, env, out, err, conduct=None, token=None, serve=None, clock=None, make_server=Server, begin=begin_checking):
    """Run podium; return its exit code. conduct is the command to ask, token the secret in the link,
    serve what runs the server until it is stopped, clock the time in UTC, begin what starts the standing check's loop: all for tests to
    supply."""
    if argv[:1] in (["-h"], ["--help"]):
        out.write(parser().format_help())
        return 0
    try:
        try:
            s = settings_of(env)
        except SettingsRefused as why:
            raise Stop(2, str(why))
        try:
            a = parser().parse_args(argv)
            if a.port is not None:
                check_port(a.port, "--port", shown=True)
        except SettingsRefused as why:
            raise Stop(2, f"{why} (podium --help shows the form)")
        port = int(a.port if a.port is not None else s["PODIUM_PORT"])
        token = token or secrets.token_urlsafe(32)
        conduct = conduct or conduct_beside()
        clock = clock or (lambda: datetime.datetime.now(datetime.timezone.utc))
        panel = Panel(conduct, env, clock, s["PODIUM_LOG"], idle_warn=int(s["IDLE_WARN"]),
                      server_every=int(s["SERVER_EVERY"]) if s["SERVER_TOOLS"] and s["SERVER_SETTINGS"] else 0,
                      server_idle_warn=int(s["SERVER_IDLE_WARN"]), usage_every=int(s["USAGE_CACHE"]), usage_source=s["USAGE_SOURCE"],
                      usage_stale=int(s["USAGE_STALE"]), check_every=int(s["CHECK_EVERY"]), check_state=s["CHECK_STATE"],
                      order_path=s["PROJECT_ORDER"], needs_path=s["NEEDS_ORDER"], load_path=s["LOAD_WORD"],
                      gone_wait=int(s["RESTART_GONE_WAIT"]))
        handler = handler_for(token, panel, clock)
        try:
            server, busy = listen(port, handler, make_server)
        except OSError as why:
            raise Stop(4, f"could not start serving on 127.0.0.1 port {port} ({why.strerror})")
    except Stop as stopped:
        err.write(f"podium: {stopped.message}\n")
        return stopped.code
    stop = threading.Event()
    try:
        try:
            before = panel.clear_left(s["PS"])
        except Exception as fault:  # noqa: BLE001 - whatever it is, it must not keep podium from serving, at this start and every later one
            before = []
            err.write(f"podium: what was under way when podium was last stopped could not be looked at ({type(fault).__name__}: {fault}): "
                      "serving all the same\n")
        if panel.check_every:
            begin(panel.keep_checking, stop)
        serving = server.server_address[1]
        if busy is not None:
            out.write(f"Port {busy} is in use: using {serving} instead.\n")
        link = f"http://127.0.0.1:{serving}/?t={urllib.parse.quote(token, safe='')}"
        out.write(f"podium is serving at {link}\nIt runs only while this command runs: stop it with Ctrl-C.\n" + "".join(before))
        out.flush()   # the link must be readable now, also when the output is a file or a pipe
        if not a.no_open:
            open_in_browser(link, env, err)
        try:
            (serve or (lambda running: running.serve_forever()))(server)
        except KeyboardInterrupt:
            pass
        out.write("podium stopped.\n" + "".join(panel.going_on()))
    finally:
        stop.set()
        server.server_close()
    return 0


def open_in_browser(link, env, err):
    """Open the page with macOS's open. If that fails the page is still served: say so and carry on."""
    try:
        done = subprocess.run(["open", link], env=env, capture_output=True, text=True, check=False)
        why = None if done.returncode == 0 else (done.stderr or done.stdout).strip() or f"exit {done.returncode}"
    except OSError as failed:
        why = failed.strerror
    if why:
        err.write(f"podium: the page could not be opened in the browser ({why}); open the link above yourself\n")


class Refused(ValueError):
    """An action the page asked for that podium does not offer; the message says why."""


PACES = ("eager", "normal", "relaxed")
BRIEF_LIMIT = 20000
NAME_LIMIT = 60
OPTIONS = {"start": ("pace", "brief", "name"), "stop": ("wait",), "dormant": (), "wake": (), "dream": ("minutes", "then")}


def whole(value, low, high):
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def command_for(action, names):
    """(conduct's arguments, the brief's text or None) for an action the page sent. Only the verbs and
    options podium offers, and only a project in the listing it last showed: anything else is Refused."""
    if not isinstance(action, dict):
        raise Refused("an action must be a JSON object")
    verb = action.get("verb")
    if verb == "restart":
        raise Refused("podium sends a restart from the strip only")
    if not isinstance(verb, str) or verb not in OPTIONS:
        raise Refused(f"podium does not offer the verb {verb!r}")
    for key in action:
        if key not in ("verb", "project", "all") + OPTIONS[verb]:
            raise Refused(f"{verb} does not take {key}")
    project, everything = action.get("project"), action.get("all", False)
    if not isinstance(everything, bool) or everything == (project is not None):
        raise Refused("name one project, or everything at once")
    if everything:
        if verb == "start":
            raise Refused("start is for one project at a time")
        argv = [verb, "--all"]
    else:
        if not isinstance(project, str) or project not in names:
            raise Refused(f"{project!r} is not a mailbox in the listing podium last showed")
        if project == "bernstein":
            raise Refused("podium does not act on bernstein's own session")
        if project.startswith("-"):
            raise Refused(f"{project!r} cannot be given to conduct as a project: it starts with a dash")
        argv = [verb, project]
    brief = None
    if verb == "start":
        if action.get("pace") is not None:
            if action["pace"] not in PACES:
                raise Refused("the pace must be eager, normal or relaxed")
            argv += ["--pace", action["pace"]]
        brief = action.get("brief")
        if brief is not None and not isinstance(brief, str):
            raise Refused("the brief must be text")
        if brief is not None and len(brief) > BRIEF_LIMIT:
            raise Refused(f"the brief is longer than {BRIEF_LIMIT} characters")
        brief = brief or None
        name = action.get("name")
        if name is not None and not isinstance(name, str):
            raise Refused("the name must be text")
        if name is not None and name.strip():
            if "\n" in name or "\r" in name:
                raise Refused("the name must be one line")
            if len(name.strip()) > NAME_LIMIT:
                raise Refused(f"the name is longer than {NAME_LIMIT} characters")
            argv += ["--name=" + name.strip()]
    if verb == "stop" and action.get("wait") is not None:
        if not whole(action["wait"], 1, 600):
            raise Refused("the wait must be a whole number of seconds from 1 to 600")
        argv += ["--wait", str(action["wait"])]
    if verb == "dream":
        minutes, then = action.get("minutes", 60), action.get("then", "dormant")
        if not whole(minutes, 5, 240):
            raise Refused("the minutes must be a whole number from 5 to 240")
        if then not in ("dormant", "stop"):
            raise Refused("then must be dormant or stop")
        argv += ["--minutes", str(minutes), "--then", then]
    if verb != "start":
        argv += ["--no-ring"]       # the page says what is sent and to whom, and it does not ring (PLAN.md, Settled 181)
    return argv, brief


CANCEL = "cancel"                   # the strip's third verb (Request 116): it ends a Shut down or a Restart under way, and is no Panel action of its own
CANCELLED = "cancelled"             # what an entry and the log say of a conduct that was ended by SIGTERM, whoever sent it
CANCELLING = "cancelling, telling its session"
ASK_WAIT = 900                      # seconds the conductor's Restart waits for the handover, and conduct as long again for the next session
LATER = ("stop", "restart")        # the verbs the strip sends (Request 104), each in a thread of its own
STOP_WAIT = 600                     # seconds the strip's Shut down waits for the handover (conduct stop --wait), as conduct restart's own wait: a session in the
                                    # middle of a turn may take many minutes (Request 105)
LATER_LIMITS = {"stop": 900, "restart": 3600, ASK: 2 * ASK_WAIT + 300}       # seconds before conduct is stopped: a stop waits STOP_WAIT and then the listing; a restart waits for the
                                                    # handover, for the old session to leave and for him to send the form
HANG_LIMIT = 900                    # seconds over what an action of the Projects page may itself wait, after which its conduct is taken to hang
CANCEL_LIMIT = 60                   # the same for a Cancel, which waits for nothing but the process it ends
SAYS_MINUTES = {False: 10, True: 60}                # how long an ended action stays said on its entry: a success, a failure
CUT = 140
STEPS = ((re.compile(r"step 1 of 3", re.IGNORECASE), "stopping, waiting for the handover"),
         (re.compile(r"step 2 of 3", re.IGNORECASE), "handed over, starting the next"),
         (re.compile(r"step 3 of 3", re.IGNORECASE), "waiting for you to send the form"))
STARTS = {"stop": "sending the Stop", "restart": "stopping, waiting for the handover", ASK: "asking it to restart"}
WELL = (0, NOT_ALL_PRINTED)         # conduct's exit codes for a run that did what it was asked
ENDS = {"stop": ("shut down", "shut down"), "restart": ("restarted", "restart")}      # how it ended well, and its word for a failure
WAITING_FOR = f"waiting up to {STOP_WAIT // 60} minutes for the handover"
SENT = re.compile(r"^Sent the Stop message to ")
ASKED = re.compile(r"^Sent the Restart message to \S+: (.+)$")                # conduct ask-restart, with the message's id
ASK_UP = "Its next session is up."
RANG = re.compile(r"^Rang .*: the line (was|is) (.+)\.$")
HANDED = re.compile(r"^\S+ has handed over\.$")
HANDED_ALREADY = re.compile(r"has handed over already: no Stop was sent\.$")
ENDED = re.compile(r"^Ended .* background session ")
AFTER_HANDOVER = tuple(words for _step, words in STEPS[1:])         # a restart's words once the session has handed over: nothing to cancel then


def cancellable(said):
    """Whether an entry that says this (what Panel.says gave for it) is to have Cancel: a Shut down or a Restart under way, not yet handed
    over and not being cancelled."""
    return (isinstance(said, dict) and not said.get("done") and said.get("verb") in LATER
            and said.get("text") not in AFTER_HANDOVER + (CANCELLING,))


def later_command(action, names, kinds):
    """conduct's arguments for an action the strip sent (Request 104): Stop or Restart for one project in the listing podium last showed,
    never bernstein's or a conductor's; or ask-restart for a conductor. Anything else is Refused."""
    if not isinstance(action, dict):
        raise Refused("an action must be a JSON object")
    verb = action.get("verb")
    if not isinstance(verb, str) or verb not in LATER + (CANCEL, ASK):
        raise Refused("the strip offers Shut down and Restart only")
    for key in action:
        if key not in ("verb", "project", "all"):
            raise Refused(f"{verb} does not take {key}")
    project = action.get("project")
    if "all" in action or not isinstance(project, str):
        raise Refused("name one project: the strip acts on one at a time")
    if project == "bernstein" and verb != ASK:
        raise Refused("podium does not act on bernstein's own session")
    if project not in names:
        raise Refused(f"{project!r} is not a mailbox in the listing podium last showed")
    if project.startswith("-"):
        raise Refused(f"{project!r} cannot be given to conduct as a project: it starts with a dash")
    if verb == ASK:                 # the one thing podium sends a conductor: its own session restarts itself (Request 136)
        if kinds.get(project) != "conductor":
            raise Refused(f"{project} is not a conductor: its own Restart is the one for a project")
        return [ASK, project, "--wait", str(ASK_WAIT)]
    if kinds.get(project) == "conductor":
        raise Refused(f"{project} is a conductor: podium does not stop or restart it")
    return [verb, project, "--wait", str(STOP_WAIT)] if verb == "stop" else [verb, project]     # a Stop rings and waits (Request 105); cancel: as is


def shown(argv, brief):
    """The command as it could be typed, for the page and the log. A brief is shown by its length."""
    typed = argv[-2:] == ["--brief", apart.STDIN]
    text = "conduct " + " ".join(shlex.quote(a) for a in (argv[:-2] if typed else argv))
    if brief:
        text += f" --brief <the brief typed in podium, {len(brief)} characters>"
    elif typed:
        text += " --brief <the brief typed in podium>"
    return text


BUSY = (409, {"error": "podium is busy with another action: try again when it has finished"})
REMINDER = ("Now in the desktop app: confirm the folder or folders it shows, then send the first line. If it is a "
            "Claude Code session, check its folder is the project's before anything else (the app has dropped it "
            "before), and ask a bernstein session to set its model and effort.")


def indented(text):
    """What a run printed, as the log file keeps it."""
    return "".join("  " + line + "\n" for line in text.splitlines())


def log_text(entry):
    """One run as the log file keeps it: a line saying when, what and how it ended, then what it printed."""
    ended = CANCELLED if entry["exit"] == -signal.SIGTERM else f"exit {entry['exit']}" if entry["exit"] is not None else "not run"
    return f"{entry['time']}  {entry['command']}  ({ended})\n{indented(entry['output'] + entry['error'])}"


def action_name(argv):
    """An action in the words of its button on the strip, where it is one of those for one project; else as it could be typed."""
    verb, project = argv[:2]
    if verb not in (*LATER, ASK, CANCEL) or project.startswith("-"):
        return shown(argv, None)
    words = {"stop": "Shut down", CANCEL: "Cancel"}.get(verb, "Restart")
    return f"{words} of {project}"


def limit_of(argv, gone_wait):
    """The seconds conduct is given for an action of the Projects page: what it may itself wait and HANG_LIMIT more, so that only one that hangs is
    ended, never one at work on the last of many projects. A stop waits as it is told, or 120 seconds for a background session's handover; a
    start gone_wait (RESTART_GONE_WAIT), for the old session to go."""
    waits = int(argv[argv.index("--wait") + 1]) if "--wait" in argv else {"stop": 120, "start": gone_wait}.get(argv[0], 0)
    return HANG_LIMIT + waits


def last_said(lines, error):
    """In a few words, why conduct did not run to its end or, where it did, the last thing it printed."""
    said = error or next((x.strip() for x in reversed(lines) if x.strip()), "conduct printed nothing")
    return said if len(said) <= CUT else said[:CUT] + "…"


def asked_ended(code, saw, reason):
    """(what the conductor's line says once conduct ask-restart has ended, whether that is a failure)."""
    reason = reason.removeprefix("conduct: ")
    if saw["up"] or code == NOT_ALL_PRINTED:                   # with exit 6 too: it was not rung, and it has restarted all the same
        return "restarted", False
    if code == 5:
        return f"asked {ASK_WAIT // 60} minutes ago, has not handed over", True
    if code == 8:
        return "handed over, and no next session is up yet: its form may wait for you to press send", True
    if not saw["asked"]:
        return f"not asked: {reason}", True
    return "asked to restart, and then conduct " + (f"failed (exit {code})" if code is not None else "did not finish") + f": {reason}", True


class Panel:
    """What podium knows and does between requests: the names in the last listing, what it has run, and
    the one action that may run at a time. It runs conduct, never with --dry-run (there
    is no preview since 15 November 2026: an action sent is run), and `ps`, only to read; it writes only the log and, beside it, the file of
    what each action prints (apart.py)."""

    def __init__(self, conduct, env, clock, log_path, run=subprocess.run, idle_warn=60, server_every=None,
                 server_idle_warn=60, usage_every=None, popen=subprocess.Popen, usage_source="", usage_stale=6, check_every=0, check_state=None,
                 order_path="", needs_path="", load_path="", gone_wait=120):
        self.conduct, self.env, self.clock, self.log_path, self.run = conduct, env, clock, log_path, run
        self.idle_warn = idle_warn      # the minutes at which the page marks an idle session (IDLE_WARN)
        self.starts = {}                # the Starts that worked, by project, for start_checks: in memory only
        self.names, self.entries = None, []
        self.lock = threading.Lock()
        # the strip's actions (Request 104): each runs in a thread of its own with conduct started by popen, and holds no lock but its project's
        self.popen, self.kinds, self.threads = popen, {}, []
        self.active = {}                # project (or "*" for everything) -> the verb being run on it; one at a time, whoever sent it
        self.guard = threading.Lock()   # for active, said and entries
        self.said = {}                  # project -> what the last strip action there says (verb, text, failed, done, when it ended)
        self.cancelling = set()         # the projects whose Shut down or Restart a Cancel is ending now (Request 116)
        self.gone_wait = gone_wait      # the seconds a conduct start may wait for an old session to go (RESTART_GONE_WAIT)
        self.running = {}               # project (or "*") -> (the arguments, the process number or None until conduct runs) of every action under way
        self.earlier, self.unlisted, self.ps = [], False, None      # the runs of an earlier podium that go on, or may where the processes were not listed
        # the server (Settled 194): None, not looked at; 0, not set up; else the minutes between looks (SERVER_EVERY)
        self.server_every, self.server_idle_warn = server_every, server_idle_warn
        self.server_fallback = {"set_up": False} if server_every == 0 else None     # for the page alone, not /status
        self.server, self.server_seen, self.places = None, None, {}
        # the usage strip (Settled 214): None, not asked; else the minutes between asks of conduct usage (USAGE_CACHE)
        self.usage_every, self.usage_told, self.usage_at = usage_every, None, None
        self.usage_source, self.usage_stale = usage_source, usage_stale      # Request 122: who is asked, and how old its figures may be
        self.usage_lock = threading.Lock()
        # the standing check (Request 137): the minutes between looks (0: podium makes none), where conduct keeps the last, and the order
        self.check_every, self.check_state, self.order_path, self.check_why = check_every, check_state, order_path, None
        self.needs_path, self.load_path = needs_path, load_path
        # one conduct status at a time, and the last that was good (Request 144)
        self.look_lock, self.looking, self.good, self.look_wait = threading.Lock(), None, None, LOOK_WAIT

    def asked(self):
        """The Look under way, or a new one, begun in a thread of its own: podium never has two conduct status running."""
        with self.look_lock:
            if self.looking is None or self.looking.done.is_set():
                self.looking = Look(self.clock())
                threading.Thread(target=self.look, args=(self.looking,), daemon=True).start()
            return self.looking

    def look(self, looking):
        try:
            looking.answer = self.ask()
            looking.seconds = (self.clock() - looking.began).total_seconds()
            if looking.answer[2] is None and not unread_said(json.loads(looking.answer[1])):
                self.good = looking
        except Exception as fault:  # noqa: BLE001 - raised again by result() for whoever waits
            looking.fault = fault
        finally:
            looking.done.set()

    def listing(self):
        """(rows, what conduct printed, None) or ([], None, why) of the run under way or a new one, waited for to its end."""
        looking = self.asked()
        looking.done.wait()
        return looking.result()

    def shown(self):
        """What a page shows: (rows, what conduct printed, the error, how old they are). The run under way or a new one is given look_wait seconds;
        then, or where it fails, the last good answer is shown, with {"as_of": when it was begun, "why": why there is no newer}; so too, for
        OLD_MINUTES, where the answer could not read who is alive: no answer is good that shows nobody because nobody could look. The error is given
        only where no answer has been good since podium started, and that first answer is waited for to its end."""
        looking = self.asked()
        looking.done.wait(self.look_wait if self.good else None)
        rows, raw, error = looking.result() if looking.done.is_set() else ([], None, UNANSWERED)
        good = self.good
        if error is None:
            error = unread_said(json.loads(raw))
            if not error or good is None or self.clock() - good.began >= datetime.timedelta(minutes=OLD_MINUTES):
                slow = looking.seconds > FRESH
                return rows, raw, None, {"as_of": looking.began, "why": f"conduct status took {looking.seconds:.0f} seconds to answer"} if slow else None
        if good is None:
            return rows, raw, error, None
        return *good.answer, {"as_of": good.began, "why": error}

    def ask(self):
        """conduct status --json, remembering the mailboxes it names for the actions that follow. With the server set
        up, --server at the first look and whenever the last is SERVER_EVERY minutes old; between, the last server
        facts are put into what conduct printed, so the page and /status always have them, with the time asked."""
        now = self.clock() if self.server_every else None         # the clock only when there is a server to time
        due = bool(self.server_every) and (
            self.server_seen is None or now - self.server_seen >= datetime.timedelta(minutes=self.server_every))
        rows, raw, error = ask_conduct(self.conduct, self.env, self.run, server=due)
        if error:
            return rows, raw, error
        self.names = {r["mailbox"] for r in rows}
        self.kinds = {r["mailbox"]: r.get("kind") for r in rows}
        top = json.loads(raw)
        if due and isinstance(top.get("server"), dict):
            self.server, self.server_seen = top["server"], now
            self.places = {r["mailbox"]: r.get("card_places") for r in rows}
        elif self.server is not None:
            top["server"] = self.server
            for r in top["mailboxes"]:
                r["card_places"] = self.places.get(r["mailbox"])
            raw, rows = json.dumps(top, indent=1) + "\n", top["mailboxes"]
        return rows, raw, error

    def keep_checking(self, stop):
        """Run conduct check, and again so many minutes after each has ended, until stop is set. Two never look at once: conduct refuses."""
        while True:
            self.check_why = self.check_once()
            if stop.wait(self.check_every * 60):
                return

    def check_once(self):
        """One conduct check: None once a look was made or another is being made, or why there was none."""
        try:
            done = self.run([self.conduct, "check", "--json"], env=self.env, capture_output=True, text=True, check=False,
                            timeout=CHECK_SECONDS)
        except subprocess.TimeoutExpired:
            return f"conduct check did not answer within {CHECK_SECONDS} seconds"
        except OSError as why:
            return f"{self.conduct} could not be run ({why.strerror})"
        if done.returncode in LOOKED:
            return None
        said = (done.stderr or done.stdout).strip().split("\n", 1)[0]
        return f"conduct check failed (exit {done.returncode})" + (f": {said}" if said else "")

    def awake(self):
        """What awake.block shows: {"look": the last look conduct check kept (None: there is none; "unreadable"), "why", "every", "order"}; None
        when podium is not told where that is."""
        if self.check_state is None:
            return None
        from bernstein import awake  # here and not above: awake uses what this module defines
        look, order = None, []
        try:
            with open(self.check_state, encoding="utf-8") as f:
                look = json.load(f)["look"]
        except FileNotFoundError:
            pass
        except (OSError, ValueError, KeyError, TypeError):
            look = "unreadable"
        if self.order_path:
            with contextlib.suppress(OSError, ValueError), open(self.order_path, encoding="utf-8") as f:      # no order: by name
                order = awake.order_of(f.read())
        return {"look": look, "why": self.check_why, "every": self.check_every, "order": order}

    def load_word(self):
        """The load word (Request 145), read afresh, or None where no file is set."""
        return loadword.read(self.load_path) if self.load_path else None

    def order_text(self):
        """(the text of the file NEEDS_ORDER names, read afresh, or None; why there is none, or None)."""
        if not self.needs_path:
            return None, NO_ORDER
        try:
            with open(self.needs_path, encoding="utf-8") as f:
                return f.read(), None
        except (OSError, ValueError) as why:
            return None, f"the order file could not be read ({getattr(why, 'strerror', None) or 'it is not text'})"

    def needs_order(self):
        """The order of Needs you (Request 140): {"names": the mailboxes of the order file, highest first, or None, "why": why there is none, or
        None}."""
        from bernstein import awake
        text, why = self.order_text()
        return {"names": None if text is None else awake.order_of(text), "why": why}

    def results(self):
        """The results the order file names, and who serves each (Request 11): resultpage.results_of."""
        from bernstein import resultpage
        text, why = self.order_text()
        return resultpage.nothing(why) if text is None else resultpage.results_of(text)

    def checks(self, rows, top, now):
        """What became of the Starts podium sent, from the listing just read (start_checks)."""
        return start_checks(self.starts, rows, top, now)

    def take(self, project, verb):
        """None once project (None: everything) is taken for verb, or the 409 that says why not. A project has one action at a time, whoever
        sent it, and an action on everything has none beside it."""
        held = self.still_held(project)
        if held:
            return held
        with self.guard:
            if project is None:
                if self.active:
                    name, doing = next(iter(self.active.items()))
                    return 409, {"error": f"podium is already working on {name} ({doing}): wait for it to finish"}
            elif "*" in self.active:
                return BUSY
            elif project in self.active:
                return 409, {"error": f"podium is already working on {project} ({self.active[project]}): wait for it to finish"}
            self.active[project or "*"] = verb
        return None

    def let_go(self, project):
        with self.guard:
            self.active.pop(project or "*", None)
            self.running.pop(project or "*", None)

    def record(self, argv, brief, code, output, error):
        """The run as Activity and the log keep it, made when it ends."""
        entry = {"time": f"{self.clock():%Y-%m-%dT%H:%M:%SZ}", "command": shown(argv, brief), "exit": code,
                 "output": output, "error": error,
                 "reminder": REMINDER if argv[0] == "start" and code in WELL else None, "log_error": None}
        with self.guard:
            why = self.to_log(log_text(entry))
            if why:
                entry["log_error"] = f"the log {self.log_path} could not be written ({why})"
            self.entries.append(entry)
        return entry

    def to_log(self, text):
        """Add text to the log: None, or why it could not be written. The caller holds guard, so that no two entries are mixed."""
        try:
            os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as log:
                log.write(text)
        except OSError as why:
            return why.strerror
        return None

    def send(self, action):
        """(status, the run as recorded) for an action the page sent: it is run for real, at once."""
        if not self.lock.acquire(blocking=False):
            return BUSY
        try:
            if self.names is None:
                self.listing()
            try:
                argv, brief = command_for(action, self.names or set())
            except Refused as why:
                return 400, {"error": str(why)}
            project = None if "--all" in argv else argv[1]
            busy = self.take(project, argv[0])
            if busy:
                return busy
            try:
                began = self.clock()                    # before conduct runs: the session of a Start can only be later than this
                with self.guard:
                    self.running[project or "*"] = (argv, None)
                run, code, lines, error = self.carry_out([*argv, "--brief", apart.STDIN] if brief else argv, limit_of(argv, self.gone_wait), began,
                                                         begun=lambda pid: self.has_begun(project, argv, brief, pid, began), given=brief,
                                                         look="the page before trying again")
                if argv[0] == "start" and code in WELL:
                    self.starts.pop(argv[1], None)                          # a later Start takes the earlier one's place
                    self.starts[argv[1]] = {"at": began.replace(microsecond=0), "entry": len(self.entries),
                                            "right": None}
                return 200, self.finished(run, argv, code, lines, error, brief)
            finally:
                self.let_go(project)
        finally:
            self.lock.release()

    def say(self, project, verb, text, failed=False, done=False):
        with self.guard:
            before = self.said.get(project)
            sent = before["since"] if before and not before["done"] and before["verb"] == verb else self.clock()     # a step is not a new sending
            self.said[project] = {"verb": verb, "text": text, "failed": failed, "done": done, "at": self.clock(), "since": sent}

    def says(self):
        """What the strip's actions say, by project: those under way, and those that ended lately (a success for ten minutes, a failure for an
        hour, or until the next action on that project). In memory only: a podium that is restarted has forgotten them."""
        now = self.clock()
        with self.guard:
            for project in [p for p, s in self.said.items()
                            if s["done"] and now - s["at"] >= datetime.timedelta(minutes=SAYS_MINUTES[s["failed"]])]:
                del self.said[project]
            return {p: dict({k: s[k] for k in ("verb", "text", "failed", "done")},
                            **({} if s["done"] else {"since": f"{s['since']:%Y-%m-%dT%H:%M:%SZ}"}))      # Request 106: for the minutes on its card
                    for p, s in self.said.items()}

    def send_later(self, action):
        """(status, the answer) for a Shut down or a Restart the strip sent (Request 104). It is started in a thread of its own and answered at
        once with 202: the Panel's lock is not taken, so that nothing else waits for a restart that may take many minutes. Only the project
        itself is held: a second action on it, from here or from the Projects page, is 409."""
        if self.names is None:
            self.listing()
        try:
            argv = later_command(action, self.names or set(), self.kinds)
        except Refused as why:
            return 400, {"error": str(why)}
        verb, project = argv[0], argv[1]
        if verb == CANCEL:
            return self.start_cancel(project, argv)
        busy = self.take(project, verb)
        if busy:
            return busy
        self.say(project, verb, STARTS[verb])
        with self.guard:
            self.running[project] = (argv, None)
        thread = threading.Thread(target=self.run_later, args=(verb, project, argv), daemon=True)
        self.threads = [t for t in self.threads if t.is_alive()] + [thread]
        thread.start()
        return 202, {"started": verb, "project": project, "command": shown(argv, None)}

    def start_cancel(self, project, argv):
        """(status, the answer) for a Cancel (Request 116): conduct cancel for a project whose Shut down or Restart podium is running and that has
        not handed over, in a thread of its own. It holds nothing: the action it ends holds the project. The entry says it is cancelling; the
        action's own thread says "cancelled" when its conduct ends, and a refusal by conduct cancel is said here as a failure."""
        with self.guard:
            doing = self.said.get(project)
            if project in self.cancelling:
                return 409, {"error": f"podium is already cancelling {project}"}
            if doing is not None and not doing["done"] and doing["text"] in AFTER_HANDOVER:
                return 409, {"error": f"{project}'s session has handed over already: a Stop cannot be taken back, and there is nothing to "
                                      "cancel; a Start is the way on"}
            if doing is None or doing["done"] or doing["verb"] not in LATER or project not in self.active:
                return 409, {"error": f"nothing of podium's is under way for {project}: there is nothing to cancel here (conduct cancel "
                                      f"{project} from Terminal ends one sent from there)"}
            self.cancelling.add(project)
            verb = doing["verb"]
        self.say(project, verb, CANCELLING)
        thread = threading.Thread(target=self.run_cancel, args=(project, argv), daemon=True)
        self.threads = [t for t in self.threads if t.is_alive()] + [thread]
        thread.start()
        return 202, {"started": CANCEL, "project": project, "command": shown(argv, None)}

    def run_cancel(self, project, argv):
        """The thread of a Cancel: conduct cancel is run to its end and recorded; if it refused or failed, that is said on the entry."""
        try:
            run, code, lines, error = self.carry_out(argv, CANCEL_LIMIT, self.clock())
            self.finished(run, argv, code, lines, error)
            if code != 0:
                self.say(project, CANCEL, "cancel failed" + (f" (exit {code})" if code is not None else "") + f": {last_said(lines, error)}",
                         failed=True, done=True)
        finally:
            with self.guard:
                self.cancelling.discard(project)

    def carry_out(self, argv, limit, now, begun=None, hear=None, given=None, look="the project"):
        """(the Run or None, its exit code or None, the lines it printed, why it did not run to its end) of conduct with these arguments, run apart
        from podium and stopped at its limit. begun is told its process number, hear each line as it comes; given is the text it reads from
        apart.STDIN, and look what to look at where it was stopped."""
        lines, expired = [], []
        try:
            run = apart.begin(self.popen, self.conduct, argv, self.env, os.path.dirname(self.log_path), now, given)
        except apart.NotBegun as why:
            return None, None, lines, str(why)
        if begun:
            begun(run.proc.pid)

        def stop_it():
            expired.append(True)
            run.proc.kill()
        timer = threading.Timer(limit, stop_it)
        timer.daemon = True
        timer.start()
        try:
            for line in apart.lines(run):
                lines.append(line)
                if hear:
                    hear(line.rstrip("\n"))
        finally:
            timer.cancel()
        if expired:
            return run, None, lines, (f"conduct was stopped after {limit:g} seconds without finishing; some of it may have been done: "
                                      f"look at {look}")
        return run, run.proc.returncode, lines, ""

    def finished(self, run, argv, code, lines, error, brief=None):
        """Record what carry_out gave, and take away the file that holds it. Where it is not in the log the file is the only copy that outlives podium:
        it is kept, and the next start puts it there. The entry."""
        entry = self.record(argv, brief, code, "".join(lines), error)
        if run and entry["log_error"]:
            run.reader.close()
        elif run:
            apart.drop(run)
        return entry

    def run_later(self, verb, project, argv):
        """The thread of a strip action: conduct is read a line at a time, so that the entry can say how far it has got, and stopped at its limit."""
        saw = {"handed": False, "already": False, "ended": False, "asked": False, "up": False}      # what conduct said of the handover
        try:
            now = self.clock()
            run, code, lines, error = self.carry_out(argv, LATER_LIMITS[verb], now, begun=lambda pid: self.has_begun(project, argv, None, pid, now),
                                                     hear=lambda line: self.hear(verb, project, line, saw))
            reason = last_said(lines, error)
            well, noun = ENDS.get(verb, ("", ""))
            if verb == ASK:
                words, failed = asked_ended(code, saw, reason)
                self.say(project, verb, words, failed=failed, done=True)
            elif code == -signal.SIGTERM:
                self.say(project, verb, CANCELLED, done=True)       # ended by SIGTERM, which conduct cancel sends (Request 116)
            elif verb == "stop" and code == NOT_ALL_PRINTED and not (saw["handed"] or saw["ended"]):
                self.say(project, verb, "ended, and not all it said could be printed: whether it was sent and has handed over is not known", failed=True,
                         done=True)
            elif verb == "stop" and code == 0 and not (saw["handed"] or saw["ended"]):
                # conduct ended well and the project has not handed over in this run: it was sent nothing, or had handed over before
                if saw["already"]:
                    self.say(project, verb, "had handed over already: nothing was sent", done=True)
                else:
                    self.say(project, verb, f"nothing was sent: {reason}", failed=True, done=True)
            elif code in WELL:
                self.say(project, verb, well, done=True)
            elif verb == "stop" and code == 5:
                self.say(project, verb, f"asked to stop {STOP_WAIT // 60} minutes ago, has not handed over", failed=True, done=True)
            elif verb == "stop" and code == 6:
                self.say(project, verb, f"the Stop was sent and nobody was told (exit 6): {reason}", failed=True, done=True)
            else:
                self.say(project, verb, f"{noun} failed" + (f" (exit {code})" if code is not None else "") + f": {reason}", failed=True, done=True)
            self.finished(run, argv, code, lines, error)
        finally:
            self.let_go(project)

    def has_begun(self, project, argv, brief, pid, now):
        """Keep, and write in the log at once, that an action's conduct is running, with its process number: it goes on when podium is
        stopped, and must be found then. A log that cannot be written is said when the run is recorded."""
        with self.guard:
            self.running[project or "*"] = (argv + (["--brief", apart.STDIN] if brief else []), pid)
            self.to_log(f"{now:%Y-%m-%dT%H:%M:%SZ}  {shown(argv, brief)}  (begun, process {pid})\n")

    def under_way(self, project):
        """How far the strip's action on a project has got, in its words, or None where none is under way. The caller holds guard."""
        said = self.said.get(project)
        return said["text"] if said and not said["done"] else None

    def going_on(self):
        """A line for each action under way, for the Terminal podium is being stopped in: they go on without it."""
        with self.guard:
            running = [(project, argv, pid, self.under_way(project), project in self.cancelling)
                       for project, (argv, pid) in sorted(self.running.items())]
        said = []
        for project, argv, pid, text, cancelling in running:
            what, verb = action_name(argv), argv[0]
            cancel = f"{shlex.quote(self.conduct)} {CANCEL} {project}"
            if cancelling:
                how = f"It is being cancelled; to do it again: {cancel}"
            elif verb == ASK and text == STARTS[ASK]:       # its session looks in podium's log for the message's id, and no podium will write it (log_asked)
                how = f"Its message was not sent yet, and {project} will not act on one sent now: ask again when podium runs."
            elif verb == ASK:
                how = f"It only waits to see {project} restart itself."
            elif text in AFTER_HANDOVER:
                how = "Its session has handed over: there is nothing to cancel."
            else:
                how = self.to_end(argv, pid)
            said.append((f"Just being started as podium stopped: {what}. Whether it goes on is not known: look in the project." if pid is None else
                         f"Still under way, and goes on without podium: {what} (process {pid}).") + f" {how}\n")
        return said

    def clear_left(self, ps):
        """At podium's start: look at what the actions of an earlier podium left (look_left); a line for the Terminal for each."""
        self.ps = ps
        return self.look_left(apart.left(os.path.dirname(self.log_path)))

    def look_left(self, found):
        """What is to be said of each of these runs of an earlier podium. One that has ended: what it printed goes to the log, and its file is taken
        away. One still running, or that may be, is kept in earlier, and its project held (still_held). One that another podium reads, or that
        cannot be put in the log, is left for a later start."""
        listing, why = watches.read(self.ps, self.env, self.run) if found else ("", None)
        if found and listing is not None and not apart.whole(listing):
            listing, why = None, "the listing was not whole"
        said, going = [], []
        for one in found:
            what = f"{action_name(one.argv)} (process {one.process or 'not known'}, begun {one.begun})"
            if listing is None or apart.goes_on(one, listing):
                going.append(one)
                said.append(("Still under way from before podium was stopped" if listing is not None else "It may still be under way from before podium "
                             f"was stopped, for the processes on this Mac could not be listed ({why})") + f": {what}. {self.to_end(one.argv, one.process)}\n")
                continue
            with apart.taken(one) as printed, self.guard:
                if printed is None:
                    continue
                how = (f"podium was stopped as it began it, {one.begun}: whether it ran is not known" if one.process is None and not printed else
                       f"begun {one.begun}, ended after podium was stopped: its exit is not known")
                if self.to_log(f"{self.clock():%Y-%m-%dT%H:%M:%SZ}  {shown(one.argv, None)}  ({how})\n{indented(printed)}") is None:
                    apart.clear(one.path)
                    said.append(f"Ended after podium was stopped: {action_name(one.argv)} (begun {one.begun}). The last it said: "
                                f"{last_said(printed.splitlines(), '')}. The rest is in the log, {self.log_path}\n")
        with self.guard:
            self.earlier, self.unlisted = going, listing is None
        return said

    def to_end(self, argv, pid):
        """How an action under way is ended from Terminal, where it can be."""
        verb, project = argv[:2]
        if verb in LATER and not project.startswith("-"):
            return f"To end it: {shlex.quote(self.conduct)} {CANCEL} {project}"
        return f"It ends by itself; if it hangs: kill {pid}" if pid else "It ends by itself."

    def still_held(self, project):
        """The 409 for an action on project (None: on everything) while a run of an earlier podium still goes on there, or may; else None. The
        processes are listed again for it, and only while there is such a run."""
        if self.earlier:
            self.look_left(self.earlier)
        for one in self.earlier:
            if project is None or one.argv[1] in (project, "--all"):
                goes = "may still be under way" if self.unlisted else "is still under way"
                return 409, {"error": f"{action_name(one.argv)} from before podium was stopped {goes} (process {one.process or 'not known'}): "
                                      f"wait for it to finish. {self.to_end(one.argv, one.process)}"}
        return None

    def hear(self, verb, project, line, saw):
        """What one line of conduct's output tells of how far a strip action has got (Request 104, 105): a restart's three steps; a stop's
        sending, its ring and, only when conduct says so, the handover. Nothing is said to be done that conduct has not said is done."""
        if verb == "restart":
            for step, words in STEPS:
                if step.search(line):
                    self.say(project, verb, words)
            return
        if verb == ASK:
            asked = ASKED.match(line)
            if asked:
                saw["asked"] = True
                why = self.log_asked(project, asked.group(1))
                self.say(project, verb, f"asked, but the log {self.log_path} could not be written ({why}): it will not act on it" if why
                         else "asked to restart, waiting for its handover")
            elif HANDED.match(line):
                saw["handed"] = True
                self.say(project, verb, "handed over: set the model in its form and press send")
            elif line == ASK_UP:
                saw["up"] = True
            return
        rang = RANG.match(line)
        if SENT.match(line):
            self.say(project, verb, f"asked to stop, {WAITING_FOR}")
        elif rang:
            self.say(project, verb, f"asked to stop and rung (the line {rang.group(1)} {rang.group(2)}), {WAITING_FOR}")
        elif HANDED.match(line):
            saw["handed"] = True
        elif HANDED_ALREADY.search(line):
            saw["already"] = True
        elif ENDED.match(line):
            saw["ended"] = True

    def log_asked(self, project, ident):
        """Write in the log, at once, that the conductor's session was asked, with the message's id: that session looks for it there before it
        acts, and the run's own record comes only when it has ended. None, or why the log could not be written."""
        with self.guard:
            return self.to_log(f"{self.clock():%Y-%m-%dT%H:%M:%SZ}  {shown([ASK, project, '--wait', str(ASK_WAIT)], None)}  (sent {ident})\n")

    def idle(self, seconds=None):
        """Wait for the strip's actions that are under way to end (for the tests and for nothing else)."""
        for thread in list(self.threads):
            thread.join(seconds)

    def usage(self):
        """(what conduct usage --json says, None), or (None, why it could not say), or (None, None) when podium is not to
        ask (USAGE_CACHE not given). conduct is asked at most every usage_every minutes, and what it said is kept between
        (reading every transcript of the week is not for every refresh of the page); a failure is not kept, so that the
        next look asks again."""
        if self.usage_every is None:
            return None, None
        with self.usage_lock:
            now = self.clock()
            if self.usage_told is not None and now - self.usage_at < datetime.timedelta(minutes=self.usage_every):
                return self.usage_told, None
            found, why = ask_figures(self.conduct, self.usage_source, self.env, self.run, now, self.usage_stale)
            if why:
                self.usage_told = None
                return None, why
            self.usage_told, self.usage_at = found, now
            return found, None
