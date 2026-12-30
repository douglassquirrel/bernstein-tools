"""set-model: set a project's MODEL or EFFORT, and send it the notice, as the mailbox it is run as (PLAN.md,
Settled 239, Request 121; fable since Settled 245, Request 130).

The change itself is set-conf's (setconf.run): one line, the old file kept in the project's _to_delete/, a session on
duty refused. What set-model adds is a narrower door: only MODEL (opus, sonnet or fable) and EFFORT, never a project
that must stay on opus lowered below it, never a conductor, never a project's own, and the notice, sent after the change.
"""

import json

from bernstein import conduct, facts, setconf
from bernstein.names import NameRefused, check_name
from bernstein.setconf import Stop
from bernstein.settings import EFFORTS, Parser, SettingsRefused, conf_path, settings_of

KEYS = ("MODEL", "EFFORT")
MODELS = ("opus", "sonnet", "fable")
LOWER = ("sonnet",)                 # the models below opus, which a project on OPUS_ONLY is never put on
NOTHING = setconf.NOTHING


def parser():
    p = Parser(prog="set-model",
               description="Set a project's MODEL (opus, sonnet or fable) or EFFORT in its lobster.conf, and send it the "
               "notice, as the mailbox given with --as (the project that decides who runs on which model, say). One line changes and every other byte "
               "stays; the file as it was is kept in the project's _to_delete/. Refused while anyone is on duty for "
               "the project, for a conductor, for a project named in OPUS_ONLY in ~/.bernstein.conf when the model "
               "would be lower than opus (OPUS_ONLY must be set: names separated by spaces, or none), and for any "
               "other setting. The new setting counts from the project's next start. Nothing is committed.")
    p.add_argument("--dry-run", action="store_true", help="show the line as it is and as it would be, where the file "
                   "as it is would be kept and the notice whole; change and send nothing")
    p.add_argument("--as", dest="mailbox", required=True, metavar="MAILBOX",
                   help="the mailbox the notice is sent as: the project that runs this command")
    p.add_argument("project", metavar="PROJECT", help="a lobster project's name, as conduct takes it")
    p.add_argument("setting", metavar="KEY=VALUE", help="MODEL=opus, MODEL=sonnet, MODEL=fable, or EFFORT=" + ", ".join(EFFORTS[:-1])
                   + " or " + EFFORTS[-1])
    return p


def refuse_setting(argument):
    """(KEY, VALUE) for MODEL or EFFORT with an allowed value; Stop (exit 2 or 3) saying why not."""
    key, equals, value = argument.partition("=")
    key = key.strip()
    if not equals or not key:
        raise Stop(2, f"{argument!r} is not KEY=VALUE: give MODEL=opus, MODEL=sonnet or EFFORT=high, for example "
                      "(set-model --help shows the form)")
    if key not in KEYS:
        raise Stop(3, f"set-model changes only MODEL and EFFORT, not {key}; {NOTHING}")
    key, value = setconf.setting(argument)
    if key == "MODEL" and value not in MODELS:
        raise Stop(3, f"MODEL must be opus, sonnet or fable, not {value or 'empty'}: no other model is set without "
                      f"Squirrel's OK; {NOTHING}")
    if key == "EFFORT" and value not in EFFORTS:
        raise Stop(3, f"EFFORT must be one of {', '.join(EFFORTS)}, not {value or 'empty'}; {NOTHING}")
    return key, value


def must_stay(s, path):
    """The projects that set-model does not lower; Stop if the setting has not been made."""
    names = s["OPUS_ONLY"].split()
    if not names:
        raise Stop(3, f"OPUS_ONLY is not set in {path}: say which projects must stay on opus (names separated by "
                      f"spaces, or none), so that set-model knows what it must not lower; {NOTHING}")
    return [] if names == ["none"] else names


def value_of(line):
    return "not set" if line is None else line.split("=", 1)[1].strip()


