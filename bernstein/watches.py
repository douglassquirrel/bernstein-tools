"""Which mail watches are running on the Mac for a mailbox, from the process listing (PLAN.md, "`conduct reset` for a
fresh duty whose session is gone", Settled 189).

A watch is a `lobster-mail wait` or `lobster-mail checkin` whose `--as` names the mailbox. `ps` prints each command
line with its words joined by spaces, so the program is found as a word that is `lobster-mail` or ends in
`/lobster-mail`, the verb as the word after it, and the mailbox as the word after `--as` (or in `--as=`). A shell or
anything else naming such a command counts too: a false alarm only makes reset refuse, which is the side to be
wrong on. A watch that names its mailbox only in LOBSTER_MAIL_AS cannot be seen. Everything here only reads.
"""

import re
import subprocess

from bernstein import serverwaits

LIMIT = 5           # seconds: the listing comes at once
PROGRAM = re.compile(r"(?:^|[\s/])lobster-mail\s+(?:wait|checkin)(?=\s|$)")
LINE = re.compile(r"^\s*(\d+)\s+(.*?)\s*$")


def is_watch(command, mailbox):
    """Whether a command line is a watch for this mailbox."""
    program = PROGRAM.search(command)
    return program is not None and re.search(r"(?:^|\s)--as(?:\s+|=)" + re.escape(mailbox) + r"(?=\s|$)", command[program.end():]) is not None


def found(text, mailbox):
    """[(process number, command line)] of the watches for this mailbox in what `ps -axo pid=,command=` printed."""
    lines = [m for m in map(LINE.match, text.splitlines()) if m]
    return [(int(m.group(1)), m.group(2)) for m in lines if is_watch(m.group(2), mailbox)]


def own(text, mailbox, pids):
    """Whether a watch for this mailbox descends from one of these sessions' processes, in what `ps -axo pid=,ppid=,etime=,command=` printed
    (serverwaits.read): one that an earlier session left running wakes nobody (Request 137). Where a session's process number is not known (None),
    any watch for the mailbox counts."""
    processes = serverwaits.table(text)
    running = [pid for pid, (_parent, _seconds, command) in processes.items() if is_watch(command, mailbox)]
    return any(None in pids or set(pids) & set(serverwaits.ancestors(pid, processes)) for pid in running)


def read(command, env, run=subprocess.run, limit=LIMIT):
    """(what the process listing printed, None), or (None, why it could not be read). The command is run once,
    with `-axo pid=,command=`, and given `limit` seconds."""
    asked = f"{command} -axo pid=,command="
    try:
        done = run([command, "-axo", "pid=,command="], env=env, capture_output=True, text=True, check=False,
                   timeout=limit, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return None, f"{command} was not found"
    except OSError as why:
        return None, f"{command} could not be run ({why.strerror})"
    except subprocess.TimeoutExpired:
        return None, f"{asked} gave no answer in {limit} seconds"
    except UnicodeDecodeError:
        return None, f"{asked} printed what is not text"
    if done.returncode != 0:
        return None, f"{asked} failed (exit {done.returncode})"
    return done.stdout, None
