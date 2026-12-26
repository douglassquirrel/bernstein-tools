"""Who is alive on the Mac on every Claude account that a project is on, for the commands that look, and for conduct before it acts (Request 155; PLAN.md).

`claude agents` lists the sessions of one account: that of ~/.claude, or of the folder that CLAUDE_CONFIG_DIR names. A Sight asks the first account as
ever, and each further one it is told of, and puts what they list together, each session of a further one marked with its `account`. What cannot be read
of one account is not known of that account's projects, and says nothing of the others'. Two things are never taken on trust:
- `claude agents` makes the folder it is pointed at, and writes in it (seen with Claude Code 2.1.332). So a folder is asked only where it is one that
  Claude Code has set up for an account, by the .claude.json in it. Nothing else here writes.
- it lists no session, with exit 0, for an account that is signed out too. So "none is alive" is believed only of an account that is signed in.
"""

import os
from collections import namedtuple

from bernstein import background, claude_accounts, live
from bernstein.context import last_turn
from bernstein.keptfigures import stat_of
from bernstein.settings import conf_path

# where the transcripts of an account's sessions are, and the environment in which claude and session-check work on it
Place = namedtuple("Place", "store env")


def not_set_up(folder):
    """(why the folder is not one that claude may be asked about, or None; whether it is known for certain that it never was one). Only "not found" says
    that nobody ever signed in there: a file that cannot be looked at may be that of an account at work."""
    file = os.path.join(folder, ".claude.json")
    try:
        os.stat(file)
    except (FileNotFoundError, NotADirectoryError):
        return f"{folder} is not the folder of an account that was ever signed in to (it has no .claude.json)", True
    except OSError as why:
        return f"{file} cannot be looked at ({why.strerror})", False
    return None, False


def listing_of(s, env, name):
    """live.read of the account called name ("" for the first); (None, why) for a further one whose folder is not named in the settings or is not set up,
    which is then not asked. A session called idle here though claude lists it as busy keeps claude's word as "listed"; one whose transcript cannot tell
    stays busy, and is "unsure". "silent" and "waits" are last_turn's words of one called idle."""
    if name:
        folders = claude_accounts.folders(s, env["HOME"])
        why = claude_accounts.unknown(name, s, env["HOME"], conf_path(env)) or not_set_up(folders[name])[0]
        if why:
            return None, why
    found, why = live.read(s["CLAUDE"], claude_accounts.environment(s, env, name))
    store = claude_accounts.store(s, env["HOME"], name)
    for session in (session for there in (found or {}).values() for session in there):
        # claude lists one in the background as busy for as long as a command of its own runs, its mail watch and keep-warm too: its transcript tells
        if session["kind"] == "background" and session["status"] == "busy":
            look = last_turn(store, session["id"])
            session.update({"status": "idle", "listed": "busy", "silent": look.silent, "waits": look.waits} if look.over else {"unsure": look.over is None})
    return found, why


def signed_out(s, env, name):
    """Why no session listed says nothing of an account, or None where it is signed in; given no longer than a listing."""
    why = background.not_signed_in(s["CLAUDE"], claude_accounts.environment(s, env, name), limit=live.LIMIT)
    return why and f"no session is listed there, and {why}"


class Sight:
    """One look at the first account and at the further ones named in `accounts`. found: every session, {real folder: [them, oldest first]}; own: those
    that no scheduled task of the app started, which are the projects' own; timed: the ids of the others; whys: {account: why its listing could not be
    read, or None}, "" being the first."""

    def __init__(self, s, env, accounts):
        self.s, self.env, self.accounts = s, env, sorted(accounts)
        self.folders = claude_accounts.folders(s, env["HOME"])
        self.found, self.whys, self.homes, self.signed_out = {}, {}, {}, {}
        for name in ["", *self.accounts]:
            listed, self.whys[name] = listing_of(s, env, name)
            for folder, there in (listed or {}).items():
                for session in there:
                    if name:
                        session["account"] = name
                    if session["id"]:
                        self.homes[session["id"]] = name
                self.found.setdefault(folder, []).extend(there)
        if self.accounts:
            for there in self.found.values():
                there.sort(key=lambda session: session["started"] or "")
        self.timed = live.timed(s["APP_SESSIONS"]) if self.any_read() else set()
        self.own = live.without(self.found, self.timed)

    def any_read(self):
        return None in self.whys.values()

    def whole(self):
        """Whether every account asked was seen for certain."""
        return not any(self.whys.values()) and not any(self.signed_out.values())

    def of(self, folder, account=""):
        """(the sessions alive in the folder of a project on this account, whatever account each is on; None, or why it is not known whether they are
        all of them)."""
        there = live.there(self.own, folder)
        if account not in self.whys:
            return there, f"{claude_accounts.called(account)} was not asked: its line in lobster.conf is newer than this look"
        why = self.whys[account]
        if why is None and self.to_be_asked(account, there):
            why = self.why_signed_out(account)
        return there, why

    def to_be_asked(self, account, there):
        """Whether an account that shows no session of a project has to be asked if it is signed in. The first only while a further one is in use, and
        only where it lists nobody at all: it is asked nothing more than before otherwise."""
        if account:
            return not any(session.get("account") == account for session in there)
        return bool(self.accounts) and not any(not session.get("account") for each in self.found.values() for session in each)

    def why_signed_out(self, account):
        """signed_out of this account, asked once."""
        if account not in self.signed_out:
            self.signed_out[account] = signed_out(self.s, self.env, account)
        return self.signed_out[account]

    def unseen(self):
        """[(an account, why it was not seen for certain)], but for a listing of the first that could not be read, which each command says itself."""
        return [(name, why) for name in ["", *self.accounts] for why in [(name and self.whys[name]) or self.signed_out.get(name)] if why]

    def place(self, ident):
        """The Place of the session whose transcript has this id: of the account it is alive on, else of the further one that holds its transcript, else
        of the first."""
        home = self.homes.get(ident)
        if home is None:
            home = next((name for name in self.accounts if name in self.folders and stat_of(self.store(name), ident)), "")
        return Place(self.store(home), claude_accounts.environment(self.s, self.env, home))

    def store(self, name):
        return claude_accounts.store(self.s, self.env["HOME"], name)

    def store_of(self, ident):
        return self.place(ident).store
