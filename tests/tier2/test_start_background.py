"""conduct start --background: everything a start does, and then `claude --bg` in the project's folder in place of
the link (PLAN.md, "`conduct start --background`", Settled 180). The claude here is the stand-in: its `--bg` prints
bg.txt and makes live-after.json what `agents --json` prints from then on. Every name, folder and id is invented."""

import json
import os
import shlex

import pytest
from conftest import tree, write_tree
from test_conduct_live import listed
from test_conduct_status import entry
from test_session_setting import ganglion

from bernstein import background

ID = "0a1b2c3d"
NAME = "soups-tools · 18 October"
LINK = "https://claude.ai/code/session_01Invented-Name_9"


def claw(world, after=True, said=None, logs=f"Remote Control active\n{LINK}\n"):
    """A lone tools project, soups-tools, with nobody on duty; its folder. after: whether the session is listed
    once it has been started; said: what `claude --bg` prints; logs: what `claude logs` prints."""
    folder = world.project("soups-tools", "code", sister="")
    world.listing([entry("soups-tools", None)])
    files = {"bg.txt": f"backgrounded · {ID} · {NAME}\n" if said is None else said, "logs.txt": logs}
    if after:
        files["live-after.json"] = json.dumps([listed(folder, name=NAME, status="busy", kind="background")])
    write_tree(world.bin, files)
    return folder


def ran(world, prog):
    return [c for c in world.calls() if c["prog"] == prog]


def sent(world):
    return [c for c in ran(world, "lobster-mail") if c["args"][0] == "send"]


def started(world):
    return [c for c in ran(world, "claude") if c["args"][0] == "--bg"]


def refused(world, code, said, *argv):
    """A start that is refused, and as a dry run: the message, and nothing sent, written, opened or started."""
    before = tree(world.home)
    for extra in ((), ("--dry-run",)):
        assert world.conduct("start", *argv, *extra) == (code, "", f"conduct: {said}\n")
    assert sent(world) == started(world) == ran(world, "open") == [] and tree(world.home) == before


# --- what is refused, before anything is sent or written ---

def test_a_session_alive_in_the_folder_is_refused_although_nobody_is_on_duty(world):
    folder = claw(world)
    world.live([listed(folder, name="soups · é")])
    refused(world, 3, 'a session is alive in its folder ("soups · é", idle): a second one is never started there. '
            "Speak to that session, or stop it, first; nothing was sent or started", "soups-tools", "--background")


def test_two_sessions_alive_in_the_folder_are_both_named(world):
    folder = claw(world)
    world.live([listed(folder, name="first"), listed(folder, name="second", kind="background", status="busy")])
    refused(world, 3, '2 sessions are alive in its folder ("first", idle; "second", busy, background): another is '
            "never started there. Speak to them, or stop them, first; nothing was sent or started",
            "soups-tools", "--background")


def test_a_session_alive_in_another_folder_is_not_in_the_way(world):
    claw(world)
    world.live([listed(world.home)])
    assert world.conduct("start", "soups-tools", "--background")[0] == 0


@pytest.mark.parametrize("broken, why", [
    ("not found", "{} was not found"), ("fails", "{} agents --json failed (exit 1)"),
    ("not json", "{} agents --json did not print the expected JSON")])
def test_a_listing_that_cannot_be_read_is_refused(world, broken, why):
    claw(world)
    if broken == "not found":
        os.remove(os.path.join(world.bin, "claude"))
    if broken == "fails":
        world.fail("claude:agents")
    if broken == "not json":
        world.live("Please sign in.")
    refused(world, 4, "the listing of live sessions could not be read ({}), so whether a session is alive in its "
            "folder is not known: nothing was sent or started".format(why.format("claude")),
            "soups-tools", "--background")


def test_a_claude_that_is_not_signed_in_is_refused(world):
    claw(world)
    world.fail("claude:auth")
    refused(world, 4, "claude is not signed in (claude auth status, exit 1): sign it in from Terminal with claude "
            "auth login; nothing was sent or started", "soups-tools", "--background")


