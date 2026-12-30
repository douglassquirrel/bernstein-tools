"""local-history: a git repository, with no remote, for the folder around a public checkout.

PLAN.md ("A local history for the folder around a public checkout") is the specification. Exit codes: 0 done
(or a dry run), 2 bad arguments or settings or a folder that is not there, 3 refused, 5 a program it ran failed.
"""

import argparse
import os
import subprocess
import time

from bernstein import conduct
from bernstein.lobsterconf import read_conf_file
from bernstein.newlobster import CTRL_C, Stop, already, run_program
from bernstein.settings import Parser, SettingsRefused, settings_of

MESSAGE = "Start of this folder's local history (no remote)"
NOTHING = " Nothing was made."

# Left out of a folder's history wherever they are, by name. The top-level inbox is left out too, whole: what
# is dropped there is his original, not the folder's record, and its README.md is the template's.
LEFT_OUT_FOLDERS = (".venv", "_to_delete", "__pycache__")
LEFT_OUT_FILES = (".DS_Store",)
EXCLUDE_HEAD = ("# Left out by bernstein's local-history: the checkouts inside this folder, each by its path, "
                "and what is not this folder's record.")


def pattern_for(rel):
    """The exclude line for one folder inside, by its own path: every character of the name is data."""
    if "\n" in rel or "\r" in rel:
        raise ValueError(rel)
    escaped = "".join("\\" + c if c in "\\*?[" else c for c in rel)
    if escaped.endswith(" "):
        escaped = escaped[:-1] + "\\ "
    return "/" + escaped + "/"


def exclude_lines(nested):
    """The lines for .git/info/exclude: what is left out of the history."""
    return ([EXCLUDE_HEAD] + [pattern_for(rel) for rel in nested]
            + [name + "/" for name in LEFT_OUT_FOLDERS] + list(LEFT_OUT_FILES)
            + ["/inbox/"])


def scan(folder):
    """What is in the folder: the git repositories inside, the folders left out by name, the files kept
    (each with its size). Nothing inside a repository or a left-out folder is looked at, nor the folder's own .git,
    which look() lets pass only where it is a history that was begun."""
    nested, left_out, files = [], [], []
    for here, folders, names in os.walk(folder):
        rel_here = os.path.relpath(here, folder)
        inside = "" if rel_here == "." else rel_here + "/"
        kept = []
        for name in sorted(folders):
            if name == ".git":
                continue
            if os.path.lexists(os.path.join(here, name, ".git")):
                nested.append(inside + name)
            elif name in LEFT_OUT_FOLDERS or (name == "inbox" and not inside):
                left_out.append(inside + name)
            else:
                kept.append(name)
        folders[:] = kept
        for name in sorted(names):
            if name in LEFT_OUT_FILES:
                continue
            files.append((inside + name, os.lstat(os.path.join(here, name)).st_size))
    return {"nested": sorted(nested), "left_out": sorted(left_out), "files": files}


def write_exclude(repo, lines):
    """Put the lines that are not there yet in the repository's .git/info/exclude, after anything that is there."""
    info = os.path.join(repo, ".git", "info")
    os.makedirs(info, exist_ok=True)
    path = os.path.join(info, "exclude")
    before = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            before = f.read()
    held = before.splitlines()
    with open(path, "a", encoding="utf-8") as f:
        f.write(("" if before.endswith("\n") or not before else "\n") + "".join(line + "\n" for line in lines if line not in held))


class Refusing(Parser):
    def error(self, message):
        raise Stop(2, f"{message} (local-history --help shows the form)")


def parser():
    p = Refusing(prog="local-history", description=(
        "Start a git repository, with no remote, in the folder around a checkout, so that the files kept "
        "beside a public repository (rules, plan, diary) have a history of their own on this Mac. It creates "
        ".git in each FOLDER and changes no file that exists; it never adds a remote and never pushes. Left "
        "out: every git repository inside (the checkout), .venv, _to_delete, __pycache__, .DS_Store, and "
        "the top inbox."))
    p.add_argument("--dry-run", action="store_true",
                   help="check everything and say what would be committed and left out; make nothing")
    p.add_argument("folders", nargs="+", metavar="FOLDER", help="the folder around a checkout")
    return p


