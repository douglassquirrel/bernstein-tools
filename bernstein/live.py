"""Which Claude Code sessions are alive on the Mac, from `claude agents --json`.

PLAN.md ("Whether a session is alive") is the specification. A duty's heartbeat says that a mail watch is
running; this says whether the session itself is alive. Everything here only reads: the one command is
`claude agents --json`, which lists the sessions and uses no model. The listing is the `claude` command's
own, not ours: what is missing or not the type expected is "not known" (None), and a listing that cannot
be read at all gives a reason and no sessions, never an error.

A timed run (one of the app's scheduled tasks) is listed like any other session and stays alive long after it has finished; the
app's own record of each session, which is only read, tells it from the project's session (Settled 258).
"""

import datetime
import glob
import json
import os
import subprocess

from bernstein import claude_accounts

LIMIT = 5           # seconds: the listing comes at once, so one that has not come by then is not coming


def started(value):
    """`startedAt` (milliseconds) as lobster-mail's UTC stamp, or None."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    try:
        when = datetime.datetime.fromtimestamp(value / 1000, datetime.timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    return f"{when:%Y-%m-%dT%H:%M:%SZ}"


def words(entry, key):
    """One fact of a listed session that should be text, or None."""
    return entry[key] if isinstance(entry.get(key), str) else None


def sessions(text):
    """{real folder: its sessions, oldest first} from what `claude agents --json` printed. ValueError when
    that is not a JSON array, or one of which no entry has a folder: a later claude may call it something else, and that
    says nothing of who is alive. An entry that is not an object with a folder is passed over beside one that is."""
    listed = json.loads(text)
    if not isinstance(listed, list):
        raise ValueError("not an array")        # noqa: TRY004 (one error for every listing that cannot be read)
    found = {}
    for entry in listed:
        if not isinstance(entry, dict) or not isinstance(entry.get("cwd"), str) or not entry["cwd"]:
            continue
        pid = entry.get("pid")
        found.setdefault(os.path.realpath(entry["cwd"]), []).append({
            "name": words(entry, "name"), "status": words(entry, "status"), "kind": words(entry, "kind"),
            "pid": pid if isinstance(pid, int) and not isinstance(pid, bool) else None,
            "started": started(entry.get("startedAt")), "id": words(entry, "sessionId"),
            "short": words(entry, "id")})      # a background session's: what `claude stop` takes
    if listed and not found:
        raise ValueError("no folder in any entry")
    for there in found.values():
        there.sort(key=lambda session: session["started"] or "")
    return found


def read(command, env, run=subprocess.run, limit=LIMIT):
    """(the sessions by real folder, None), or (None, why the listing could not be read). The command is
    run once, with `agents --json` and nothing else, and given `limit` seconds."""
    asked = f"{command} agents --json"
    try:
        done = run([command, "agents", "--json"], env=env, capture_output=True, text=True, check=False,
                   timeout=limit, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return None, f"{command} was not found"
    except OSError as why:
        return None, f"{command} could not be run ({why.strerror})"
    except subprocess.TimeoutExpired:
        return None, f"{asked} gave no answer in {limit} seconds"
    if done.returncode != 0:
        return None, f"{asked} failed (exit {done.returncode})"
    try:
        return sessions(done.stdout), None
    except ValueError:
        return None, f"{asked} did not print the expected JSON"


def label(session):
    """A session's name for a list of names: with its kind when it is not an interactive one."""
    name = session["name"] if session["name"] is not None else "a session with no name"
    return name if session["kind"] in (None, "interactive") else f"{name} ({session['kind']})"


def there(found, folder):
    """The sessions alive in a project's folder, oldest first: those whose folder is the same real path."""
    return found.get(os.path.realpath(folder), [])


