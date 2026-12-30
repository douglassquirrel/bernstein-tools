"""Whether the jobs a live session runs of its own are moving (Request 100, PLAN.md "Idle or working in the background", step 1).

A session that uses no tokens is not idle if something under it is doing work: a download, a build. A job being there says little; two looks at
it say a great deal. For each job (the whole tree of programs under one shell the app started) this compares two looks, the processor time of
the programs in it (`ps`) and the network bytes they moved (`nettop`), and calls it moving when either rose by more than a small amount. The
last look is kept in a small file, so that one run has the look before it. In doubt a job counts as working: the first look says nothing either
way (`moving` is None). The mail watch, `sleep`, `caffeinate` and `git` are left out of the figures altogether.

Nothing here writes but `save`, and nothing starts or stops anything: it only reads what `ps` and `nettop` print.
"""

import datetime
import json
import os
import re
import subprocess

from bernstein import accounts, keeping, ownjobs

REFERENCE = 15          # seconds: the figures are for two looks this far apart; longer gaps are scaled down, shorter ones are not scaled up
CPU_TIME = re.compile(r"^(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+(?:\.\d+)?)$")
CPU_LINE = re.compile(r"^\s*(\d+)\s+(\S+)\s*$")
CLOCK = re.compile(r"^\d{1,2}:\d\d:\d\d(?:\.\d+)?$")
LEFT_OUT = ("sleep", "caffeinate", "git")           # never movement, whatever they use
LIMIT = 5           # seconds to wait for `ps` or `nettop`


def stamp(when):
    return f"{when:%Y-%m-%dT%H:%M:%SZ}"


def when_of(text):
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None


def cpu_of(text):
    """{pid: seconds of processor time} from what `ps -axo pid=,time=` printed; a line that is not one is passed over."""
    found = {}
    for line in text.splitlines():
        line_found = CPU_LINE.match(line)
        said = CPU_TIME.match(line_found.group(2)) if line_found else None
        if said:
            days, hours, minutes, seconds = said.groups()
            found[int(line_found.group(1))] = ((int(days or 0) * 24 + int(hours or 0)) * 60 + int(minutes)) * 60 + float(seconds)
    return found


def net_of(text):
    """{pid: bytes in plus bytes out} from what `nettop -P -x -L 1` printed (CSV: time, name.pid, interface, state, bytes_in, bytes_out, ...);
    a line that is not one is passed over."""
    found = {}
    for line in text.splitlines():
        fields = line.split(",")
        if len(fields) < 6 or not CLOCK.match(fields[0]) or "." not in fields[1]:
            continue
        pid = fields[1].rsplit(".", 1)[1]
        if not (pid.isdigit() and fields[4].isdigit() and fields[5].isdigit()):
            continue
        found[int(pid)] = found.get(int(pid), 0) + int(fields[4]) + int(fields[5])
    return found


def shaped(state):
    """The kept look as it is, or None when it is not the shape written (so that it is no look before)."""
    if not (isinstance(state, dict) and when_of(state.get("at")) and isinstance(state.get("procs"), dict)):
        return None
    moved = state.get("moved")
    return dict(state, moved=moved if isinstance(moved, dict) else {})


def left_out(command):
    words = command.split()
    return ownjobs.mail_watch(command) or (bool(words) and os.path.basename(words[0]) in LEFT_OUT)


def stilled(minutes, limits):
    """Whether a job has been still for long enough to be said so (the setting STILL_MINUTES)."""
    return minutes is not None and minutes >= limits["still"]


