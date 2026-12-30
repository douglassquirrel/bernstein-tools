"""conduct cancel: what it reads and does besides the mail (PLAN.md, Settled 238, open question 168; Request 116, part 1).

`running` finds, in the process listing, the `conduct stop` and `conduct restart` of one project; `newest_stop` finds the Stop that
bernstein sent a project in the last hour; `end` ends a process with SIGTERM and waits a few seconds for it to go; `withdrawal` is the
fixed notice. Nothing here writes anything but the signal.
"""

import datetime
import os
import re
import signal
from collections import namedtuple

HOUR = datetime.timedelta(hours=1)
SUBJECT = "Stop withdrawn: carry on"
STOP_SUBJECT = "Stop: hand over"
HANDOVER_SUBJECT = "Handover"       # how the subject of a handover begins, which a session sends its own mailbox (lobster-mail)
VERBS = ("stop", "restart")
WAIT = 3                    # seconds the process is given to go after SIGTERM
STAMP = "%Y-%m-%dT%H:%M:%SZ"


# A process that is conduct: its own program is `conduct`, or it is Python running a script of that name. `ps` joins the words with spaces, so a path
# with a space in it is taken where it is a whole path (from its first slash, with no option and no second path begun inside it). A shell that runs
# conduct, an editor or another script with such a line behind it is none (gardener's Request 61, F).
WHOLE_PATH = r"/(?:(?! [-/]).)*/"
CONDUCT = re.compile(r"(?:(?:" + WHOLE_PATH + r")?[Pp]ython[\d.]*(?: -(?:[bBdEhiIOqsSuvVx]+|[WX] ?\S+))* (?:" + WHOLE_PATH + r"|\S*/)?|\S*/)?"
                     r"conduct (?P<verb>" + "|".join(VERBS) + r")(?P<rest> .*)?$")
WITH_VALUE = ("--wait", "--brief")      # the flags of those verbs that take the next word


def project_of(rest):
    """The project among a verb's words: the first that is no flag and no flag's value, or None."""
    words = iter(rest.split())
    for word in words:
        if word in WITH_VALUE:
            next(words, None)
        elif not word.startswith("-"):
            return word
    return None


def running(text, name):
    """[(process number, verb)] for the lines of `ps -axo pid=,command=` that are a `conduct stop` or `conduct restart` of this very project
    (CONDUCT, project_of)."""
    found = []
    for line in text.splitlines():
        pid, _, command = line.strip().partition(" ")
        is_conduct = CONDUCT.match(command.strip()) if pid.isdigit() else None
        if is_conduct and project_of(is_conduct["rest"] or "") == name:
            found.append((int(pid), is_conduct["verb"]))
    return found


def running_for_all(text):
    """The process numbers of each `conduct stop --all` in the same listing: it names no project, and is every project's."""
    found = []
    for line in text.splitlines():
        pid, _, command = line.strip().partition(" ")
        is_conduct = CONDUCT.match(command.strip()) if pid.isdigit() else None
        if is_conduct and is_conduct["verb"] == "stop" and "--all" in (is_conduct["rest"] or "").split():
            found.append(int(pid))
    return found


# A Stop that was sent: its id, when, and whether its session has closed it already.
SentStop = namedtuple("SentStop", "id at closed")


def sent_at(message):
    """When a message was sent, or None where its time cannot be read."""
    try:
        return datetime.datetime.strptime(message["sent"], STAMP).replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        return None


def newest_stop(mail, now, name):
    """The newest SentStop from bernstein in this mail ([(sender, message)], as conduct reads the mailbox `name`: unread, claimed and closed) of the
    hour before now, or None. A message with a time that cannot be read, or from later than now, is not counted; nor is a Stop closed by a session
    that has handed over since: it was obeyed, and is none of the next session's."""
    timed = [(sender, message, sent_at(message)) for sender, message in mail]
    handovers = [at for sender, message, at in timed if at and sender == name and message["subject"].startswith(HANDOVER_SUBJECT)]
    stops = [SentStop(message["id"], at, message["state"] == "closed") for sender, message, at in timed
             if at and now - HOUR <= at <= now and sender == "bernstein" and message["subject"].startswith(STOP_SUBJECT)]
    return max((stop for stop in stops if not (stop.closed and any(at >= stop.at for at in handovers))), key=lambda stop: stop.at, default=None)


def withdrawn(mail, stop):
    """The id of the notice from bernstein that already takes this Stop back (sent at or after it), or None."""
    return next((message["id"] for sender, message in mail
                 if sender == "bernstein" and message["subject"] == SUBJECT and sent_at(message) and sent_at(message) >= stop.at), None)


def withdrawal(stop):
    """The body of the notice that takes a Stop back; stop is what newest_stop gave."""
    which, close = (", which you have closed,", "close this") if stop.closed else ("", "close both")
    return (f"The Stop of {stop.at:%H:%M}Z ({stop.id}){which} is withdrawn at Squirrel's word: do not hand over because of it; carry on as "
            f"before it came; {close} with `done`; keep your timer and your mail watch.\n")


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
