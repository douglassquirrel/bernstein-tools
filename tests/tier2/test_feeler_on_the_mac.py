"""SESSION=code in a feeler's lobster.conf: a feeler may run as a Claude Code session on the Mac, as a ganglion
may (PLAN.md, "A feeler on the Mac: SESSION=code", Settled 176)."""

import json
import os

import pytest
from conftest import tree, write_tree
from test_session_setting import HOOK
from test_set_conf import DRY, KEPT, OWED, setconf


def feeler(world, line=None, claws=""):
    """The feeler agents with nobody on duty; line is added to its lobster.conf."""
    folder = os.path.join(world.non_code, "agents")
    conf = "KIND=feeler\nSELF=agents\nSISTER=\n" + (f"CLAWS={claws}\n" if claws else "") + "MODEL=opus\nEFFORT=high\n"
    write_tree(folder, {"lobster.conf": conf + (line + "\n" if line is not None else ""),
                        "START-HERE.txt": "Start agents.\n"})
    world.duty({"agents": None})
    return folder


def calls(world, verb):
    return [c for c in world.calls() if c["args"][:1] == [verb] or c["prog"] == verb]


def test_set_conf_sets_a_feelers_session_to_code_and_back_keeping_the_file_each_time(world):
    folder = feeler(world)
    conf = os.path.join(folder, "lobster.conf")
    before = tree(folder)
    kept = os.path.join(folder, KEPT)
    code, out, err = setconf(world, "--dry-run", "agents", "SESSION=code")
    assert (code, err) == (0, "")
    assert out == (f"agents: {conf}\n  is:       (no SESSION line)\n  would be: SESSION=code (added as the last line)\n"
                   f"  the file as it is would be kept in {kept}\n" + DRY.format("agents"))
    assert tree(folder) == before
    code, out, err = setconf(world, "agents", "SESSION=code")
    assert (code, err) == (0, "")
    assert out == (f"agents: {conf}\n  was: (no SESSION line)\n  now: SESSION=code (added as the last line)\n"
                   f"  the file as it was is kept in {kept}\n" + OWED.format("agents"))
    after = tree(folder)
    assert after.pop(KEPT) == before["lobster.conf"]
    assert after.pop("lobster.conf") == before["lobster.conf"] + b"SESSION=code\n"
    assert after == {k: v for k, v in before.items() if k != "lobster.conf"}
    code, out, err = setconf(world, "agents", "SESSION=cowork")
    assert (code, err) == (0, "") and "  was: SESSION=code\n  now: SESSION=cowork\n" in out


@pytest.mark.parametrize("state", ["fresh", "stale"])
def test_set_conf_will_not_change_a_feelers_session_under_a_session_on_duty(world, state):
    folder = feeler(world)
    world.duty({"agents": state})
    before = tree(folder)
    code, out, err = setconf(world, "agents", "SESSION=code")
    assert (code, out) == (3, "") and err.startswith("set-conf: mac is on duty for agents (last beat ")
    assert err.endswith("a project's files are not changed under a session. Stop it with conduct stop, or conduct "
                        "reset if it is gone; nothing was changed\n")
    assert tree(folder) == before


ON_THE_MAC = "a Claude Code one on the Mac (SESSION=code in its lobster.conf).\n"
BOTH = {
    "common/global-files": "RULES.md\nSTART-HERE.txt\n",
    "common/lobster.conf": "KIND={{KIND}}\nCLAWS={{CLAWS}}\nMODEL={{MODEL_SETTING}}\nEFFORT={{EFFORT}}\nSESSION={{SESSION}}\n",
    "common/sections/where-cowork.md": "Your claws are under ~/mnt:\n{{CLAW_MOUNTS}}\n",
    "common/sections/where-code.md": "Your claws are on the Mac:\n{{CLAW_MOUNTS}}\n",
    "feeler/CLAUDE.md": "# {{NAME}}\n\n{{FEELER_CLAWS}}\n",
    "feeler/RULES.md": "Rules for the feeler {{NAME}}.\n",
    "feeler/START-HERE.txt": "Start {{NAME}}.\n{{> sections/where-{{SESSION}}.md}}\n",
    "feeler/.claude/settings.json": HOOK.replace("ROOT", "{{MAIL_ROOT_SHELL}}"),
}


def for_both(world, **changed):
    """A template whose feeler names its session in lobster.conf, says one thing to each kind of session, and has
    the lobster-mail start hook; changed replaces files, None taking one out."""
    files = dict(BOTH, **changed)
    write_tree(world.template, {rel: text for rel, text in files.items() if text is not None})


