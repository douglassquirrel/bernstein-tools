"""Waits on the card or the server, from the Mac's own process listing (PLAN.md, "Waits on the card or the server, step 1",
Settled 191).

server-tools' commands that wait while a job runs on the server's card, or on the server itself, are told by the words
of their command lines, as `ps` joins them with spaces: a program is a word that is its name or ends in `/` and its name.
A wait belongs to a project when it descends from a session alive in the project's folder, or names the project with
`--who`. Everything here only reads: one `ps`, no network, no server-tools command.
"""

import datetime
import re
import subprocess

LIMIT = 5           # seconds: the listing comes at once
FIELDS = "pid=,ppid=,etime=,command="
LINE = re.compile(r"^\s*(\d+)\s+(\d+)\s+(\S+)\s+(.*?)\s*$")
ETIME = re.compile(r"^(?:(?:(\d+)-)?(\d+):)?(\d+):(\d+)$")
CARD_OPTIONS = ("--settings", "--server")       # server-card's own, each with a value, before the verb


def program(words, name):
    """Where the program of that name is among the words, or None."""
    return next((i for i, word in enumerate(words) if word == name or word.endswith("/" + name)), None)


def who_of(words):
    """The name given with --who NAME or --who=NAME, or None."""
    for i, word in enumerate(words):
        if word == "--who" and i + 1 < len(words):
            return words[i + 1]
        if word.startswith("--who="):
            return word[len("--who="):]
    return None


def number(word):
    return int(word) if word is not None and word.isdigit() else None


def card_verb(words):
    """server-card's verb and what follows it: the first word that is not one of its options or an option's value."""
    i = 0
    while i < len(words):
        word = words[i]
        if word in CARD_OPTIONS:
            i += 2
        elif any(word.startswith(option + "=") for option in CARD_OPTIONS):
            i += 1
        else:
            return word, words[i + 1:]
    return None, []


def kind(command):
    """What a command line waits on: {"what": "card" or "server", "job": N or None, "tool", "who"}, or None when it is
    not one of server-tools' waiting commands."""
    words = command.split()
    at = program(words, "server-card")
    if at is not None:
        verb, rest = card_verb(words[at + 1:])
        if verb == "wait":
            return wait("card", number(rest[0] if rest else None), "server-card wait", rest)
        if verb == "run" or (verb == "reserve" and "--wait" in rest):
            return wait("card", None, f"server-card {verb}", rest)
        return None
    at = program(words, "after-job")
    if at is not None:
        rest = " ".join(words[at + 1:]).replace("--card-job=", "--card-job ").split()
        if "--card-job" in rest:
            given = rest.index("--card-job") + 1
            return wait("card", number(rest[given] if given < len(rest) else None), "after-job", rest)
        return wait("server", None, "after-job", rest)
    for name in ("server-run", "server-copy"):
        at = program(words, name)
        if at is not None:
            return wait("server", None, name, words[at + 1:])
    return None


def wait(what, job, tool, rest):
    return {"what": what, "job": job, "tool": tool, "who": who_of(rest)}


def seconds(etime):
    """`ps`'s elapsed time, [[dd-]hh:]mm:ss, in seconds; None when it is not one."""
    m = ETIME.match(etime)
    if not m:
        return None
    days, hours, minutes, secs = (int(part) if part else 0 for part in m.groups())
    return ((days * 24 + hours) * 60 + minutes) * 60 + secs


def table(text):
    """{pid: (ppid, seconds or None, command)} from what `ps -axo pid=,ppid=,etime=,command=` printed."""
    found = {}
    for line in text.splitlines():
        m = LINE.match(line)
        if m:
            found[int(m.group(1))] = (int(m.group(2)), seconds(m.group(3)), m.group(4))
    return found


def ancestors(pid, processes):
    """The processes a process descends from, nearest first; a loop in the numbers ends the walk."""
    seen, chain = {pid}, []
    parent = processes[pid][0]
    while parent in processes and parent not in seen:
        chain.append(parent)
        seen.add(parent)
        parent = processes[parent][0]
    if parent not in seen:
        chain.append(parent)        # the last one, not itself listed (launchd's parent, 0, say)
    return chain


def find(text, sessions, names, now):
    """{mailbox: [its waits]} for every wait that belongs to a project: one descended from a session of that mailbox's
    (sessions: {mailbox: the sessions' process numbers}) or naming one of names with --who. A wait inside another is
    counted once, as the outer one. Each wait: {"what", "job", "tool", "pid", "since"}, since as a UTC stamp."""
    processes = table(text)
    waits = {pid: kind(command) for pid, (_parent, _secs, command) in processes.items()}
    owner_of = {pid: mailbox for mailbox, pids in sessions.items() for pid in pids}
    found = {}
    for pid, wait_ in waits.items():
        if wait_ is None:
            continue
        above = ancestors(pid, processes)
        if any(waits.get(up) for up in above):
            continue
        mailbox = next((owner_of[up] for up in above if up in owner_of), None)
        if mailbox is None and wait_["who"] in names:
            mailbox = wait_["who"]
        if mailbox is None:
            continue
        secs = processes[pid][1]
        since = None if secs is None else f"{now - datetime.timedelta(seconds=secs):%Y-%m-%dT%H:%M:%SZ}"
        found.setdefault(mailbox, []).append({"what": wait_["what"], "job": wait_["job"], "tool": wait_["tool"],
                                              "pid": pid, "since": since})
    return found


def read(command, env, run=subprocess.run, limit=LIMIT):
    """(what the process listing printed, None), or (None, why it could not be read)."""
    asked = f"{command} -axo {FIELDS}"
    try:
        done = run([command, "-axo", FIELDS], env=env, capture_output=True, text=True, check=False, timeout=limit,
                   stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return None, f"{command} was not found"
    except OSError as why:
        return None, f"{command} could not be run ({why.strerror})"
    except subprocess.TimeoutExpired:
        return None, f"{asked} gave no answer in {limit} seconds"
    if done.returncode != 0:
        return None, f"{asked} failed (exit {done.returncode})"
    return done.stdout, None
