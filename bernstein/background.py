"""Starting a project's session in the background, with nobody at the Mac: `claude --bg` in its folder.

PLAN.md ("`conduct start --background`") is the specification; conduct's start does the rest. Every command here is
a list of arguments, never a shell's text.
"""

import datetime
import json
import os
import re
import shlex
import subprocess
import tempfile

from bernstein import claude_accounts
from bernstein.usage import minute, span

LIMIT = 20          # seconds for each of claude's own short commands


def auth_status(claude, env, run=subprocess.run, limit=LIMIT):
    """(why `claude` cannot be used, or None; the time its login ends, or None), from `claude auth status`: by its exit
    code (0 when it is signed in) and by the `loggedIn` of the JSON it prints, which is false for a login that has lapsed
    though the exit code is 0 (open question 138). Of what else it prints, only `loginExpiresAt` is read, and nothing is
    repeated: the rest holds the account's own facts."""
    try:
        done = run([claude, "auth", "status"], env=env, capture_output=True, text=True, check=False, timeout=limit,
                   stdin=subprocess.DEVNULL)
    except OSError as why:
        return f"{claude} could not be run ({why.strerror})", None
    except subprocess.TimeoutExpired:
        return f"{claude} auth status gave no answer in {limit} seconds", None
    folder = env.get(claude_accounts.VARIABLE)          # typed without it, the line would sign in the first account's folder instead
    fix = f"sign it in from Terminal with {f'{claude_accounts.VARIABLE}={shlex.quote(folder)} ' if folder else ''}{claude} auth login"
    if done.returncode != 0:
        return f"{claude} is not signed in ({claude} auth status, exit {done.returncode}): {fix}", None
    try:
        facts = json.loads(done.stdout)
    except ValueError:
        return None, None
    if not isinstance(facts, dict):
        return None, None
    if facts.get("loggedIn") is False:
        return f"{claude} is not signed in ({claude} auth status says loggedIn is false): {fix}", None
    ends = facts.get("loginExpiresAt")
    try:
        return None, datetime.datetime.strptime(ends[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
    except (TypeError, ValueError):
        return None, None


def not_signed_in(claude, env, run=subprocess.run, limit=LIMIT):
    """Why `claude` cannot be used to start a session or ring one, or None."""
    return auth_status(claude, env, run, limit)[0]


def login_note(ends, now, warn_days):
    """What to say of a login that ends within warn_days of now (or has ended): when, and how to sign in again; else None."""
    if ends is None:
        return None
    fix = "sign it in again from Terminal with claude auth login"
    if ends <= now:
        return f"claude's login ended {minute(ends)}: {fix}, or the doorbell will not ring."
    if ends - now <= datetime.timedelta(days=warn_days):
        return (f"claude's login ends {minute(ends)} (in {span((ends - now).total_seconds() / 3600)}): {fix} before then, "
                "or the doorbell will not ring.")
    return None


START_LIMIT = 60    # seconds for `claude --bg`, which returns at once
WAIT = 2            # seconds between two looks
LISTED_LOOKS = 5    # looks at the listing, after the first, for the session that was started
LINK_LOOKS = 10     # looks at `claude logs`, after the first, for the session's link
CODES = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")       # a terminal's colours and the like
STARTED = re.compile(r"^backgrounded · ([A-Za-z0-9]+)\b", re.MULTILINE)
LINK = re.compile(r"https://claude\.ai/code/session_[A-Za-z0-9_-]+")


# Claude Code refuses a background session's edits to a shared git checkout until it moves into a worktree; this one
# setting, for that session alone and written in no file, turns that guard off (tried for real, PLAN.md, Settled 184).
NO_ISOLATION = '{"worktree":{"bgIsolation":"none"}}'


def command(claude, name, model, effort, mode, line, isolation="worktree"):
    """`claude --bg` as a list of arguments. Each option is --key=value, so that a name beginning with a dash is
    data; the first line is one argument of its own, and so is the setting that turns worktree isolation off."""
    off = ["--settings", NO_ISOLATION] if isolation == "none" else []
    return [claude, "--bg", f"--name={name}", f"--remote-control={name}", f"--model={model}", f"--effort={effort}",
            f"--permission-mode={mode}", *off, line]


def begin(argv, folder, env, run=subprocess.run, limit=START_LIMIT):
    """Run `claude --bg` in the project's folder: (what it printed, None, True), or (None, why not, whether it is
    known that nothing was started)."""
    asked = f"{argv[0]} --bg"
    try:
        done = run(argv, env=env, cwd=folder, capture_output=True, text=True, check=False, timeout=limit,
                   stdin=subprocess.DEVNULL)
    except OSError as why:
        return None, f"{asked} could not be run ({why.strerror})", True
    except subprocess.TimeoutExpired:
        return None, f"{asked} gave no answer in {limit} seconds", False
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip()
        return None, f"{asked} failed (exit {done.returncode})" + (f"\n  {detail}" if detail else ""), True
    return done.stdout, None, True


def plain(text):
    return CODES.sub("", text)


def started_id(text):
    """The short id in what `claude --bg` printed, or None."""
    found = STARTED.search(plain(text))
    return found.group(1) if found else None


def link(claude, ident, env, run=subprocess.run, limit=LIMIT):
    """The session's claude.ai/code link, from `claude logs ID`, or None when it is not there (yet)."""
    try:
        done = run([claude, "logs", ident], env=env, capture_output=True, text=True, check=False, timeout=limit,
                   stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = LINK.search(plain(done.stdout)) if done.returncode == 0 else None
    return found.group(0) if found else None


KEEP_DAYS = 30      # a kept link is dropped, at the next start, this long after it was kept


def keep(path, ident, link, project, now):
    """Keep a background session's link in the file at path, by the session's short id, so that conduct status can give it
    (Request 96, Settled 221): what is there stays, but what was kept more than KEEP_DAYS days ago; the file is written whole
    beside itself and moved into place, so that it is never half written. None when it is kept, else why not: a file that
    is not a JSON object is left exactly as it is, and a folder that cannot be made or written is a reason, not an error."""
    temporary = None
    try:
        held = {}
        if os.path.lexists(path):
            with open(path, encoding="utf-8") as f:
                try:
                    held = json.load(f)
                except ValueError:
                    held = None
            if not isinstance(held, dict):
                return f"{path} is not a JSON object"
        cutoff = now - datetime.timedelta(days=KEEP_DAYS)
        for key, value in list(held.items()):
            saved = value.get("saved") if isinstance(value, dict) else None
            try:
                when = datetime.datetime.strptime(saved, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
            except (TypeError, ValueError):
                continue
            if when < cutoff:
                del held[key]
        held[ident] = {"link": link, "project": project, "saved": f"{now:%Y-%m-%dT%H:%M:%SZ}"}
        folder = os.path.dirname(path)
        os.makedirs(folder, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=folder, prefix=".links-", suffix=".tmp")
        with os.fdopen(handle, "w", encoding="utf-8") as f:
            json.dump(held, f, indent=1)
            f.write("\n")
        os.replace(temporary, path)
        return None
    except OSError as why:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)
        return f"{path} could not be written ({why.strerror})"


def known(path):
    """{short id: link} of the links kept in the file at path. Only a link of the app's own shape is given; a file that is
    missing or damaged gives nothing, never an error."""
    try:
        with open(path, encoding="utf-8") as f:
            held = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(held, dict):
        return {}
    return {key: value["link"] for key, value in held.items() if isinstance(value, dict)
            and isinstance(value.get("link"), str) and LINK.fullmatch(value["link"])}


def looked_for(look, sleep, looks):
    """What look() finds, asked again up to `looks` times, WAIT seconds apart; None when it finds nothing."""
    found = look()
    while not found and looks > 0:
        sleep(WAIT)
        looks -= 1
        found = look()
    return found or None


USABLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*")


def usable(ident):
    """Whether a listed short id can be given to `claude stop`: never anything that could be an option."""
    return bool(ident) and USABLE.fullmatch(ident) is not None


def end(claude, ident, env, run=subprocess.run, limit=LIMIT):
    """End a background session with `claude stop ID`, which keeps its conversation: None, or why it was not ended."""
    try:
        done = run([claude, "stop", ident], env=env, capture_output=True, text=True, check=False, timeout=limit,
                   stdin=subprocess.DEVNULL)
    except OSError as why:
        return f"{claude} could not be run ({why.strerror})"
    except subprocess.TimeoutExpired:
        return f"{claude} stop gave no answer in {limit} seconds"
    if done.returncode != 0:
        detail = (done.stderr or done.stdout).strip()
        return f"{claude} stop failed (exit {done.returncode})" + (f"\n  {detail}" if detail else "")
    return None
