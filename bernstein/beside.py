"""conduct start --beside (PLAN.md, Request 139): whether a project's next session may be opened while its old one is still alive in the folder,
and what is said of it. An overlap is safe only where the old session does nothing by itself any more: it has handed over, holds no duty, and
nothing of its own will wake it. Only decisions and words live here: conduct.py reads and acts."""

import json

from bernstein import succession

ARCHIVE = "archive_session"        # the end of the app's archive tool's name, whatever server it is given under
UNDONE = "nothing was sent or opened"
WHY_LIMIT = 300                    # characters of the reason given with --keep-old
STAYS = "do not archive it and do not write to it. This stands over\nSTART-HERE.txt step 1, which says to archive it."


def named(session):
    return "a session with no name" if session["name"] is None else json.dumps(session["name"], ensure_ascii=False)


def plural(n, one, many):
    return f"{n} {one if n == 1 else many}"


def if_it_died(session):
    """What to do where the helper agent that holds the next session up died without a word: nothing else ever says that it has ended. "" for a session in
    the background, which the app does not show."""
    if session["kind"] != "interactive":
        return ""
    ident = f" (id {session['id']})," if session["id"] else ","
    return f"; one that died without a word never ends: if so, archive the old session, {named(session)}{ident} in the app, then run this again"


def of_its_own(session, work):
    """Why what an idle session runs of its own would wake it, or None. work: {"jobs", "watching", "helpers"}, or None where it is not known."""
    if work is None:
        return "whether it has commands of its own running is not known"
    if work["jobs"]:
        return f"it has {plural(work['jobs'], 'command', 'commands')} of its own still running, whose end wakes it"
    if work["watching"]:
        return "it is still watching its mail, and new mail wakes it"
    if work["helpers"]:
        return f"it has {plural(work['helpers'], 'helper agent', 'helper agents')} still at work, whose end wakes it{if_it_died(session)}"
    return None


def at_a_card(tool):
    """Why the card a session waits at would set it working again once Squirrel answers it, or None: at its archive card it only goes."""
    if tool is None:
        return "it waits at a card that is not known to be its archive card"
    if tool.endswith(ARCHIVE):
        return None
    return f"it waits at a card that is not its archive card ({tool}), and goes on with its work once that is answered"


def opened_since(session, mail, project):
    """Whether a session is known to have started after the newest handover that waits, which is then an earlier session's. mail: the mailbox's new
    messages."""
    began = succession.started_at(session)
    return began is not None and succession.handover(mail, project, began)[0] is None and succession.handover(mail, project, None)[0] is not None


def not_over(session, mail, project):
    """Why a session is not known to be the one that left the newest handover waiting, or None. mail: the mailbox's new messages."""
    if succession.handover(mail, project, None) == (None, None):
        return "no handover of its own waits in its mailbox"
    if succession.started_at(session) is None:
        return "when it started is not known, so it may be the new one"
    if opened_since(session, mail, project):
        return "it started after the newest handover, so it is the new one"
    return None


def at_work(session, work, tool):
    """Why a session is still at work, or may be, or None: busy, something of its own that will wake it, or a card that is not its archive card.
    work is as of_its_own takes it; tool, what the card it waits at asks for."""
    if session["status"] == "busy":
        return "it is busy"
    if session["status"] not in ("idle", "waiting"):
        return "what it is doing is not known"
    return of_its_own(session, work) or (at_a_card(tool) if session["status"] == "waiting" else None)


def refusal(session, mail, project, work, tool):
    """Why the next session may not be opened beside this one, or None."""
    if session["kind"] != "interactive":
        return "it is not one opened in the app"
    return not_over(session, mail, project) or at_work(session, work, tool)


def handed_over_at(session, mail, project, today):
    """When it handed over, in words."""
    return succession.said(succession.handover(mail, project, succession.started_at(session))[0]["date"], today)


def why_refusal(why):
    """Why the reason given with --keep-old cannot be used, or None: it becomes a line of the Start message."""
    if not why.strip():
        return "the reason for --keep-old is empty"
    if len(why.splitlines()) > 1:
        return "the reason for --keep-old must be one line"
    return f"the reason for --keep-old is longer than {WHY_LIMIT} characters" if len(why.strip()) > WHY_LIMIT else None


def out_line(session, at, keep=None):
    """What conduct start says of the old session. keep: why it stays open, or None where the new session is to archive it."""
    told = "archive it." if keep is None else f"leave it open: {keep}"
    return (f"Its old session, {named(session)}, is still in the folder: it handed over at {at}. Opening the next one beside it: the old one "
            f"does nothing unless Squirrel writes in it, and the new one is told to {told}\n")


def message(session, at, keep=None):
    """The Start message's paragraph for the new session. keep: why the old one stays open, or None where it is to be archived."""
    if keep is not None:
        return (f"An earlier session of this project, {named(session)}, is still in this folder.\n"
                f"It handed over at {at} and is idle. Read its handover before you touch anything. That session\n"
                f"stays open: {STAYS}\nWhy it stays open: {keep}\n"
                "It does nothing unless Squirrel writes in it: if he does, two sessions are at work here, so tell him.\n\n")
    return (f"An earlier session of this project, {named(session)}, is still in this folder.\n"
            f"It handed over at {at} and is idle. Read its handover before you touch anything. Then archive that\n"
            "session, as START-HERE.txt step 1 says, sending it nothing. It does nothing unless Squirrel writes\n"
            "in it: if he does, two sessions are at work here, so tell him.\n\n")


def message_of_none_alive(keep):
    """The paragraph where --keep-old was given and no old session is alive: one that the app has put to sleep is still in his list, and would be
    archived as START-HERE.txt says."""
    return (f"If an earlier session of this project is still in Squirrel's list, it stays there: {STAYS}\n"
            f"Why it stays: {keep}\n\n")
