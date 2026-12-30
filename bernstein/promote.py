"""promote-lobster: turn a feeler into a ganglion with a sister claw, in place (PLAN.md, "`promote-lobster`", Settled 211).

Every check is made first, and nothing is changed if any fails. Then, in order: the claw NEW-NAME-tools as new-lobster
makes the claw half of a pair, the folder, the mailbox, Claude Code's history for the folder, SELF, KIND and SISTER in
the project's lobster.conf, and the lines in other projects' lobster.conf that name it. Each lobster.conf changed is kept
first in its project's own _to_delete/; nothing is committed or sent. The project's own files and its results are only
carried with the folder; its global files and hooks are brought by its next conduct start, which the dry run describes.

With NEW-NAME the same as FEELER (Request 120, PLAN.md Settled 237) the feeler is promoted in place: only the claw is made
and the project's own lobster.conf changed (KIND, SISTER); the folder, mailbox, history and other projects' lines stay.
"""

import argparse
import os
import subprocess
from types import SimpleNamespace

from bernstein import (
    conduct,
    conform,
    facts,
    globalfiles,
    lobsterconf,
    newlobster,
    rename,
    setconf,
)
from bernstein.names import NameRefused, check_name
from bernstein.render import TemplateRefused, render_half, values_for
from bernstein.settings import Parser, SettingsRefused, options_for_new_lobster, settings_of

Stop = rename.Stop
NOTHING = rename.NOTHING
FORM = "promote-lobster [--public] [--facts-to FILE] [--dry-run] FEELER NEW-NAME"


def parser():
    p = Parser(prog="promote-lobster", formatter_class=argparse.RawDescriptionHelpFormatter,
               description="Turn a feeler that runs on the Mac into a ganglion with a sister claw NEW-NAME-tools, in "
               "place: its folder is renamed, its mailbox moved, Claude Code's history for it moved, its lobster.conf "
               "made a ganglion's, the lines in other projects that name it changed, and the claw made. Its own files "
               "and its results are only carried with the folder. With NEW-NAME the same as FEELER it is promoted in "
               "place under its own name: the claw is made and its lobster.conf made a ganglion's, and nothing is "
               f"renamed or moved.\n\n  {FORM}")
    p.add_argument("feeler", metavar="FEELER", help="the feeler's name now")
    p.add_argument("new", metavar="NEW-NAME", help="the ganglion's new name (the same as FEELER to keep its name); "
                   "its claw is NEW-NAME-tools")
    p.add_argument("--public", action="store_true", help="make the claw's repository public, as new-lobster --public: "
                   "its checkout inside its folder (the default is private, the folder being the checkout)")
    p.add_argument("--facts-to", metavar="FILE", help=facts.HELP)
    p.add_argument("--dry-run", action="store_true", help="say every step it would take; change nothing")
    return p


history_folder = rename.history_folder


def git_changes(folder, env):
    """The lines `git status --porcelain` prints in folder; Stop 3 if it is not a repository, 5 if git fails."""
    if not conduct.is_repository(folder):
        raise Stop(3, f"{folder} is not a git repository, so what is committed in it is not known: {NOTHING}")
    try:
        done = subprocess.run(["git", "status", "--porcelain"], cwd=folder, env=env, capture_output=True, text=True,
                              check=False)
    except OSError as why:
        raise Stop(5, f"git could not be run ({why.strerror}); {NOTHING}")
    if done.returncode != 0:
        raise Stop(5, f"git status failed (exit {done.returncode}) in {folder}; {NOTHING}")
    return [line for line in done.stdout.splitlines() if line.strip()]


def claw_options(a, s, home):
    """The options new-lobster would have for the claw: a lone claw's, private unless --public."""
    try:
        o = options_for_new_lobster(["--claw"] + (["--public"] if a.public else []) + [a.new + "-tools"], s)
    except SettingsRefused as why:
        raise Stop(2, f"{why}; {NOTHING}")
    o.settings, o.home = s, home
    return o