def test_a_cowork_project_is_refused_and_claude_is_not_run(world):
    ganglion(world)
    refused(world, 3, "recipes runs as a Claude Cowork session, which cannot be started in the background: start it "
            "without --background", "recipes", "--background")
    assert ran(world, "claude") == []


def test_a_session_on_duty_and_a_conductor_are_refused_as_in_a_plain_start(world):
    claw(world)
    world.conductor("maestro")
    world.project("maestro-tools", "code", sister="maestro")
    world.listing([entry("soups-tools", "fresh"), entry("maestro", None)])
    for name in ("soups-tools", "maestro"):
        plain = world.conduct("start", name)
        assert plain[0] == 3 and world.conduct("start", name, "--background") == plain
    assert sent(world) == started(world) == []


@pytest.mark.parametrize("mode", ["bypassPermissions", "dontAsk"])
def test_a_mode_that_never_asks_is_refused_by_name(world, mode):
    claw(world)
    refused(world, 2, f"--permission-mode must not be {mode}: it starts a session that never asks for permission; use "
            "acceptEdits, auto, manual or plan", "soups-tools", "--background", "--permission-mode", mode)
    assert world.calls() == []


def test_a_mode_that_is_not_one_and_a_mode_without_background_are_refused(world):
    claw(world)
    refused(world, 2, "--permission-mode must be one of acceptEdits, auto, manual, plan", "soups-tools",
            "--background", "--permission-mode", "default")
    refused(world, 2, "--permission-mode is only for --background: a session opened in the app has the app's mode",
            "soups-tools", "--permission-mode", "auto")
    assert world.calls() == []


# --- what is run ---

def line(folder, name=NAME):
    return (f'Session title: {name}. This session must work in {folder}. If your working folder is anything else, say '
            '"the app opened me in the wrong folder" and stop. Otherwise read START-HERE.txt there and do what it '
            "says, starting with its step 0 before anything else.")


FREE = ["--settings", '{"worktree":{"bgIsolation":"none"}}']


def command(folder, name=NAME, model="opus", effort="high", mode="auto", free=True):
    return ["--bg", f"--name={name}", f"--remote-control={name}", f"--model={model}", f"--effort={effort}",
            f"--permission-mode={mode}", *(FREE if free else []), line(folder, name)]


def test_the_session_is_started_in_its_folder_in_place_of_the_link_after_the_start_message(world):
    folder = claw(world)
    code, _out, err = world.conduct("start", "soups-tools", "--background")
    assert (code, err) == (0, "")
    (bg,) = started(world)
    assert bg["args"] == command(folder) and bg["cwd"] == os.path.realpath(folder)
    assert ran(world, "open") == []
    told = [(c["prog"], c["args"][0]) for c in world.calls()]
    assert told.index(("lobster-mail", "send")) < told.index(("claude", "--bg"))


def test_the_start_message_is_the_one_a_plain_start_sends(world):
    claw(world)
    world.conduct("start", "soups-tools", "--background")
    world.live([])
    world.conduct("start", "soups-tools")
    background, plain = sent(world)
    assert background == plain


@pytest.mark.parametrize("name", ['"quoted" $HOME `id` · é', "--dangerously-skip-permissions", "a\\b; rm -rf </script>"])
def test_a_name_is_data_in_every_argument(world, name):
    folder = claw(world)
    assert world.conduct("start", "soups-tools", "--background", f"--name={name}")[0] == 0
    assert started(world)[0]["args"] == command(folder, name)


def test_the_model_and_effort_are_those_of_lobster_conf_and_the_mode_the_setting_s(world):
    folder = claw(world)
    with open(os.path.join(folder, "lobster.conf"), "w") as f:
        f.write("KIND=code\nSELF=soups-tools\nSISTER=\nMODEL=sonnet\nEFFORT=max\n")
    world.write_conf("BACKGROUND_MODE=manual\n")
    world.conduct("start", "soups-tools", "--background")
    assert started(world)[0]["args"] == command(folder, model="sonnet", effort="max", mode="manual")