def test_a_feeler_made_for_the_mac_says_so_in_its_settings_has_the_hook_and_shows_its_claws_where_they_are(world):
    for_both(world)
    code, out, err = world.run("--feeler", "--session", "code", "--claws", "knives", "agents")
    assert (code, err) == (0, "")
    folder = os.path.join(world.non_code, "agents")
    files = tree(folder)
    assert files["lobster.conf"] == b"KIND=feeler\nCLAWS=knives\nMODEL=opus\nEFFORT=high\nSESSION=code\n"
    assert files["START-HERE.txt"] == (b"Start agents.\nYour claws are on the Mac:\n"
                                       b"| `~/projects/code/knives` | the claw `knives`: read and run only |\n")
    assert files[".claude/settings.json"].decode() == HOOK.replace("ROOT", "'" + world.mail + "'")
    assert out.startswith(f"Made the feeler agents: {folder}\n  Its session is {ON_THE_MAC}"
                          f"Mailbox agents in {world.mail}, at the relaxed pace\n")
    world.duty({"agents": None})
    os.makedirs(os.path.join(world.code, "knives"))
    with open(os.path.join(world.code, "knives", "lobster.conf"), "w") as f:
        f.write("KIND=code\nSELF=knives\nSISTER=\nMODEL=opus\nEFFORT=high\n")
    code, shown, err = world.conduct("start", "--dry-run", "agents")        # and conduct takes it as one
    assert (code, err) == (0, "") and "claude://code/new?" in shown


@pytest.mark.parametrize("flags", [(), ("--session", "cowork")])
def test_a_feeler_made_without_the_flag_or_for_cowork_is_as_ever_but_says_cowork(world, flags):
    for_both(world)
    code, out, err = world.run("--feeler", *flags, "agents")
    assert (code, err) == (0, "")
    folder = os.path.join(world.non_code, "agents")
    assert tree(folder)["lobster.conf"] == b"KIND=feeler\nCLAWS=\nMODEL=opus\nEFFORT=high\nSESSION=cowork\n"
    assert tree(folder)["START-HERE.txt"] == b"Start agents.\nYour claws are under ~/mnt:\n\n"
    assert "SESSION" not in out and "Its session" not in out


def test_the_feeler_dry_run_says_its_session_would_be_on_the_mac_and_makes_nothing(world):
    for_both(world)
    folder = os.path.join(world.non_code, "agents")
    code, out, err = world.run("--feeler", "--session", "code", "--dry-run", "agents")
    assert (code, err) == (0, "")
    assert out == (f"Make the feeler agents: {folder}\n  Its session would be {ON_THE_MAC}"
                   f"Then: git init -b main; lobster-mail init agents in {world.mail}, pace relaxed; a first commit.\n"
                   "Dry run: nothing was made.\n")
    assert os.listdir(world.non_code) == []


NO_LINE = ("new-lobster: the template cannot be used: the lobster.conf it renders for a feeler does not say "
           "SESSION=code, so a feeler made from it would open in Claude Cowork: add the line SESSION={{SESSION}} "
           "to its common/lobster.conf; nothing was made\n")
NO_HOOK = ("new-lobster: the template cannot be used: it has no feeler/.claude/settings.json with the lobster-mail "
           "start hook for {root}, so a feeler made from it would not read its mail when its session starts on the "
           "Mac: add one; nothing was made\n")


@pytest.mark.parametrize("changed, said", [
    ({"common/lobster.conf": "KIND={{KIND}}\nMODEL={{MODEL_SETTING}}\nEFFORT={{EFFORT}}\n"}, NO_LINE),
    ({"feeler/.claude/settings.json": None}, NO_HOOK),
    ({"feeler/.claude/settings.json": HOOK.replace("ROOT", "/elsewhere/mail")}, NO_HOOK),
])
def test_a_template_that_cannot_make_a_feeler_for_the_mac_stops_the_run_before_anything_is_made(world, changed, said):
    for_both(world, **changed)
    for argv in (("--feeler", "--session", "code", "agents"), ("--feeler", "--session", "code", "--dry-run", "agents"),
                 ("--feeler", "--session", "code", "--render-into", os.path.join(world.home, "rendered"), "agents")):
        code, out, err = world.run(*argv)
        assert (code, out, err) == (4, "", said.replace("{root}", world.mail))
    assert os.listdir(world.non_code) == [] and not os.path.exists(os.path.join(world.home, "rendered"))
    assert [c for c in world.calls() if c["args"][:1] != ["duty"]] == []