def notice(done, mailbox, today):
    """(subject, body) of the notice to the project: which setting changed, from what to what, and when it counts."""
    subject = f"Notice: your {done.key} is now {value_of(done.now)}"
    body = (f"To {done.name}, from {mailbox}.\n\nOn {facts.when(today)} your lobster.conf was changed with set-model: "
            f"{done.key} was {value_of(done.was)} and is now {value_of(done.now)}. The new setting counts from your "
            "next start; nothing else in your project changed. The file as it was is kept in "
            f"{done.kept}.\n")
    return subject, body


def send(s, env, done, mailbox, subject, body, err):
    """Send the notice as mailbox; its id, or None where lobster-mail delivered it but could not say. A failure is
    exit 4 and gives the notice, since the file is changed already."""
    try:
        sent = conduct.run([s["LOBSTER_MAIL"], "send", "--as", mailbox, "--to", done.name, "--subject", subject,
                            "--root", s["MAIL_ROOT"], "--json", "-"], env, f"lobster-mail send to {done.name}",
                           stdin=body, also_fine=(conduct.DELIVERED,))
    except conduct.Stop as stopped:
        raise Stop(stopped.code, f"{stopped.message}\n  lobster.conf WAS changed (the old file is kept in "
                                 f"{done.kept}); the notice was NOT sent. Send it as {mailbox}:\n\n{body}")
    if isinstance(sent, tuple):
        err.write(f"set-model: the notice reached {done.name}, but {mailbox}'s own copy of it could not be kept "
                  f"(lobster-mail exit {conduct.DELIVERED}); it was not sent again\n  {sent[1]}\n")
        return None
    try:
        return json.loads(sent)["id"] + ""
    except (ValueError, KeyError, TypeError):
        return None


def run(a, s, env, today, out, err, sleep, path):
    key, value = refuse_setting(a.setting)
    stay = must_stay(s, path)
    if key == "MODEL" and value in LOWER and a.project in stay:
        raise Stop(3, f"{a.project} must stay on opus: set-model does not lower it; {NOTHING}")
    if key == "MODEL" and value in LOWER:
        lost = [name for name in stay if not conduct.is_project(name, s)]
        if lost:
            raise Stop(3, f"OPUS_ONLY in {path} names {', '.join(lost)}, which {'is no project' if len(lost) == 1 else 'are no projects'}: it may have been "
                          f"renamed, and its new name be the one to protect. Put that right first; {NOTHING}")
    if a.project == a.mailbox:
        raise Stop(3, f"{a.project} cannot change its own settings: run set-model as another mailbox; {NOTHING}")
    a.facts_to = None
    done = setconf.run(a, s, env, today, out, sleep, owed=False)
    if done is None:
        return
    subject, body = notice(done, a.mailbox, today)
    if a.dry_run:
        out.write(f"Dry run: nothing was changed and nothing was sent. After the real run {done.name} is sent this "
                  f"notice, as {a.mailbox}, subject \"{subject}\":\n\n{body}")
        return
    ident = send(s, env, done, a.mailbox, subject, body, err)
    out.write(f"Nothing was committed. The notice was sent to {done.name} as {a.mailbox}"
              + (f": {ident}\n" if ident else ".\n"))


def main(argv, env, today, out, err, sleep):
    """Run set-model; return its exit code. today is a datetime in UTC, for the kept copy's name and the notice."""
    if "-h" in argv or "--help" in argv:
        out.write(parser().format_help())
        return 0
    try:
        try:
            s = settings_of(env)
        except SettingsRefused as why:
            raise Stop(2, str(why))
        try:
            a = parser().parse_args(argv)
            check_name(a.mailbox, claw=True)
        except SettingsRefused as why:
            raise Stop(2, f"{why} (set-model --help shows the form)")
        except NameRefused as why:
            raise Stop(2, f"--as: {why} (set-model --help shows the form)")
        run(a, s, env, today, out, err, sleep, conf_path(env))
    except Stop as stop:
        err.write(f"set-model: {stop.message}\n")
        return stop.code
    return 0
