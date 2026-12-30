"""The stand-in programs, answered inside the test process.

A command under test starts its external programs with subprocess.run. Where the program is a World's link to
tests/tier2/stub.sh, tests/tier2/standin.py answers in the test process what the shell script would have answered, and
no program is started. Everything else still starts the script itself: a command run as a real program, a start not
made by subprocess.run, a link a test has replaced with a program of its own, and any call whose answer by the script
is not plain. These tests hold the two to the same answers, exit codes, log and files, and pin which calls are left to
the script.
"""

import os
import shutil
import subprocess
import threading

import conftest
from conftest import World, write_tree

ODD = 'a "b" $HOME `x` \\n \\\\ é\tlast'
ROUNDS = ("nothing canned", "canned", "made to fail")
ANSWERS = {
    "duty.json": '{"a": "' + ODD + '"}', "check.json": "[0]", "check-soups.json": "[1]\n\n", "list-new.json": "no end",
    "list-new-soups.json": "[5]\n", "list-open-soups.json": "", "read-m1.txt": ODD + "\n\n  indented\n",
    "read-bad.txt": b"\xff\r\nx\ry\n", "status.json": "{}\n", "usage.json": "{}", "git-log": "one\ntwo", "live.json": "[]\n",
    "live-after.json": "[2]", "live-stopped.json": "[3]", "live-stopped-s2.json": "[4]", "bg.txt": "\x1b[1mbg\x1b[0m\n",
    "logs.txt": "l\n", "auth.json": "{}", "ring.txt": "rung\n", "ps.txt": "  1 a\n", "ps-time.txt": " 1 0:01\n",
    "nettop.txt": ",x\n", "nettop-exit": "3\n", "server-up.json": "{}", "server-up-exit": "4", "server-card.json": "[]",
    "figures.json": "{}", "context-t1.json": "{}", "context-t1-exit": "1", "github/GET/user": '{"login": "x"}\n200',
    "github/POST/user/repos/n1": "made\n201", "github/POST/user/repos/plain": "made plain\n201",
    "github/GET/https://elsewhere.example/user": "elsewhere\n200", "on-.claude-x-live.json": "[9]", "on-.claude-x-auth.json": '{"loggedIn": true}',
    "on-.claude-x-live-after.json": "[92]", "on-.claude-x-live-stopped-s1.json": "[93]",
    "on-.claude-x-context-t1.json": '{"x": 1}', "on-.claude-x-context-t1-exit": "0", "on-.claude-y-auth-exit": "1",
}
IN_THE_FOLDER = {".git/stub-status": " M a\n?? b", ".git/stub-push-exit": "128\n", ".git/stub-rev-list": "3\n",
                 ".git/stub-rev-list-exit": "0"}
FAILING = "git:push:5 open\tlobster-mail:check pip claude:-p:7 session-check:context:0  conduct:status:9 curl::6"


def really(argv, input=None, capture_output=False, check=False, timeout=None, **how):
    """What subprocess.run does, written out, so that the program is truly started: only a start that subprocess.run
    itself makes is answered in the test process."""
    if input is not None:
        how["stdin"] = subprocess.PIPE
    if capture_output:
        how["stdout"] = how["stderr"] = subprocess.PIPE
    with subprocess.Popen(argv, **how) as started:
        out, err = started.communicate(input, timeout=timeout)
    if check and started.returncode:
        raise subprocess.CalledProcessError(started.returncode, started.args, output=out, stderr=err)
    return subprocess.CompletedProcess(started.args, started.returncode, out, err)


def given(**how):
    """What subprocess.run is given with a call."""
    return how


