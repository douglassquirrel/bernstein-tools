"""An invented factory with one project in trouble of each kind (gardener's Request 96, 26 December 2026), for the table of test_every_project.py: every command
that works on all projects is run over it. A new kind of trouble is written here once, as one function, and is then asked of every such command.

A kind is a function (factory, name) that lays the project down and gives (its entry in the duty listing, its sessions, whether its mail watch runs)."""

import json
import os
import subprocess

from conftest import write_tree
from test_conduct_live import DORMANT, listed
from test_conduct_status import entry
from test_notice import waits_unread

ACCOUNTS = "ACCOUNTS=second=~/.claude-second:third=~/.claude-third\n"
KEPT = ("AT_WORK", "CHECK_STATE", "CHECK_LOG", "RODS")
SUBJECTS = ("Notice: x", "Stop: x", "Dormant: x", "Wake: x", "Dream: x")
KINDS, ACCOUNT_KINDS = {}, set()            # {what is wrong: its function}; those that there are only where further accounts are set up


def kind(what, of_accounts=False):
    def keep(lay):
        KINDS[what] = lay
        if of_accounts:
            ACCOUNT_KINDS.add(what)
        return lay
    return keep


class Factory:
    """Two healthy projects and those in trouble: names, in the order of the duty listing. accounts: whether further Claude accounts are set up; the
    last healthy project is then on the second."""

    def __init__(self, world, monkeypatch, troubles, first=False, accounts=False):
        self.world, self.refuses, self.hangs, self.unread, self.on = world, set(), set(), {}, {}
        self.accounts = accounts
        os.makedirs(os.path.join(world.home, ".claude", "projects"))
        world.write_conf((ACCOUNTS if accounts else "") + "".join(f"{key}={world.home}/.bernstein/{key.lower()}\n" for key in KEPT))
        if accounts:
            world.account("second")
            world.account("third", signed_in=False)
        self.troubles = {f"bad{n}": what for n, what in enumerate(troubles, 1)}
        self.healthy = ["good1", "good2"]
        self.names = [*self.troubles, *self.healthy] if first else [self.healthy[0], *self.troubles, self.healthy[1]]
        entries, sessions, watched = [], {None: [], "second": [], "third": []}, []
        for name in self.names:
            made, alive, watch = KINDS[self.troubles[name]](self, name) if name in self.troubles else self.well(name)
            entries.append(made)
            sessions[self.on.get(name)] += alive
            watched += [name] if watch else []
        world.listing(entries)
        for account, there in sessions.items():
            if account is None or accounts:
                world.live(there, account)
        world.processes("".join(f"{self.pid(name)} 1 02:00:00 claude\n" for name in self.names)
                        + "".join(f"{9000 + self.pid(name)} {self.pid(name)} 10:00 /usr/bin/python3 /x/lobster-mail wait --as {name} --session mac\n"
                                  for name in watched))
        real = subprocess.run

        def run(argv, **how):
            to = argv[argv.index("--to") + 1] if argv[1:2] == ["send"] else None
            if to in self.hangs:
                raise subprocess.TimeoutExpired(argv, how.get("timeout") or 0)
            if to in self.refuses:
                return subprocess.CompletedProcess(argv, 1, "", "lobster-mail: its mailbox is damaged\n")
            return real(argv, **how)
        monkeypatch.setattr(subprocess, "run", run)

    def project(self, name, conf=""):
        folder = self.world.project(name, "code", sister="")
        with open(os.path.join(folder, "lobster.conf"), "a", encoding="utf-8") as f:
            f.write(conf)
        return folder

    def pid(self, name):
        return 4000 + self.names.index(name)

    def session(self, folder, name, status="idle"):
        return listed(folder, name=f"{name} 0", sid=None, status=status, pid=self.pid(name))

    def well(self, name, account=None, **how):
        """A project with nothing wrong: on duty, its session idle and its mail watch running."""
        account = account or ("second" if self.accounts and name == "good2" else None)
        self.on[name] = account
        folder = self.project(name, f"ACCOUNT={account}\n" if account else "")
        return entry(name, "fresh", **how), [self.session(folder, name)], True

    def mail(self):
        """A message of each kind from bernstein lies unread for each project."""
        for name in self.names:
            for subject in SUBJECTS:
                waits_unread(self.world, name, f"m-{name}-{subject.split(':')[0].lower()}", "x", subject=subject)

    # --- what was done ---

    def calls(self, prog, verb):
        return [c for c in self.world.calls() if c["prog"] == prog and c["args"][0] == verb]

    def told(self):
        return {c["args"][c["args"].index("--to") + 1] for c in self.calls("lobster-mail", "send")}

    def paced(self):
        return {c["args"][c["args"].index("--as") + 1] for c in self.calls("lobster-mail", "pace")}

    def rung(self):
        lines = [line for c in self.calls("claude", "-p") for line in c["stdin"].splitlines() if line.startswith("{")]
        return {json.loads(line)["to"].split(" ")[0] for line in lines}


# --- the kinds of trouble; the two that touch a SCRAM come first ---

@kind("a mailbox that refuses mail")
def refuses(factory, name):
    factory.refuses.add(name)
    return factory.well(name)


@kind("a send that hangs")
def hangs(factory, name):
    factory.hangs.add(name)
    return factory.well(name)


@kind("a name in two places")
def twice(factory, name):
    made = factory.well(name)
    write_tree(os.path.join(factory.world.code, f"{name}-code"), {f"{name}/x": "x", "lobster.conf": f"KIND=code\nSELF={name}\n"})
    return made


@kind("a lobster.conf that cannot be read")
def no_text(factory, name):
    made = factory.well(name)
    with open(os.path.join(factory.world.code, name, "lobster.conf"), "wb") as f:
        f.write(b"KIND=code\nMODEL=\xff\n")
    return made


@kind("no START-HERE.txt")
def no_start(factory, name):
    made = factory.well(name)
    os.remove(os.path.join(factory.world.code, name, "START-HERE.txt"))
    return made


@kind("a stale duty, its session alive")
def stale(factory, name):
    _entry, sessions, _watch = factory.well(name)
    return entry(name, "stale"), sessions, False


@kind("a stale duty, its session gone")
def gone(factory, name):
    factory.well(name)
    return entry(name, "stale"), [], False


@kind("a stale duty in Claude Cowork")
def cowork(factory, name):
    factory.world.project(name, "non-code", sister="good1")
    return entry(name, "stale"), [], False


@kind("a stale duty in a mailbox with no project")
def no_project(_factory, name):
    return entry(name, "stale"), [], False


@kind("dormant")
def dormant(factory, name):
    return factory.well(name, reported=DORMANT)


@kind("dormant, its duty stale")
def dormant_stale(factory, name):
    _entry, sessions, _watch = factory.well(name)
    return entry(name, "stale", reported=DORMANT), sessions, False


@kind("two sessions in its folder")
def two_sessions(factory, name):
    made, sessions, watch = factory.well(name)
    return made, [*sessions, dict(sessions[0], name=f"{name} 1")], watch


@kind("its account signed out", of_accounts=True)
def signed_out(factory, name):
    factory.well(name, "third")
    return entry(name, "fresh"), [], True


@kind("its account not known", of_accounts=True)
def unknown(factory, name):
    factory.project(name, "ACCOUNT=fourth\n")
    return entry(name, "fresh"), [], True


@kind("at the relaxed pace, in a turn that does not end")
def in_a_turn(factory, name):
    factory.well(name)
    return entry(name, "fresh", pace="relaxed"), [factory.session(os.path.join(factory.world.code, name), name, "busy")], False
