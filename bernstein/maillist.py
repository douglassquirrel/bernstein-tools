"""What `lobster-mail list --json` and `check --json` say of a mailbox, read in one place.

What somebody put in the folder by hand is a message too, and is listed with no sender; what of that cannot be read (a folder, say) is listed as
such, and nobody can claim it. Neither may cost a command the rest of the list.
"""

NO_SENDER = "no sender"             # no mailbox's name: those have no spaces


def is_message(m):
    return (isinstance(m, dict) and all(isinstance(m.get(key), str) for key in ("id", "subject", "date"))
            and "from" in m and (m["from"] is None or isinstance(m["from"], str)))


def message(m):
    unreadable = m.get("unreadable") is True
    return {"id": m["id"], "from": NO_SENDER if m["from"] is None else m["from"], "date": m["date"], "urgent": m.get("urgent") is True,
            "subject": f"{m['id']} {m['subject']}" if unreadable else m["subject"],         # lobster-mail's words there leave its name out
            "unreadable": unreadable}


def read(listed):
    """[{"id", "from", "subject", "date", "urgent", "unreadable"}] in the list's order, "from" NO_SENDER where there is none. ValueError where it is
    not a list of messages as lobster-mail prints one."""
    if not (isinstance(listed, list) and all(is_message(m) for m in listed)):
        raise ValueError("not what lobster-mail lists")
    return [message(m) for m in listed]
