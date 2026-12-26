"""The Claude accounts that projects are on (Request 155): Claude Code keeps each account in a folder of its own, which CLAUDE_CONFIG_DIR names.

The first account is the one of ~/.claude, and it has no name here. The setting ACCOUNTS says which folder each further one has, and a project says
by ACCOUNT in its lobster.conf which account it is on. Everything here is words and paths: nothing is read, run or made (sight.py looks).
"""

import os
import re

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


def store(s, home, name=""):
    """The folder of the transcripts of an account's sessions."""
    return os.path.join(folders(s, home)[name], "projects") if name else s["APP_TRANSCRIPTS"]


def called(name):
    """An account in a sentence."""
    return f"the Claude account {name}" if name else "the first Claude account"


def headed(row):
    """A project's name as the first words of its line, with the further account its figures are of, where they are of one."""
    return f"{row['project']}, on {called(row['account'])}" if row.get("account") else row["project"]


def unknown(name, s, home, conf):
    """Why a project cannot be put on the account called name, or None: the settings, in the file conf, name none such."""
    named = folders(s, home)
    return None if name in named else f"ACCOUNTS in {conf} names no account {name} (it names {', '.join(named) or 'none'})"


def not_yet(name, verb):
    """What is so of a project on the account called name, for a verb that works on the first account alone."""
    return f"it is on the Claude account {name}, where {verb} does not work yet"


def not_known(project, why):
    """What is said of a project (or "it") whose account cannot be read: it is never taken for one of the first."""
    return f"which Claude account {project} is on is not known ({why})"


def refusal(project, name, verb):
    """The refusal of such a verb for one project; the caller adds how things are left."""
    return f"{project} is on the Claude account {name} (ACCOUNT in its lobster.conf), where {verb} does not work yet"
