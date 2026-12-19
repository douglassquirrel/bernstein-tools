"""The jobs a live session runs of its own, from the Mac's process listing (PLAN.md, "`podium` in four linked pages",
Request 94, Settled 220).

A session that looks idle may have a download or a build running that it started in the background: such a run is a shell
the app starts with `-c source ...snapshot-...` below the session's process. The session's mail watch (`lobster-mail wait`)
is one of them and is no job, nor are the app's own helpers (a `sh -c exec 3<&0` that runs git, say). Everything here only
reads what `serverwaits.read` printed: no second `ps`.
"""

import re

from bernstein import serverwaits

SNAPSHOT = re.compile(r"(?:^|/)snapshot-[A-Za-z0-9_.-]+\.sh$")


def job_shell(command):
    """Whether a command line is a shell the app started for a run: `-c`, then `source` and a snapshot file."""
    words = command.split()
    return (len(words) > 3 and "-c" in words and words.index("-c") + 2 < len(words)
            and words[words.index("-c") + 1] == "source" and SNAPSHOT.search(words[words.index("-c") + 2]) is not None)


def mail_watch(command):
    """Whether a command line is `lobster-mail wait`."""
    words = command.split()
    at = serverwaits.program(words, "lobster-mail")
    return at is not None and "wait" in words[at + 1:]


def of(text, pid):
    """{"count", "seconds"} for the jobs of the session whose process number is pid: how many shells of that kind descend
    from it without a mail watch in them and not inside another such job, and how long the oldest has run (None when
    there is none, or its time cannot be told). None when the session has no process number."""
    if not isinstance(pid, int) or isinstance(pid, bool):
        return None
    processes = serverwaits.table(text)
    watching = {up for number, (_parent, _secs, command) in processes.items() if mail_watch(command)
                for up in serverwaits.ancestors(number, processes)}
    jobs = []
    for number, (_parent, secs, command) in processes.items():
        if not job_shell(command) or number in watching:
            continue
        above = serverwaits.ancestors(number, processes)
        if pid not in above:
            continue
        inside = above[:above.index(pid)]
        if any(job_shell(processes[up][2]) for up in inside if up in processes):
            continue
        jobs.append(secs)
    known = [secs for secs in jobs if secs is not None]
    return {"count": len(jobs), "seconds": max(known) if known else None}
