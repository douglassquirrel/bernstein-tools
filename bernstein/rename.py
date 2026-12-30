"""rename-lobster: rename a lone claw or a ganglion (PLAN.md, "`rename-lobster`", Settled 206).

Every check is made first, and nothing is changed if any fails. Then, in order: with --github the repository on GitHub
(by its name alone), the folder, the mailbox, SELF in its lobster.conf, each other project's SISTER, CLAWS and FOLDERS
lines that name it, and with --github the checkout's origin. Each lobster.conf changed is kept first in its project's own
_to_delete/; nothing is committed or sent. What only the project's own session should change (the name in its own files,
its package, its .venv) is listed, not touched.
"""

import argparse
import contextlib
import os
import re
import subprocess
from types import SimpleNamespace

from bernstein import (
    claude_accounts,
    conduct,
    facts,
    live,
    lobsterconf,
    localhistory,
    maillist,
    newlobster,
    replacing,
    setconf,
)
from bernstein.names import NameRefused, check_name
from bernstein.settings import Parser, SettingsRefused, conf_path, settings_of

NOTHING = "nothing was changed"
OWNER = newlobster.OWNER
FORM = "rename-lobster OLD NEW [--github] [--facts-to FILE] [--dry-run]"
GLOBAL = ("LOBSTER-RULES.md", "START-HERE.txt")
NOT_SCANNED = GLOBAL + ("DIARY.md", "answered-questions.md")
SCANNED = (".md", ".txt", ".toml", ".cfg", ".json")
VENV = "/usr/bin/python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt"


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def parser():
    p = Parser(prog="rename-lobster", description="Rename a lone claw or a ganglion: its folder, its mailbox, SELF in its "
               "lobster.conf, the lines of other projects that name it, and with --github its GitHub repository and "
               f"its checkout's origin.\n\n  {FORM}", formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("old", metavar="OLD", help="the project's name now")
    p.add_argument("new", metavar="NEW", help="its new name")
    p.add_argument("--github", action="store_true", help="rename its repository on GitHub too, with GITHUB_TOKEN from "
                   "lobster-tools' secrets run github, and point its origin at the new name")
    p.add_argument("--facts-to", metavar="FILE", help=facts.HELP)
    p.add_argument("--dry-run", action="store_true", help="say every step it would take; change nothing")
    return p


def history_folder(folder, s):
    """Where Claude Code keeps the transcripts and memory of the sessions opened in a folder: APP_TRANSCRIPTS, then the
    folder's path with every character that is not a letter or a digit written as a dash."""
    return os.path.join(s["APP_TRANSCRIPTS"], re.sub(r"[^A-Za-z0-9]", "-", folder))


def expand(path, home):
    return home + path[1:] if path == "~" or path.startswith("~/") else path


def tilde(path, home):
    return "~" + path[len(home):] if path.startswith(home + "/") else path


def moved(path, old, new):
    """path with the folder old at its start made new, or None when it is not old or inside it."""
    if path == old or path.startswith(old + "/"):
        return new + path[len(old):]
    return None


def kept_place(folder, stamp, what="rename"):
    return os.path.join(replacing.free(os.path.join(folder, "_to_delete", f"before-{what}-{stamp}")), "lobster.conf")


def joined(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + ", and " + items[-1]


def facts_unwritten(path, blocks):
    """Record these projects' facts, in their order; None, or why one could not be written."""
    return next((why for why in (facts.unwritten(path, name, block) for name, block in blocks.items()) if why), None)


def stopped_part_way(code, what, done, rest, changed, facts_to, blocks, half=()):
    """Stop with what is done and what is left. changed: the other projects whose lines were changed, in a step that is still left where not all were;
    half: what was begun of another such step, in words. The facts of what was changed are kept, since those projects are owed their notice."""
    half = [*half, *([f"the lines in {', '.join(changed)} changed."] if changed and rest else [])]
    unwritten = facts_unwritten(facts_to, blocks) if facts_to and blocks else None
    kept = f" {unwritten}." if unwritten else f" The facts of what was changed are in {facts_to}." if facts_to and blocks else ""
    raise Stop(code, f"{what}. Done: {' '.join([*done, *half]) or 'nothing.'} Left: {joined([*rest, 'what its own session does'])}.{kept}")


@contextlib.contextmanager
def cut_short(a):
    """A Ctrl-C, or a file that cannot be read or written, ends the run in words: with what is done and what is left once there is something (a.failed)."""
    try:
        yield
    except (KeyboardInterrupt, OSError) as why:
        code, what = ((newlobster.CTRL_C, "stopped by Ctrl-C") if isinstance(why, KeyboardInterrupt) else
                      (4, f"{why.filename or 'a file'} could not be read or written ({why.strerror})"))
        if hasattr(a, "failed"):
            a.failed(code, what)
        raise Stop(code, f"{what}; {NOTHING}")


def protected_by_name(s, env, old, new):
    """The line that says that OPUS_ONLY still names the project by its old name, or ""."""
    return (f"OPUS_ONLY in {conf_path(env)} still names {old}: put {new} in its place there, or set-model may lower its model\n"
            if old in s["OPUS_ONLY"].split() else "")


def line_changes(text, values):
    """(the new text, [(key, the line as it was, the line as it is now)]) for {key: new value}."""
    said = []
    for key, value in values.items():
        changed = setconf.change(text, key, value)
        if changed is not None:
            text = changed.text
            said.append((key, changed.was, changed.now))
    return text, said


def look_at_other_accounts(name, folder, s, env, undone):
    """Stops where a session of the project is, or may be, alive on another Claude account than the first."""
    try:
        conduct.refuse_elsewhere(name, folder, s, env, undone)
    except conduct.Stop as stopped:
        raise Stop(stopped.code, stopped.message)


@contextlib.contextmanager
def start_lock(name, s, dry_run):
    """Hold the project's start lock (conduct.start_lock) while it is moved. A dry run writes nothing, so it takes none."""
    if dry_run:
        yield
        return
    try:
        with conduct.start_lock(name, s, NOTHING):
            yield
    except conduct.Stop as stopped:
        raise Stop(stopped.code, stopped.message)


def duties(s, env, undone=NOTHING):
    """conduct.listing_of_each: who is on duty where, and why that cannot be told of the others."""
    try:
        return conduct.listing_of_each(s, env, lambda seconds: None)
    except conduct.Stop as stopped:
        raise Stop(5, f"{stopped.message}; {undone}")


def nobody_there(name, folders, s, env, now, undone=NOTHING, would="", on_the_mac=True):
    """Stops where somebody is at work in a project that is to be moved, or may be about to be: on duty, with a Start that waits unread, or with a session
    alive in one of its folders (asked only of one whose sessions are Claude Code's). undone says what was not done."""
    boxes, hidden = duties(s, env, undone)
    if name in hidden:
        raise Stop(5, f"whether a session is on duty for {name} is not known: {hidden[name]}; {undone}")
    duty = (boxes.get(name) or {}).get("duty")
    if duty is not None:
        raise Stop(3, f"{would}{duty['holder']} is on duty for {name} (last beat {duty['last_beat']}): stop it with conduct stop first; {undone}")
    try:
        sent = conduct.waiting_start(s, env, name, now)
    except conduct.Stop as stopped:
        raise Stop(stopped.code, f"{stopped.message}; {undone}")
    if sent is not None:
        raise Stop(3, f"{would}a Start sent to {name} at {sent:%H:%M}Z waits unread in its mailbox, so its session may be opening now: stop it once it is up "
                      f"(conduct stop {name}), or, if none opened, run this again after {sent + conduct.START_WAIT:%H:%M}Z; {undone}")
    if not on_the_mac:
        return
    look_at_other_accounts(name, folders[0], s, env, undone)
    for _ in range(conduct.LISTING_TRIES):
        alive, why = live.read(s["CLAUDE"], claude_accounts.environment(s, env))
        if alive is not None:
            break
    if alive is None:
        raise Stop(4, f"the listing of live sessions could not be read ({why}): whether a session is alive in its folder is not known; {undone}")
    there = [session for folder in dict.fromkeys(folders) for session in live.there(alive, folder)]
    if there:
        raise Stop(3, f"{would}{conduct.sessions_alive(there)}: stop it first (conduct stop {name}); {undone}")


def lines_naming(conf_text, old, new, old_folder, new_folder, home):
    """{key: new value} for the lines of another project's lobster.conf that name old."""
    values = lobsterconf.conf_settings(line for line, _end in setconf.lines_of(conf_text))
    found = {}
    if values.get("SISTER", "").strip() == old:
        found["SISTER"] = new
    claws = values.get("CLAWS", "").split()
    if old in claws:
        found["CLAWS"] = " ".join(new if word == old else word for word in claws)
    entries = [entry for entry in values.get("FOLDERS", "").split(":") if entry]
    changed = []
    for entry in entries:
        there = moved(expand(entry, home), old_folder, new_folder)
        changed.append(entry if there is None else (tilde(there, home) if entry.startswith("~") else there))
    if changed != entries:
        found["FOLDERS"] = ":".join(changed)
    return found


def read_text(path):
    with open(path, "rb") as f:
        return f.read()


def git_origin(checkout, env):
    """The checkout's origin URL, or None."""
    if not conduct.is_repository(checkout):
        return None
    try:
        done = subprocess.run(["git", "config", "--get", "remote.origin.url"], cwd=checkout, env=env,
                              capture_output=True, text=True, check=False)
    except OSError as why:
        raise Stop(5, f"git could not be run ({why.strerror}); {NOTHING}")
    return done.stdout.strip() or None


def names_old(url, old):
    return url is not None and (url.endswith((f"/{old}.git", f":{OWNER}/{old}.git", f"/{old}")))


def others_naming(old, new, folder, new_folder, s, seen, home):
    """The other projects whose lobster.conf names old, with the lines that would change; exit 3 when one is on duty, 5 where that cannot be told.
    seen: what duties gave."""
    others, (boxes, hidden) = [], seen
    for name, places in sorted(conduct.discovered(s).items()):
        for other_folder, _placed in places:
            if os.path.realpath(other_folder) == os.path.realpath(folder):
                continue
            conf = os.path.join(other_folder, "lobster.conf")
            try:
                data = read_text(conf)
                text = data.decode("utf-8")
            except FileNotFoundError:
                continue
            except (OSError, UnicodeDecodeError) as why:
                if isinstance(why, UnicodeDecodeError) and old.encode() not in data:
                    continue
                said = "it is not UTF-8 text" if isinstance(why, UnicodeDecodeError) else why.strerror
                raise Stop(4, f"{conf} cannot be read ({said}), so whether it names {old} is not known: put it right first; {NOTHING}")
            values = lines_naming(text, old, new, folder, new_folder, home)
            if not values:
                continue
            if name in hidden:
                raise Stop(5, f"whether a session is on duty for {name}, whose lobster.conf would change, is not known: {hidden[name]}; {NOTHING}")
            held = (boxes.get(name) or {}).get("duty")
            if held is not None:
                raise Stop(3, f"{held['holder']} is on duty for {name}, whose lobster.conf would change: stop it first; "
                              f"{NOTHING}")
            now_text, said = line_changes(text, values)
            others.append(SimpleNamespace(name=name, folder=other_folder, conf=conf, was=data,
                                          now=now_text.encode("utf-8"), said=said))
    return others


def refuse_other_account(project, command):
    """Stops for a project on another Claude account than the first: its sessions and transcripts are not where command looks (Request 155)."""
    if project.account:
        raise Stop(3, f"{claude_accounts.refusal(project.name, project.account, command)}: put it back on the first account with set-conf "
                      f"{project.name} ACCOUNT= first; {NOTHING}")


def plan(a, s, env, now):
    """Every check, in order; the rename as it would be made. Stop when any fails, with nothing changed."""
    old, new, home = a.old, a.new, env["HOME"]
    if a.facts_to and facts.refusal(a.facts_to):
        raise Stop(2, f"{facts.refusal(a.facts_to)}; {NOTHING}")
    if new == old:
        raise Stop(2, f"{new} is its name already; {NOTHING}")
    if conduct.conductor_folder(old, s["CODE_DIR"]):
        raise Stop(3, f"{old} is a conductor: it is renamed by hand, if ever; {NOTHING}")
    try:
        project = conduct.find_project(old, s["NON_CODE_DIR"], s["CODE_DIR"], home)
    except conduct.ProjectRefused as why:
        raise Stop(3, f"{why}; {NOTHING}")
    refuse_other_account(project, "rename-lobster")
    if project.kind == "feeler":
        raise Stop(3, f"{old} is a feeler, a one-off project: it is not renamed; {NOTHING}")
    try:
        check_name(new, claw=project.kind == "code")
    except NameRefused as why:
        raise Stop(2, f"{new} cannot be a name: {why}; {NOTHING}")
    pair = (project.kind == "non-code" and project.sister == old + "-tools") or (
        project.kind == "code" and project.sister and old == project.sister + "-tools")
    if pair:
        other = project.sister
        raise Stop(3, f"{old} is one half of a pair ({other} is the other): a pair is renamed both halves together, and "
                      f"rename-lobster does not do that yet; {NOTHING}")
    old_box, new_box = os.path.join(s["MAIL_ROOT"], old), os.path.join(s["MAIL_ROOT"], new)
    if not os.path.isdir(old_box):
        raise Stop(3, f"{old} has no mailbox in {s['MAIL_ROOT']}; {NOTHING}")
    folder, checkout = project.folder, project.checkout
    parent = os.path.dirname(folder)
    if checkout == folder:
        new_folder = new_checkout = os.path.join(parent, new)
        moves = [(folder, new_folder)]
    else:
        new_folder = os.path.join(parent, f"{new}-code")
        new_checkout = os.path.join(new_folder, new)
        moves = [(checkout, os.path.join(folder, new)), (folder, new_folder)]
    for there in (new_folder, new_checkout if new_checkout != new_folder else None):
        if there and os.path.lexists(there):
            raise Stop(3, f"{there} is there already; {NOTHING}")
    if os.path.lexists(new_box):
        raise Stop(3, f"a mailbox {new} is there already ({new_box}); {NOTHING}")
    try:
        taken = conduct.find_folder(new, s["NON_CODE_DIR"], s["CODE_DIR"])
    except conduct.ProjectRefused:
        taken = None
    if taken is not None:
        raise Stop(3, f"a project {new} is there already ({taken[0]}); {NOTHING}")
    old_history, new_history = history_folder(folder, s), history_folder(new_folder, s)
    if os.path.isdir(old_history) and os.path.lexists(new_history):
        raise Stop(3, f"{new_history} is there already (Claude Code's history for a folder of that name): move it "
                      f"away first; {NOTHING}")
    seen = duties(s, env)
    nobody_there(old, (folder, checkout), s, env, now, on_the_mac=project.session == "code")
    others = others_naming(old, new, folder, new_folder, s, seen, home)
    origin = git_origin(checkout, env)
    hub = None
    if a.github:
        token = a.token
        if not token or any(ord(c) < 32 or ord(c) == 127 for c in token):
            raise Stop(2, "GITHUB_TOKEN is not set: run rename-lobster through lobster-tools' secrets, as secrets run "
                          f"github --need GITHUB_TOKEN -- rename-lobster {old} {new} --github; {NOTHING}")
        if not names_old(origin, old):
            raise Stop(2, f"{checkout} has no origin naming {old}, so there is no repository of its name to rename; "
                          f"{NOTHING}")
        hub = newlobster.GitHub(token, env)
        try:
            status, answer = hub.call("GET", "user", [])
            if status == 401:
                raise Stop(2, f"GitHub refused GITHUB_TOKEN ({status}{hub.said(answer)}): it may have expired or been "
                              f"revoked; store a new one with secrets set github GITHUB_TOKEN; {NOTHING}")
            if status != 200 or answer.get("login") != OWNER:
                raise Stop(2, f"GITHUB_TOKEN is not {OWNER}'s ({status}{hub.said(answer)}); {NOTHING}")
            status, answer = hub.call("GET", f"repos/{OWNER}/{old}", [])
            if status != 200:
                raise Stop(3, f"{OWNER}/{old} is not on GitHub ({status}{hub.said(answer)}); {NOTHING}")
            status, answer = hub.call("GET", f"repos/{OWNER}/{new}", [])
            if status == 200:
                raise Stop(3, f"{OWNER}/{new} is on GitHub already; {NOTHING}")
            if status != 404:
                raise Stop(5, f"GitHub would not say whether {OWNER}/{new} is free ({status}{hub.said(answer)}); "
                              f"{NOTHING}")
        except newlobster.Stop as stopped:
            raise Stop(stopped.code, f"{stopped.message}; {NOTHING}")
    return SimpleNamespace(project=project, folder=folder, checkout=checkout, new_folder=new_folder,
                           new_checkout=new_checkout, moves=moves, old_box=old_box, new_box=new_box, others=others,
                           origin=origin, hub=hub, old_history=old_history if os.path.isdir(old_history) else None,
                           new_history=new_history)


def handover_lines(old, new, s, env):
    """What is said of each handover that waits while its project is renamed: lobster-mail knows one by its sender, the mailbox's own name, and mail is
    never rewritten."""
    try:
        waiting = conduct.judged_by_mail(old, s, env, lambda mail: [m["id"] for m in maillist.read(mail) if m["from"] == old])
    except conduct.Stop as stopped:
        raise Stop(stopped.code, f"{stopped.message}; {NOTHING}")
    return [f"the handover that waits in its mailbox ({ident}) is from {old}, so the next start does not take it for one and lists it as mail from somebody "
            f"else: read it first, with lobster-mail read --as {new} {ident}" for ident in waiting]


def read_lines(path):
    """The lines of a file; none where it cannot be read."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().splitlines()
    except OSError:
        return []


def left_lines(r, old, new, home):
    """What only the project's own session should change, as lines, read where the folder will be (or is)."""
    lines = []
    for there in dict.fromkeys([r.new_folder, r.new_checkout]):
        here = there if os.path.isdir(there) else (r.folder if there == r.new_folder else r.checkout)
        try:
            names = sorted(os.listdir(here))
        except OSError:
            names = []
        for name in names:
            path = os.path.join(here, name)
            if name in NOT_SCANNED or not name.endswith(SCANNED) or not os.path.isfile(path):
                continue
            try:
                with open(path, encoding="utf-8") as f:
                    count = sum(1 for line in f if old in line)
            except (OSError, UnicodeDecodeError):
                continue
            if count:
                lines.append(f"{os.path.join(there, name)} names {old} on {count} line{'s' if count != 1 else ''}")
    inside = r.new_checkout if os.path.isdir(r.new_checkout) else r.checkout
    package = old.replace("-", "")
    if os.path.isdir(os.path.join(inside, package)):
        lines.append(f"{os.path.join(r.new_checkout, package)}: the package, named after {old}")
    if os.path.isfile(os.path.join(inside, f"{old}.conf.example")):
        lines.append(os.path.join(r.new_checkout, f"{old}.conf.example"))
    exclude = os.path.join(".git", "info", "exclude")
    if r.new_checkout != r.new_folder and localhistory.pattern_for(old) in read_lines(os.path.join(r.folder, exclude)):
        lines.append(f"{os.path.join(r.new_folder, exclude)} leaves out {localhistory.pattern_for(old)}, the checkout's old name: add the line "
                     f"{localhistory.pattern_for(new)} before the next git add -A there")
    if os.path.isfile(os.path.join(home, f".{old}.conf")):
        lines.append(f"{os.path.join(home, f'.{old}.conf')}: the settings file of its users")
    if os.path.isdir(os.path.join(inside, ".venv")):
        lines.append(f"{os.path.join(r.new_checkout, '.venv')} holds the old folder's path: move it into _to_delete/ "
                     f"and make it again with {VENV}")
    lines.append(f"its global files ({', '.join(GLOBAL)}): the next conduct start brings them up to date")
    return lines


def run(a, s, env, today, out):
    old, new, home = a.old, a.new, env["HOME"]
    r = plan(a, s, env, today)
    stamp = f"{today:%Y-%m-%d-%H%M}"
    self_conf = os.path.join(r.new_folder, "lobster.conf")
    data = read_text(os.path.join(r.folder, "lobster.conf"))
    self_text, self_said = line_changes(data.decode("utf-8"), {"SELF": new})
    new_url = f"git@github.com:{OWNER}/{new}.git"
    left = handover_lines(old, new, s, env) + left_lines(r, old, new, home)
    protected = protected_by_name(s, env, old, new)
    if a.dry_run:
        if a.github:
            out.write(f"Would rename on GitHub: {OWNER}/{old} -> {OWNER}/{new}\n")
        out.write(f"Would rename the folder: {r.folder} -> {r.new_folder}\n")
        out.write(f"Would move the mailbox: {r.old_box} -> {r.new_box}\n")
        if r.old_history:
            out.write(f"Would move Claude Code's history: {r.old_history} -> {r.new_history}\n")
        for key, was, now in self_said:
            out.write(f"Would change {new}: {was} -> {now} in {self_conf}\n")
        for other in r.others:
            for key, was, now in other.said:
                out.write(f"Would change {other.name}: {was} -> {now} in {other.conf}\n")
        if a.github:
            out.write(f"Would set origin in {r.new_checkout} to {new_url}\n")
        out.write(f"Left for {new}'s own session:\n" + "".join(f"  {line}\n" for line in left) + protected)
        out.write(f"Dry run: {NOTHING}.\n")
        return
    steps = (["the repository on GitHub"] if a.github else []) + [
        "the folder", "the mailbox"] + (["Claude Code's history"] if r.old_history else []) + [
        "SELF in its lobster.conf", "the lines in other projects"] + (
        ["the origin remote"] if a.github else [])
    done, changed, blocks = [], [], {}

    def failed(code, what, half=()):
        stopped_part_way(code, what, done, steps[len(done):], changed, a.facts_to, blocks, half)
    a.failed = failed

    nobody_there(old, (r.folder, r.checkout), s, env, today, on_the_mac=r.project.session == "code")          # once more, just before anything moves
    if a.github:
        unknown = (f"whether {OWNER}/{old} was renamed is not known: look at https://github.com/{OWNER}/{new}. Nothing on this Mac was changed. If it was "
                   "renamed, run this again without --github, then set the origin as it says; if not, run it again as it was")
        try:
            status, answer = r.hub.call("PATCH", f"repos/{OWNER}/{old}", [], data={"name": new})
        except newlobster.Stop as stopped:
            raise Stop(stopped.code, f"{stopped.message}; {unknown}")
        except KeyboardInterrupt:
            raise Stop(newlobster.CTRL_C, f"stopped by Ctrl-C; {unknown}")
        if status >= 500:
            raise Stop(5, f"GitHub failed at renaming {OWNER}/{old} ({status}{r.hub.said(answer)}); {unknown}")
        if status != 200:
            raise Stop(5, f"GitHub would not rename {OWNER}/{old} ({status}{r.hub.said(answer)}); {NOTHING}")
        out.write(f"Renamed on GitHub: {OWNER}/{old} -> {OWNER}/{new}\n")
        done.append(f"the repository renamed to {OWNER}/{new} on GitHub.")
    moved_so_far = []
    try:
        for source, target in r.moves:
            os.rename(source, target)
            moved_so_far.append((source, target))
    except OSError as why:
        half = []
        for source, target in moved_so_far:            # the checkout inside: with its new name in the old folder, conduct would not find it
            try:
                os.rename(target, source)
            except OSError as stuck:
                half.append(f"the checkout inside renamed to {target}, which could not be put back ({stuck.strerror}): rename it to {source} by hand.")
        failed(4, f"the folder {r.folder} could not be renamed to {r.new_folder} ({why.strerror})", half)
    out.write(f"Renamed the folder: {r.folder} -> {r.new_folder}\n")
    done.append(f"the folder renamed to {r.new_folder}.")
    try:
        os.rename(r.old_box, r.new_box)
    except OSError as why:
        failed(4, f"the mailbox {r.old_box} could not be moved to {r.new_box} ({why.strerror})")
    out.write(f"Moved the mailbox: {r.old_box} -> {r.new_box}\n")
    done.append(f"the mailbox moved to {r.new_box}.")
    if r.old_history:
        try:
            os.rename(r.old_history, r.new_history)
        except OSError as why:
            failed(4, f"Claude Code's history {r.old_history} could not be moved to {r.new_history} ({why.strerror})")
        out.write(f"Moved Claude Code's history: {r.old_history} -> {r.new_history}\n")
        done.append("Claude Code's history moved.")
    kept = kept_place(r.new_folder, stamp)
    try:
        setconf.write(self_conf, None, kept, data, self_text.encode("utf-8"))
    except setconf.Stop as stopped:
        failed(4, stopped.message)
    for key, was, now in self_said:
        out.write(f"{new}: {was} -> {now} in {self_conf} (the file as it was is kept in {kept})\n")
    done.append("SELF set.")
    blocks[new] = {"OLD": old, "NEW": new, "KEPT": kept, "WHEN": facts.when(today), "LEFT": "; ".join(left)}
    for other in r.others:
        other_kept = kept_place(other.folder, stamp)
        try:
            setconf.write(other.conf, None, other_kept, other.was, other.now)
        except setconf.Stop as stopped:
            failed(4, stopped.message)
        for key, was, now in other.said:
            out.write(f"{other.name}: {was} -> {now} in {other.conf} (the file as it was is kept in {other_kept})\n")
        blocks[other.name] = {"KEY": " and ".join(k for k, _w, _n in other.said),
                              "WAS": "; ".join(w for _k, w, _n in other.said),
                              "NOW": "; ".join(n for _k, _w, n in other.said), "KEPT": other_kept,
                              "WHEN": facts.when(today)}
        changed.append(other.name)
    done.append("the lines in other projects changed.")
    changed.clear()
    if a.github:
        try:
            remote = subprocess.run(["git", "remote", "set-url", "origin", new_url], cwd=r.new_checkout, env=env,
                                    capture_output=True, text=True, check=False)
        except OSError as why:
            failed(5, f"git could not be run ({why.strerror})")
        if remote.returncode != 0:
            failed(5, f"git remote set-url failed (exit {remote.returncode})")
        out.write(f"Set origin in {r.new_checkout} to {new_url}\n")
    elif names_old(r.origin, old):
        out.write(f"GitHub's {OWNER}/{old} is left as it is: rename it there to {new}, then in {r.new_checkout}: "
                  f"git remote set-url origin {new_url}\n")
    out.write(f"Left for {new}'s own session:\n" + "".join(f"  {line}\n" for line in left) + protected)
    if a.facts_to:
        why = facts_unwritten(a.facts_to, blocks)
        if why:
            raise Stop(4, why)
        out.write(f"The facts for the notices are in {a.facts_to}.\n")
    out.write(f"Nothing was committed or sent: {new} and each project changed are owed a notice.\n")


def main(argv, env, today, out, err, sleep):
    """Run rename-lobster; return its exit code. today is a datetime in UTC, for the kept copies' names."""
    if "-h" in argv or "--help" in argv:
        out.write(parser().format_help())
        return 0
    token, env = newlobster.token_apart(env)
    try:
        try:
            s = settings_of(env)
        except SettingsRefused as why:
            raise Stop(2, str(why))
        try:
            a = parser().parse_args(argv)
        except SettingsRefused as why:
            raise Stop(2, f"{why} ({FORM})")
        a.token = token
        with start_lock(a.old, s, a.dry_run), cut_short(a):
            run(a, s, env, today, out)
    except Stop as stopped:
        err.write(f"rename-lobster: {stopped.message}\n")
        return stopped.code
    return 0
