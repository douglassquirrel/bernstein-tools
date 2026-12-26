"""conduct start and conduct restart with --no-form: whether the app's own tool start_session can take the place of the form, what the session
that runs conduct is to pass to it, and the note that a Start was left to it.

PLAN.md (Request 149) is the specification. What is passed is the project's own: the model and effort of its lobster.conf and the permission mode
it runs in, never what the caller happens to have. The tool starts nothing above the caller's own (a higher model it ignores without a word), so
where one of the three is higher, or is not known, the answer is the form. Doubt about the mode never raises it. The app's records are only read.
"""

import contextlib
import json
import os

from bernstein import keeping, live, succession
from bernstein.ranks import MODELS, rank
from bernstein.settings import EFFORTS

PERMISSION_MODES = ("plan", "default", "acceptEdits", "auto", "bypassPermissions")      # lowest first, in the app's own order and words
NEVER_ASKS = "bypassPermissions"
UNKNOWN = "its usual permission mode is not known: "
# The tool refuses a background of fewer than 80 characters.
BACKGROUND = ("This is the next session of {}, one of the lobster projects, started by its conductor. What it is to do is in its own folder and its "
              "mailbox: START-HERE.txt says how to begin, and the Start message waits to be read.")
NOT_STARTED = "NOT STARTED YET: call start_session now with the values above.\n"


class NotKnown(Exception):
    """Why something that has to be known before a session may be started cannot be told."""


def place(value, order):
    """Where a word stands in its order, lowest first; None where it is not exactly one of them."""
    return order.index(value) if isinstance(value, str) and value in order else None


def shown(value):
    return json.dumps(value, ensure_ascii=False)


def listed(words):
    return ", ".join(words[:-1]) + " and " + words[-1]


def active(record):
    """When a record's session was last active, or None where it does not say."""
    last = record.get("lastActivityAt")
    return last if type(last) is int else None


def newest(records, untold):
    """The record of the session that was active last, or None where there is none. NotKnown, with these words, where there are several and one does
    not say when."""
    if len(records) > 1 and any(active(record) is None for record in records):
        raise NotKnown(untold)
    return max(records, key=active, default=None)


def mode_in(record, whose):
    mode = record.get("permissionMode")
    if place(mode, PERMISSION_MODES) is None:
        raise NotKnown(f"{UNKNOWN}the app's record of {whose} says {shown(mode)}")
    return mode


def mode_replaced(records, ids):
    """The permission mode of the sessions that the next one replaces, by their ids: the lowest, where there are several."""
    modes = []
    for ident in ids:
        record = newest([r for r in records if r.get("cliSessionId") == ident],
                        f"{UNKNOWN}the app has more than one record of the session that is replaced, and which is the newest is not known")
        if record is None:
            raise NotKnown(f"{UNKNOWN}the app has no record of the session that is replaced")
        modes.append(mode_in(record, "the session that is replaced"))
    return min(modes, key=PERMISSION_MODES.index)


def mode_of_last(records, unread, folder, begins):
    """The permission mode of the newest session in a project's folder that is titled as conduct start titles one. Any other session there (but a
    scheduled run) can only cast doubt on it: one as new or newer, in a lower mode or one not known."""
    real = os.path.realpath(folder)
    there = [r for r in records if not r.get("scheduledTaskId") and isinstance(r.get("cwd"), str) and os.path.realpath(r["cwd"]) == real]
    last = newest([r for r in there if isinstance(r.get("title"), str) and r["title"].startswith(begins)],
                  f"{UNKNOWN}one of the app's records of its sessions does not say when it was last active, so which was the last is not known")
    if last is None:
        raise NotKnown(f'{UNKNOWN}the app has no record of a session titled "{begins}..." in its folder')
    mode = mode_in(last, "its last session")
    if unread:
        raise NotKnown(f"{UNKNOWN}a record in the app's store cannot be read, and it may be that of a newer session")
    for other in there:
        older = None not in (active(other), active(last)) and active(other) < active(last)
        its = place(other.get("permissionMode"), PERMISSION_MODES)
        if not older and (its is None or its < place(mode, PERMISSION_MODES)):
            raise NotKnown(f'{UNKNOWN}its last session titled "{begins}..." ran in {shown(mode)}, and another in its folder, as new or newer, in '
                           f"{shown(other.get('permissionMode'))}")
    return mode


