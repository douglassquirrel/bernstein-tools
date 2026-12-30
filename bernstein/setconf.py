"""set-conf: set one setting in the lobster.conf of one lobster project or of several, guarded (PLAN.md, Settled 159, Request 159), or one of a short
list of Claude Code's own in its .claude/settings.json (claudesettings.py; Request 163).

One line of the file changes, or one is added; every other byte stays. The file as it was is kept in the
project's own _to_delete/, the new one arrives by a rename, and nothing is committed or sent.
"""

import argparse
import os
import re
from collections import namedtuple

from bernstein import (
    claude_accounts,
    claudesettings,
    conduct,
    facts,
    hook,
    lobsterconf,
    otheraccounts,
    replacing,
    sight,
)
from bernstein.settings import (
    Parser,
    SettingsRefused,
    check_effort,
    check_model,
    conf_path,
    settings_of,
)

# was, now: the line before and after, without its ending (was is None for a line that is added, now for one that is taken out).
# on_lines: the numbers of the lines that set the key in the text as it was, from 1. added: where a line that is added goes.
Change = namedtuple("Change", "text was now on_lines added", defaults=("last",))
# what a run that changed (or, as a dry run, would change) the file hands to a caller that goes on from there: the
# project, the setting, the line as it was (None for a line that is added) and as it is (None for one taken out), where the old file is (or
# would be) kept, and the file
Done = namedtuple("Done", "name key was now kept conf")

LINE = re.compile(r"([^\r\n]*)(\r\n|\r|\n|\Z)")    # a line as conduct reads one: ended by LF, CRLF or CR


def lines_of(text):
    """[(the line, its ending)] for a text; joined again they are the text, byte for byte."""
    return [m.groups() for m in LINE.finditer(text) if m.group(0)]


def sets(line, key):
    """Whether this line is the key's setting, as conduct.read_conf_file would take it."""
    return "=" in line and not line.lstrip().startswith("#") and line.split("=", 1)[0].strip() == key


def change(text, key, value):
    """The text of a lobster.conf with KEY set to VALUE, and what changed; None if nothing would."""
    lines = lines_of(text)
    on_lines = [n for n, (line, _end) in enumerate(lines, start=1) if sets(line, key)]
    if not on_lines:
        if value == "":
            return None
        end = next((end for _line, end in lines if end), "\n")
        if lines and not lines[-1][1]:
            lines[-1] = (lines[-1][0], end)
        now = f"{key}={value}"
        return Change("".join(line + e for line, e in lines) + now + end, None, now, [])
    last = on_lines[-1] - 1
    was, end = lines[last]
    if was.split("=", 1)[1].strip() == value:
        return None
    now = was[: was.index("=") + 1] + value
    lines[last] = (now, end)
    return Change("".join(line + e for line, e in lines), was, now, on_lines)


