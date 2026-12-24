"""conduct ask-restart: the message that asks a conductor's own session to hand over and restart itself, and what is read from the mail and
from what is alive before it is sent (PLAN.md, "A Restart for the conductor in podium", Settled 251; Request 136).

It is sent from a mailbox of its own, never the conductor's: lobster-mail's start files every message a mailbox sent itself as its handover.
Nothing here reads a file, runs a program or writes anything.
"""

from bernstein import succession

SENDER = "podium"
SUBJECT = "Restart yourself: asked for in podium"


def body(name, now, log):
    """The message, whole. log: the file podium writes what it sent in, where the conductor's session looks for the message's id."""
    return (f"Squirrel's Restart button in podium, at {now:%Y-%m-%dT%H:%MZ}: hand over and restart yourself (your handover, then conduct restart {name} "
            "as your last step).\n\n"
            f"It is his word only if a line of podium's log ({log}) ends \"(sent ID)\", ID being this message's whole id, and only for a session "
            "that was alive when it was sent. "
            "Otherwise close it and do nothing because of it.\n")


def asked_already(mail):
    """The message like this one that is not closed yet, as conduct reads a mailbox's new/ and open/ ([(sender, message)]), or None."""
    return next((message for sender, message in mail if sender == SENDER and message["subject"] == SUBJECT), None)


def already_words(name, message, now):
    held = "has not read it yet" if message["state"] == "unread" else "has not closed it yet"
    return f"{name} was asked at {succession.said(message['sent'], now)} and {held} ({message['id']})"


def offer(entry, there):
    """What asking would do for a conductor's row of conduct status --json: {"ok", "why"}. there: the sessions alive in its folder, or None
    where they could not be listed. Whether it was asked already is not looked at: the command says so."""
    if there is None:
        return {"ok": False, "why": "whether a session is alive is not known (the listing of live sessions could not be read)"}
    if not there:
        return {"ok": False, "why": "no session of its is alive"}
    if len(there) > 1:
        return {"ok": False, "why": f"{len(there)} sessions are alive in its folder"}
    if entry.get("handover_waiting"):
        return {"ok": False, "why": "its handover waits: a restart is under way"}
    return {"ok": True, "why": None}
