"""What stub.sh answers, worked out inside the test process.

Starting stub.sh costs about 4 ms and the suite does it some 9,600 times. conftest.py's Spawned asks answer() first, for
each program that subprocess.run is about to start: where the program is a World's link to stub.sh, answer() gives back
what the script would have printed, its exit code, and does what the script would have done to the log and the files.
Where the answer is not plain it gives None, having changed nothing, and the script is started as ever.

stub.sh is the measure: this file follows it name by name, and test_standin.py holds the two to the same answers. A
change to one is made to both.
"""

import io
import os
import re
import subprocess

NONE = b'{"root": "", "mailboxes": [], "skipped": []}'
SENT = (rb'{"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": '
        rb'"{\"success\": true, \"message\": \"queued there\"}"}]}}' + b"\n")
ASKED = (b'{"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "SendMessage", "input": ',
         b"}]}}\n")
GITHUB = b"https://api.github.com/"
CODE = re.compile(rb"0|[1-9][0-9]{0,2}")
TAKEN = {"stdin", "stdout", "stderr", "env", "cwd", "text", "universal_newlines", "encoding", "errors"}
WHERE = (None, subprocess.PIPE, subprocess.DEVNULL)


class Left(Exception):
    """This call is left to the script."""


class Answered:
    """What subprocess.run needs of a Popen, for a program that was never started."""

    def __init__(self, args, code, out, err, how):
        self.args, self.returncode, self.out, self.err, self.how = args, code, out, err, how

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return None

    def communicate(self, input=None, timeout=None):
        return self.read(self.out), self.read(self.err)

    def read(self, printed):
        if printed is None or not as_text(self.how):
            return printed
        return io.TextIOWrapper(io.BytesIO(printed), encoding=self.how.get("encoding"), errors=self.how.get("errors")).read()

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        return None


def answer(stub, args, how, given):
    """The program args as subprocess.Popen(args, **how) would run it, given the input `given` (None: none), or None
    where it is not a link to stub or its answer is not plain. Nothing is changed before the answer is known whole."""
    try:
        call = Call(stub, args, how, given)
        call.work_out()
    except Left:
        return None
    try:
        with open(call.at(call.here, b"calls.log"), "ab") as log:
            log.write(b"".join(call.log))
    except OSError:
        return None
    call.do()
    return Answered(args, call.code, call.sent_to("stdout"), call.sent_to("stderr"), how)


def as_text(how):
    return bool(how.get("encoding") or how.get("errors") or how.get("text") or how.get("universal_newlines"))


def program(stub, name, env):
    """The path the program is started by, if it is a link to stub, perhaps through another (a venv's pip)."""
    if "/" not in name:
        name = os.path.join(env["PATH"].split(":")[0], name)
    if not os.path.isabs(name):
        raise Left
    target = name
    for _ in range(3):
        try:
            target = os.readlink(target)
        except OSError:
            raise Left from None
        if target == stub:
            return name
    raise Left


