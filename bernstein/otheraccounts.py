"""What the other Claude accounts say of a project that conduct is about to act on (Request 155, part 2; PLAN.md, its section).

conduct works on a project's own account, and sees the sessions of that one alone. A project that was moved, or whose session was started by hand, may have
one alive on another: a second beside it would edit the same files, and nobody would see the first. So every account that ACCOUNTS names is looked at
before a session is started or its duty cleared; conduct decides what to do of what is found. Everything here only reads.
"""

import glob
import os

from bernstein import background, claude_accounts, live, lobsterconf, sight, tokens


class Elsewhere:
    """One look at a project's folder on the accounts that this run does not work on. alive: the sessions there, oldest first; unread: [(an account, why it
    is not known whether one is alive there)]. seen: a Sight of every account, where there is one already."""

    def __init__(self, name, folder, s, env, seen=None):
        self.name, self.folder, self.s, self.env = name, folder, s, env
        self.mine = claude_accounts.of_run(s)
        self.alive, self.every, self.unread = [], [], []
        further = claude_accounts.folders(s, env["HOME"])
        if not further:
            return
        seen = seen or sight.Sight(s, env, further)
        self.every = seen.of(folder, self.mine)[0]
        self.alive = [session for session in self.every if session.get("account", "") != self.mine]
        looks = [(account, seen.of(folder, account)[1]) for account in ["", *sorted(further)] if account != self.mine]
        self.unread = [(account, why) for account, why in looks if why]

    def said(self):
        """Which sessions are alive in the folder, and that one is not on the project's account; for where one is."""
        return f"{live.sessions_alive(self.every)}: {live.astray(self.every, self.mine)}"

    def by_hand(self):
        """How those of the other accounts are ended."""
        return "; ".join(by_hand([session for session in self.alive if session.get("account", "") == account], account, self.s, self.env)
                         for account in sorted({session.get("account", "") for session in self.alive}))

    def worked_on(self, account):
        """Whether the project had a session on that account before, so that one may be alive there still: its folder of transcripts is there, or a
        lobster.conf that set-conf kept has the account's line. An account's folder that cannot be looked into leaves the second to tell; the first
        account is the one that every project begins on, so of that one it is then taken to be so."""
        store = claude_accounts.store(self.s, self.env["HOME"], account)
        for folder in {self.folder, os.path.realpath(self.folder)}:
            try:
                os.stat(os.path.join(store, tokens.folder_name(folder)))
                return True
            except (FileNotFoundError, NotADirectoryError):
                pass
            except OSError:
                if not account:
                    return True
        return any(kept in (account, None) for kept in kept_accounts(self.folder))


def kept_accounts(folder):
    """The account that each lobster.conf kept in the project's _to_delete/ names ("" the first), and None for one that cannot be read."""
    for path in glob.glob(os.path.join(glob.escape(folder), "_to_delete", "*", "lobster.conf")):
        try:
            yield lobsterconf.read_conf_file(path).get("ACCOUNT", "")
        except (OSError, UnicodeDecodeError):
            yield None


def by_hand(there, account, s, env):
    """How sessions alive on an account are ended without conduct: the line to type for each background one, else in the app."""
    if all(session["kind"] == "background" and background.usable(session["short"] or "") for session in there):
        on = claude_accounts.environment(s, env, account)
        return "; ".join(claude_accounts.typed(on, [s["CLAUDE"], "stop", session["short"]]) for session in there)
    return f"archive {'it' if len(there) == 1 else 'them'} in the app" + (", signed in to that account" if account else "")