def repository_above(folder):
    """The nearest folder above this one that has a .git, or None."""
    here = os.path.dirname(folder)
    while True:
        if os.path.lexists(os.path.join(here, ".git")):
            return here
        up = os.path.dirname(here)
        if up == here:
            return None
        here = up


def mailbox_of(folder):
    """The mailbox the folder's lobster.conf names in SELF, or None when it has none."""
    path = os.path.join(folder, "lobster.conf")
    if not os.path.isfile(path):
        return None
    try:
        return read_conf_file(path).get("SELF") or None
    except (UnicodeDecodeError, OSError) as why:
        wrong = (f"cannot be read ({why.strerror}): check its permissions" if isinstance(why, OSError) else
                 "is not plain UTF-8 text: save it again as UTF-8")
        raise Stop(3, f"{path} {wrong}, so that it is known whether a session is at work there.{NOTHING}")


def duty_listing(s, env, names):
    """Who is on duty, by mailbox, as lobster-mail says: a duty caught changing is looked at again. Stop where that cannot be told of one of these."""
    skipped = []
    try:
        boxes = conduct.listing(s, env, time.sleep, skipped)
    except conduct.Changing as changing:
        raise Stop(5, f"the duty of {', '.join(changing.names)} kept changing while it was read; run this again.{NOTHING}")
    except conduct.Stop as stopped:
        raise Stop(5, stopped.message)
    unread = [name for name in names if name in skipped]
    if unread:
        raise Stop(5, f"lobster-mail passed over the mailbox {', '.join(unread)}, which it cannot read, so whether a session is on duty there is not "
                      f"known.{NOTHING}")
    return {name: entry.get("duty") for name, entry in boxes.items()}


def had_commits(git):
    """Whether anything in a .git folder says that there was a commit once: a record of what HEAD was, or a branch. Where the branch alone is lost, by a
    power cut say, git counts no commit and calls that well, though every commit is still there."""
    try:
        with open(os.path.join(git, "packed-refs"), encoding="utf-8", errors="replace") as f:
            packed = any(line.strip() and not line.startswith("#") for line in f)
    except FileNotFoundError:
        packed = False
    except OSError:
        packed = True
    return packed or os.path.lexists(os.path.join(git, "logs", "HEAD")) or any(names for _here, _dirs, names in os.walk(os.path.join(git, "refs", "heads")))


def only_begun(folder, env):
    """Whether the folder's .git is a history that was begun and has nothing in it: git finds no commit on any branch, and no remote (a checkout has
    one), and nothing says that there ever was one. False wherever git cannot say so."""
    def said(*asked):
        try:
            done = subprocess.run(["git", "--git-dir=.git", *asked], cwd=folder, env=env, capture_output=True, text=True, check=False)
        except OSError:
            return None
        return done.stdout.strip() if done.returncode == 0 else None
    git = os.path.join(folder, ".git")
    return os.path.isdir(git) and said("rev-list", "--all", "--count") == "0" and said("remote") == "" and not had_commits(git)


def look(folder, env):
    """Check one folder and say what its history would hold; stop if it must be refused."""
    if not os.path.lexists(folder):
        raise Stop(2, f"there is no folder {folder}")
    if not os.path.isdir(folder):
        raise Stop(2, f"{folder} is a file, not a folder")
    there = os.path.lexists(os.path.join(folder, ".git"))
    if there and not only_begun(folder, env):
        raise Stop(3, f"{folder} already has a .git: it has a history, or is itself a checkout.{NOTHING}")
    above = repository_above(folder)
    if above:
        raise Stop(3, f"{folder} is inside the git repository at {above}: it is already in a history.{NOTHING}")
    found = scan(folder)
    if not found["nested"]:
        raise Stop(3, f"nothing inside {folder} is a git repository, so it is not the folder around a "
                      f"checkout.{NOTHING}")
    if not found["files"]:
        raise Stop(3, f"{folder} holds nothing of its own to keep: everything in it is a checkout or is left "
                      f"out.{NOTHING}")
    try:
        found["exclude"] = exclude_lines(found["nested"])
    except ValueError:
        raise Stop(3, f"{folder} cannot be given a history: a folder inside it has a line break in its name, "
                      f"which cannot be written as a line of what to leave out.{NOTHING}")
    found["mailbox"] = mailbox_of(folder)
    found["begun"] = there
    return found