def test_a_cowork_feeler_needs_neither_the_line_nor_the_hook(world):
    for_both(world, **{"common/lobster.conf": "KIND={{KIND}}\n", "feeler/.claude/settings.json": None})
    code, _out, err = world.run("--feeler", "agents")
    assert (code, err) == (0, "")


def test_render_into_renders_a_feeler_for_the_mac_with_each_claw_where_it_is(world):
    for_both(world)
    world.project("video-tools", "code", public=True, under="video", sister="")
    into = os.path.join(world.home, "rendered")
    code, _out, err = world.run("--feeler", "--session", "code", "--claws", "video-tools", "--render-into", into,
                               "agents")
    assert (code, err) == (0, "")
    files = tree(into)
    assert files["feeler/lobster.conf"] == b"KIND=feeler\nCLAWS=video-tools\nMODEL=opus\nEFFORT=high\nSESSION=code\n"
    assert files["feeler/START-HERE.txt"] == (
        b"Start agents.\nYour claws are on the Mac:\n"
        b"| `~/projects/code/video/video-tools-code/video-tools` | the claw `video-tools`: read and run only |\n")
    assert files["feeler/.claude/settings.json"].decode() == HOOK.replace("ROOT", "'" + world.mail + "'")


# conduct, for a feeler on the Mac (step 2).

NAME = "agents · 18 October"
SAYS = "The form will say: Before you press send: set the model to Opus and the effort to High.\n"
MAC = "A Claude Code session on the Mac would open, as SESSION=code in its lobster.conf says.\n"
REL = ".claude/settings.json"


def link_in(out):
    return next(line.strip() for line in out.splitlines() if line.strip().startswith("claude://"))


def asked(link):
    """(the app's path, the folders, the first line) of a link that opens a session."""
    from urllib.parse import parse_qsl, urlsplit
    parts = urlsplit(link)
    pairs = parse_qsl(parts.query)
    return (parts.netloc + parts.path, [v for k, v in pairs if k == "folder"],
            "".join(v for k, v in pairs if k == "q"))


def first_line(folder, name=NAME):
    return (f"Before you press send: set the model to Opus and the effort to High. Session title: {name}. This session must work in {folder}. If your working folder is anything else, "
            "say \"the app opened me in the wrong folder\" and stop. Otherwise read START-HERE.txt there and do what "
            "it says, starting with its step 0 before anything else.")


def mac_feeler(world, settings=None, line="SESSION=code"):
    """A feeler on the Mac whose .claude/settings.json holds `settings` (None: no such file), with files of its
    own, and a template whose feeler has the hook: (its folder, the hook as rendered for this mail root)."""
    folder = feeler(world, line)
    write_tree(world.template, {"feeler/" + REL: HOOK.replace("ROOT", "{{MAIL_ROOT_SHELL}}")})
    write_tree(folder, {"CLAUDE.md": "The feeler's own.\n", "notes/keep.md": "kept é\n"})
    if settings is not None:
        write_tree(folder, {REL: settings})
    return folder, HOOK.replace("ROOT", "'" + world.mail + "'")


def test_the_dry_run_of_a_feeler_on_the_mac_shows_a_claude_code_session_and_the_hook_it_would_put(world):
    folder, _hook = mac_feeler(world)
    before = tree(folder)
    code, out, err = world.conduct("start", "--dry-run", "agents")
    assert (code, err) == (0, "")
    link = link_in(out)
    assert asked(link) == ("code/new", [folder], first_line(folder))
    assert "cowork" not in link and "~/mnt" not in out and "Claude Cowork" not in out
    assert "If you have a tool that names or renames a\nsession" in out
    assert out.endswith(f"Would put the lobster-mail start hook in {os.path.join(folder, REL)}, which is not there.\n"
                        f"Would open:\n  {link}\n{SAYS}{MAC}Would name the session: {NAME}\n"
                        "Dry run: nothing was sent or opened.\n")
    assert calls(world, "send") == [] and calls(world, "open") == [] and tree(folder) == before