def test_the_flag_is_the_mode_for_one_start(world):
    folder = claw(world)
    world.write_conf("BACKGROUND_MODE=manual\n")
    world.conduct("start", "soups-tools", "--background", "--permission-mode", "acceptEdits")
    assert started(world)[0]["args"] == command(folder, mode="acceptEdits")


def test_a_setting_that_never_asks_is_refused_before_anything_is_run(world):
    claw(world)
    world.write_conf("BACKGROUND_MODE=dontAsk\n")
    refused(world, 2, f"{world.conf}: line 7: BACKGROUND_MODE must not be dontAsk: it starts a session that never asks "
            "for permission; use acceptEdits, auto, manual or plan", "soups-tools", "--background")
    assert world.calls() == []


def test_a_ganglion_on_the_mac_is_started_in_its_own_folder(world):
    folder = ganglion(world, "SESSION=code")
    write_tree(world.bin, {"bg.txt": f"backgrounded · {ID} · recipes\n"})
    assert world.conduct("start", "recipes", "--background")[0] == 0
    (bg,) = started(world)
    assert bg["args"] == command(folder, "recipes · 18 October") and bg["cwd"] == os.path.realpath(folder)


def test_the_pace_and_the_brief_go_as_in_a_plain_start(world, tmp_path):
    claw(world)
    brief = tmp_path / "brief.md"
    brief.write_text("Look at é first.\n")
    assert world.conduct("start", "soups-tools", "--background", "--pace", "relaxed", "--brief", str(brief))[0] == 0
    assert ["pace", "--as", "soups-tools", "relaxed", "--root", world.mail] in [c["args"] for c in world.calls()]
    assert sent(world)[0]["stdin"].endswith("Look at é first.\n")


def test_the_claude_run_is_the_one_the_setting_names(world):
    folder = claw(world)
    tools = os.path.join(world.home, "my tools")
    os.makedirs(tools)
    os.rename(os.path.join(world.bin, "claude"), os.path.join(tools, "claude"))
    world.write_conf("CLAUDE=~/my tools/claude\n")
    out = world.conduct("start", "soups-tools", "--background")[1]
    assert started(world)[0]["args"] == command(folder)
    assert f"  '{tools}/claude' logs {ID}\n" in out


def test_a_plain_start_opens_the_link_and_starts_nothing_with_claude(world):
    claw(world)
    code, out, err = world.conduct("start", "soups-tools")
    assert (code, err) == (0, "") and len(ran(world, "open")) == 1 and started(world) == []
    assert "background" not in out


# --- what it says afterwards ---

def test_it_says_the_id_the_session_alive_the_link_and_the_two_commands(world):
    folder = claw(world)
    code, out, err = world.conduct("start", "soups-tools", "--background")
    assert (code, err) == (0, "")
    assert out == (
        "The template's code/.claude/settings.json has no script guard: none was added.\n"
        "The template's code/.claude/settings.json has no compaction hook: none was added.\n"
        "Sent the Start message to soups-tools.\n"
        f"The session is to be named: {NAME}\n"
        f"Started a background session for soups-tools, {ID}, in {folder}: opus at high, permission mode auto.\n"
        "Asked for the model by the word opus: MODEL_IDS in the settings has no id for it, and claude may take it for an older one than the app does.\n"
        f'The listing shows it alive in its folder ("{NAME}", busy, background).\n'
        f"Open it on any device: {LINK}\n"
        f"Its link is kept for conduct status in {os.path.join(world.home, '.bernstein', 'background-links.json')}.\n"
        f"To see what it shows:\n  claude logs {ID}\nTo end it:\n  claude stop {ID}\n" + OFF
        + "Which model it runs on is not known yet: it has not replied. conduct status --json says it, as model in live, once it has replied.\n")


def test_colours_in_what_claude_prints_do_not_hide_the_id_or_the_link(world):
    claw(world, said=f"\x1b[2mbackgrounded · \x1b[1m{ID}\x1b[0m · {NAME}\n", logs=f"\x1b[4m{LINK}\x1b[24m\x1b[K\n")
    out = world.conduct("start", "soups-tools", "--background")[1]
    assert f", {ID}, in " in out and f"Open it on any device: {LINK}\n" in out