def stands(outer, repo, claw, new, box, env):
    """Whether the claw is there from an earlier run of this very promotion, whole but perhaps for its .venv, which is made again. Stop where such a run
    left it without its mailbox or its first commit. Anything else at its place is not this one's: False."""
    try:
        conf = lobsterconf.read_conf_file(os.path.join(outer, "lobster.conf"))
    except (OSError, UnicodeDecodeError):
        return False
    if (conf.get("KIND"), conf.get("SELF"), conf.get("SISTER")) != ("code", claw, new):
        return False
    if not os.path.isdir(box) or not has_commit(repo, env):
        raise Stop(3, f"{outer} is there already, made in part by an earlier run: move it, and the mailbox {box} if it is there, away first; {NOTHING}")
    return True


def has_commit(repo, env):
    if not os.path.isdir(os.path.join(repo, ".git")):
        return False
    try:
        return subprocess.run(["git", "rev-parse", "--verify", "--quiet", "HEAD"], cwd=repo, env=env, capture_output=True, check=False).returncode == 0
    except OSError:
        return False


def plan(a, s, env, today):
    """Every check, in order; the promotion as it would be made. Stop when any fails, with nothing changed."""
    old, new, claw, home = a.feeler, a.new, a.new + "-tools", env["HOME"]
    in_place = new == old
    would = "would refuse: " if a.dry_run else ""
    if a.facts_to and facts.refusal(a.facts_to):
        raise Stop(2, f"{facts.refusal(a.facts_to)}; {NOTHING}")
    for name, is_claw in ((new, False), (claw, True)):
        try:
            check_name(name, claw=is_claw)
        except NameRefused as why:
            raise Stop(2, f"{name} cannot be a name: {why}; {NOTHING}")
    if conduct.conductor_folder(old, s["CODE_DIR"]):
        raise Stop(3, f"{old} is a conductor: only a feeler is promoted; {NOTHING}")
    try:
        project = conduct.find_project(old, s["NON_CODE_DIR"], s["CODE_DIR"], home)
    except conduct.ProjectRefused as why:
        raise Stop(3, f"{why}; {NOTHING}")
    if project.kind != "feeler":
        what = "a non-code project" if project.kind == "non-code" else "a tools project"
        raise Stop(3, f"{old} is {what}: only a feeler is promoted; {NOTHING}")
    rename.refuse_other_account(project, "promote-lobster")
    if project.session != "code":
        raise Stop(3, f"{old} runs as a Claude Cowork session: only a feeler on the Mac is promoted, since a "
                      f"ganglion made from it runs in Claude Code; {NOTHING}")
    old_box, new_box = os.path.join(s["MAIL_ROOT"], old), os.path.join(s["MAIL_ROOT"], new)
    if not os.path.isdir(old_box):
        raise Stop(3, f"{old} has no mailbox in {s['MAIL_ROOT']}; {NOTHING}")
    folder = project.folder
    changes = git_changes(folder, env)
    if changes:
        raise Stop(3, f"{old} has uncommitted changes in git ({len(changes)} file{'s' if len(changes) != 1 else ''}): "
                      f"commit them first; {NOTHING}")
    new_folder = os.path.join(os.path.dirname(folder), new)
    o = claw_options(a, s, home)
    outer = os.path.join(s["CODE_DIR"], claw + "-code") if a.public else os.path.join(s["CODE_DIR"], claw)
    repo = os.path.join(outer, claw) if a.public else outer
    standing = stands(outer, repo, claw, new, os.path.join(s["MAIL_ROOT"], claw), env)
    for there in (() if in_place else (new_folder,)) + (() if standing else (outer,)):
        if os.path.lexists(there):
            raise Stop(3, f"{there} is there already; {NOTHING}")
    for box in (() if in_place else (new,)) + (() if standing else (claw,)):
        if os.path.lexists(os.path.join(s["MAIL_ROOT"], box)):
            raise Stop(3, f"a mailbox {box} is there already ({os.path.join(s['MAIL_ROOT'], box)}); {NOTHING}")
        try:
            taken = conduct.find_folder(box, s["NON_CODE_DIR"], s["CODE_DIR"])
        except conduct.ProjectRefused:
            taken = None
        if taken is not None:
            raise Stop(3, f"a project {box} is there already ({taken[0]}); {NOTHING}")
    old_history, new_history = history_folder(folder, s), history_folder(new_folder, s)
    for stray in ((history_folder(outer, s),) if in_place else (new_history,)):    # in place the feeler's own is not in the way
        if os.path.lexists(stray):
            raise Stop(3, f"{stray} is there already (Claude Code's history for a folder of that name): move it "
                          f"away first; {NOTHING}")
    try:
        boxes = conduct.listing(s, env, lambda seconds: None)
    except conduct.Stop as stopped:
        raise Stop(5, f"{stopped.message}; {NOTHING}")
    rename.nobody_there(old, (folder,), s, env, today, would=would)
    others = [] if in_place else rename.others_naming(old, new, folder, new_folder, s, boxes, home)
    further = list(project.claw_names)
    claw_paths = {name: pair[0] for name, pair in zip(further, project.claws)}
    claw_paths[claw] = repo
    try:
        rendered = globalfiles.renders(s, "non-code", new, claw, folder, folder, repo, further, home, today.date(),
                                       session="code", claw_paths=claw_paths)
        claw_files = newlobster.render_code_half(o, new, claw, env, today.date())
        globalfiles.renders(s, "code", claw, new, outer, repo, new_folder, [], home, today.date())    # the same every day
        values = values_for(new, "non-code", model=s["MODEL"], effort=s["EFFORT"], non_code_dir=s["NON_CODE_DIR"],
                            code_dir=s["CODE_DIR"], mail_root=s["MAIL_ROOT"], lobster_mail=s["LOBSTER_MAIL"],
                            public=a.public, today=today.date(), home=home, tools=claw, tools_path=repo, claws=further,
                            backlog=False, session="code", claw_paths=claw_paths)
        ganglion = render_half(s["TEMPLATE"], "non-code", values, a.public)
        headings, wording = conform.required_sections(s, "non-code", new, claw, a.public, home, further,
                                                      backlog=globalfiles.keeps_tickets(folder), session="code")
        states = globalfiles.state(rendered, folder)
    except globalfiles.ProjectUnreadable as why:
        raise Stop(4, f"{why}; {NOTHING}")
    except newlobster.Stop as stopped:
        raise Stop(stopped.code, f"{stopped.message}; {NOTHING}")
    except (TemplateRefused, OSError) as why:
        raise Stop(4, f"the template cannot be used: {why}; {NOTHING}")
    return SimpleNamespace(project=project, folder=folder, new_folder=new_folder, old_box=old_box, new_box=new_box,
                           others=others, o=o, outer=outer, repo=repo, claw=claw, claw_files=claw_files,
                           states=states, ganglion=ganglion, headings=headings,
                           wording=wording, old_history=old_history, new_history=new_history,
                           has_history=os.path.isdir(old_history), further=further, in_place=in_place, standing=standing)