def to_pass(project, store, ident, begins, replaced=()):
    """({model, effort, permission_mode}, None) for start_session, or (None, why the form is opened in its place). ident: the id of the session that
    runs conduct; begins: how the title of the project's own sessions begins; replaced: the ids of the old sessions whose place the next one takes."""
    try:
        return checked(project, store, ident, begins, replaced), None
    except NotKnown as why:
        return None, str(why)


def checked(project, store, ident, begins, replaced):
    if project.session != "code":
        raise NotKnown(f"{project.name} runs in Claude Cowork, and start_session opens Claude Code sessions only")
    if not ident:
        raise NotKnown("this run is in no Claude Code session (it has no CLAUDE_CODE_SESSION_ID), and only a session can call start_session")
    for key, value, order in (("MODEL", project.model, MODELS), ("EFFORT", project.effort, EFFORTS)):
        if place(value, order) is None:         # exactly: the project's own session can write this file, and what it says is passed on
            raise NotKnown(f"its lobster.conf says {key}={shown(value)}, which is none of {listed(order)}")
    every = list(live.every_record(store))
    records = [record for record in every if record is not None]
    caller = newest([r for r in records if r.get("cliSessionId") == ident],
                    "the app has more than one record of the session that runs this, and which is the newest is not known")
    if caller is None:
        raise NotKnown("the app has no record of the session that runs this, so what it may start is not known")
    mode = mode_replaced(records, replaced) if replaced else mode_of_last(records, len(records) < len(every), project.folder, begins)
    if mode == NEVER_ASKS:
        raise NotKnown(f"its last session ran in the permission mode {mode}, which never asks and is not passed on")
    model = caller.get("model")
    for what, asked, own, highest, order in (
            ("model", project.model, model, rank(model, MODELS) if isinstance(model, str) else None, MODELS),
            ("effort", project.effort, caller.get("effort"), place(caller.get("effort"), EFFORTS), EFFORTS),
            ("permission mode", mode, caller.get("permissionMode"), place(caller.get("permissionMode"), PERMISSION_MODES), PERMISSION_MODES)):
        if highest is None:
            raise NotKnown(f"the {what} of the session that runs this is not known from the app's record of it")
        if place(asked, order) > highest:
            raise NotKnown(f"its {what}, {asked}, is above that of the session that runs this ({own})")
    return {"model": project.model, "effort": project.effort, "permission_mode": mode}


def lines(project, title, prompt, passed, link):
    """What is printed for start_session: the form's link for a refusal, then each value on its line, and what goes with them."""
    values = {"cwd": project.folder, "use_worktree": "false", "title": title, "prompt": prompt, "background": BACKGROUND.format(project.name), **passed}
    return ("Only if start_session refuses, open the form in its place with this link, for Squirrel to send, never both; a card it shows is his to "
            f"press:\n  {link}\nFor start_session, each value as it stands:\n"
            + "".join(f"  {name}: {value}\n" for name, value in values.items())
            + ("The model is the word in its lobster.conf: pass the full id of the newest model of that name. " if passed["model"] in MODELS else "")
            + "The permission mode is that of its last session. initiation says who asked for this start, which is not known here. Then detach_session with the id it gives.\n")


def note_of(starts, name):
    return os.path.join(starts, name + ".left")


def note(starts, name, now):
    """Keep that the Start about to be sent to a project is left to start_session, so that nobody is given its form as well."""
    keeping.write_whole(note_of(starts, name), f"{now:{succession.STAMP}}\n")


def forget(starts, name):
    """The Start about to be sent has a form of its own."""
    with contextlib.suppress(FileNotFoundError):
        os.unlink(note_of(starts, name))


def left(starts, name, sent):
    """Whether the Start sent to a project at this time, the newest that waits there, was left to start_session. A note that cannot be read counts:
    a form too many is two sessions in one folder."""
    try:
        with open(note_of(starts, name), encoding="utf-8") as f:
            noted = succession.when(f.read().strip())
    except FileNotFoundError:
        return False
    except (OSError, ValueError):
        noted = None
    return noted is None or noted <= sent
