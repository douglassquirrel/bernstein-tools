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


def keeps_warm(command):
    """Whether a command line is lobster-tools' keep-warm, which every session leaves running to keep its prompt cache."""
    return serverwaits.program(command.split()[:2], "keep-warm") is not None


def keep_warm(job):
    """Whether a job of jobs_of's does nothing but keep the session's prompt cache warm, or that and watch its mail."""
    return job["waits"]


def nothing_but(waiting, tree, above):
    """Whether a job runs nothing but these programs of its tree: every other one there was started by one of them, or waits for one to end."""
    return bool(waiting) and all(one in waiting or any(up in waiting for up in above[one]) or any(one in above[program] for program in waiting)
                                 for one in tree)


def jobs_of(text, pid):
    """The jobs of the session whose process number is pid, by process number: [{"pid", "seconds", "command", "tree": [process numbers of
    the job's shell and every program under it], "commands": {process number: command line}, "waits": see keep_warm}]. A job is a shell of that
    kind that descends from the session, runs more than a mail watch and is not inside another such job. [] when the session has no process number."""
    if not isinstance(pid, int) or isinstance(pid, bool):
        return []
    processes = serverwaits.table(text)
    above = {number: serverwaits.ancestors(number, processes) for number in processes}
    jobs = []
    for number, (_parent, secs, command) in sorted(processes.items()):
        if not job_shell(command) or pid not in above[number]:
            continue
        inside = above[number][:above[number].index(pid)]
        if any(job_shell(processes[up][2]) for up in inside if up in processes):
            continue
        tree = [number] + [other for other in sorted(processes) if number in above[other]]
        commands = {member: processes[member][2] for member in tree}
        watches = [member for member in tree if mail_watch(commands[member])]
        if nothing_but(watches, tree, above):
            continue
        waiting = watches + [member for member in tree if keeps_warm(commands[member])]
        jobs.append({"pid": number, "seconds": secs, "command": command, "tree": tree, "commands": commands, "waits": nothing_but(waiting, tree, above)})
    return jobs


def any_shell(text, pid):
    """Whether any command that the app started runs under the session whose process number is pid, its mail watch and its keep-warm too."""
    processes = serverwaits.table(text)
    return any(job_shell(command) and pid in serverwaits.ancestors(number, processes) for number, (_parent, _secs, command) in processes.items())


def of(text, pid):
    """{"count", "seconds"} for the jobs of the session whose process number is pid: how many jobs_of finds, and how long the oldest has run (None
    when there is none, or its time cannot be told). None when the session has no process number."""
    if not isinstance(pid, int) or isinstance(pid, bool):
        return None
    jobs = jobs_of(text, pid)
    known = [job["seconds"] for job in jobs if job["seconds"] is not None]
    return {"count": len(jobs), "seconds": max(known) if known else None}
