"""A conductor's own restart: what `conduct restart` reads and says when the project is a conductor (PLAN.md, "`conduct
restart` for a conductor", Settled 246; Request 131).

`first_line` is the first line of the conductor's next session; `handover` finds, among a mailbox's new mail, the handover
that the session running the command left; `started_at` and `said` read and say a time. `finish_stands` is a feeler's: whether
it is to have a next session at all. Nothing here reads a file, runs a program or writes anything.
"""

import datetime

from bernstein.ranks import lower, shown
from bernstein.render import MONTHS

STAMP = "%Y-%m-%dT%H:%M:%SZ"


def set_first(model, effort):
    """How every form's text begins, for a project and for a conductor: the model and effort for Squirrel to choose in the form, which keeps those picked
    last and whose link cannot carry them (Requests 135 and 162)."""
    return f"Before you press send: set the model to {shown(model)} and the effort to {shown(effort)}."


def first_line(folder, title, name, model, effort):
    """The first line of a conductor's next session, which the app's form carries: a conductor has no START-HERE.txt, so
    the line itself says that it follows a restart and what to do."""
    return (f"{set_first(model, effort)} Session title: {title}. This session must work in {folder}. If your working folder is anything else, say "
            "\"the app opened me in the wrong folder\" and stop. Otherwise: this session follows a restart of "
            f"{name}'s own session, which handed over and then ran conduct restart {name} to open this one. Start as "
            "CLAUDE.md there says, then carry on from the handover: do its next step without waiting to be told, unless it "
            "needs Squirrel's word, and ask him if it does.")


def came_up_on(known, model, effort, seconds):
    """(what to say of the model and effort the new session runs on, whether it is lower than asked); known is the app's record of
    them as (model, effort or None), or None where there was none in that many seconds."""
    if known is None:
        return f"Its model and effort are not known: the app's record of it shows none after {seconds} seconds (asked for: {model}, {effort}).", False
    said = f"Its model and effort, by the app's record: {known[0]}, {known[1] or 'effort not known'}"
    if lower(*known, model, effort):
        return f"{said}: lower than asked ({model}, {effort}).", True
    return f"{said} (asked for: {model}, {effort}).", False


def when(stamp):
    """A lobster-mail stamp as a time in UTC, or None when it is not one."""
    if not isinstance(stamp, str):
        return None
    try:
        return datetime.datetime.strptime(stamp, STAMP).replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def started_at(session):
    """When a listed session started (live.sessions gives the stamp), or None when that is not known."""
    return when(session.get("started")) if session else None


def handover(listed, name, started):
    """(the handover this session left, None), or (None, the newest handover that is an earlier session's, or None).

    listed is the mailbox's new mail, oldest first, as `lobster-mail check --json` gives it. A handover is a message from
    the mailbox itself whose subject starts "Handover". It is this session's when it was sent at or after the session
    started; where the start is not known, the newest one waiting is taken, for a session's start claims the last one."""
    own = [m for m in listed if m["from"] == name and m["subject"].startswith("Handover")]
    if started is None:
        return (own[-1], None) if own else (None, None)
    since = [m for m in own if when(m["date"]) is not None and when(m["date"]) >= started]
    if since:
        return since[-1], None
    return None, (own[-1] if own else None)


def finish_stands(mail):
    """The stamp of the newest Finish from bernstein in a feeler's mail ([(sender, message)], as conduct's listed_mail gives it), or None where there
    is none or a Start of bernstein's came after it. While one stands the feeler's job is ended, and a restart would take it up again (Request 153).
    A Finish whose time cannot be read stands, and a Start whose time cannot be read undoes none: a refused restart costs less than a wrong one."""
    ours = [message for sender, message in mail if sender == "bernstein"]
    begun = max((at for at in (when(m["sent"]) for m in ours if m["subject"].startswith("Start: ")) if at), default=None)
    finishes = [m["sent"] for m in ours if m["subject"].startswith("Finish: ")]
    return max((at for at in finishes if begun is None or when(at) is None or when(at) >= begun), default=None)      # stamps sort as they stand


def said(stamp, today):
    """A stamp as words: the hour and minute, with the day when that is not today's."""
    at = when(stamp)
    if at is None:
        return "at a time that cannot be read"
    if at.date() == today.date():
        return f"{at:%H:%M}Z"
    return f"{at:%H:%M}Z on {at.day} {MONTHS[at.month - 1]}"
