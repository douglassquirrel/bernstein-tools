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

LIMIT = 5           # seconds: the listing comes at once
PROGRAM = re.compile(r"(?:^|[\s/])lobster-mail\s+(?:wait|checkin)(?=\s|$)")
LINE = re.compile(r"^\s*(\d+)\s+(.*?)\s*$")


def found(text, mailbox):
    """[(process number, command line)] of the watches for this mailbox in what `ps -axo pid=,command=` printed."""
    named = re.compile(r"(?:^|\s)--as(?:\s+|=)" + re.escape(mailbox) + r"(?=\s|$)")
    watches = []
    for line in text.splitlines():
        m = LINE.match(line)
        if m and PROGRAM.search(m.group(2)):
            after = m.group(2)[PROGRAM.search(m.group(2)).end():]
            if named.search(after):
                watches.append((int(m.group(1)), m.group(2)))
    return watches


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
    if done.returncode != 0:
        return None, f"{asked} failed (exit {done.returncode})"
    return done.stdout, None