def test_start_puts_the_hook_in_a_feeler_on_the_mac_and_opens_a_claude_code_session_in_its_folder(world):
    folder, hook = mac_feeler(world)
    before = tree(folder)
    code, out, err = world.conduct("start", "agents")
    assert (code, err) == (0, "")
    assert tree(folder) == dict(before, **{REL: hook.encode()})
    assert asked(calls(world, "open")[0]["args"][0]) == ("code/new", [folder], first_line(folder))
    message = calls(world, "send")[0]["stdin"]
    assert "bernstein put the lobster-mail start hook in .claude/settings.json just before this session started" in message
    assert f'This session\'s name is "{NAME}". If you have a tool that names or renames a\nsession' in message
    assert out == (f"Put the lobster-mail start hook in {os.path.join(folder, REL)} (there was no such file).\n"
                   "Sent the Start message to agents.\n"
                   f"The session is to be named: {NAME}\n"
                   "Opened a Claude Code session for agents: confirm its folder, then send its first line.\n"
                   "Ask a bernstein session in the desktop app to set its model and effort to opus, high.\n")
    code, out, err = world.conduct("start", "--again", "agents")             # and the next start finds it right
    assert (code, err) == (0, "") and "start hook" not in out and tree(folder) == dict(before, **{REL: hook.encode()})


def test_the_templates_hooks_go_in_beside_a_feelers_own_settings_and_the_file_is_kept_as_it_was(world):
    own = '{"env": {"HETZNER_HOST": "gpu-1"}}\n'
    folder, hook = mac_feeler(world, own)
    before = tree(folder)
    kept = "_to_delete/before-hook-2026-10-18-0940/.claude/settings.json"
    code, out, err = world.conduct("start", "--dry-run", "agents")
    assert (code, err) == (0, "")
    assert (f"Would put the template's hooks in {os.path.join(folder, REL)}, which has no lobster-mail start hook for {world.mail}, beside what it holds, "
            f"keeping the file as it is in {os.path.join(folder, kept)}\n") in out
    assert tree(folder) == before
    code, out, err = world.conduct("start", "agents")
    assert (code, err) == (0, "")
    after = tree(folder)
    assert json.loads(after.pop(REL)) == dict(json.loads(hook), **json.loads(own)) and after.pop(kept) == own.encode()
    assert after == {rel: held for rel, held in before.items() if rel != REL}


@pytest.mark.parametrize("template_hook, why", [
    (None, "the template has no feeler/.claude/settings.json to put in {folder}"),
    ("{}\n", "the template's feeler/.claude/settings.json has no lobster-mail start hook for {mail}"),
])
def test_a_template_that_cannot_give_a_feeler_the_hook_is_exit_4_and_nothing_is_written_sent_or_opened(
        world, template_hook, why):
    folder, _hook = mac_feeler(world)
    if template_hook is None:
        os.remove(os.path.join(world.template, "feeler", REL))
    else:
        write_tree(world.template, {"feeler/" + REL: template_hook})
    before = tree(folder)
    for argv in (("start", "agents"), ("start", "--dry-run", "agents")):
        assert world.conduct(*argv) == (
            4, "", "conduct: " + why.format(folder=folder, mail=world.mail) + ", so a Claude Code session in "
                   f"{folder} would not read its mail when it starts: nothing was sent or opened\n")
    assert tree(folder) == before and calls(world, "send") == [] and calls(world, "open") == []


@pytest.mark.parametrize("line", [None, "SESSION=", "SESSION=cowork"])
def test_a_feeler_in_claude_cowork_starts_as_ever_and_is_never_given_the_hook(world, line):
    folder, _hook = mac_feeler(world, line=line)
    before = tree(folder)
    code, out, err = world.conduct("start", "agents")
    assert (code, err) == (0, "")
    assert calls(world, "open")[0]["args"][0].startswith("claude://cowork/new?")
    assert out.endswith("Opened a Claude session for agents: confirm its folders, then send its first line.\n")
    assert "hook" not in out and tree(folder) == before


def test_a_feeler_on_the_mac_may_name_further_folders_which_are_there_and_not_connected(world):
    models = os.path.join(world.home, "models", "qwen")
    again = os.path.join(world.home, "other", "qwen")                   # the same last name: no clash on the Mac
    for path in (models, again):
        os.makedirs(path)
    folder, _hook = mac_feeler(world, line=f"SESSION=code\nFOLDERS=~/models/qwen:{again}")
    code, out, err = world.conduct("start", "--dry-run", "agents")
    assert (code, err) == (0, "")
    assert asked(link_in(out))[1] == [folder]
    assert (f"Named in FOLDERS in its lobster.conf, and there on the Mac with nothing to connect: {models}, {again}\n"
            f"Would name the session: {NAME}\n") in out


