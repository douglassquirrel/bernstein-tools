"""The rented server's state and its card's queue, for podium, with no AWS key (PLAN.md, "The server's state and the
card's queue, steps 2 and 3", Settled 192 to 194).

Two of server-tools' commands are run, and nothing else of it: `server-up --json` (does the server answer over ssh) and,
only while it is up, `server-card status --json` (the card's queue). The state `aws-server` last had from AWS is read
from the file it keeps beside the settings file. Each is given SERVER_TOOLS_SETTINGS; nothing is written; a part that
cannot be read gives the reason and never stops the rest.
"""

import datetime
import json
import os
import re
import subprocess

UP_SECONDS = 20                 # server-up gives up within about 10
QUEUE_SECONDS = 45              # server-card status: up to 30 against a server that does not answer (server-tools)
UP_CODES = (0, 140, 141, 142, 143)      # up; not set up (three ways); not answering
PLAIN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def stamp(when):
    return f"{when:%Y-%m-%dT%H:%M:%SZ}"


def from_epoch(value):
    """card's seconds since 1970 as a UTC stamp, or None when it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return stamp(datetime.datetime.fromtimestamp(value, datetime.timezone.utc))
    except (OverflowError, OSError, ValueError):
        return None


def ask(tools, name, args, settings, env, run, limit, fine):
    """(what the command printed, None) or (None, why), for one of server-tools' commands."""
    program = os.path.join(tools, name)
    asked = " ".join([name, *args])
    try:
        done = run([program, *args], env=dict(env, SERVER_TOOLS_SETTINGS=settings), capture_output=True, text=True,
                   check=False, timeout=limit, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return None, f"{program} was not found"
    except OSError as why:
        return None, f"{program} could not be run ({why.strerror})"
    except subprocess.TimeoutExpired:
        return None, f"{asked} gave no answer in {limit} seconds"
    if done.returncode not in fine:
        return None, f"{asked} failed (exit {done.returncode})"
    return done.stdout, None


def ask_up(tools, settings, env, run=subprocess.run):
    """(server-up's JSON object, None), or (None, why)."""
    printed, why = ask(tools, "server-up", ["--json"], settings, env, run, UP_SECONDS, UP_CODES)
    if why:
        return None, why
    try:
        found = json.loads(printed)
    except ValueError:
        found = None
    if not isinstance(found, dict) or not isinstance(found.get("state"), str):
        return None, "server-up --json did not print the expected JSON"
    return found, None


def read_state(settings, name):
    """(the state aws-server last had from AWS, as its file holds it, None), or (None, why)."""
    if name is None:
        return None, "server-up named no server"
    if not isinstance(name, str) or not PLAIN.match(name):
        return None, "the server's name is not a plain name"
    path = os.path.join(os.path.dirname(settings), f"aws-server-state-{name}.json")
    try:
        with open(path, encoding="utf-8") as f:
            found = json.load(f)
    except FileNotFoundError:
        return None, f"there is no {path}"
    except OSError as why:
        return None, f"{path} cannot be read ({why.strerror})"
    except ValueError:
        found = None
    if not isinstance(found, dict) or not isinstance(found.get("state"), str):
        return None, f"{path} is not the expected JSON"
    return found, None


def job(entry):
    return {"id": entry.get("id"), "who": entry.get("who"), "name": entry.get("name"),
            "started": from_epoch(entry.get("started"))}


def ask_queue(tools, settings, env, run, up_seconds, now):
    """(the card's queue, None), or (None, why): the job running, those waiting in turn order, the reservation, and,
    when nothing runs or waits, since when the card has been idle (the later of the last job's end and the server's
    start)."""
    printed, why = ask(tools, "server-card", ["status", "--json"], settings, env, run, QUEUE_SECONDS, (0,))
    if why:
        return None, why
    try:
        found = json.loads(printed)
    except ValueError:
        found = None
    if (not isinstance(found, dict) or not isinstance(found.get("waiting"), list)
            or not isinstance(found.get("running"), (dict, type(None)))
            or not all(isinstance(entry, dict) for entry in found["waiting"])):
        return None, "server-card status --json did not print the expected JSON"
    held = found.get("reservation")
    idle = None
    if found["running"] is None and not found["waiting"]:
        times = [entry.get("ended") for entry in found.get("ended") or [] if isinstance(entry, dict)]
        times = [t for t in times if isinstance(t, (int, float)) and not isinstance(t, bool)]
        if isinstance(up_seconds, (int, float)) and not isinstance(up_seconds, bool):
            times.append((now - datetime.timedelta(seconds=up_seconds)).timestamp())
        idle = from_epoch(max(times)) if times else None
    return {"running": job(found["running"]) if found["running"] else None,
            "waiting": [job(entry) for entry in found["waiting"]],
            "reservation": {"who": held.get("who"), "until": from_epoch(held.get("until"))} if isinstance(held, dict)
            else None,
            "idle_since": idle}, None


def look(s, env, now, run=subprocess.run):
    """Everything said of the server at one look: whether it is set up, server-up's answer, the state file, the queue."""
    found = {"set_up": bool(s.get("SERVER_TOOLS") and s.get("SERVER_SETTINGS")), "asked": stamp(now), "up": None,
             "up_why": None, "state": None, "state_why": None, "queue": None, "queue_why": None}
    if not found["set_up"]:
        return found
    tools, settings = s["SERVER_TOOLS"], s["SERVER_SETTINGS"]
    found["up"], found["up_why"] = ask_up(tools, settings, env, run)
    found["state"], found["state_why"] = read_state(settings, (found["up"] or {}).get("server"))
    if found["up"] and found["up"]["state"] == "up":
        found["queue"], found["queue_why"] = ask_queue(tools, settings, env, run, found["up"].get("up_seconds"), now)
    else:
        found["queue_why"] = "the server is not up"
    return found


def places(queue, mailboxes):
    """{mailbox: [{"job", "place"}]}: place 0 for its job running, 1, 2, ... for its jobs waiting; None for every
    mailbox when the queue was not read."""
    if queue is None:
        return {name: None for name in mailboxes}
    order = ([queue["running"]] if queue["running"] else [None]) + queue["waiting"]
    return {name: [{"job": entry["id"], "place": place} for place, entry in enumerate(order)
                   if entry is not None and entry["who"] == name] for name in mailboxes}
