"""conduct start and conduct restart with --no-form: whether the app's own tool start_session can take the place of the form, and what the session
that runs conduct is to pass to it.

PLAN.md (Request 149) is the specification. What is passed is the project's own: the model and effort of its lobster.conf and the permission mode
its last session ran in, never what the caller happens to have. The tool starts nothing above the caller's own (a higher model it ignores without
a word), so where one of the three is higher, or is not known, the answer is the form. The app's records are only read.
"""

import json
import os

from bernstein import live
from bernstein.ranks import MODELS, rank
from bernstein.settings import EFFORTS

PERMISSION_MODES = ("plan", "default", "acceptEdits", "auto", "bypassPermissions")      # lowest first, in the app's own order and words
NEVER_ASKS = "bypassPermissions"
# The tool refuses a background of fewer than 80 characters.
BACKGROUND = ("This is the next session of {}, one of the lobster projects, started by its conductor. What it is to do is in its own folder and its "
              "mailbox: START-HERE.txt says how to begin, and the Start message waits to be read.")


def newest(records):
    """The record of the session that was active last, or None where there is none. ValueError where there are several and one does not say when."""
    found = list(records)
    if len(found) > 1 and any(type(record.get("lastActivityAt")) is not int for record in found):
        raise ValueError("which record is the newest is not known")
    return max(found, key=lambda record: record.get("lastActivityAt"), default=None)


def last_session(records, folder, begins):
    """The record of the newest session of a project: in its folder, titled as conduct start titles one, and no scheduled run."""
    real = os.path.realpath(folder)
    return newest(record for record in records if not record.get("scheduledTaskId")
                  and isinstance(record.get("title"), str) and record["title"].startswith(begins)
                  and isinstance(record.get("cwd"), str) and os.path.realpath(record["cwd"]) == real)


def place(value, order):
    """Where a model, an effort or a permission mode stands in its order, lowest first; None where it is none of them."""
    if not isinstance(value, str):
        return None
    return rank(value, order) if order is not PERMISSION_MODES else order.index(value) if value in order else None


def listed(words):
    return ", ".join(words[:-1]) + " and " + words[-1]


def to_pass(project, store, ident, begins):
    """({model, effort, permission_mode}, None) for start_session, or (None, why the form is opened in its place). ident: the id of the session that
    runs conduct; begins: how the title of the project's own sessions begins."""
    if project.session != "code":
        return None, f"{project.name} runs in Claude Cowork, and start_session opens Claude Code sessions only"
    if not ident:
        return None, "this run is in no Claude Code session (it has no CLAUDE_CODE_SESSION_ID), and only a session can call start_session"
    records = list(live.records(store))
    try:
        caller = newest(record for record in records if record["cliSessionId"] == ident)
    except ValueError:
        return None, "the app has more than one record of the session that runs this, and which is the newest is not known"
    if caller is None:
        return None, "the app has no record of the session that runs this, so what it may start is not known"
    for key, value, order in (("MODEL", project.model, MODELS), ("EFFORT", project.effort, EFFORTS)):
        if place(value, order) is None:
            return None, f"its lobster.conf says {key}={value}, which is none of {listed(order)}"
    try:
        last = last_session(records, project.folder, begins)
    except ValueError:
        return None, ("its usual permission mode is not known: one of the app's records of its sessions does not say when it was last active, so "
                      "which was the last is not known")
    if last is None:
        return None, f'its usual permission mode is not known: the app has no record of a session titled "{begins}..." in its folder'
    mode = last.get("permissionMode")
    if place(mode, PERMISSION_MODES) is None:
        return None, f"its usual permission mode is not known: the app's record of its last session says {json.dumps(mode, ensure_ascii=False)}"
    if mode == NEVER_ASKS:
        return None, f"its last session ran in the permission mode {mode}, which never asks and is not passed on"
    for what, asked, own, order in (("model", project.model, caller.get("model"), MODELS), ("effort", project.effort, caller.get("effort"), EFFORTS),
                                    ("permission mode", mode, caller.get("permissionMode"), PERMISSION_MODES)):
        if place(own, order) is None:
            return None, f"the {what} of the session that runs this is not known from the app's record of it"
        if place(asked, order) > place(own, order):
            return None, f"its {what}, {asked}, is above that of the session that runs this ({own})"
    return {"model": project.model, "effort": project.effort, "permission_mode": mode}, None


def lines(project, title, prompt, passed, link):
    """What is printed for start_session: each value on its line, and what to do after it."""
    values = {"cwd": project.folder, "use_worktree": "false", "title": title, "prompt": prompt, "background": BACKGROUND.format(project.name), **passed}
    return "".join(f"  {name}: {value}\n" for name, value in values.items()) + (
        "The model is the word in its lobster.conf: pass the full id of the newest model of that name. The permission mode is that of its last "
        "session.\n"
        "Then detach_session with the id it gives. If it shows a card, that is Squirrel's to press. Only if it refuses, open the form in its place "
        f"with this link, for him to send, never both:\n  {link}\n")