def test_the_start_after_a_switch_brings_a_feeler_the_files_for_its_new_kind_of_session(world):
    folder, _hook = mac_feeler(world, line="CLAWS=knives")
    world.project("knives", "code", sister="")
    write_tree(world.template, {
        "common/global-files": "RULES.md\n",
        "common/sections/where-cowork.md": "Your claws are under ~/mnt:\n{{CLAW_MOUNTS}}\n",
        "common/sections/where-code.md": "Your claws are on the Mac:\n{{CLAW_MOUNTS}}\n",
        "feeler/RULES.md": "Rules for {{NAME}}.\n{{> sections/where-{{SESSION}}.md}}\n"})
    write_tree(folder, {"RULES.md": "Rules for agents.\nYour claws are under ~/mnt:\n"
                                    "| `~/mnt/knives` | the claw `knives`: read and run only |\n"})
    code, out, err = world.conduct("start", "--dry-run", "agents")
    assert (code, err) == (0, "") and "up to date" not in out                 # in line, for the virtual machine
    with open(os.path.join(folder, "lobster.conf"), "a") as f:
        f.write("SESSION=code\n")
    code, out, err = world.conduct("start", "agents")
    assert (code, err) == (0, "")
    assert tree(folder)["RULES.md"] == (b"Rules for agents.\nYour claws are on the Mac:\n"
                                        b"| `~/projects/code/knives` | the claw `knives`: read and run only |\n")
    assert f"Brought up to date in {folder}: RULES.md (the old copies are in " in out


@pytest.mark.parametrize("argv", [("stop", "agents"), ("stop", "--dry-run", "agents"), ("finish", "agents"),
                                  ("finish", "--dry-run", "agents"), ("dormant", "agents"), ("wake", "agents"),
                                  ("dream", "agents"), ("dream", "agents", "--then", "stop"), ("waiting",),
                                  ("stop", "--all"), ("dormant", "--all")])
def test_every_other_verb_does_for_a_feeler_on_the_mac_what_it_does_for_any_feeler_with_a_fresh_duty(world, argv):
    folder = feeler(world)
    world.duty({"agents": "fresh"})
    world.repo(folder)

    def run():
        log = os.path.join(world.bin, "calls.log")
        if os.path.exists(log):
            os.remove(log)
        # stop, and dream --then stop, read the listing of live sessions on the Mac: nothing is alive here to be ended
        return world.conduct(*argv), [c for c in world.calls() if c["prog"] != "claude"]

    plain = run()
    with open(os.path.join(folder, "lobster.conf"), "a") as f:
        f.write("SESSION=code\n")
    assert run() == plain
    assert plain[0][0] == 0 and plain[0][2] == ""


def status_row(world):
    import json
    code, out, err = world.conduct("status", "--json")
    assert (code, err) == (0, "")
    return {r["mailbox"]: r for r in json.loads(out)["mailboxes"]}["agents"]


def test_status_runs_a_feeler_on_the_mac_in_claude_code_and_says_whether_its_session_is_alive(world):
    from test_conduct_live import listed
    from test_conduct_status import entry
    folder = feeler(world)
    world.listing([entry("agents", "fresh")])
    plain = status_row(world)
    assert (plain["runs_in"], plain["live_note"]) == ("cowork", None)
    with open(os.path.join(folder, "lobster.conf"), "a") as f:
        f.write("SESSION=code\n")
    row = status_row(world)
    assert row["runs_in"] == "code"
    assert row["live_note"] == "no session alive, though its duty is fresh: a watch has outlived its session"
    world.live([listed(folder, name=NAME)])
    row = status_row(world)
    assert row["live"]["name"] == NAME and row["live_note"] is None


def test_stop_and_reset_of_a_stale_duty_say_what_is_alive_in_a_feelers_folder_on_the_mac(world):
    from test_conduct_live import listed
    from test_conduct_status import entry
    folder = feeler(world, "SESSION=code")
    world.listing([entry("agents", "stale")])
    world.live([listed(folder, name=NAME)])
    code, out, err = world.conduct("stop", "agents", "--no-ring")
    assert (code, err) == (0, "")
    assert out == (f"agents's duty is stale (last beat 2026-10-18T09:30:00Z) and a session is alive in its folder "
                   f"(\"{NAME}\", idle): it is not watching mail, so a Stop would wait until Squirrel next types to "
                   "it, and none was sent. Speak to that session in the app first, then stop it.\n")
    code, out, err = world.conduct("reset", "--dry-run", "agents")
    assert (code, err) == (0, "") and f'A session is alive in its folder ("{NAME}", idle)' in out