class Call:
    def __init__(self, stub, args, how, given):
        if not (isinstance(args, (list, tuple)) and args and all(isinstance(a, str) and "\0" not in a for a in args)):
            raise Left
        if set(how) - TAKEN or ("text" in how and "universal_newlines" in how):
            raise Left
        env = os.environ if how.get("env") is None else how["env"]
        if not all(isinstance(k, str) and isinstance(v, str) and "\0" not in v for k, v in env.items()):
            raise Left
        if not os.path.isabs(env.get("PATH", "").split(":")[0]):
            raise Left
        self.path = os.fsencode(program(stub, args[0], env))
        self.name = self.path.rpartition(b"/")[2]
        self.here = os.fsencode(env["PATH"].split(":")[0])
        self.settings = os.fsencode(env.get("SERVER_TOOLS_SETTINGS", ""))
        self.config = os.fsencode(env.get("CLAUDE_CONFIG_DIR", "")) if self.name in (b"claude", b"session-check") else b""
        self.on = b"on-" + self.config.rpartition(b"/")[2] + b"-" if self.config else b""        # the account's own answers
        cwd = how.get("cwd")
        if not (cwd is None or (isinstance(cwd, str) and os.path.isdir(cwd))):
            raise Left
        self.cwd = os.fsencode(os.path.realpath(os.getcwd() if cwd is None else cwd))
        self.args = [os.fsencode(a) for a in args[1:]]
        self.how, self.stdin = how, self.what_it_reads(how, given)
        if how.get("stdout") not in WHERE or how.get("stderr") not in (*WHERE, subprocess.STDOUT):
            raise Left
        self.log, self.printed, self.code, self.files, self.links = [], [], 0, [], []

    @staticmethod
    def what_it_reads(how, given):
        """Its standard input as bytes; None where that is the test's own."""
        if how.get("stdin") not in WHERE:
            raise Left
        if given is None:
            return None if how.get("stdin") is None else b""
        if not as_text(how):
            if not isinstance(given, bytes):
                raise Left
            return given
        if not isinstance(given, str):
            raise Left
        try:
            pipe = io.TextIOWrapper(io.BytesIO(), encoding=how.get("encoding"), errors=how.get("errors"))
            return given.encode(pipe.encoding, pipe.errors)
        except (LookupError, UnicodeError):
            raise Left from None

    # the script's own words: arg N, what a file holds, its first line, print and echo

    def arg(self, n):
        return self.args[n - 1] if len(self.args) >= n else b""

    @staticmethod
    def at(folder, rel):
        return folder + b"/" + rel

    def holds(self, rel, folder=None):
        """The file's bytes, None where there is no such file; put and take read it through the shell, which drops a NUL."""
        path = self.at(self.here if folder is None else folder, rel)
        if not os.path.isfile(path):
            return None
        try:
            with open(path, "rb") as f:
                return self.plain(f.read())
        except OSError:
            raise Left from None

    @staticmethod
    def plain(text):
        if text is None or b"\0" in text:
            raise Left
        return text

    def print(self, text, stream="stdout"):
        self.printed.append((stream, text))

    def echo(self, text, stream="stdout"):
        if b"\\" in text:                                    # dash's echo would read it as an escape
            raise Left
        self.print(text + b"\n", stream)

    def put(self, rel):
        """Print the file, if there is one; whether there was."""
        text = self.holds(rel)
        if text is not None:
            self.print(text)
        return text is not None

    def show(self, rel, default):
        if self.put(rel):
            self.print(b"\n")
        else:
            self.print(default + b"\n")

    def exit(self, code):
        if not CODE.fullmatch(code) or int(code) > 255:
            raise Left
        self.code = int(code)

    def exit_as(self, text):
        self.exit(self.plain(text).partition(b"\n")[0])

    def exit_if(self, rel, folder=None):
        text = self.holds(rel, folder)
        if text is not None:
            self.exit_as(text)

    # what the script does, in its order

    def work_out(self):
        options = {}
        self.url, previous = b"", b""
        for a in self.args:
            options[previous] = a
            if a.startswith(b"https://"):
                self.url = a
            previous = a
        self.last = previous
        options.pop(b"", None)
        self.mailbox, self.to = options.get(b"--as", b""), options.get(b"--to", b"")
        self.method, self.json = options.get(b"--request", b"GET"), b"--json" in self.args
        self.write_log(options.get(b"--brief", b""))
        if self.told_to_fail():
            return
        does = getattr(self, "do_" + os.fsdecode(self.name).replace("-", "_"), None)
        if does:
            does()

    def write_log(self, brief):
        say = self.log.append
        say(b"prog\0" + self.name + b"\0cwd\0" + self.cwd + b"\n\0")
        for a in self.args:
            say(b"arg\0" + a + b"\0")
        asks = self.name == b"claude" and self.arg(1) == b"-p"
        if self.stdin is None and (self.last == b"-" or asks):
            raise Left
        rest = self.stdin
        if self.last == b"-":
            if self.name == b"curl":
                self.files.append((b"curl-in", self.plain(rest)))
            say(b"stdin\0" + rest + b"\0")
            rest = b""
        if asks:
            self.prompt = self.plain(rest).rstrip(b"\n")
            say(b"stdin\0" + self.prompt + b"\0")
        if self.name == b"conduct" and brief and self.last != b"--brief":
            say(b"brief\0" + self.brief(brief) + b"\0")
        if self.name in (b"server-up", b"server-card"):
            say(b"settings\0" + self.settings + b"\0")
        if self.config:
            say(b"config\0" + self.config + b"\0")
        say(b"end\0.\0")

    def brief(self, path):
        if path.startswith(b"-"):
            raise Left
        try:
            with open(os.path.join(self.cwd, path), "rb") as f:
                return f.read()
        except OSError:
            raise Left from None

    def told_to_fail(self):
        rules = self.holds(b"fail")
        if rules is None:
            return False
        for rule in rules.partition(b"\n")[0].replace(b"\t", b" ").split(b" "):
            prog, _, rest = rule.partition(b":")
            verb, _, code = rest.partition(b":")
            if rule and prog == self.name and verb in (b"", self.arg(1)):
                self.echo(self.name + b": stub failure", "stderr")
                self.exit(code or b"1")
                return True
        return False

    def do_lobster_mail(self):
        verb = self.arg(1)
        if verb == b"duty" and self.args[1:3] == [b"status", b"--all"]:
            self.show(b"duty.json", NONE)
        elif verb == b"check":
            self.show_one_of(b"check-" + self.mailbox + b".json", b"check.json")
        elif verb == b"list":
            box = next((b"list-" + a[2:] for a in reversed(self.args) if a in (b"--open", b"--done")), b"list-new")
            self.show_one_of(box + b"-" + self.mailbox + b".json", box + b".json")
        elif verb == b"send" and self.json:
            self.print(b'{"id": "2026-10-18-0940-bernstein-to-' + self.to + b'", "to": "' + self.to + b'"}\n')
        elif verb == b"handover":
            self.show(b"handover.txt", b"Duty for it released by mac at 2026-10-18T09:40:00Z; its folder is now duty-log")
        elif verb == b"read":
            self.put(b"read-" + self.last + b".txt")

    def show_one_of(self, own, everyones):
        if self.put(own):
            self.print(b"\n")
        else:
            self.show(everyones, b"[]")

    def do_conduct(self):
        if self.arg(1) == b"status":
            if not self.put(b"status.json"):
                self.print(NONE)
        elif self.arg(1) == b"usage":
            if not self.put(b"usage.json"):
                self.print(b'{"readings": 0, "newest": null}\n')
        elif len(self.args) >= 2:
            self.print(b"conduct stub: " + self.arg(1) + b" " + self.arg(2) + b"\n")
        else:
            self.print(b"conduct stub: " + self.arg(1) + b"\n")

    def do_git(self):
        verb = next((a for a in self.args if not a.startswith(b"-")), b"")
        if not verb:
            return
        text = self.holds(b".git/stub-" + verb, self.cwd)
        if text is not None:
            self.print(text)
        else:
            self.put(b"git-" + verb)
        self.exit_if(b".git/stub-" + verb + b"-exit", self.cwd)

    def do_curl(self):
        asked = b"github/" + self.method + b"/" + self.url.removeprefix(GITHUB)
        if self.method == b"POST":
            made = self.files[0][1] if self.files else self.plain(self.holds(b"curl-in"))
            made = made.rstrip(b"\n")
            _, found, after = made.partition(rb'\"name\": \"')
            asked += b"/" + (after if found else made).partition(rb'\"')[0]
        if not self.put(asked):
            self.print(b'{"message": "Not Found"}\n404')

    def do_claude(self):
        verb = self.arg(1)
        if verb == b"auth" and self.arg(2) == b"status":
            self.put(self.on + b"auth.json")
            self.exit_if(self.on + b"auth-exit")
        elif verb == b"agents" and self.arg(2) == b"--json":
            self.show(self.on + b"live.json", b"[]")
        elif verb == b"--bg":
            self.put(b"bg.txt")
            self.lives_on(b"live-after.json")
        elif verb == b"logs":
            self.put(b"logs.txt")
        elif verb == b"stop":
            self.lives_on(b"live-stopped-" + self.arg(2) + b".json", b"live-stopped.json")
            self.print(b"stopped " + self.arg(2) + b"\n")
        elif verb == b"-p" and not self.put(b"ring.txt"):
            before, found, after = self.prompt.partition(b"\n{")
            asked = b"{" + (after if found else before).partition(b"}\n")[0] + b"}"
            self.print(ASKED[0] + asked + ASKED[1])
            self.print(SENT)

    def lives_on(self, *names):
        """The first of these there is, for the account asked, becomes what `agents --json` prints there from now on."""
        for name in names:
            text = self.holds(self.on + name)
            if text is not None:
                self.files.append((self.on + b"live.json", text))
                return

    def do_python3(self):
        if self.args[:2] != [b"-m", b"venv"]:
            return
        if self.arg(3).startswith(b"-") or not self.arg(3):
            raise Left
        folder = os.path.join(self.cwd, self.arg(3), b"bin")
        above = folder
        while not os.path.lexists(above):
            above = os.path.dirname(above)
        if not os.path.isdir(above) or not os.access(above, os.W_OK) or os.path.lexists(self.at(folder, b"pip")):
            raise Left
        self.links.append((folder, b"pip"))

    def do_ps(self):
        self.put(b"ps-time.txt" if self.arg(2) == b"pid=,time=" else b"ps.txt")

    def do_nettop(self):
        self.put(b"nettop.txt")
        self.exit_if(b"nettop-exit")

    def do_server_up(self):
        self.put(self.name + b".json")
        self.exit_if(self.name + b"-exit")

    do_server_card = do_server_up

    def do_figures(self):
        self.put(b"figures.json")

    def do_session_check(self):
        ident = b""
        for before, a in zip(self.args, self.args[1:]):
            if before == b"--transcript":
                ident = a
        if self.arg(1) == b"context" and self.put(self.on + b"context-" + ident + b".json"):
            self.print(b"\n")
            self.exit_as(self.holds(self.on + b"context-" + ident + b"-exit"))
            return
        self.print(b"null\n")
        self.echo(b"Cannot tell: no transcript named " + ident + b" was found.", "stderr")
        self.code = 3

    # once the answer is known

    def do(self):
        for rel, text in self.files:
            with open(self.at(self.here, rel), "wb") as f:
                f.write(text)
        for folder, name in self.links:
            os.makedirs(folder, exist_ok=True)
            os.symlink(self.path, self.at(folder, name))
        for stream, text in self.printed:
            if self.goes(stream) is None:                    # the test's own output, as the script inherits it
                fd = 1 if stream == "stdout" or self.how.get("stderr") == subprocess.STDOUT else 2
                while text:
                    text = text[os.write(fd, text):]

    def goes(self, stream):
        """Where the stream goes: None, subprocess.PIPE or subprocess.DEVNULL."""
        if stream == "stderr" and self.how.get("stderr") == subprocess.STDOUT:
            stream = "stdout"
        return self.how.get(stream)

    def sent_to(self, pipe):
        """What was printed into that pipe, both streams where the one was sent to the other; None where it is no pipe."""
        if self.how.get(pipe) != subprocess.PIPE:
            return None
        both = pipe == "stdout" and self.how.get("stderr") == subprocess.STDOUT
        return b"".join(text for stream, text in self.printed if stream == pipe or both)
