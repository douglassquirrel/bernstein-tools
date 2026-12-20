"""Remembering the app's account of a real reply while keep-warm turns stand over it (Request 107, PLAN.md question 159).

The app keeps one account only, of the turn that has just ended. A session that asked him something is, half an hour later, answering a
keep-warm prompt with "warm", and the account is then about the "warm": it says nothing of use, and as a `blocked` it would put an idle session
under Needs you. `conduct status --json` therefore passes such an account over (`settle`), and shows in its place the account that was about
the real reply before it, which it saw while that reply was the newest and kept. What is kept is the few fields podium uses, for each session,
in the file the last look at the jobs is kept in (the setting LOOKS, under the key "accounts"), on this Mac only; it goes when its session has
gone from the app's store or a newer real reply has come. The words of the app's accounts hold real work: they are kept nowhere else.
"""

import copy
import json

from bernstein import keeping

FIELDS = ("category", "detail", "needs_action", "asks_user")


def kept_in(path):
    """(the whole file as a dict, the accounts in it that are as written here), both empty when the file is missing, damaged or not a dict."""
    try:
        with open(path, encoding="utf-8") as f:
            whole = json.load(f)
    except (OSError, ValueError):
        return {}, {}
    if not isinstance(whole, dict):
        return {}, {}
    found = whole.get("accounts")
    return whole, {sid: one for sid, one in (found.items() if isinstance(found, dict) else ())
                   if isinstance(sid, str) and shaped(one)}


def shaped(one):
    return (isinstance(one, dict) and isinstance(one.get("for"), str) and isinstance(one.get("category"), str)
            and isinstance(one.get("detail"), str) and isinstance(one.get("needs_action"), str) and isinstance(one.get("asks_user"), bool))


def carry(path, state):
    """The state of the last look at the jobs with the accounts the file holds, so that saving the look never loses them."""
    _whole, found = kept_in(path)
    return dict(state, accounts=found) if found else state


def write(path, whole, found):
    """Keep the accounts beside whatever else the file holds: written whole to a file beside it and moved into place. The problem as
    words, or None."""
    try:
        keeping.write_whole(path, json.dumps(dict(whole, accounts=found)))
    except OSError as why:
        return f"the accounts of the app's turns could not be kept in {path} ({why.strerror})"
    return None


def settle(path, sessions):
    """Pass over, in each session of `sessions` (the `session` of each row of conduct status, or None), an account about a keep-warm turn,
    and keep the account about a real reply. A session's summary is as `conduct.app_sessions` gives it. Changed in place:

    - an account about the newest reply, which is a real one (`passed_over` False, with `real`): kept, and left as it is;
    - an account about the newest reply, which answers a keep-warm prompt (`passed_over` True): replaced by the account kept for the real
      reply, marked `remembered`, when there is one and it is about the newest real reply; otherwise by None (nothing is invented);
    - any other summary, or one not read against its transcript: left as it is, and what is kept for the session is left, unless a newer
      real reply is known.

    What is kept for a session that is not in `sessions` is dropped. Returns the problem as words when the file could not be written, or None.
    A file that is missing, damaged or of another shape is no accounts kept; with nothing to keep, a file with no accounts in it is not written.

    What is kept is read again and changed under the lock (`keeping.locked`, Request 108), so that two runs at once keep each other's accounts.
    A run that has nothing to change takes no lock and makes no file or folder. When another run holds the lock for the whole of the wait, the
    sessions are still settled from what the file holds, nothing is kept and nothing is said: that is no fault. A folder or a lock file that
    cannot be made is.
    """
    if not _decide(path, copy.deepcopy(sessions))[2]:
        _decide(path, sessions)
        return None
    try:
        with keeping.locked(path) as got:
            whole, now, changed = _decide(path, sessions)
            return write(path, whole, now) if got and changed else None
    except OSError as why:
        _decide(path, sessions)
        return f"the accounts of the app's turns could not be kept in {path} ({why.strerror})"


def _decide(path, sessions):
    """What `settle` works out from the file as it is now: (the whole file, the accounts to keep, whether they differ from what is kept).
    The summaries of `sessions` are changed as `settle` says."""
    whole, before = kept_in(path)
    now = {}
    for session in sessions:
        summary = session.get("summary") if isinstance(session, dict) else None
        sid = session.get("id") if isinstance(session, dict) else None
        if not isinstance(sid, str) or not isinstance(summary, dict):
            continue
        old, real = before.get(sid), summary.get("real")
        if old is not None and isinstance(real, str) and old["for"] != real:
            old = None                  # a newer real reply has come, and its own account is not yet written
        if summary.get("newest") is True and summary.get("passed_over") is False and isinstance(real, str):
            now[sid] = dict({"for": real}, **{field: summary[field] for field in FIELDS})
        elif summary.get("newest") is True and summary.get("passed_over") is True:
            if old is not None:
                now[sid] = old
                session["summary"] = dict({field: old[field] for field in FIELDS}, newest=True, passed_over=False, real=old["for"],
                                          remembered=True)
            else:
                session["summary"] = None
        elif old is not None:
            now[sid] = old
    changed = not (whole.get("accounts") == now or (not now and "accounts" not in whole))      # nothing to keep, nothing to forget: no file is made
    return whole, now, changed
