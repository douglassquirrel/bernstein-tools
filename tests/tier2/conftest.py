"""Stubs on PATH for new-lobster's external programs, and a run() that drives main().

Each stub is a small shell script that records its arguments and working folder in calls.log (read back
by World.calls()). A stub
fails when its name is listed in the file `fail` in the stub folder, as `name`, `name:verb` (only that
first argument) or `name:verb:code` (that exit code; 1 otherwise). The lobster-mail stub's
`duty status --all --json` prints the JSON in `duty.json` (default: no mailboxes), and its `check --as NAME` prints
`check-NAME.json` where there is one (World.new_mail() writes it), else
the text in `check.json` (default: `[]`, no new mail); its `list --new` and `list --open` print
`list-new.json` and `list-open.json` (default: `[]`), or `list-new-<mailbox>.json` where there is one for the
mailbox named by `--as`; its `send --json` prints an id made from the recipient; its `read ... ID` prints the
file `read-ID.txt` if there is one. The git stub prints
the file `.git/stub-<verb>` of its working folder, if there is one, for its first argument that is not a flag,
and exits with the number in `.git/stub-<verb>-exit` (World.repo() writes them); where a folder has no
`.git/stub-<verb>`, it prints the stub folder's `git-<verb>` (World.git_answers() writes them), for a folder a run
makes itself. The curl stub prints, for `--request METHOD` (GET without one) and its URL under
https://api.github.com/, the file `github/METHOD/<the rest of the URL>` in the stub folder (World.github() writes
it: the body, a newline and the status, as `--write-out` would add it), or a 404 where there is none; for a POST,
the file is `github/POST/<the rest of the URL>/<the "name" in the data it was given>`. It records what it reads from
standard input after `--config -`. The conduct stub's
`status` prints the text in `status.json` (default: no mailboxes); its other verbs print "conduct stub: "
and their first two arguments, and a `--brief FILE` is read into the call's record as `brief`. The claude
stub's `agents --json` prints the text in `live.json` (default: `[]`, no session alive; World.live() writes it).
Its `--bg` prints `bg.txt`, if there is one, and makes `live-after.json` what `agents --json` prints from then on;
its `stop ID` makes `live-stopped-ID.json` or `live-stopped.json` what `agents --json` prints and says "stopped ID"; its `logs` prints
`logs.txt`; its `-p` records the prompt and prints `ring.txt`, or, with none, what a one-shot that sent
exactly what it was asked to send would print. The ps stub prints `ps.txt` (a World's default: CLAUDE, one session that runs nothing;
World.processes() writes it); the settings name it as PS. The server-up and server-card stubs print `server-up.json`
and `server-card.json` and exit with the number in `server-up-exit` and `server-card-exit` (World.server() writes them), and
record the SERVER_TOOLS_SETTINGS they were given as `settings`. Given a CLAUDE_CONFIG_DIR, claude and session-check record it as `config` and
answer for that Claude account, from files whose names begin `on-<the folder's name>-` (World.account() makes the folder; live(), figure()).
"""

import datetime
import io
import json
import os
import shutil
import subprocess
import sys

import pytest
import standin

from bernstein import newlobster

# The stub is stub.sh, beside this file. A shell script, not Python: a stub is started over a thousand times
# in a run of the suite, and /bin/sh starts in about a quarter of the time. One file, linked into each
# World's bin under each program's name, not written afresh for each test: macOS takes 40 to 160 ms over the
# first run of a script file it has not seen and about 7 over a new link to one it has (15 November 2026).
# Every program it runs is named by its full path, so that it still works when a test's PATH holds the
# stubs alone, and it finds its World's bin as the first folder of PATH. The log is NUL-separated pairs
# (key, value), one record a call: prog, cwd, arg (once for each argument), then stdin and brief when there
# are any, then end. A test that needs a different stub removes the link and writes its own file.
# Since 24 December 2026 most calls never start it: standin.py, beside this file, answers in the test process, for a
# program that subprocess.run starts, exactly what stub.sh would (test_standin.py holds the two together). What stub.sh
# does is changed in both. stub.sh itself still answers a command run as a real program and whatever is not plain.
STUB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stub.sh")
with open(STUB, "rb") as _f:
    STUB_AS_COMMITTED = _f.read()