def left_lines(r, a, s):
    """What only the ganglion's own session, or its next conduct start, should do, as lines."""
    old = a.feeler
    lines = []
    add = [rel for rel, how in r.states if how == "missing"]
    behind = [rel for rel, how in r.states if how == "behind"]
    kept = [rel for rel, how in r.states if how in ("foreign", "blocked")]
    parts = ([f"add {', '.join(add)}"] if add else []) + ([f"bring {', '.join(behind)} up to date"] if behind else []) + (
        [f"leave {', '.join(kept)} as it is"] if kept else []) + [
        "put in .claude/settings.json the hooks a ganglion on the Mac has"]
    lines.append(f"its next conduct start (dry run it first) will: {'; '.join(parts)}")
    lines += [f"as a ganglion its CLAUDE.md lacks {gap}" for gap in conform.claude_gaps(r.folder, r.headings, r.wording)]
    try:
        with open(os.path.join(r.folder, ".gitignore"), encoding="utf-8") as f:
            have = {line.strip() for line in f}
    except OSError:
        have = set()
    wanted = [line.strip() for line in r.ganglion.get(".gitignore", "").splitlines()
              if line.strip() and not line.startswith("#")]
    absent = [line for line in dict.fromkeys(wanted) if line not in have]
    if absent:
        lines.append(f".gitignore lacks, for its own session to add: {', '.join(absent)}")
    for name in () if r.in_place else sorted(os.listdir(r.folder)):         # in place nothing names the feeler anew
        path = os.path.join(r.folder, name)
        if name in rename.NOT_SCANNED or not name.endswith(rename.SCANNED) or not os.path.isfile(path):
            continue
        try:
            with open(path, encoding="utf-8") as f:
                count = sum(1 for line in f if old in line)
        except (OSError, UnicodeDecodeError):
            continue
        if count:
            lines.append(f"{os.path.join(r.new_folder, name)} names {old} on {count} line{'s' if count != 1 else ''}")
    if not r.in_place:
        lines.append("Claude Code keeps the trust of a folder by its path: it will ask again at the first session")
    return lines