class Stop(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


KEYS = ("SISTER", "CLAWS", "FOLDERS", "MODEL", "EFFORT", "SESSION", "ACCOUNT", "KEEP_OUTPUT")
NOTHING = "nothing was changed"


def setting(argument):
    """(KEY, VALUE) from a KEY=VALUE argument, the spaces round each dropped; Stop if it cannot be set."""
    key, equals, value = argument.partition("=")
    key = key.strip()
    if not equals or not key:
        raise Stop(2, f"{argument!r} is not KEY=VALUE: give the setting and its new value, as in "
                      "FOLDERS=~/models/voices (set-conf --help shows the form)")
    if key in ("KIND", "SELF"):
        raise Stop(3, f"KIND and SELF say what a project is, and set-conf never changes them; {NOTHING}")
    if key not in KEYS and key not in claudesettings.LIMITS:
        raise Stop(3, f"set-conf does not know the setting {key}: it sets {', '.join(KEYS[:-1])} or {KEYS[-1]}, and of Claude Code's own "
                      f"{', '.join(claudesettings.LIMITS)}; {NOTHING}")
    if "\n" in value or "\r" in value:
        raise Stop(3, f"the value for {key} has a line break in it: a setting is one line; {NOTHING}")
    value = value.strip()
    if key == "KEEP_OUTPUT" and value not in ("yes", "no"):         # as job turn reads it: only yes keeps, and it takes any other word for no
        raise Stop(3, f"KEEP_OUTPUT is yes or no, written so, not {value or 'empty'}: lobster-tools' job turn keeps nothing for any other word; "
                      f"{NOTHING}")
    if key in claudesettings.LIMITS:
        try:
            claudesettings.value_of(key, value)
        except ValueError as why:
            raise Stop(3, f"{why}; {NOTHING}")
    return key, value


USAGE = ("set-conf [-h] [--dry-run] [--facts-to FILE] PROJECT KEY=VALUE\n"
         "       set-conf [-h] [--dry-run] [--facts-to FILE] KEY=VALUE PROJECT [PROJECT ...]")


def parser():
    p = Parser(prog="set-conf", usage=USAGE, description="Set one setting in one lobster project's lobster.conf, or in those of several: SISTER, "
               "CLAWS, FOLDERS, MODEL, EFFORT, SESSION, ACCOUNT or KEEP_OUTPUT; or, of Claude Code's own settings in the project's "
               f".claude/settings.json, {', '.join(claudesettings.LIMITS)}, which an empty value takes out. "
               "One line changes or is added and every other byte stays. The file as "
               "it was is kept in the project's _to_delete/. Refused while anyone is on duty for the project, and "
               "when conduct start would refuse the project with the new value; of several, such a one is passed over and named, the others are done, "
               "and the exit code is 3. Nothing is committed or sent.")
    p.add_argument("words", metavar="PROJECT KEY=VALUE", nargs="*", help="a lobster project's name, as conduct takes it, and the setting with its new "
                   "value, as in FOLDERS=~/models/voices; an empty value (CLAWS=) is allowed. For several projects the setting comes first")
    p.add_argument("--dry-run", action="store_true", help="show the line as it is and as it would be, and where "
                   "the file as it is would be kept; change nothing")
    p.add_argument("--facts-to", metavar="FILE", help=facts.HELP)
    return p


def asked(words):
    """(KEY=VALUE, [the projects, each once]) from the words of a run: PROJECT KEY=VALUE, or KEY=VALUE PROJECT [PROJECT ...]. SettingsRefused if they
    are neither. A project's name has no equals sign in it."""
    if words and "=" in words[0]:
        projects, over = [word for word in words[1:] if "=" not in word], [word for word in words[1:] if "=" in word]
        missing = [] if projects else ["PROJECT"]
        argument = words[0]
    else:
        projects, over, missing = words[:1], words[2:], ["PROJECT", "KEY=VALUE"][len(words):]
        argument = "".join(words[1:2])
    if over:
        raise SettingsRefused(f"unrecognized arguments: {' '.join(over)}")
    if missing:
        raise SettingsRefused(f"the following arguments are required: {', '.join(missing)}")
    return argument, list(dict.fromkeys(projects))


def kept_place(folder, stamp):
    """Where the file as it was goes: a folder in the project's _to_delete/ that does not exist yet."""
    return os.path.join(replacing.free(os.path.join(folder, "_to_delete", f"before-conf-change-{stamp}")), "lobster.conf")


def write(conf, temp, kept, was, now):
    """Put the new text in place of lobster.conf, the file as it was kept first (replacing.replace_all). temp: the new file's name while it is beside its
    place, for a caller that has looked that it is free; None: a free one is found. If any step fails, what this run made
    (and only that) is taken away again and lobster.conf is as it was; so too where it no longer holds `was`, what the change was worked out from."""
    try:
        replacing.replace_all([replacing.Change(conf, now, kept, was)], beside=temp)
    except replacing.NotReplaced as stopped:
        after = (f". Left behind, to be looked at and removed by hand: {', '.join(stopped.left)}" if stopped.left
                 else ", and nothing this run made is left")
        if stopped.why == replacing.CHANGED:
            raise Stop(4, f"{conf} has been changed by somebody else since it was read: it is left as it is now{after}. Look at it, and run "
                          "this again")
        raise Stop(4, f"{conf} could not be changed ({stopped.why}): it is as it was{after}")


def joined(items):
    """1, 5 and 7"""
    *before, last = map(str, items)
    return f"{', '.join(before)} and {last}" if before else last


def ways_to_end(name, there, account):
    """How the sessions that are in the way can be ended: the app does not show a background one, and none of a further account."""
    if account and all(otheraccounts.in_the_background(session) for session in there):
        return f"conduct stop {name}"
    it, was = ("it", "it was") if len(there) == 1 else ("them", "they were")
    return f"{f'close {it} where {was} opened' if account else f'archive {it} in the app'}; conduct stop {name} for one in the background"


def refuse_left_behind(name, folder, account, s, env):
    """Stops where a session of the account that the project leaves is alive in its folder, with nobody on duty: once the project is on another conduct
    looks for its session there, and could not end this one. Where that is not known it stops too. An account never signed in to has none, and of one
    that the settings do not name nothing can be asked, so that the line that names it can be mended: then it gives the line that says it was not
    looked at, else ""."""
    named = claude_accounts.folders(s, env["HOME"])
    unnamed = claude_accounts.unknown(account, s, env["HOME"], conf_path(env)) if account else None
    why, never = (unnamed, True) if unnamed else sight.not_set_up(named[account]) if account else (None, False)
    if never:
        return f"Not looked at: whether a session of {claude_accounts.called(account)} is alive in its folder ({why}).\n"
    there, unread = sight.Sight(s, env, {account} - {""}).of(folder, account)
    there = [session for session in there if session.get("account", "") == account]
    if unread:
        raise Stop(4, f"whether a session of {claude_accounts.called(account)} is alive in its folder is not known ({unread}), and conduct could not end "
                      f"one once {name} is on another account: put that right and run this again; {NOTHING}")
    if there:
        it = "it" if len(there) == 1 else "them"
        raise Stop(3, f"{conduct.sessions_alive(there)}, and conduct could not end {it} once {name} is on another account: end {it} first "
                      f"({ways_to_end(name, there, account)}), then run this again; {NOTHING}")
    return ""


def in_full(done, changed, dry):
    """What is said of the change to a project, over several lines."""
    none = f"(no {done.key} line)"
    was_line = none if done.was is None else done.was
    now_line = none if done.now is None else done.now + (f" (added as the {changed.added} line)" if done.was is None else "")
    of_several = f"  {last_of(done.key, changed)}\n" if len(changed.on_lines) > 1 else ""
    if dry:
        return (f"{done.name}: {done.conf}\n{of_several}  is:       {was_line}\n  would be: {now_line}\n"
                f"  the file as it is would be kept in {done.kept}\n")
    return f"{done.name}: {done.conf}\n{of_several}  was: {was_line}\n  now: {now_line}\n  the file as it was is kept in {done.kept}\n"


def in_a_line(done, changed, dry):
    """What is said of it in a run for several projects."""
    if done.was is None:
        change_made = (f"{done.now} would be added (there is no {done.key} line)" if dry else
                       f"{done.now} added (there was no {done.key} line)")
    elif done.now is None:
        change_made = f"{done.was} {'would be ' if dry else ''}taken out"
    else:
        change_made = f"{done.was} {'would be' if dry else 'is now'} {done.now}"
    of_several = f" ({last_of(done.key, changed)})" if len(changed.on_lines) > 1 else ""
    return f"{done.name}: {change_made}{of_several}; the file as it {'is would be' if dry else 'was is'} kept in {done.kept}\n"


def last_of(key, changed):
    return f"{key} is set on lines {joined(changed.on_lines)}: conduct reads the last, and that is the line changed"


def owed_words(names, dry):
    """The closing line: who is to be told of the change by mail."""
    who = f"{joined(names)} {'is' if len(names) == 1 else 'are'} owed a notice by mail of"
    return (f"Dry run: nothing was changed. After the real run {who} the change.\n" if dry else
            f"Nothing was committed and nothing was sent: {who} this change.\n")


def facts_words(path, dry):
    return f"The facts for a notice {'would be written to' if dry else 'are in'} {path}.\n"


def each(a, projects, s, env, today, out, sleep):
    """The run for several projects, one after another. One that is refused is passed over and named at the end, and the others are done; a failure ends the
    run there."""
    setting(a.setting)                      # what is wrong with the setting is wrong for all: said once, before anybody is looked at
    changed, wrong, code = [], [], 0
    for n, name in enumerate(projects):
        try:
            done = run(argparse.Namespace(**{**vars(a), "project": name}), s, env, today, out, sleep, owed=False, words=in_a_line)
        except Stop as stopped:
            code = stopped.code
            if code == 3:
                wrong.append(f"{name} was passed over: {stopped.message.removesuffix(f'; {NOTHING}')}")
                continue
            wrong.append(f"{name}: {stopped.message}")
            if projects[n + 1:]:
                wrong.append(f"not looked at: {joined(projects[n + 1:])}")
            break
        if done:
            changed.append(name)
    if changed:
        out.write(owed_words(changed, a.dry_run) + (facts_words(a.facts_to, a.dry_run) if a.facts_to else "")
                  + (AT_ONCE if setting(a.setting)[0] in claudesettings.LIMITS else ""))
    if wrong:
        raise Stop(code, "\nset-conf: ".join(wrong))


def place_of(name, s):
    """What conduct.find_folder gives for a project whose settings may be set here; Stop for any other."""
    try:
        found = conduct.find_folder(name, s["NON_CODE_DIR"], s["CODE_DIR"])
    except conduct.ProjectRefused as why:
        raise Stop(3, f"{why}; {NOTHING}")
    if found is None:
        raise Stop(3, f"no project {name} in {s['NON_CODE_DIR']} or {s['CODE_DIR']}, or a folder directly inside "
                      f"either; {NOTHING}")
    if conduct.conductor_folder(name, s["CODE_DIR"]):
        raise Stop(3, f"{name} is a conductor: its lobster.conf is its own, and is changed there by hand; {NOTHING}")
    if not os.path.lexists(os.path.join(found[0], "lobster.conf")):
        raise Stop(3, f"{found[0]} has no lobster.conf, so it is not a lobster project whose settings can be set; "
                      f"{NOTHING}")
    return found


def text_of(path):
    """(the bytes of a settings file, their text); Stop for what is no plain file or no UTF-8."""
    if os.path.islink(path) or not os.path.isfile(path):
        what = "link" if os.path.islink(path) else "folder"
        raise Stop(3, f"{path} is a {what}, not a file: it is left alone; {NOTHING}")
    try:
        with open(path, "rb") as f:
            was = f.read()
        return was, was.decode("utf-8")
    except OSError as why:
        raise Stop(3, f"{path} cannot be read ({why.strerror}): check its permissions; {NOTHING}")
    except UnicodeDecodeError:
        raise Stop(3, f"{path} is not plain UTF-8 text: save it again as UTF-8; {NOTHING}")


def refuse_on_duty(name, s, env, sleep):
    """Stop while anybody is on duty for the project, and where that cannot be told."""
    try:
        boxes, hidden = conduct.listing_of_each(s, env, sleep)
    except conduct.Stop as stopped:
        raise Stop(stopped.code, f"{stopped.message}\n  {NOTHING}")
    if name in hidden:
        raise Stop(4, f"whether a session is on duty for {name} is not known: {hidden[name]}\n  {NOTHING}")
    duty = boxes.get(name, {}).get("duty")
    if duty is not None:
        raise Stop(3, f"{duty['holder']} is on duty for {name} (last beat {duty['last_beat']}): a project's files "
                      "are not changed under a session. Stop it with conduct stop, or conduct reset if it is gone; "
                      f"{NOTHING}")


def finish(a, done, changed, today, out, owed, words, before=""):
    """What follows a change made, or planned in a dry run: it is said, after `before`, and its facts are written."""
    out.write(before + words(done, changed, a.dry_run) + (owed_words([done.name], a.dry_run) if owed else ""))
    if a.facts_to and not a.dry_run:
        why = facts.unwritten(a.facts_to, done.name, {"KEPT": done.kept, "KEY": done.key, "WAS": done.was or "",
                                                      "NOW": done.now or "", "WHEN": facts.when(today)})
        if why:
            raise Stop(4, why)
    if a.facts_to and owed:
        out.write(facts_words(a.facts_to, a.dry_run))
    return done


AT_ONCE = "Claude Code takes the change up at once, in a session that is running too.\n"          # seen 30 December 2026, Claude Code 2.1.352


def run_claude(a, key, value, folder, s, env, today, out, sleep, owed, words):
    """run, for one of Claude Code's own settings, in the project's .claude/settings.json."""
    name, conf = a.project, os.path.join(folder, hook.REL)
    if os.path.islink(os.path.dirname(conf)):
        raise Stop(3, f"{os.path.dirname(conf)} is a link, not a folder: it is left alone; {NOTHING}")
    if not os.path.lexists(conf):
        raise Stop(3, f"{conf} is not there: conduct start puts the template's in place; {NOTHING}")
    was, text = text_of(conf)
    wanted = claudesettings.value_of(key, value)
    try:
        found = claudesettings.change(text, key, wanted)
    except hook.NotSettings as why:
        raise Stop(3, f"{conf} is no settings file ({why}): it is left alone; {NOTHING}")
    except claudesettings.TooMuch:
        raise Stop(4, f"the new text of {conf} would have changed more than {key}: a fault of set-conf's own, to be told to bernstein-tools; {NOTHING}")
    beware = claudesettings.goes_before(folder, key)
    if found is None:
        out.write(f"{beware}{name}: {key} is {f'already {wanted}' if wanted else 'not set'} in {conf}: nothing to change\n")
        return None
    refuse_on_duty(name, s, env, sleep)
    changed = Change(*found, [], "first")
    done = Done(name, key, changed.was, changed.now, hook.kept_place(folder, f"{today:%Y-%m-%d-%H%M}", "setting"), conf)
    if not a.dry_run:
        write(conf, None, done.kept, was, changed.text.encode("utf-8"))
    finish(a, done, changed, today, out, owed, words, beware)
    if owed:
        out.write(AT_ONCE)
    return done


def run(a, s, env, today, out, sleep, owed=True, words=in_full):
    """Change the file as set-conf does. With owed False the closing lines, that a notice is owed and where its facts are, are left to the
    caller; a Done is returned for a change made or, in a dry run, planned, else None. words: how the change is said."""
    if a.facts_to and facts.refusal(a.facts_to):
        raise Stop(2, facts.refusal(a.facts_to))
    key, value = setting(a.setting)
    name = a.project
    found = place_of(name, s)
    folder = found[0]
    if key in claudesettings.LIMITS:
        return run_claude(a, key, value, folder, s, env, today, out, sleep, owed, words)
    conf = os.path.join(folder, "lobster.conf")
    was, text = text_of(conf)
    changed = change(text, key, value)
    if changed is None:
        how = value if value else "empty"
        if not value and key not in lobsterconf.conf_settings(line for line, _end in lines_of(text)):
            how = f"empty (the file has no {key} line, which reads the same)"
        out.write(f"{name}: {key} is already {how} in {conf}: nothing to change\n")
        return None
    then = lobsterconf.conf_settings(line for line, _end in lines_of(changed.text))
    try:
        conduct.checked_project(name, found, then, s["CODE_DIR"], env["HOME"])
    except conduct.ProjectRefused as why:
        raise Stop(3, f"with {key}={value} conduct start would refuse {name}: {why}; {NOTHING}")
    try:
        check_model(then["MODEL"], "MODEL")
        check_effort(then["EFFORT"], "EFFORT")
    except SettingsRefused as why:
        raise Stop(3, f"with {key}={value} the file would not do: {why}; {NOTHING}")
    why = claude_accounts.unknown(value, s, env["HOME"], conf_path(env)) if key == "ACCOUNT" and value else None
    if why:
        raise Stop(3, f"with {key}={value} the file would not do: {why}; {NOTHING}")
    refuse_on_duty(name, s, env, sleep)
    not_looked = ""
    if key == "ACCOUNT":
        not_looked = refuse_left_behind(name, folder, lobsterconf.conf_settings(line for line, _end in lines_of(text)).get("ACCOUNT", ""), s, env)
    temp = conf + ".set-conf-new"
    if os.path.lexists(temp):
        raise Stop(3, f"{temp} is in the way: set-conf writes the new file there first, and never writes over "
                      f"anything. Look at it, and move it away if an earlier run left it; {NOTHING}")
    kept = kept_place(folder, f"{today:%Y-%m-%d-%H%M}")
    done = Done(name, key, changed.was, changed.now, kept, conf)
    if not a.dry_run:
        write(conf, temp, kept, was, changed.text.encode("utf-8"))
    return finish(a, done, changed, today, out, owed, words, not_looked)


def main(argv, env, today, out, err, sleep):
    """Run set-conf; return its exit code. today is a datetime in UTC, for the kept copy's name."""
    if "-h" in argv or "--help" in argv:
        out.write(parser().format_help())
        return 0
    try:
        try:
            s = settings_of(env)
        except SettingsRefused as why:
            raise Stop(2, str(why))
        try:
            a = parser().parse_intermixed_args(argv)
            a.setting, projects = asked(a.words)
        except SettingsRefused as why:
            raise Stop(2, f"{why} (set-conf --help shows the form)")
        if len(projects) == 1:
            a.project = projects[0]
            run(a, s, env, today, out, sleep)
        else:
            each(a, projects, s, env, today, out, sleep)
    except Stop as stop:
        err.write(f"set-conf: {stop.message}\n")
        return stop.code
    return 0