def pytest_sessionfinish(session, exitstatus):
    """Every World links to the one stub, so a test that wrote to its link would have changed it for all."""
    with open(STUB, "rb") as f:
        assert f.read() == STUB_AS_COMMITTED, "a test wrote over tests/tier2/stub.sh: restore it with git"


def read_calls(path):
    """The stubs' log as [{"prog", "args", "cwd"} and "stdin" or "brief" when the call had one]."""
    with open(path, "rb") as f:
        fields = f.read().decode("utf-8").split("\0")
    calls, entry = [], None
    for key, value in zip(fields[0::2], fields[1::2]):
        if key == "prog":
            entry = {"prog": value, "args": []}
        elif key == "arg":
            entry["args"].append(value)
        elif key == "cwd":
            entry["cwd"] = value[:-1]          # what pwd prints, without its line end
        elif key == "end":
            calls.append(entry)
        else:
            entry[key] = value
    return calls


TEMPLATE = {
    "README.md": "The test template.\n",
    "common/sections/rule.md": "Rule for {{SELF}}, sister {{SISTER}}.\n",
    "common/sections/repo-private.md": "{{TOOLS}} is private.\n",
    "common/sections/repo-public.md": "{{TOOLS}} is public.\n",
    "common/inbox/README.md": "Inbox of {{SELF}}.\n",
    "common/lobster.conf": "KIND={{KIND}}\nMODEL={{MODEL_SETTING}}\nEFFORT={{EFFORT}}\n",
    "non-code/CLAUDE.md": "# {{NAME}}\n\n{{> sections/rule.md}}\n\n{{to fill: the purpose}}\n",
    "non-code/START-HERE.txt": "Start {{NAME}} on {{DATE}}.\n",
    "non-code/.gitignore": "inbox/*\n",
    "code/CLAUDE.md": "# {{TOOLS}}\n{{> sections/repo-{{VISIBILITY}}.md}}\n",
    "code/START-HERE.txt": "Start {{TOOLS}}.\n",
    "code/PLAN.md": "Plan for {{TOOLS}}.\n",
    "code/pyproject.toml": "addopts = \"--cov={{PACKAGE}}\"\n",
    "code/requirements-dev.txt": "pytest\n",
    "code/tools.conf.example": "# ~/.{{TOOLS}}.conf\n",
    "code/LICENSE": "MIT {{YEAR}}\n",
}


RUN = subprocess.run.__code__


class Spawned(subprocess.Popen):
    """subprocess.Popen that finds the program on the PATH it is given itself and leaves close_fds off, for then macOS starts it with
    posix_spawn; otherwise it forks, copying the whole test process each of the many thousand times. Nothing else changes: the program
    sees the same argv, and Python's own files are never inherited (PEP 446). With a cwd it forks as ever. starts counts the programs
    started, for the tests of the stand-in. Where subprocess.run asks for a World's stand-in, no program is started: standin.py
    answers, or gives None and the program is started as ever."""

    starts = 0

    def __new__(cls, args, *more, **how):
        asker = sys._getframe(1)
        if asker.f_code is RUN and not more:
            answered = standin.answer(STUB, args, how, asker.f_locals["input"])
            if answered is not None:
                return answered
        return super().__new__(cls)

    def __init__(self, args, *more, **how):
        Spawned.starts += 1
        if not more and how.get("cwd") is None and isinstance(args, (list, tuple)) and not (
                {"shell", "executable", "preexec_fn", "start_new_session", "pass_fds"} & set(how)):
            env = how.get("env")
            found = shutil.which(args[0], path=(os.environ if env is None else env).get("PATH"))
            if found:
                how.update(executable=found, close_fds=False)
        super().__init__(args, *more, **how)


subprocess.Popen = Spawned


# The conduct verbs that never read the template: a World lays it down (some twenty files and folders) only when something may read it.
WITHOUT_TEMPLATE = {"stop", "watch", "ring", "waiting", "status", "tokens", "usage", "dormant", "wake", "dream", "reset", "finish", "cancel", "check"}


def write_tree(root, files):
    for rel, text in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)


def tree(root):
    """Every file under root, with its bytes, but for the empty locks conduct start and restart take in ~/.bernstein/starts (test_one_start.py)."""
    found = {}
    for here, _, names in os.walk(root):
        for n in names:
            if here.endswith(os.path.join(".bernstein", "starts")) and n.endswith(".lock"):
                continue
            p = os.path.join(here, n)
            with open(p, "rb") as f:
                found[os.path.relpath(p, root)] = f.read()
    return found


