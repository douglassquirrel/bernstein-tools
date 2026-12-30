"""What `lobster-mail list --json` and `check --json` give for what somebody put in a mailbox's folder by hand: no headers, so no sender. Seen from
the real program, 30 December 2026, over an invented mail root with one plain file and one folder in it."""


def stray_file(ident="note", date="2026-10-18T09:00:00Z", box="new"):
    """A plain text file: listed by its file name, and it can be claimed."""
    return {"id": ident, "from": None, "date": date, "subject": f"{ident}.md", "box": box, "path": f"/mail/{ident}.md", "headers": False,
            "urgent": False}


def stray_folder(ident="folder", date="2026-10-18T09:00:00Z", box="new"):
    """A folder, or a file without the right to read it: nobody can claim it, and it wakes no mail watch."""
    return {"id": ident, "from": None, "date": date, "subject": "cannot be read: Is a directory", "box": box, "path": f"/mail/{ident}",
            "headers": False, "urgent": False, "unreadable": True}


BOTH = [stray_file(), stray_folder()]
