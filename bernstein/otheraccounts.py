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
    is not known whether one is alive there)]; own_unread: the same of the run's own account, or None. seen: a Sight of every account, where there is one
    already."""

    def __init__(self, name, folder, s, env, seen=None):
        self.name, self.folder, self.s, self.env = name, folder, s, env
        self.mine = claude_accounts.of_run(s)
        self.alive, self.every, self.unread, self.own_unread = [], [], [], None
        further = claude_accounts.folders(s, env["HOME"])
        if not further:
            return
        seen = seen or sight.Sight(s, env, further)
        self.every, self.own_unread = seen.of(folder, self.mine)
        self.alive = [session for session in self.every if session.get("account", "") != self.mine]
        looks = [(account, seen.of(folder, account)[1]) for account in ["", *sorted(further)] if account != self.mine]
        self.unread = [(account, why) for account, why in looks if why]

    def said(self):
        """Which sessions are alive in the folder, and that one is not on the project's account; for where one is."""
        return f"{live.sessions_alive(self.every)}: {live.astray(self.every, self.mine)}"

    def it(self):
        return "it" if len(self.alive) == 1 else "them"

    def ending(self):
        """How those of the other accounts are ended once they have handed over, and what ends them at once, said to be without a handover: a line that
        ends a session is never given bare, for it may be at work."""
        return "; ".join(self.ending_on(account, [session for session in self.alive if session.get("account", "") == account])
                         for account in sorted({session.get("account", "") for session in self.alive}))

    def ending_on(self, account, there):
        it = "it" if len(there) == 1 else "them"
        if not all(in_the_background(session) for session in there):
            return f"close {it} where {'it was' if len(there) == 1 else 'they were'} opened" if account else f"archive {it} in the app"
        on = claude_accounts.environment(self.s, self.env, account)
        lines = "; ".join(claude_accounts.typed(on, [self.s["CLAUDE"], "stop", session["short"]]) for session in there)
        return (f"set-conf {self.name} ACCOUNT={account} and then conduct stop {self.name} end {it}, or at once and without a handover: {lines}")

    def worked_on(self, account):
        return worked_on(self.folder, account, self.s, self.env["HOME"])


def worked_on(project, account, s, home):
    """What says that the project in this folder may have had a session on that account, so that one may be alive there still, in words: a folder of its
    transcripts, or a lobster.conf that set-conf kept with the account's line. "" where nothing does, and None where that is not known. An account that
    nobody ever signed in to has no session, whatever was kept. The first is the one that every project begins on: where its folder cannot be looked into
    it is taken to be so."""
    unknown = False
    named = claude_accounts.folders(s, home)
    if account and account not in named:
        return ""
    store = claude_accounts.store(s, home, account)
    for folder in {project, os.path.realpath(project)}:
        try:
            os.stat(os.path.join(store, tokens.folder_name(folder)))
            return "it has a folder of transcripts there"
        except (FileNotFoundError, NotADirectoryError):
            pass
        except OSError as why:
            if not account:
                return f"{store} cannot be looked into ({why.strerror})"
            unknown = True
    if account and sight.not_set_up(named[account])[1]:
        return ""
    kept = set(kept_accounts(project))
    if account in kept:
        return f"a lobster.conf kept in its _to_delete/ names {'it' if account else 'no other'}"
    return "a lobster.conf kept in its _to_delete/ cannot be read" if None in kept else None if unknown else ""


def seen_in(seen, folder, account):
    """What the Sight `seen` says of the folder of a project on this account (Sight.of); but where nobody is seen there, and another account that was
    asked could not be seen while the project may have worked on it, that is not known either: nobody then calls the project's session gone."""
    there, why = seen.of(folder, account)
    if why is None and not there:
        for other in ["", *seen.accounts]:
            unsure = seen.of(folder, other)[1] if other != account else None
            if unsure and worked_on(folder, other, seen.s, seen.env["HOME"]):
                return there, f"a session of its may be alive on {claude_accounts.called(other)} ({unsure})"
    return there, why


def kept_accounts(folder):
    """The account that each lobster.conf kept in the project's _to_delete/ names ("" the first), and None for one that cannot be read."""
    for path in glob.glob(os.path.join(glob.escape(folder), "_to_delete", "*", "lobster.conf")):
        try:
            yield lobsterconf.read_conf_file(path).get("ACCOUNT", "")
        except (OSError, UnicodeDecodeError):
            yield None


def in_the_background(session):
    """Whether a session is one that claude stop, and so conduct stop, can end."""
    return session["kind"] == "background" and background.usable(session["short"] or "")