def test_the_link_is_waited_for_and_then_said_to_be_missing(world):
    claw(world, logs="Remote Control connecting\n")
    waits = []
    code, out, err = world.conduct("start", "soups-tools", "--background", sleep=waits.append)
    assert (code, err) == (0, "")
    assert ("Its claude.ai/code link was not in claude logs after 20 seconds: look again with the line below, or find "
            "the session by its name in the Claude app.\n") in out
    assert sum(waits) == 30 and len([c for c in ran(world, "claude") if c["args"] == ["logs", ID]]) == 11       # 10 more for its model (Request 156)


def test_claude_logs_failing_is_the_same_as_no_link(world):
    claw(world)
    world.fail("claude:logs")
    code, out, _err = world.conduct("start", "soups-tools", "--background")
    assert code == 0 and "Its claude.ai/code link was not in claude logs after 20 seconds" in out


def test_a_session_not_in_the_listing_is_said_and_is_not_an_error(world):
    claw(world, after=False)
    waits = []
    code, out, err = world.conduct("start", "soups-tools", "--background", sleep=waits.append)
    assert (code, err) == (0, "") and waits == [2] * 5
    assert ("The listing did not show a session alive in its folder within 10 seconds: look with conduct status.\n") in out


def test_a_session_listed_in_another_folder_is_not_taken_for_it(world):
    folder = claw(world)
    write_tree(world.bin, {"live-after.json": json.dumps([listed(os.path.dirname(folder), kind="background")])})
    assert "The listing did not show a session alive in its folder within 10 seconds" in world.conduct(
        "start", "soups-tools", "--background")[1]


def test_no_id_in_what_claude_printed_is_said_with_what_it_printed(world):
    claw(world, said="Started, somewhere.\n")
    code, out, err = world.conduct("start", "soups-tools", "--background")
    assert (code, err) == (0, "")
    assert ('Started a background session for soups-tools, but no id was in what claude printed ("Started, '
            'somewhere."): claude agents lists it.\n') in out
    assert "claude logs" not in out and [c for c in ran(world, "claude") if c["args"][0] == "logs"] == []


# --- claude --bg failing ---

def test_claude_failing_after_the_start_message_has_its_own_exit_code_and_says_what_was_done(world):
    claw(world)
    world.fail("claude:--bg:9")
    code, _out, err = world.conduct("start", "soups-tools", "--background")
    assert code == 6 and len(sent(world)) == 1 and ran(world, "open") == []
    assert err == ("conduct: the Start message was sent to soups-tools and waits in its mailbox, but no session was "
                   "started: claude --bg failed (exit 9)\n  claude: stub failure\n  It was asked for the model opus.\nWhat was brought up to date above "
                   "stays so. Put that right, then: conduct start soups-tools --background --again\n")


def test_a_start_message_that_cannot_be_sent_starts_no_session(world):
    claw(world)
    world.fail("lobster-mail:send")
    code, _out, _err = world.conduct("start", "soups-tools", "--background")
    assert code == 4 and started(world) == []


# --- the dry run ---

def test_the_dry_run_shows_the_message_the_command_and_its_folder_and_runs_nothing(world):
    folder = claw(world)
    before = tree(world.home)
    code, out, err = world.conduct("start", "soups-tools", "--background", "--dry-run", "--name", "it's $1")
    assert (code, err) == (0, "") and tree(world.home) == before
    assert 'Would send to soups-tools, as bernstein, subject "Start: soups-tools":' in out
    shown = shlex.join(["claude", *command(folder, "it's $1")])
    assert f"Would run, in {folder}:\n  {shown}\n" in out and "Would open" not in out
    assert out.endswith("Would name the session: it's $1\nDry run: nothing was sent or started.\n")
    assert sent(world) == started(world) == []
    assert [c["args"][0] for c in ran(world, "claude")] == ["agents", "auth"]