def step(jobs, cpu, net, state, now, limits):
    """(the verdict for each job, the look to keep). jobs: [{"pid", "tree": [pids], "command", "commands": {pid: command}}]; cpu: {pid: seconds};
    net: {pid: bytes} or None when nettop could not be read; state: the look before, or None; limits: {"cpu": seconds, "bytes", "still": minutes}.
    A verdict: {"pid", "command", "moving" (True, False, or None with no look before), "cpu" and "bytes" (what the job's programs
    did between the looks, scaled to fifteen seconds when the gap is longer; bytes None without nettop), "still_minutes" (whole minutes
    since it last moved, for a job that is not moving now and was seen to)}."""
    before = shaped(state)
    gap = (now - when_of(before["at"])).total_seconds() if before else None
    scale = 1 if gap is None or gap <= REFERENCE else REFERENCE / gap
    short = gap is not None and gap < REFERENCE       # too close to the kept look to see slow movement: it is said again, and kept as it was
    kept = before.get("verdicts") if short and isinstance(before.get("verdicts"), dict) else {}
    report, procs, moved, verdicts = [], {}, {}, {}
    for one in jobs:
        for pid in one["tree"]:
            procs[str(pid)] = {"cmd": one["commands"].get(pid, ""), "cpu": cpu.get(pid, 0.0),
                               "net": None if net is None else net.get(pid, 0)}
        said = {"pid": one["pid"], "command": one["command"], "moving": None, "cpu": None, "bytes": None, "still_minutes": None}
        if before is not None:
            cpu_rose, bytes_rose = 0.0, None if net is None else 0
            for pid in one["tree"]:
                command = one["commands"].get(pid, "")
                if left_out(command):
                    continue
                old = before["procs"].get(str(pid))
                same = isinstance(old, dict) and old.get("cmd") == command
                before_cpu = old.get("cpu") if same and isinstance(old.get("cpu"), (int, float)) else 0.0
                cpu_rose += max(0.0, cpu.get(pid, 0.0) - before_cpu)
                if net is not None:
                    before_net = old.get("net") if same and isinstance(old.get("net"), int) else None
                    if before_net is not None:
                        bytes_rose += max(0, net.get(pid, 0) - before_net)
                    elif not same:
                        bytes_rose += net.get(pid, 0)
            said["cpu"] = cpu_rose * scale
            said["bytes"] = None if bytes_rose is None else int(bytes_rose * scale)
            said["moving"] = round(said["cpu"], 4) >= limits["cpu"] or (said["bytes"] is not None and said["bytes"] >= limits["bytes"])
            first = before["procs"].get(str(one["pid"]))
            if not said["moving"] and gap > REFERENCE and not (isinstance(first, dict) and first.get("cmd") == one["commands"].get(one["pid"], "")):
                said["moving"] = None          # begun since that look: what it did in its own short time was spread over the whole gap
            again = kept.get(str(one["pid"]))
            if isinstance(again, dict) and isinstance(again.get("moving"), bool):
                said.update(moving=again["moving"], cpu=again.get("cpu"), bytes=again.get("bytes"))
            verdicts[str(one["pid"])] = {"moving": said["moving"], "cpu": said["cpu"], "bytes": said["bytes"]}
            noted = before["moved"].get(str(one["pid"]))
            if said["moving"]:
                moved[str(one["pid"])] = stamp(now)
            elif when_of(noted):
                moved[str(one["pid"])] = noted
                said["still_minutes"] = int((now - when_of(noted)).total_seconds() // 60)
        report.append(said)
    if short:
        return report, before
    return report, {"at": stamp(now), "procs": procs, "moved": moved, "verdicts": verdicts}


def read(command, args, env, run=subprocess.run, limit=LIMIT):
    """(what the program printed, None), or (None, why it could not be read)."""
    try:
        done = run([command, *args], env=env, capture_output=True, text=True, check=False, timeout=limit, stdin=subprocess.DEVNULL)
    except FileNotFoundError:
        return None, f"{command} was not found"
    except OSError as why:
        return None, f"{command} could not be run ({why.strerror})"
    except subprocess.TimeoutExpired:
        return None, f"{command} gave no answer in {limit} seconds"
    if done.returncode != 0:
        return None, f"{command} failed (exit {done.returncode})"
    return done.stdout, None


def load(path):
    """The look kept in the file, or None when there is none or it cannot be read as one."""
    try:
        with open(path, encoding="utf-8") as f:
            return shaped(json.load(f))
    except (OSError, ValueError):
        return None


def save(path, state):
    """Keep the look: written whole to a file beside it and moved into place, so that a reader never sees half of it. An error is
    returned as its words, never raised: a look that cannot be kept only means the next run has none before it. The accounts the file holds
    are read and the file written under the lock (`keeping.locked`, Request 108): when another run holds it for the whole of the wait, nothing
    is kept and nothing is said, since that is no fault."""
    try:
        with keeping.locked(path) as got:
            if got:
                keeping.write_whole(path, json.dumps(accounts.carry(path, state)))
    except OSError as why:
        return f"the last look could not be kept in {path} ({why.strerror})"
    return None


def limits_of(s):
    """The limits the settings give: {"cpu": seconds, "bytes", "still": minutes}."""
    return {"cpu": float(s["MOVE_CPU"]), "bytes": int(s["MOVE_BYTES"]), "still": int(s["STILL_MINUTES"])}


def look(s, env, jobs, now, run=subprocess.run):
    """Look at the jobs now and compare with the look kept: (the verdict for each job as step gives it, why nettop could not be read or
    None, what went wrong with ps or with keeping the look, as words, or None). With no job nothing is asked of ps or nettop. A job
    whose processor time could not be read is counted as working (moving None): in doubt it is."""
    if not jobs:
        return [], None, None
    limits = limits_of(s)
    cpu_text, cpu_why = read(s["PS"], ["-axo", "pid=,time="], env, run)
    net_text, net_why = read(s["NETTOP"], ["-P", "-x", "-L", "1"], env, run)
    net = None if net_text is None else net_of(net_text)
    if cpu_text is None:
        return ([{"pid": one["pid"], "command": one["command"], "moving": None, "cpu": None, "bytes": None, "still_minutes": None}
                 for one in jobs], net_why, f"the processor time of the jobs could not be read ({cpu_why}): they count as working")
    path = s["LOOKS"]

    def turn(held):
        state = load(path)
        report, kept = step(jobs, cpu_of(cpu_text), net, state, now, limits)
        problem = None
        if held and (state is None or kept.get("at") != state.get("at")):
            problem = save(path, kept)
        return report, net_why, problem

    try:
        with keeping.locked(path) as got:       # the look kept is read, compared and replaced in one turn (Request 108)
            return turn(got)
    except OSError as why:
        return turn(False)[0], net_why, f"the last look could not be kept in {path} ({why.strerror})"


def said(report, limits):
    """One job's verdict as conduct status says it: no command line, which may hold anything."""
    return {"pid": report["pid"], "moving": report["moving"], "cpu": None if report["cpu"] is None else round(report["cpu"], 3),
            "bytes": report["bytes"], "still_minutes": report["still_minutes"], "stilled": stilled(report["still_minutes"], limits)}