def lay(base, kind):
    """A World at base with a folder to work in and another beside it, and what the round cans."""
    w = World(base)
    work, other = os.path.join(base, "wo rk"), os.path.join(base, "other")
    write_tree(work, {"BRIEF": ODD, ".git/HEAD": "x\n"})
    write_tree(other, {".git/stub-log": "the other folder's log\n", "BRIEF": "the other brief"})
    if kind != "nothing canned":
        write_tree(work, IN_THE_FOLDER)
        for rel, text in ANSWERS.items():
            path = os.path.join(w.bin, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(text if isinstance(text, bytes) else text.encode("utf-8"))
    if kind == "made to fail":
        with open(os.path.join(w.bin, "fail"), "w") as f:
            f.write(FAILING)
    return w, work, other


def the_calls(w, work, other):
    """Every call as (argv, what subprocess.run is given with it): each thing the stand-in does, with and without its
    canned answer, and each way a command starts a program."""
    env = {"PATH": w.bin + ":/usr/bin:/bin", "HOME": w.home}
    plain = {"capture_output": True, "text": True, "env": env}             # how nearly every command starts a program
    calls = [(list(argv), dict(plain)) for argv in (
        ["lobster-mail", "duty", "status", "--all", "--json"], ["lobster-mail", "duty", "status"],
        ["lobster-mail", "check", "--as", "soups"], ["lobster-mail", "check", "--as", "other"], ["lobster-mail", "check"],
        ["lobster-mail", "list", "--as", "soups", "--new"], ["lobster-mail", "list", "--as", "soups", "--open"],
        ["lobster-mail", "list", "--open", "--as", "other"], ["lobster-mail", "list", "--done", "--as", "other"], ["lobster-mail", "list", "--done", "--as", "soups"], ["lobster-mail", "list"], ["lobster-mail", "list", "--as"],
        ["lobster-mail", "send", "--to", "soups", "--json"], ["lobster-mail", "send", "--to", ODD, "--json"],
        ["lobster-mail", "handover", "--as", "soups"], ["lobster-mail", "read", "m1"], ["lobster-mail", "read", "m2"], ["lobster-mail", "read"], ["lobster-mail", "pace"],
        ["lobster-mail"],
        ["conduct", "status", "--json"], ["conduct", "usage"], ["conduct", "start", ODD], ["conduct", "x"], ["conduct"],
        ["conduct", "start", "x", "--brief", "BRIEF"], ["conduct", "start", "--brief"], ["conduct", "--brief", "BRIEF", "--brief"],
        ["conduct", "start", "--brief", os.path.join(work, "BRIEF"), "x"],
        ["git", "-C", "log"], ["git", "log"], ["git", "status", "--porcelain"], ["git", "push"], ["git", "rev-list", "--count"],
        ["git"], ["git", "--version"], ["git", ""], ["git", "/abs/olute"],
        ["claude", "auth", "status"], ["claude", "auth"], ["claude", "agents", "--json"], ["claude", "--bg", "x"],
        ["claude", "agents", "--json"], ["claude", "stop", "s1"], ["claude", "agents", "--json"], ["claude", "stop", "s2"],
        ["claude", "agents", "--json"], ["claude", "stop"], ["claude", "logs", "s"], ["claude"],
        ["ps", "-axo", "pid=,time="], ["ps", "-axo", "pid=,command="], ["ps"], ["nettop", "-P", "-x"],
        ["server-up", "--json"], ["server-card", "status"], ["figures", "--json"],
        ["session-check", "context", "--json", "--transcript", "t1"], ["session-check", "context", "--transcript", "t2"],
        ["session-check", "context", "--transcript"], ["session-check", "start"], ["session-check"],
        ["open", "claude://x?q=" + ODD], ["open"], ["open", "x\udcffy"], ["backlog", "init", "x"],
        ["python3", "-c", "pass"], ["python3", "-m", "venv", "VENV"],
        [os.path.join(work, "VENV", "bin", "pip"), "install", "-r", "x.txt"],
        [os.path.join(w.bin, "git"), "log"],
        ["curl", "https://api.github.com/none"],
        ["curl", "--request", "GET", "https://api.github.com/user"], ["curl", "https://elsewhere.example/user"], ["curl"],
        ["curl", "--request"],
    )]
    for argv, how in calls:
        how["cwd"] = work
    body = "body " + ODD + "\nno end"
    prompt = 'Say\n{"to": "' + ODD.replace('"', '\\"') + '"}\nend\n\n'
    data = 'data = "{\\"name\\": \\"n1\\", \\"private\\": true}"\n'

    def call(*argv, **how):
        calls.append((list(argv), dict({"env": env, "cwd": work}, **how)))

    # what a program reads from standard input, as text and as bytes
    call("lobster-mail", "send", "--to", "soups", "--json", "-", capture_output=True, text=True, input=body)
    call("lobster-mail", "send", "--subject", ODD, "-", capture_output=True, input=body.encode("utf-8") + b"\0\xff")
    call("lobster-mail", "send", "-", capture_output=True, text=True, input="")
    call("lobster-mail", "send", "-", capture_output=True, text=True, stdin=subprocess.DEVNULL)
    call("lobster-mail", "send", "-", capture_output=True, encoding="latin-1", input="caf\u00e9\r\n")
    call("lobster-mail", "send", "--json", capture_output=True, text=True, input="not read")
    call("claude", "-p", "--x", capture_output=True, text=True, input=prompt)
    call("claude", "-p", capture_output=True, text=True, input="no braces at all")
    call("claude", "-p", capture_output=True, text=True, input='two\n{"a": 1}\nand\n{"b": 2}\n')
    call("claude", "-p", "-", capture_output=True, text=True, input=prompt)
    call("claude", "-p", capture_output=True, text=True, stdin=subprocess.DEVNULL)
    call("curl", "--request", "GET", "https://api.github.com/user", "--config", "-", capture_output=True, text=True,
         input="header = x\n")
    call("curl", "--request", "POST", "https://api.github.com/user/repos", "-", capture_output=True, text=True, input=data)
    call("curl", "--request", "POST", "https://api.github.com/user/repos", capture_output=True, text=True)
    call("curl", "--request", "POST", "https://api.github.com/user/repos", "-", capture_output=True, text=True,
         input="no name in it")
    call("curl", "--request", "POST", "https://api.github.com/user/repos", "-", capture_output=True, text=True, input="plain")
    call("curl", "https://api.github.com/none", "-", capture_output=True, text=True, input="")
    # where what a program prints goes
    call("conduct", "start", "to", "the test's own output")
    call("session-check", "context", "--transcript", "to the test's own error output")
    call("git", "push", "origin")
    call("conduct", "start", "nowhere", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    call("session-check", "context", "--transcript", "both in one", stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    call("session-check", "context", "--transcript", "both to the output", stderr=subprocess.STDOUT)
    call("session-check", "context", "--transcript", "only the errors", stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    call("git", "push", stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    # how what it prints is read
    call("lobster-mail", "read", "m1", capture_output=True)
    call("lobster-mail", "read", "bad", capture_output=True)
    call("lobster-mail", "read", "bad", capture_output=True, encoding="utf-8", errors="replace")
    call("lobster-mail", "read", "bad", capture_output=True, errors="ignore")
    call("lobster-mail", "read", "bad", capture_output=True, encoding="latin-1")
    call("lobster-mail", "read", "m1", capture_output=True, universal_newlines=True)
    call("conduct", "usage", stdout=subprocess.PIPE, text=True)
    # the rest of what subprocess.run takes
    call("git", "push", capture_output=True, text=True, check=True)
    call("git", "status", capture_output=True, text=True, check=True, timeout=5)
    call("session-check", "context", "--transcript", "t9", capture_output=True, text=True, check=True)
    call("server-up", "--json", capture_output=True, text=True, check=False, timeout=20, stdin=subprocess.DEVNULL)
    # the folder it runs in and what it is given as its environment
    call("git", "log", capture_output=True, text=True, cwd=other)
    call("conduct", "start", "x", "--brief", "BRIEF", capture_output=True, text=True, cwd=other)
    call("git", "status", capture_output=True, text=True, cwd=None)
    call("python3", "-m", "venv", os.path.join(other, "deep", "VENV"), capture_output=True, text=True, cwd=None)
    call("server-up", "--json", capture_output=True, text=True, env=dict(env, SERVER_TOOLS_SETTINGS="/s e/t.conf"))
    call("server-card", "status", capture_output=True, text=True, env=dict(env, SERVER_TOOLS_SETTINGS=""))
    for account in (".claude-x", ".claude-y", ""):          # a second Claude account, by the folder that CLAUDE_CONFIG_DIR names
        there = dict(env, CLAUDE_CONFIG_DIR=account and "/h ome/" + account)
        call("claude", "agents", "--json", capture_output=True, text=True, env=there)
        call("claude", "auth", "status", capture_output=True, text=True, env=there)
        for argv in (("--bg", "x"), ("agents", "--json"), ("stop", "s1"), ("agents", "--json")):
            call("claude", *argv, capture_output=True, text=True, env=there)
        call("session-check", "context", "--transcript", "t1", capture_output=True, text=True, env=there)
        call("git", "status", capture_output=True, text=True, env=there)
    call("git", "status", "--porcelain", capture_output=True, text=True, env=None)
    call("ps", "-axo", "pid=,command=", capture_output=True, text=True, env={"PATH": w.bin})
    return calls


def said(run, argv, how, capfd):
    """What one call gave back, or raised, and what reached the test's own output and error output."""
    try:
        done = run(argv, **how)
        back = (done.args, done.returncode, done.stdout, done.stderr)
    except subprocess.CalledProcessError as e:
        back = ("raised", e.cmd, e.returncode, e.output, e.stderr)
    return back, tuple(capfd.readouterr())


def left(base):
    """Everything under base: each file's bytes, each link's target, each folder."""
    found = {}
    for here, folders, names in os.walk(base):
        for name in folders + names:
            path = os.path.join(here, name)
            if os.path.islink(path):
                found[os.path.relpath(path, base)] = ("link", os.readlink(path))
            elif os.path.isdir(path):
                found[os.path.relpath(path, base)] = "folder"
            else:
                with open(path, "rb") as f:
                    found[os.path.relpath(path, base)] = f.read()
    return found


def test_a_stand_in_answered_in_the_test_process_says_logs_and_leaves_what_the_shell_script_does(tmp_path, monkeypatch, capfd):
    base = str(tmp_path / "w")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", os.path.join(base, "bin") + ":/usr/bin:/bin")         # for the calls given no environment
    told = {}
    for run in (really, subprocess.run):
        for kind in ROUNDS:
            w, work, other = lay(base, kind)
            os.chdir(work)                                                           # for the calls given no folder
            calls, before = the_calls(w, work, other), conftest.Spawned.starts
            results = [said(run, argv, dict(how), capfd) for argv, how in calls]
            told[run, kind] = (calls, results, left(base), conftest.Spawned.starts - before)
            os.chdir(tmp_path)
            shutil.rmtree(base)
    for kind in ROUNDS:
        (calls, script, script_left, script_started), (_, ours, ours_left, we_started) = told[really, kind], told[subprocess.run, kind]
        assert (script_started, we_started) == (len(calls), 0), kind
        for (argv, how), by_script, by_us in zip(calls, script, ours):
            assert by_us == by_script, (kind, argv, how)
        assert ours_left == script_left, kind
    # the rounds are not three times the same: a canned answer, a default and a failure are each really seen
    first = {kind: told[really, kind][1][0][0] for kind in ROUNDS}
    assert first["nothing canned"][1:] == (0, '{"root": "", "mailboxes": [], "skipped": []}\n', "")
    assert first["canned"][1:] == (0, '{"a": "' + ODD + '"}\n', "")
    assert told[really, "made to fail"][1][2][0][1:] == (1, "", "lobster-mail: stub failure\n")


def test_a_call_whose_answer_is_not_plain_is_left_to_the_shell_script(world, tmp_path, monkeypatch):
    env = {"PATH": world.bin + ":/usr/bin:/bin", "HOME": world.home}
    work = str(tmp_path / "work")
    write_tree(work, {"BRIEF": "b", "VENV/bin/pip": "there already\n"})
    write_tree(world.bin, {"nettop-exit": "x\n", "context-t1.json": "{}", "server-up-exit": "300", "server-card-exit": "",
                           "read-nul.txt": "a\0b"})
    mine = os.path.join(world.bin, "open")
    os.remove(mine)
    with open(mine, "w") as f:
        f.write("#!/bin/sh\necho mine\n")
    os.chmod(mine, 0o755)
    elsewhere = os.path.join(world.bin, "backlog")
    os.remove(elsewhere)
    os.symlink(mine, elsewhere)
    monkeypatch.chdir(work)
    with open(os.path.join(work, "out.txt"), "w") as out:
        left_to_the_script = [
            # a program that is not the stand-in: a test put its own in the link's place
            (["open", "x"], given(capture_output=True, text=True, env=env)),
            (["backlog", "x"], given(capture_output=True, text=True, env=env)),
            # standard input is the test's own, and the stand-in reads it
            (["lobster-mail", "send", "-"], given(capture_output=True, text=True, env=env)),
            (["claude", "-p"], given(capture_output=True, text=True, env=env)),
            # what it is given to read does not suit how it is read: subprocess.run itself refuses
            (["lobster-mail", "send", "-"], given(capture_output=True, env=env, input="text, with no word that it is text")),
            (["lobster-mail", "send", "-"], given(capture_output=True, text=True, env=env, input=b"bytes, as text")),
            # a NUL where the script reads through the shell, which drops it
            (["curl", "https://api.github.com/user", "-"], given(capture_output=True, env=env, input=b"a\0b")),
            (["claude", "-p"], given(capture_output=True, env=env, input=b"a\0b")),
            (["lobster-mail", "read", "nul"], given(capture_output=True, env=env)),
            # an exit code that is none, and one that is missing
            (["nettop", "-x"], given(capture_output=True, text=True, env=env)),
            (["server-up"], given(capture_output=True, text=True, env=env)),
            (["server-card"], given(capture_output=True, text=True, env=env)),
            (["session-check", "context", "--transcript", "t1"], given(capture_output=True, text=True, env=env)),
            # a backslash where the script's echo would read it as an escape
            (["session-check", "context", "--transcript", "a\\nb"], given(capture_output=True, text=True, env=env)),
            # files in the way, and a file that is not there
            (["python3", "-m", "venv", "VENV"], given(capture_output=True, text=True, env=env, cwd=work)),
            (["python3", "-m", "venv", "BRIEF/under-a-file"], given(capture_output=True, text=True, env=env, cwd=work)),
            (["conduct", "start", "--brief", "no-such-file", "x"], given(capture_output=True, text=True, env=env, cwd=work)),
            (["curl", "--request", "POST", "https://api.github.com/user/repos"], given(capture_output=True, text=True, env=env)),
            # a program or a PATH that is not a full path
            (["../bin/git", "log"], given(capture_output=True, text=True, env=env, cwd=work)),
            (["../bin/git", "log"], given(capture_output=True, text=True, env=env)),
            (["git", "log"], given(capture_output=True, text=True, env={"PATH": "../bin"}, cwd=work)),
            (["git", "log"], given(capture_output=True, text=True, env={"PATH": "/usr/nowhere:" + world.bin})),
            # anything else subprocess.Popen can be told
            ([os.path.join(world.bin, "git"), "log"], given(capture_output=True, text=True, env=env, bufsize=0)),
            (["git", "log"], given(capture_output=True, text=True, env=env, close_fds=True)),
            (["git", "log"], given(capture_output=True, text=True, env=env, start_new_session=True)),
            (["git", "log"], given(stdout=out, env=env)),
            (["git", "log"], given(stderr=out, env=env)),
            (["git", "log"], given(stdin=out, env=env)),
            (["git", "log"], given(capture_output=True, text=True, universal_newlines=True, env=env)),
            (["git", "log"], given(capture_output=True, text=True, env=env, cwd=os.fsencode(work))),
            (["git", os.fsencode("log")], given(capture_output=True, text=True, env=env)),
        ]
        for argv, how in left_to_the_script:
            before = conftest.Spawned.starts
            try:
                subprocess.run(argv, check=False, **how)
            except (TypeError, AttributeError):          # subprocess.run's own word on text given as bytes and bytes as text
                assert "input" in how, (argv, how)
            assert conftest.Spawned.starts - before == 1, (argv, how)
    # and a start that subprocess.run does not make is the script whatever it is told
    for start in (lambda: subprocess.Popen(["git", "log"], env=env).wait(),
                  lambda: subprocess.check_call(["git", "log"], env=env),
                  lambda: subprocess.call(["git", "log"], env=env)):
        before = conftest.Spawned.starts
        assert (start(), conftest.Spawned.starts - before) == (0, 1)
    assert [c["prog"] for c in world.calls()].count("git") == 15       # every one but the PATH with no folder for the log


def test_a_command_run_in_a_world_starts_no_program_for_what_the_stand_in_answers(world):
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    world.mailboxes(["recipes", "recipes-tools"])
    before = conftest.Spawned.starts
    code, out, err = world.conduct("status")
    assert (code, err) == (0, "") and out.count("\n") == 2
    assert [c["prog"] for c in world.calls()][:1] == ["lobster-mail"]
    assert conftest.Spawned.starts == before


def test_a_call_logged_while_the_shell_script_runs_never_splits_its_record(world):
    env, going = {"PATH": world.bin + ":/usr/bin:/bin"}, [True]

    def others():
        while going[0]:
            subprocess.run(["conduct", "status", "--json"], env=env, capture_output=True, check=True)

    meanwhile = threading.Thread(target=others)
    meanwhile.start()
    try:
        for _ in range(100):
            assert subprocess.Popen(["conduct", "stop", "x"], env=env, stdout=subprocess.DEVNULL).wait() == 0
    finally:
        going[0] = False
        meanwhile.join()
    calls = [c["args"] for c in world.calls()]
    assert calls.count(["stop", "x"]) == 100
    assert calls.count(["status", "--json"]) == len(calls) - 100 > 0
    assert [n for n in os.listdir(world.bin) if n.startswith("calls.")] == ["calls.log"]