def test_claude_giving_no_answer_says_that_a_session_may_have_started(world, monkeypatch):
    claw(world)
    monkeypatch.setattr(background, "begin", lambda *a: (None, "claude --bg gave no answer in 60 seconds", False))
    code, _out, err = world.conduct("start", "soups-tools", "--background")
    assert code == 6 and err == (
        "conduct: the Start message was sent to soups-tools and waits in its mailbox, but whether a session was started "
        "is not known: claude --bg gave no answer in 60 seconds\nWhat was brought up to date above stays so. Look with "
        "conduct status, and if there is none: conduct start soups-tools --background --again\n")


# --- worktree isolation ---

OFF = ("This background session may edit its folder directly (worktree isolation off): do not open another session there "
       "while it runs, for nothing then keeps the two from editing the same files.\n")


def test_isolation_is_off_unless_it_is_asked_to_be_on_and_the_start_says_so(world):
    folder = claw(world)
    code, out, err = world.conduct("start", "soups-tools", "--background")
    assert (code, err) == (0, "") and started(world)[0]["args"] == command(folder) and OFF in out


def test_the_flag_leaves_it_to_claude_and_says_nothing_of_it(world):
    folder = claw(world)
    out = world.conduct("start", "soups-tools", "--background", "--isolation", "worktree")[1]
    assert started(world)[0]["args"] == command(folder, free=False) and OFF not in out


def test_the_setting_leaves_it_too_and_the_flag_beats_the_setting(world):
    folder = claw(world)
    world.write_conf("BACKGROUND_ISOLATION=worktree\n")
    assert OFF not in world.conduct("start", "soups-tools", "--background")[1]
    world.live([])
    out = world.conduct("start", "soups-tools", "--background", "--isolation", "none", "--again")[1]
    assert [c["args"] for c in started(world)] == [command(folder, free=False), command(folder)] and OFF in out


def test_no_settings_file_of_the_project_is_written_and_none_is_read_for_it(world):
    claw(world)
    before = tree(world.home)
    assert world.conduct("start", "soups-tools", "--background", "--isolation", "none")[0] == 0
    after = tree(world.home)
    assert sorted(set(after) - set(before)) == [os.path.join(".bernstein", "background-links.json")]   # the kept link, nothing else
    assert {k: v for k, v in after.items() if k in before} == before


def test_the_dry_run_shows_the_setting_in_the_command_and_says_what_it_is(world):
    folder = claw(world)
    out = world.conduct("start", "soups-tools", "--background", "--isolation", "none", "--dry-run")[1]
    assert shlex.join(["claude", *command(folder)]) in out and OFF.replace("may edit", "would be able to edit") in out


def test_an_isolation_that_is_neither_and_one_without_background_are_refused(world):
    claw(world)
    refused(world, 2, "--isolation must be worktree or none", "soups-tools", "--background", "--isolation", "off")
    refused(world, 2, "--isolation is only for --background: it says nothing of a session opened in the app",
            "soups-tools", "--isolation", "none")
    assert world.calls() == []


def test_an_isolation_setting_that_is_neither_is_refused_before_anything_is_run(world):
    claw(world)
    world.write_conf("BACKGROUND_ISOLATION=off\n")
    refused(world, 2, f"{world.conf}: line 7: BACKGROUND_ISOLATION must be worktree or none", "soups-tools", "--background")
    assert world.calls() == []


def test_a_plain_start_is_as_it_was_whatever_the_setting_says(world):
    claw(world)
    world.write_conf("BACKGROUND_ISOLATION=none\n")
    out = world.conduct("start", "soups-tools")[1]
    assert started(world) == [] and "worktree isolation" not in out


def test_the_dry_run_with_isolation_left_on_says_nothing_of_it(world):
    folder = claw(world)
    out = world.conduct("start", "soups-tools", "--background", "--isolation", "worktree", "--dry-run")[1]
    assert shlex.join(["claude", *command(folder, free=False)]) in out and "worktree isolation" not in out