def make_claw(a, s, r, env, today, out):
    """Make the claw as new-lobster makes a pair's claw half: its folders, files, git, mailbox, first commit and .venv."""
    o = r.o
    if r.standing:                      # its .venv last, as when it is made: that long step is where a Ctrl-C comes
        made = o.made = [r.outer]
        newlobster.venv(o, r.repo, env, made)
        if a.public and not has_commit(r.outer, env):
            newlobster.outer_history(r.outer, r.repo, env, made, out)
        out.write(f"Went on with the claw {r.claw}, which an earlier run made: {r.outer}\n")
        return
    made = o.made = []
    outer_files, repo_files = (newlobster.split_public(r.claw_files, newlobster.global_names(o)) if a.public
                               else ({}, r.claw_files))
    try:
        os.makedirs(r.outer)
    except FileExistsError:
        raise Stop(3, f"{r.outer} appeared while promote-lobster was running; it was left alone")
    made.append(r.outer)
    if a.public:
        os.makedirs(r.repo)
        newlobster.write_files(r.outer, outer_files)
    newlobster.write_files(r.repo, repo_files)
    for empty in (os.path.join(r.repo, "tests", "tier1"), os.path.join(r.repo, "tests", "tier2")):
        os.makedirs(empty, exist_ok=True)
    newlobster.git_init(r.repo, env, made)
    newlobster.run_program([o.lobster_mail, "init", "--root", o.mail_root, r.claw], os.getcwd(), env,
                           f"lobster-mail init {r.claw}", made)
    newlobster.commit(r.repo, repo_files, False, f"Start the claw {r.claw} from the lobster-project template", env, made)
    newlobster.venv(o, r.repo, env, made)
    if a.public:
        newlobster.outer_history(r.outer, r.repo, env, made, out)
    out.write(f"Made the claw {r.claw}: {r.outer}\nMailbox {r.claw} in {s['MAIL_ROOT']}\n")


SAME_NAME = "No other project's lobster.conf needs to change: the name is the same.\n"


def move_all(r, history, nothing_to_move, out, done, failed):
    """Rename the folder, move the mailbox and Claude Code's history, as far as each is there (never in place)."""
    try:
        os.rename(r.folder, r.new_folder)
    except OSError as why:
        failed(4, f"the folder {r.folder} could not be renamed to {r.new_folder} ({why.strerror})")
    out.write(f"Renamed the folder: {r.folder} -> {r.new_folder}\n")
    done.append(f"the folder renamed to {r.new_folder}.")
    try:
        os.rename(r.old_box, r.new_box)
    except OSError as why:
        failed(4, f"the mailbox {r.old_box} could not be moved to {r.new_box} ({why.strerror})")
    out.write(f"Moved the mailbox: {r.old_box} -> {r.new_box}\n")
    done.append(f"the mailbox moved to {r.new_box}.")
    if history:
        try:
            os.rename(r.old_history, r.new_history)
        except OSError as why:
            failed(4, f"Claude Code's history {r.old_history} could not be moved to {r.new_history} ({why.strerror})")
        out.write(f"Moved Claude Code's history: {history}\n")
        done.append("Claude Code's history moved.")
    else:
        out.write(nothing_to_move)