def every_record(store, holding=""):
    """The app's own record of each of its sessions, an object; only those whose text has `holding`. None in the place of one that cannot be read."""
    for path in glob.glob(os.path.join(glob.escape(store), "*", "*", "local_*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if holding not in text:
                continue
            record = json.loads(text)
        except (OSError, ValueError):
            record = None
        yield record if isinstance(record, dict) else None


def records(store, holding=""):
    """Those that can be read and name the session's id."""
    return (record for record in every_record(store, holding) if record and isinstance(record.get("cliSessionId"), str))


def timed(store):
    """The ids of the sessions that a scheduled task started. A session with no record is not taken for a timed one."""
    return {record["cliSessionId"] for record in records(store, '"scheduledTaskId"') if record.get("scheduledTaskId")}


def unrecorded(store, ident):
    """Whether the app keeps records and none is of this session: one that has only just begun, or was not opened in the app."""
    ids = {record["cliSessionId"] for record in records(store)}
    return bool(ids) and ident not in ids


def only(found, ids):
    """The sessions by real folder, only those of these ids."""
    return {folder: [session for session in there if session["id"] in ids] for folder, there in found.items()}


def without(found, ids):
    """The sessions by real folder, those of these ids left out."""
    return {folder: [session for session in there if session["id"] not in ids] for folder, there in found.items()}


def of(found, folder, links=None):
    """What conduct status --json says is alive in a project's folder: the newest interactive session
    there (the newest of any kind, when none is interactive), with how many there are (and each name, when
    more than one), or None when there is none. A background session also has its link, when links (short id: link, as
    background.known gives it) has one, and None when it has not (Request 96)."""
    alive = there(found, folder)
    if not alive:
        return None
    newest = next((session for session in reversed(alive) if session["kind"] == "interactive"), alive[-1])
    said = {"name": newest["name"], "status": newest["status"], "kind": newest["kind"],
            "started": newest["started"], "pid": newest["pid"], "count": len(alive)}
    if len(alive) > 1:
        said["names"] = [label(session) for session in alive]
    said["id"] = newest["id"]
    if newest["kind"] == "background":
        said["link"] = (links or {}).get(newest["short"])
    return {**said, **account_of(newest)}


def account_of(session):
    """{"account": the further Claude account it is on}, or {} for the first, whose sessions say nothing of accounts."""
    return {"account": session["account"]} if session.get("account") else {}


def in_background(row):
    """The session alive in the folder of a row of conduct status when it is a background one, or None."""
    live = row.get("live")
    return live if isinstance(live, dict) and live.get("kind") == "background" else None


def app_record(row):
    """What the desktop app keeps of the row's session ({} where nothing is kept). Beside a background session that is alive it is nearly always an
    earlier session's: it is then given only where it is of the very session that is alive (Request 155)."""
    found, live = row.get("session"), in_background(row)
    if live is None and isinstance(row.get("live"), dict) and row["live"].get("account"):
        live = row["live"]          # the app keeps none of a further account's: its newest record of the folder is of another session
    if not isinstance(found, dict) or (live and (live.get("id") is None or found.get("transcript") != live["id"])):
        return {}
    return found


def elsewhere(found, folders):
    """The sessions alive in none of these folders, oldest first, each with the folder it was opened in:
    what conduct status --json lists beside the mailboxes, so that a session opened in the wrong folder
    can be seen."""
    taken = {os.path.realpath(folder) for folder in folders}
    away = [{"folder": folder, "name": session["name"], "status": session["status"], "kind": session["kind"],
             "started": session["started"], "pid": session["pid"], **account_of(session)}
            for folder, sessions_there in found.items() if folder not in taken for session in sessions_there]
    return sorted(away, key=lambda session: (session["started"] or "", session["folder"]))


def note(state, duty, handover_waiting, count):
    """The sentence where a mailbox's duty and the listing disagree, or None. state is conduct's word for
    the mailbox (quiet: a stale duty at the relaxed pace, which is normal there)."""
    if duty is None:
        said = None if not count else (
            "alive after its handover: not archived" if handover_waiting else "alive, not on duty")
    elif not duty.get("stale"):
        said = None if count else "no session alive, though its duty is fresh: a watch has outlived its session"
    elif not count:
        said = "no session alive: it ended without a handover"
    else:
        said = None if state == "quiet" else "alive, not watching mail"
    if count > 1:
        several = f"{count} sessions alive in its folder"
        said = several if said is None else f"{said}; {several}"
    return said


def astray(there, account):
    """The sentence where a session alive in a project's folder is on another Claude account than the project, or None."""
    wrong = sorted({session.get("account", "") for session in there} - {account})
    if not wrong:
        return None
    return (f"{'its session' if len(there) == 1 else 'one of its sessions'} is on {' and on '.join(claude_accounts.called(name) for name in wrong)}, "
            f"and the project is on {claude_accounts.called(account)}")


def shown(session):
    """One session in brackets: its name as JSON, its status, and its kind when it is not interactive."""
    name = ("a session with no name" if session["name"] is None
            else json.dumps(session["name"], ensure_ascii=False))
    parts = [name, session["status"] if session["status"] is not None else "status not known"]
    if session["kind"] not in (None, "interactive"):
        parts.append(session["kind"])
    if session.get("account"):
        parts.append(f"on {claude_accounts.called(session['account'])}")
    return ", ".join(parts)


def sessions_alive(there):
    """"a session is alive in its folder (...)", or "N sessions are alive in its folder (...)"."""
    return ("a session is alive" if len(there) == 1 else f"{len(there)} sessions are alive") + (
        " in its folder ({})".format("; ".join(shown(session) for session in there)))


def text(alive, said, each):
    """The field in conduct status's text for a project on the Mac: the note, or "alive", or "no session
    alive", and each session alive there in brackets."""
    lead = said or ("alive" if alive else "no session alive")
    return lead + (" ({})".format("; ".join(shown(session) for session in each)) if each else "")