def describe(folder, found, dry_run, out):
    files = found["files"]
    what = (f"{'Would go' if dry_run else 'Went'} on with the local history that was begun in {folder} (a .git with no commit)" if found["begun"] else
            f"{'Would start' if dry_run else 'Started'} a local history in {folder}")
    out.write(f"{what}: {len(files)} files, {sum(n for _, n in files):,} bytes, no remote.\n")
    largest = sorted(files, key=lambda f: (-f[1], f[0]))[:3]
    out.write("  Largest: " + ", ".join(f"{rel} ({size:,} bytes)" for rel, size in largest) + "\n")
    left = [rel + "/ (a git repository)" for rel in found["nested"]] + [rel + "/" for rel in found["left_out"]]
    out.write("  Left out: " + ", ".join(left) + "\n")
    if found["mailbox"]:
        out.write(f"  Duty: nobody is on duty for {found['mailbox']}.\n")
    else:
        out.write("  Duty: not checked (no lobster.conf here names a mailbox).\n")


def start(folder, found, env, made):
    run_program(["git", "init", "-b", "main"], folder, env, "git init", made)
    if not found.get("begun"):
        made.append(os.path.join(folder, ".git"))
    else:                                   # whatever was put in it then is put in again, by what is left out now
        run_program(["git", "read-tree", "--empty"], folder, env, "git read-tree", made)
    run_program(["git", "config", "user.name", "Claude"], folder, env, "git config", made)
    run_program(["git", "config", "user.email", "claude@douglassquirrel.com"], folder, env, "git config", made)
    write_exclude(folder, found["exclude"])
    run_program(["git", "add", "-A"], folder, env, "git add", made)
    run_program(["git", "commit", "-q", "-m", MESSAGE], folder, env, "git commit", made)


def run(a, env, out):
    try:
        s = settings_of(env)
    except SettingsRefused as why:
        raise Stop(2, str(why))
    folders = []
    for given in a.folders:
        folder = os.path.realpath(given)
        if folder in folders:
            raise Stop(2, f"{folder} is named twice")
        folders.append(folder)
    looked = [(folder, look(folder, env)) for folder in folders]
    if any(found["mailbox"] for _, found in looked):
        duty = duty_listing(s, env, [found["mailbox"] for _, found in looked if found["mailbox"]])
        for folder, found in looked:
            holder = duty.get(found["mailbox"]) if found["mailbox"] else None
            if holder:
                raise Stop(3, f"a session is on duty for {found['mailbox']} ({holder.get('holder', '?')}): its "
                              f"folder {folder} is not changed while it works. Ask it to hand over first "
                              f"(conduct stop {found['mailbox']}).{NOTHING}")
    for at, (folder, found) in enumerate(looked):
        if not a.dry_run:
            a.rest = [each for each, _found in looked[at + 1:]]
            start(folder, found, env, a.made)
        describe(folder, found, a.dry_run, out)
    if a.dry_run:
        out.write("Dry run: nothing was made.\n")


def main(argv, env, out, err):
    """Run local-history; return its exit code."""
    if "-h" in argv or "--help" in argv:
        out.write(parser().format_help())
        return 0
    given = argparse.Namespace(made=[], rest=[])            # the histories made so far, and the folders not begun on
    try:
        run(parser().parse_args(argv, given), env, out)
        return 0
    except Stop as stop:
        code, words = stop.code, stop.message
    except KeyboardInterrupt:
        code, words = CTRL_C, "stopped by Ctrl-C" + (already(given.made) or "; nothing was made")
    except OSError as why:
        code, words = 5, f"{why.filename or 'a file'} could not be read or written ({why.strerror})" + (already(given.made) or "; nothing was made")
    err.write(f"local-history: {words}\n" + (f"Not attempted: {', '.join(given.rest)}\n" if given.rest else ""))
    return code