def run(a, s, env, today, out):
    old, new = a.feeler, a.new
    r = plan(a, s, env, today)
    stamp = f"{today:%Y-%m-%d-%H%M}"
    self_conf = os.path.join(r.new_folder, "lobster.conf")
    data = rename.read_text(os.path.join(r.folder, "lobster.conf"))
    self_text, self_said = rename.line_changes(data.decode("utf-8"), {"SELF": new, "KIND": "non-code",
                                                                      "SISTER": r.claw})
    left = ([] if r.in_place else rename.handover_lines(old, new, s, env)) + left_lines(r, a, s)
    protected = "" if r.in_place else rename.protected_by_name(s, env, old, new)
    history = (f"{r.old_history} -> {r.new_history}" if r.has_history else None)
    nothing_to_move = f"No Claude Code history for {old} under {s['APP_TRANSCRIPTS']}: nothing to move.\n"
    if a.dry_run:
        for line in ([f"Would go on with the claw {r.claw}, which an earlier run made: {r.outer}"] if r.standing else
                     newlobster.claw_plan(r.o, r.outer, r.repo)):
            out.write(line + "\n")
        if not r.in_place:
            out.write(f"Would rename the folder: {r.folder} -> {r.new_folder}\n")
            out.write(f"Would move the mailbox: {r.old_box} -> {r.new_box}\n")
            out.write(f"Would move Claude Code's history: {history}\n" if history else nothing_to_move)
        for key, was, now in self_said:
            out.write(f"Would change {new}: {was} -> {now} in {self_conf}\n")
        out.write(f"Would keep the file as it is now in {rename.kept_place(r.new_folder, stamp, 'promote')}\n")
        for other in r.others:
            for key, was, now in other.said:
                out.write(f"Would change {other.name}: {was} -> {now} in {other.conf}\n")
            out.write(f"Would keep the file as it is now in {rename.kept_place(other.folder, stamp)}\n")
        if r.in_place:
            out.write(SAME_NAME)
        out.write(f"Left for {new}'s own session:\n" + "".join(f"  {line}\n" for line in left) + protected)
        out.write(f"Dry run: {NOTHING}.\n")
        return
    steps = (["the claw"] if r.in_place else ["the claw", "the folder", "the mailbox"] + (
        ["Claude Code's history"] if history else [])) + ["its lobster.conf"] + (
        [] if r.in_place else ["the lines in other projects"])
    done, changed, blocks = [], [], {}

    def failed(code, what):
        rename.stopped_part_way(code, what, done, steps[len(done):], changed, a.facts_to, blocks)
    a.failed = failed

    try:
        with newlobster.cut_short(r.o):
            make_claw(a, s, r, env, today, out)
    except newlobster.Stop as stopped:
        raise Stop(stopped.code, stopped.message)
    done.append(f"the claw {r.claw} made.")
    try:                    # once more, just before the feeler is touched: making the claw's .venv takes a minute, and somebody may have come
        rename.nobody_there(old, (r.folder,), s, env, today, undone=f"{old} was left as it is")
    except Stop as stopped:
        failed(stopped.code, stopped.message)
    if not r.in_place:
        move_all(r, history, nothing_to_move, out, done, failed)
    kept = rename.kept_place(r.new_folder, stamp, "promote")
    try:
        setconf.write(self_conf, None, kept, data, self_text.encode("utf-8"))
    except setconf.Stop as stopped:
        failed(4, stopped.message)
    for key, was, now in self_said:
        out.write(f"{new}: {was} -> {now} in {self_conf} (the file as it was is kept in {kept})\n")
    done.append("its lobster.conf made a ganglion's.")
    blocks[new] = {"OLD": old, "NEW": new, "CLAW": r.claw, "KEPT": kept, "WHEN": facts.when(today), "LEFT": "; ".join(left)}
    for other in r.others:
        other_kept = rename.kept_place(other.folder, stamp)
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
    if r.in_place:
        out.write(SAME_NAME)
    else:
        done.append("the lines in other projects changed.")
    out.write(f"Left for {new}'s own session:\n" + "".join(f"  {line}\n" for line in left) + protected)
    if a.facts_to:
        why = rename.facts_unwritten(a.facts_to, blocks)
        if why:
            raise Stop(4, why)
        out.write(f"The facts for the notices are in {a.facts_to}.\n")
    owed = f"{new} and {r.claw} are" if r.in_place else f"{new}, {r.claw} and each project changed are"
    out.write(f"Nothing was committed or sent: {owed} owed a notice.\n")


def main(argv, env, today, out, err, sleep):
    """Run promote-lobster; return its exit code. today is a datetime in UTC, for the kept copies' names."""
    if "-h" in argv or "--help" in argv:
        out.write(parser().format_help())
        return 0
    _token, env = newlobster.token_apart(env)          # this command has no use for one, and no program it starts either
    try:
        try:
            s = settings_of(env)
        except SettingsRefused as why:
            raise Stop(2, str(why))
        try:
            a = parser().parse_args(argv)
        except SettingsRefused as why:
            raise Stop(2, f"{why} ({FORM})")
        with rename.start_lock(a.feeler, s, a.dry_run), rename.cut_short(a):
            run(a, s, env, today, out)
    except Stop as stopped:
        err.write(f"promote-lobster: {stopped.message}\n")
        return stopped.code
    return 0
