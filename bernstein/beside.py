"""conduct start --beside (PLAN.md, Request 139): whether a project's next session may be opened while its old one is still alive in the folder,
and what is said of it. An overlap is safe only where the old session does nothing by itself any more: it has handed over, holds no duty, and
nothing of its own will wake it. Only decisions and words live here: conduct.py reads and acts."""

import json

from bernstein import succession

ARCHIVE = "archive_session"        # the end of the app's archive tool's name, whatever server it is given under
UNDONE = "nothing was sent or opened"


def named(session):
    return "a session with no name" if session["name"] is None else json.dumps(session["name"], ensure_ascii=False)


def plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def of_its_own(work):
    """Why what an idle session runs of its own would wake it, or None. work: {"jobs", "watching", "helpers"}, or None where it is not known."""
    if work is None:
        return "whether it has commands of its own running is not known"
    if work["jobs"]:
        return f"it has {plural(work['jobs'], 'command', 'commands')} of its own still running, whose end wakes it"
    if work["watching"]:
        return "it is still watching its mail, and new mail wakes it"
    if work["helpers"]:
        return f"it has {plural(work['helpers'], 'helper agent', 'helper agents')} still at work, whose end wakes it"
    return None


def at_a_card(tool):
    """Why the card a session waits at would set it working again once Squirrel answers it, or None: at its archive card it only goes."""
    if tool is None:
        return "it waits at a card that is not known to be its archive card"
    if tool.endswith(ARCHIVE):
        return None
    return f"it waits at a card that is not its archive card ({tool}), and goes on with its work once that is answered"


def not_over(session, mail, project):
    """Why a session is not known to be the one that left the newest handover waiting, or None. mail: the mailbox's new messages."""
    began = succession.started_at(session)
    if succession.handover(mail, project, None) == (None, None):
        return "no handover of its own waits in its mailbox"
    if began is None:
        return "when it started is not known, so it may be the new one"
    if succession.handover(mail, project, began)[0] is None:
        return "it started after the newest handover, so it is the new one"
    return None


def refusal(session, mail, project, work, tool):
    """Why the next session may not be opened beside this one, or None."""
    status = session["status"]
    if session["kind"] != "interactive":
        return "it is not one opened in the app"
    why = not_over(session, mail, project)
    if why:
        return why
    if status == "busy":
        return "it is busy"
    if status not in ("idle", "waiting"):
        return "what it is doing is not known"
    return of_its_own(work) or (at_a_card(tool) if status == "waiting" else None)


def handed_over_at(session, mail, project, today):
    """When it handed over, in words."""
    return succession.said(succession.handover(mail, project, succession.started_at(session))[0]["date"], today)


def out_line(session, at):
    return (f"Its old session, {named(session)}, is still in the folder: it handed over at {at}. Opening the next one beside it: the old one "
            "does nothing unless Squirrel writes in it, and the new one is told to archive it.\n")


def message(session, at):
    """The Start message's paragraph for the new session."""
    return (f"An earlier session of this project, {named(session)}, is still in this folder.\n"
            f"It handed over at {at} and is idle. Read its handover before you touch anything. Then archive that\n"
            "session, as START-HERE.txt step 1 says, sending it nothing. It does nothing unless Squirrel writes\n"
            "in it: if he does, two sessions are at work here, so tell him.\n\n")
