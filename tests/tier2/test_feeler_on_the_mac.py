"""SESSION=code in a feeler's lobster.conf: a feeler may run as a Claude Code session on the Mac, as a ganglion
may (PLAN.md, "A feeler on the Mac: SESSION=code", Settled 176)."""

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