# conduct's clock: the date for every verb, and the time of day for a dream's finish time.
NOW = datetime.datetime(2026, 10, 18, 9, 40, tzinfo=datetime.timezone.utc)


CLAUDE = " 4242     1 05:00:00 claude\n"           # what `ps` lists of a session that runs nothing of its own: the process number that the tests' sessions have


class World:
    def __init__(self, base):
        self.home = os.path.join(base, "home sq")          # a space, on purpose
        self.bin = os.path.join(base, "bin")
        self.unmade = os.path.join(base, "tmpl")            # the template: see the property
        self.non_code = os.path.join(self.home, "projects", "non-code")
        self.code = os.path.join(self.home, "projects", "code")
        self.mail = os.path.join(self.home, "projects", "mail")
        for d in (self.home, self.bin, self.non_code, self.code, self.mail):
            os.makedirs(d, exist_ok=True)
        for prog in ("git", "backlog", "lobster-mail", "python3", "open", "conduct", "claude", "ps", "nettop", "server-up",
                     "server-card", "curl", "session-check", "figures"):
            os.symlink(STUB, os.path.join(self.bin, prog))
        self.conf = os.path.join(base, "bernstein.conf")
        self.write_conf("")
        self.processes(CLAUDE)

    @property
    def template(self):
        """The template's folder, laid down the first time it is asked for: by a test, or by a command that may read it."""
        path = os.path.join(os.path.dirname(self.bin), "tmpl")
        if self.unmade:
            self.unmade = None
            write_tree(path, TEMPLATE)
        return path

    def write_conf(self, extra):
        with open(self.conf, "w") as f:
            # PS and SESSION_CHECK last, so that a test's own lines keep the numbers its words give them; session-check
            # is the stand-in unless a test names another, so that no test runs the real one
            f.write("TEMPLATE={}\nNON_CODE_DIR={}\nCODE_DIR={}\nMAIL_ROOT={}\nLOBSTER_MAIL={}\nPYTHON={}\n{}{}PS={}\nNETTOP={}\n{}".format(
                os.path.join(os.path.dirname(self.bin), "tmpl"), self.non_code, self.code, self.mail, os.path.join(self.bin, "lobster-mail"),
                os.path.join(self.bin, "python3"), extra, "\n" if extra and not extra.endswith("\n") else "",
                os.path.join(self.bin, "ps"), os.path.join(self.bin, "nettop"),
                "" if "SESSION_CHECK=" in extra else f"SESSION_CHECK={os.path.join(self.bin, 'session-check')}\n"))

    def env(self):
        """The environment a command is run in: BERNSTEIN_CONF names the world's settings file, or is not set where a test makes `conf` None, and
        the command then goes by ~/.bernstein.conf in the invented home folder."""
        found = {"PATH": self.bin + os.pathsep + "/usr/bin:/bin", "HOME": self.home}
        return found if self.conf is None else dict(found, BERNSTEIN_CONF=self.conf)

    def fail(self, *progs):
        with open(os.path.join(self.bin, "fail"), "w") as f:
            f.write(" ".join(progs))

    def mailboxes(self, names, skipped=()):
        with open(os.path.join(self.bin, "duty.json"), "w") as f:
            json.dump({"root": self.mail, "mailboxes": [{"mailbox": n, "duty": None} for n in names],
                       "skipped": list(skipped)}, f)

    def duty(self, boxes, holder="mac", pace=None, reported=None):
        """Set the duty listing: {mailbox: None (nobody), "fresh", "stale", "changing" or "handed over"}. holder is
        the session that holds each duty: mac (Claude Code on the Mac) or device (a Claude Cowork session)."""
        listing = []
        for name, state in boxes.items():
            duty = None
            if state in ("fresh", "stale"):
                duty = {"mailbox": name, "holder": holder, "since": "2026-10-18T09:00:00Z",
                        "last_beat": "2026-10-18T09:30:00Z", "stale": state == "stale", "minutes": 3}
            listing.append({"mailbox": name, "duty": duty, "new": 0, "open": 0,
                            "handover_waiting": state == "handed over", "duty_changing": state == "changing"})
            if pace:
                listing[-1]["pace"] = pace
            if reported:
                listing[-1]["reported"] = reported
        self.listing(listing)

    def listing(self, entries, skipped=()):
        """Set the duty listing to these mailbox entries, as lobster-mail would print them. A handover that waits is in the new mail too, unless the
        test has set that itself: one of 09:20."""
        with open(os.path.join(self.bin, "duty.json"), "w") as f:
            json.dump({"root": self.mail, "mailboxes": entries, "skipped": list(skipped)}, f)
        left = [entry["mailbox"] for entry in entries if entry.get("handover_waiting")]
        if left and not self.mail_set:
            self.waiting([(name, "2026-10-18T09:20:00Z", "Handover 2026-10-18 09:20Z") for name in left])
            self.mail_set = False

    def account(self, name="second", signed_in=True):
        """An invented folder of a further Claude account, as `claude` leaves one that was signed in to there once; its path. signed_in: whether
        `claude auth status` says that it still is."""
        folder = os.path.join(self.home, f".claude-{name}")
        write_tree(folder, {".claude.json": "{}", "projects/README": "transcripts\n"})
        with open(os.path.join(self.bin, f"on-.claude-{name}-auth-exit"), "w") as f:
            f.write("0" if signed_in else "1")
        return folder

    def live(self, sessions, account=None):
        """Set what `claude agents --json` prints: the sessions alive, as a list, or the raw text. account: on which further Claude account."""
        with open(os.path.join(self.bin, ("" if account is None else f"on-.claude-{account}-") + "live.json"), "w", encoding="utf-8") as f:
            f.write(sessions if isinstance(sessions, str) else json.dumps(sessions))

    def app_record(self, ident, **more):
        """The app's own record of the session whose id `claude agents` gives as ident, with these fields beside; its path."""
        folder = os.path.join(self.home, "Library", "Application Support", "Claude", "claude-code-sessions", "acct", "org")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"local_{ident}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"cliSessionId": ident, **more}, f)
        return path

    def figure(self, transcript_id, percent=None, tokens=None, window=1000000, as_of="2026-10-18T09:12:00Z", warn=None,
               code=None, text=None, measures=None, account=None):
        """What the session-check stand-in prints for `context --json --transcript ID`: the figure (an object as JSON,
        or text as it is) and the exit code it exits with (0, or 1 when warn is true). A transcript id with nothing set
        gets `null` and exit 3, as the real one gives for a transcript it cannot find."""
        if text is None:
            tokens = tokens if tokens is not None else percent * window // 100
            percent = percent if percent is not None else round(100 * tokens / window)
            text = json.dumps({"tokens": tokens, "window": window, "percent": percent, "as_of": as_of,
                               "warn": bool(warn), **(measures or {})})
        on = "" if account is None else f"on-.claude-{account}-"
        with open(os.path.join(self.bin, f"{on}context-{transcript_id}.json"), "w", encoding="utf-8") as f:
            f.write(text)
        with open(os.path.join(self.bin, f"{on}context-{transcript_id}-exit"), "w") as f:
            f.write(str(code if code is not None else (1 if warn else 0)))

    def server(self, up=None, up_exit=0, card=None, card_exit=0):
        """Set what the server-up and server-card stubs print (objects as JSON, text as it is) and exit with."""
        for name, said, code in (("server-up", up, up_exit), ("server-card", card, card_exit)):
            if said is not None:
                with open(os.path.join(self.bin, f"{name}.json"), "w", encoding="utf-8") as f:
                    f.write(said if isinstance(said, str) else json.dumps(said))
            with open(os.path.join(self.bin, f"{name}-exit"), "w") as f:
                f.write(str(code))

    def github(self, method, path, status, body):
        """What the curl stub prints for METHOD https://api.github.com/PATH: body (an object as JSON), then the status."""
        p = os.path.join(self.bin, "github", method, path)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(f"{body if isinstance(body, str) else json.dumps(body)}\n{status}")

    def git_answers(self, **verbs):
        """What the git stub prints for each verb in a folder with no .git/stub-<verb> of its own."""
        for verb, text in verbs.items():
            with open(os.path.join(self.bin, "git-" + verb.replace("_", "-")), "w") as f:
                f.write(text)

    def processes(self, text):
        """Set what `ps -axo pid=,command=` prints."""
        with open(os.path.join(self.bin, "ps.txt"), "w", encoding="utf-8") as f:
            f.write(text)

    def ps_time(self, text):
        """Set what `ps -axo pid=,time=` prints (processor time)."""
        with open(os.path.join(self.bin, "ps-time.txt"), "w", encoding="utf-8") as f:
            f.write(text)

    def nettop(self, text, exit_code=None):
        """Set what `nettop -P -x -L 1` prints, and the exit code it ends with (None: 0)."""
        with open(os.path.join(self.bin, "nettop.txt"), "w", encoding="utf-8") as f:
            f.write(text)
        if exit_code is not None:
            with open(os.path.join(self.bin, "nettop-exit"), "w") as f:
                f.write(str(exit_code))

    @property
    def looks(self):
        """Where conduct keeps the last look at the jobs (the setting LOOKS, by default under the home folder)."""
        return os.path.join(self.home, ".bernstein", "looks.json")

    mail_set = False        # whether the test has set the new mail itself

    def waiting(self, messages):
        """Set the new mail `lobster-mail check --json` lists: (sender, date, subject) each, or the raw text."""
        text = messages if isinstance(messages, str) else json.dumps(
            [{"id": f"m{i}", "from": who, "date": date, "subject": subject, "box": "new"}
             for i, (who, date, subject) in enumerate(messages)])
        with open(os.path.join(self.bin, "check.json"), "w") as f:
            f.write(text)
        self.mail_set = True

    def new_mail(self, mailbox, messages):
        """Set what `lobster-mail check --as MAILBOX --json` prints: (id, sender, date, subject) each, or the raw text."""
        text = messages if isinstance(messages, str) else json.dumps(
            [{"id": ident, "from": who, "date": date, "subject": subject, "box": "new"}
             for ident, who, date, subject in messages])
        with open(os.path.join(self.bin, f"check-{mailbox}.json"), "w") as f:
            f.write(text)

    def boxed(self, box, messages):
        """Set what `lobster-mail list --new` or `--open --json` prints: (id, sender, subject) each, or the raw text."""
        text = messages if isinstance(messages, str) else json.dumps(
            [{"id": ident, "from": who, "date": "2026-10-18T08:00:00Z", "subject": subject, "box": box}
             for ident, who, subject in messages])
        with open(os.path.join(self.bin, f"list-{box}.json"), "w") as f:
            f.write(text)

    def project(self, name, kind, public=False, under="", sister=None, claws=()):
        """A project folder with its lobster.conf, as new-lobster makes it, perhaps in a subfolder. A code
        project with sister "" is a lone claw; a non-code project's claws are its further claws."""
        if kind == "non-code":
            folder = os.path.join(self.non_code, under, name)
            sister = name + "-tools" if sister is None else sister
        else:
            sister = name[: -len("-tools")] if sister is None else sister
            base = os.path.join(self.code, under)
            folder = os.path.join(base, name + "-code") if public else os.path.join(base, name)
        os.makedirs(os.path.join(folder, name) if public else folder, exist_ok=True)
        with open(os.path.join(folder, "lobster.conf"), "w") as f:
            f.write(f"KIND={kind}\nSELF={name}\nSISTER={sister}\nMODEL=opus\nEFFORT=high\n")
            if claws:
                f.write("CLAWS={}\n".format(" ".join(claws)))
        with open(os.path.join(folder, "START-HERE.txt"), "w") as f:
            f.write(f"Start {name}.\n")
        return folder

    def conductor(self, name, claw=None, under="", outer=True, extra=""):
        """A conductor's folder in the code folder (<name>-code/, or <name>/ without outer): its lobster.conf,
        a CLAUDE.md and a git repository, and no START-HERE.txt, for it is outside the template. claw is
        what its SISTER names (default <name>-tools); the claw itself is laid down with project()."""
        folder = os.path.join(self.code, under, name + "-code" if outer else name)
        claw = name + "-tools" if claw is None else claw
        write_tree(folder, {"lobster.conf": f"KIND=conductor\nSELF={name}\nSISTER={claw}\nMODEL=fable\nEFFORT=xhigh\n"
                                            + extra,
                            "CLAUDE.md": "The conductor's own rules.\n", ".git/HEAD": "ref: refs/heads/main\n"})
        return folder

    def repo(self, folder, remote="origin", ahead=0, changed=(), upstream=True):
        """Make folder a git repository as the git stub sees it: what `git remote` prints (remote="" for
        none), how many commits `git rev-list --count` says are ahead (upstream=False: exit 128, as git
        does with no upstream branch), and the lines `git status --porcelain` prints."""
        files = {".git/HEAD": "ref: refs/heads/main\n", ".git/stub-remote": remote + "\n" if remote else "",
                 ".git/stub-status": "".join(line + "\n" for line in changed)}
        if upstream:
            files[".git/stub-rev-list"] = f"{ahead}\n"
        else:
            files[".git/stub-rev-list-exit"] = "128\n"
        write_tree(folder, files)
        return folder

    def conduct(self, *argv, sleep=None, now=NOW):
        from bernstein import conduct
        if argv[:1] and argv[0] not in WITHOUT_TEMPLATE:
            _ = self.template
        out, err = io.StringIO(), io.StringIO()
        env = self.env()
        code = conduct.main(list(argv), env=env, today=now, out=out, err=err,
                            sleep=sleep or (lambda seconds: None))
        return code, out.getvalue(), err.getvalue()

    def status(self, text):
        """What the conduct stub prints for status --json (default: no mailboxes)."""
        with open(os.path.join(self.bin, "status.json"), "w") as f:
            f.write(text)

    def podium(self, *argv, **injected):
        """Run podium's main against the conduct stub. Without serve= it serves nothing and returns at once."""
        from bernstein import podium
        out, err = io.StringIO(), io.StringIO()
        env = self.env()
        injected.setdefault("conduct", os.path.join(self.bin, "conduct"))
        injected.setdefault("token", "tok-en")
        injected.setdefault("serve", lambda server: None)
        injected.setdefault("clock", lambda: NOW)
        code = podium.main(list(argv), env=env, out=out, err=err, **injected)
        return code, out.getvalue(), err.getvalue()

    def rename(self, *argv, token=None):
        """Run rename-lobster's main; token= puts GITHUB_TOKEN in its environment, as secrets run would."""
        from bernstein import rename
        _ = self.template
        out, err = io.StringIO(), io.StringIO()
        env = self.env()
        if token is not None:
            env["GITHUB_TOKEN"] = token
        code = rename.main(list(argv), env=env, today=NOW, out=out, err=err, sleep=lambda seconds: None)
        return code, out.getvalue(), err.getvalue()

    def promote(self, *argv):
        """Run promote-lobster's main."""
        from bernstein import promote
        _ = self.template
        out, err = io.StringIO(), io.StringIO()
        env = self.env()
        code = promote.main(list(argv), env=env, today=NOW, out=out, err=err, sleep=lambda seconds: None)
        return code, out.getvalue(), err.getvalue()

    def conform(self, *argv):
        from bernstein import conform
        _ = self.template
        out, err = io.StringIO(), io.StringIO()
        env = self.env()
        code = conform.main(list(argv), env=env, out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def local_history(self, *argv, path=None):
        """Run local-history's main. path= replaces PATH (the stubs alone, to make a program truly missing)."""
        from bernstein import localhistory
        out, err = io.StringIO(), io.StringIO()
        env = {"PATH": path or self.bin + os.pathsep + "/usr/bin:/bin", "HOME": self.home,
               "BERNSTEIN_CONF": self.conf}
        code = localhistory.main(list(argv), env=env, out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def outer(self, name, lobster=True, files=None):
        """The folder around a public checkout: its own files, the checkout (a folder with a .git), and
        things that are left out of a local history. Without lobster=True it has no lobster.conf."""
        folder = os.path.join(self.code, name + "-code")
        laid = {"CLAUDE.md": "rules\n", "DIARY.md": "a diary of some length\n", name + "/.git/HEAD": "ref\n",
                name + "/code.py": "pass\n", "_to_delete/old.md": "old\n", ".venv/bin/pip": "x\n",
                "inbox/README.md": "inbox\n", "inbox/sample.dat": "real data\n"}
        if lobster:
            laid["lobster.conf"] = f"KIND=code\nSELF={name}\nSISTER=\nMODEL=opus\nEFFORT=high\n"
        laid.update(files or {})
        write_tree(folder, laid)
        return folder

    def calls(self):
        p = os.path.join(self.bin, "calls.log")
        return read_calls(p) if os.path.exists(p) else []

    def run(self, *argv):
        _ = self.template
        out, err = io.StringIO(), io.StringIO()
        env = self.env()
        code = newlobster.main(list(argv), env=env, today=datetime.date(2026, 10, 18), out=out, err=err)
        return code, out.getvalue(), err.getvalue()


@pytest.fixture
def world(tmp_path):
    return World(str(tmp_path))
