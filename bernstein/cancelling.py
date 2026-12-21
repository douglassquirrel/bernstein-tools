"""conduct cancel: what it reads and does besides the mail (PLAN.md, Settled 238, open question 168; Request 116, part 1).

`running` finds, in the process listing, the `conduct stop` and `conduct restart` of one project; `newest_stop` finds the Stop that
bernstein sent a project in the last hour; `end` ends a process with SIGTERM and waits a few seconds for it to go; `withdrawal` is the
fixed notice. Nothing here writes anything but the signal.
"""

import datetime
import os
import signal

HOUR = datetime.timedelta(hours=1)
SUBJECT = "Stop withdrawn: carry on"
STOP_SUBJECT = "Stop: hand over"
VERBS = ("stop", "restart")
WAIT = 3                    # seconds the process is given to go after SIGTERM
STAMP = "%Y-%m-%dT%H:%M:%SZ"


def running(text, name):
    """[(process number, verb)] for the lines of `ps -axo pid=,command=` that are `conduct stop` or `conduct restart` for this project: a
    word that is `conduct` or ends in `/conduct`, then the verb, and the project as a word of its own after them, never with --all.
    A project of a longer or shorter name, another verb and a command that only mentions the words are not found."""
    found = []
    for line in text.splitlines():
        parts = line.split(None, 1)
        if len(parts) != 2 or not parts[0].isdigit():
            continue
        words = parts[1].split()
        for i, word in enumerate(words[:-1]):
            if word == "conduct" or word.endswith("/conduct"):
                rest = words[i + 2:]
                if words[i + 1] in VERBS and name in rest:
                    found.append((int(parts[0]), words[i + 1]))
                break
    return found


def newest_stop(mail, now):
    """(id, when) of the newest Stop from bernstein in this mail ([(sender, message)], as conduct reads a mailbox's new/ and open/) sent
    in the hour before now, or None. A message with a time that cannot be read, or from later than now, is not counted."""
    best = None
    for sender, message in mail:
        if sender != "bernstein" or not message["subject"].startswith(STOP_SUBJECT):
            continue
        try:
            sent = datetime.datetime.strptime(message["sent"], STAMP).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
        if now - HOUR <= sent <= now and (best is None or sent > best[1]):
            best = (message["id"], sent)
    return best


def withdrawn(mail, stop):
    """The id of the notice from bernstein that already takes this Stop back (sent at or after it), or None."""
    for sender, message in mail:
        if sender != "bernstein" or message["subject"] != SUBJECT:
            continue
        try:
            sent = datetime.datetime.strptime(message["sent"], STAMP).replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
        if sent >= stop[1]:
            return message["id"]
    return None


def withdrawal(stop):
    """The body of the notice that takes a Stop back; stop is what newest_stop gave."""
    return (f"The Stop of {stop[1]:%H:%M}Z ({stop[0]}) is withdrawn at Squirrel's word: do not hand over because of it; carry on as "
            "before it came; close both with `done`; keep your timer and your mail watch.\n")


def end(pid, sleep, wait=WAIT):
    """None once the process is gone: it is sent SIGTERM and looked at once a second for `wait` seconds. Otherwise the words that say why
    not, to follow the process in a sentence: that it is still there, or could not be signalled."""
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return None
    except OSError as why:
        return f"could not be signalled ({why.strerror})"
    for step in range(wait + 1):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return None
        except OSError:
            pass
        if step < wait:
            sleep(1)
    return f"was sent SIGTERM and is still there after {wait} seconds"
