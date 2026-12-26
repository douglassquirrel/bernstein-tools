"""The Claude accounts that projects are on (Request 155): Claude Code keeps each account in a folder of its own, which CLAUDE_CONFIG_DIR names.

The first account is the one of ~/.claude, and it has no name here. The setting ACCOUNTS says which folder each further one has, and a project says
by ACCOUNT in its lobster.conf which account it is on. Everything here is words and paths: nothing is read, run or made (sight.py looks).
"""

import os
import re
import shlex

NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
FORM = "ACCOUNTS must be NAME=FOLDER, several separated by colons, as in second=~/.claude-second"


def parsed(value, home):
    """{name: folder} of the setting's value; ValueError, with what is wrong in it, where it does not say plainly which folder each has."""
    found = {}
    first = os.path.join(home, ".claude")
    for part in value.split(":") if value.strip() else []:
        name, _, folder = (word.strip() for word in part.partition("="))
        if not name or not folder:
            raise ValueError(f'"{part}" is not NAME=FOLDER')
        if not NAME.fullmatch(name):
            raise ValueError(f'the name "{name}" may have only a-z, 0-9 and -, and begins with none of those dashes')
        if not (os.path.isabs(folder) or folder.startswith("~/")):
            raise ValueError(f"{folder} is not a full path: start it with / or ~/")
        folder = os.path.normpath(os.path.join(home, folder[2:]) if folder.startswith("~/") else folder)
        if name in found:
            raise ValueError(f"{name} is named twice")
        if folder in found.values():
            raise ValueError(f"{folder} is the folder of two accounts")
        if folder == first:
            raise ValueError(f"{folder} is the first account's own folder, which needs no name")
        found[name] = folder
    return found


def folders(s, home):
    """{name: folder} of the further accounts, from settings that have been read (and so are well formed)."""
    return parsed(s["ACCOUNTS"], home)


VARIABLE = "CLAUDE_CONFIG_DIR"


def environment(s, env, name=""):
    """The environment in which claude, and lobster-tools' session-check, work on the account of that name ("" for the first). Where further accounts
    are set up the first is asked without the variable, since a run from a session on another would take that one for the first; with none set up the
    environment is left as it was given."""
    if not s["ACCOUNTS"]:
        return env
    first = {key: value for key, value in env.items() if key != VARIABLE}
    return {**first, VARIABLE: folders(s, env["HOME"])[name]} if name else first


def working_on(s, env, name):
    """(the settings, the environment) of a run that works on a further account: whatever goes by APP_TRANSCRIPTS then finds that account's own, and
    the first's are kept for store."""
    return ({**s, "ACCOUNT": name, "APP_TRANSCRIPTS": store(s, env["HOME"], name), "FIRST_TRANSCRIPTS": s["APP_TRANSCRIPTS"]},
            environment(s, env, name))


def of_run(s):
    """The account that this run works on: "", the first, but where working_on gave its settings."""
    return s.get("ACCOUNT", "")


def lead(env):
    """What a line that a person is to type begins with, so that it works on the account of this environment: nothing for the first."""
    folder = env.get(VARIABLE)
    return f"{VARIABLE}={shlex.quote(folder)} " if folder else ""


def typed(env, words):
    """A command as a line that a person can type, and that works on the account of this environment."""
    return lead(env) + shlex.join(words)


def store(s, home, name=""):
    """The folder of the transcripts of an account's sessions, whichever account the run works on."""
    return os.path.join(folders(s, home)[name], "projects") if name else s.get("FIRST_TRANSCRIPTS", s["APP_TRANSCRIPTS"])


def called(name):
    """An account in a sentence."""
    return f"the Claude account {name}" if name else "the first Claude account"


def where(account, there=()):
    """Where a session on the account called so is found, to speak to it or look at it: the app shows those of the first alone. None: the account is not
    known. there: the sessions meant, as claude lists them, where that is known."""
    if account == "":
        return "in the app"
    kinds = {session["kind"] for session in there or ()}
    opened = "where they were opened" if there and len(there) > 1 else "where it was opened"
    if account is None or kinds and "background" not in kinds:
        return opened
    on = f"on claude.ai (signed in to {called(account)})"
    return on if kinds == {"background"} else f"{opened}, or {on}"


def headed(row):
    """A project's name as the first words of its line, with the further account its figures are of, where they are of one."""
    return f"{row['project']}, on {called(row['account'])}" if row.get("account") else row["project"]


def unknown(name, s, home, conf):
    """Why a project cannot be put on the account called name, or None: the settings, in the file conf, name none such."""
    named = folders(s, home)
    return None if name in named else f"ACCOUNTS in {conf} names no account {name} (it names {', '.join(named) or 'none'})"


ASTRAY = "a session of its is on another Claude account than the project, where conduct can neither ring nor end it"


def no_restart(name):
    """Why conduct status offers no Restart of a project on the account called name."""
    return (f"it is on the Claude account {name}, and a session opened in the app is on the first: conduct stop, and then conduct start --background, "
            "in Terminal")


def not_known(project, why):
    """What is said of a project (or "it") whose account cannot be read: it is never taken for one of the first."""
    return f"which Claude account {project} is on is not known ({why})"


def said_of(project, name):
    """The first words of a refusal: which account the project is on, and where that stands."""
    return f"{project} is on {called(name)} (ACCOUNT in its lobster.conf)"


def refusal(project, name, verb):
    """The refusal of a verb that works on the first account alone, for one project; the caller adds how things are left."""
    return f"{said_of(project, name)}, where {verb} does not work yet"
