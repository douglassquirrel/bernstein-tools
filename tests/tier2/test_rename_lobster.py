"""rename-lobster: rename a lone claw or a ganglion (PLAN.md, "`rename-lobster`", Settled 206). git, lobster-mail, claude
and curl are the stand-ins; every project, mailbox, message and token is invented."""

import json
import os
import subprocess
import sys

import pytest
from conftest import tree, write_tree
from test_conduct import feeler
from test_conduct_status import entry

WAITING = "waiting for the code"
TOKEN = "ghp_invented0token"
STAMP = "2026-10-18-0940"
HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def mailbox(world, name, files=("new/m1.md", "open/m2.md", "done/m3.md", "duty/.keep")):
    write_tree(os.path.join(world.mail, name), {rel: f"invented message {rel}\n" for rel in files})


def voice(world, duty=None, origin="git@github.com:douglassquirrel/voice-tools.git"):
    """A lone claw voice-tools whose folder is its checkout, with a mailbox, git and an origin."""
    folder = world.project("voice-tools", "code", sister="")
    write_tree(folder, {"CLAUDE.md": "# voice-tools\nvoice-tools makes voices.\nNothing else.\n",
                        "voicetools/__init__.py": "", "voice-tools.conf.example": "# ~/.voice-tools.conf\n",
                        ".venv/bin/pip": f"#!{folder}/.venv/bin/python3\n"})
    world.repo(folder)
    if origin:
        with open(os.path.join(folder, ".git", "stub-config"), "w") as f:
            f.write(origin + "\n")
    mailbox(world, "voice-tools")
    mailbox(world, "bernstein", ("new/x.md",))
    world.listing([entry("voice-tools", duty), entry("bernstein", None)])
    return folder


def others(world):
    """Two projects that name voice-tools: film's CLAWS and FOLDERS, and a ganglion speaker whose home claw it is."""
    film = world.project("film", "non-code", claws=("voice-tools", "video-tools"))
    with open(os.path.join(film, "lobster.conf"), "a") as f:
        f.write("FOLDERS=~/projects/code/voice-tools/samples:~/models/kokoro\n")
    speaker = world.project("speaker", "non-code", sister="voice-tools")
    world.listing([entry("voice-tools", None), entry("film", None), entry("speaker", None), entry("bernstein", None)])
    return film, speaker


def conf(folder):
    with open(os.path.join(folder, "lobster.conf"), encoding="utf-8") as f:
        return f.read()


def git_calls(world):
    return [c["args"] for c in world.calls() if c["prog"] == "git"]


# --- a rename ---

def test_a_lone_claw_s_folder_mailbox_and_self_are_renamed_and_the_old_file_kept(world):
    folder = voice(world)
    code, out, err = world.rename("voice-tools", "cast-tools")
    assert (code, err) == (0, "")
    new = os.path.join(world.code, "cast-tools")
    assert not os.path.exists(folder) and os.path.isdir(new)
    assert sorted(tree(os.path.join(world.mail, "cast-tools"))) == ["done/m3.md", "duty/.keep", "new/m1.md", "open/m2.md"]
    assert not os.path.exists(os.path.join(world.mail, "voice-tools"))
    assert "SELF=cast-tools\n" in conf(new) and "SELF=voice-tools" not in conf(new)
    kept = os.path.join(new, "_to_delete", f"before-rename-{STAMP}", "lobster.conf")
    assert "SELF=voice-tools\n" in conf(os.path.dirname(kept))
    assert f"Renamed the folder: {folder} -> {new}\n" in out
    assert f"Moved the mailbox: {world.mail}/voice-tools -> {world.mail}/cast-tools\n" in out
    assert out.endswith("Nothing was committed or sent: cast-tools and each project changed are owed a notice.\n")
    assert not [args for args in git_calls(world) if args[:1] == ["commit"]]


def test_other_projects_lines_that_name_it_are_changed_each_with_its_old_file_kept(world):
    voice(world)
    film, speaker = others(world)
    code, out, _ = world.rename("voice-tools", "cast-tools")
    assert code == 0
    assert "CLAWS=cast-tools video-tools\n" in conf(film)
    assert "FOLDERS=~/projects/code/cast-tools/samples:~/models/kokoro\n" in conf(film)
    assert "SISTER=cast-tools\n" in conf(speaker)
    for folder in (film, speaker):
        kept = os.path.join(folder, "_to_delete", f"before-rename-{STAMP}", "lobster.conf")
        assert "voice-tools" in conf(os.path.dirname(kept))
    assert f"film: CLAWS=voice-tools video-tools -> CLAWS=cast-tools video-tools in {film}/lobster.conf" in out
    assert f"speaker: SISTER=voice-tools -> SISTER=cast-tools in {speaker}/lobster.conf" in out


def test_a_public_claw_is_renamed_at_both_levels(world):
    outer = world.project("soups-tools", "code", public=True, sister="")
    world.repo(os.path.join(outer, "soups-tools"))
    mailbox(world, "soups-tools")
    world.listing([entry("soups-tools", None)])
    assert world.rename("soups-tools", "stocks-tools")[0] == 0
    assert os.path.isdir(os.path.join(world.code, "stocks-tools-code", "stocks-tools", ".git"))
    assert not os.path.exists(outer)


def test_a_ganglion_is_renamed_and_its_claw_s_sister_line_follows(world):
    world.project("soups-tools", "code", sister="chef")      # a ganglion: chef, not soups, so no pair by name
    ganglion = world.project("chef", "non-code", sister="soups-tools")
    mailbox(world, "chef")
    world.listing([entry("chef", None), entry("soups-tools", None)])
    assert world.rename("chef", "cook")[0] == 0
    assert not os.path.exists(ganglion)
    assert "SISTER=cook\n" in conf(os.path.join(world.code, "soups-tools"))


def test_what_is_left_for_its_own_session_is_listed(world):
    voice(world)
    write_tree(world.home, {".voice-tools.conf": "X=1\n"})
    code, out, _ = world.rename("voice-tools", "cast-tools")
    assert code == 0
    new = os.path.join(world.code, "cast-tools")
    left = out.split("Left for cast-tools's own session:\n", 1)[1]
    assert f"  {new}/CLAUDE.md names voice-tools on 2 lines\n" in left
    assert f"  {new}/voicetools: the package, named after voice-tools\n" in left
    assert f"  {new}/voice-tools.conf.example\n" in left
    assert f"  {world.home}/.voice-tools.conf: the settings file of its users\n" in left
    assert (f"  {new}/.venv holds the old folder's path: move it into _to_delete/ and make it again with "
            "/usr/bin/python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt\n") in left
    assert "  its global files (LOBSTER-RULES.md, START-HERE.txt): the next conduct start brings them up to date\n" in left


def test_facts_to_holds_a_block_for_it_and_each_project_changed(world, tmp_path):
    voice(world)
    others(world)
    facts = tmp_path / "facts.json"
    assert world.rename("voice-tools", "cast-tools", "--facts-to", str(facts))[0] == 0
    found = json.loads(facts.read_text())
    assert set(found) == {"cast-tools", "film", "speaker"}
    assert (found["cast-tools"]["OLD"], found["cast-tools"]["NEW"]) == ("voice-tools", "cast-tools")
    assert found["speaker"]["KEY"] == "SISTER" and found["speaker"]["NOW"] == "SISTER=cast-tools"
    assert found["film"]["WHEN"] == "18 October 2026, 09:40Z"


# --- the dry run ---

def test_the_dry_run_says_every_step_and_changes_nothing(world):
    folder = voice(world)
    others(world)
    before = tree(world.home)
    code, out, err = world.rename("voice-tools", "cast-tools", "--dry-run")
    assert (code, err) == (0, "")
    assert tree(world.home) == before
    assert f"Would rename the folder: {folder} -> {world.code}/cast-tools\n" in out
    assert "Would change film: CLAWS=voice-tools video-tools -> CLAWS=cast-tools video-tools" in out
    assert "Would change cast-tools: SELF=voice-tools -> SELF=cast-tools" in out
    assert out.endswith("Dry run: nothing was changed.\n")


# --- GitHub ---

def hub(world, new_free=True):
    world.github("GET", "user", 200, {"login": "douglassquirrel"})
    world.github("GET", "repos/douglassquirrel/voice-tools", 200, {"name": "voice-tools"})
    if not new_free:
        world.github("GET", "repos/douglassquirrel/cast-tools", 200, {"name": "cast-tools"})
    world.github("PATCH", "repos/douglassquirrel/voice-tools", 200, {"name": "cast-tools"})


def curls(world):
    return [c for c in world.calls() if c["prog"] == "curl"]


def test_with_github_the_repository_is_renamed_by_name_alone_and_the_remote_follows(world):
    voice(world)
    hub(world)
    code, out, _ = world.rename("voice-tools", "cast-tools", "--github", token=TOKEN)
    assert code == 0
    (patch,) = [c for c in curls(world) if "PATCH" in c["args"]]
    assert patch["args"][patch["args"].index("--request") + 2] == "https://api.github.com/repos/douglassquirrel/voice-tools"
    assert '"{\\"name\\": \\"cast-tools\\"}"' in patch["stdin"]
    assert all(TOKEN not in arg for c in curls(world) for arg in c["args"]) and TOKEN not in out
    assert ["remote", "set-url", "origin", "git@github.com:douglassquirrel/cast-tools.git"] in git_calls(world)
    assert "Renamed on GitHub: douglassquirrel/voice-tools -> douglassquirrel/cast-tools\n" in out


def test_without_github_the_remote_is_left_and_the_steps_to_follow_are_said(world):
    voice(world)
    code, out, _ = world.rename("voice-tools", "cast-tools")
    assert code == 0 and curls(world) == []
    assert not [args for args in git_calls(world) if args[:2] == ["remote", "set-url"]]
    assert ("GitHub's douglassquirrel/voice-tools is left as it is: rename it there to cast-tools, then in "
            f"{world.code}/cast-tools: git remote set-url origin git@github.com:douglassquirrel/cast-tools.git\n") in out


@pytest.mark.parametrize("how, code, words", [
    ("no token", 2, "GITHUB_TOKEN is not set: run rename-lobster through lobster-tools' secrets"),
    ("taken", 3, "douglassquirrel/cast-tools is on GitHub already"),
    ("no origin", 2, "has no origin naming voice-tools"),
])
def test_with_github_a_missing_token_a_name_taken_or_no_origin_is_refused_before_anything_moves(world, how, code, words):
    folder = voice(world, origin=None if how == "no origin" else "git@github.com:douglassquirrel/voice-tools.git")
    hub(world, new_free=how != "taken")
    before = tree(world.home)
    found = world.rename("voice-tools", "cast-tools", "--github", token=None if how == "no token" else TOKEN)
    assert found[0] == code and words in found[2] and found[2].endswith("nothing was changed\n")
    assert tree(world.home) == before and os.path.isdir(folder)
    assert not [c for c in curls(world) if "PATCH" in c["args"]]


def test_with_github_a_rename_github_refuses_is_exit_5_and_nothing_on_the_mac_has_moved(world):
    folder = voice(world)
    hub(world)
    world.github("PATCH", "repos/douglassquirrel/voice-tools", 422, {"message": "name already exists"})
    code, _, err = world.rename("voice-tools", "cast-tools", "--github", token=TOKEN)
    assert code == 5 and "GitHub would not rename douglassquirrel/voice-tools (422: name already exists)" in err
    assert os.path.isdir(folder) and os.path.isdir(os.path.join(world.mail, "voice-tools"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("status, body", [("", ""), (502, {"message": "bad gateway"})])
def test_where_github_s_answer_to_the_rename_did_not_come_it_is_said_to_be_not_known_and_what_to_do(world, status, body):
    folder = voice(world)
    hub(world)
    world.github("PATCH", "repos/douglassquirrel/voice-tools", status, body)
    code, _, err = world.rename("voice-tools", "cast-tools", "--github", token=TOKEN)
    assert code == 5 and os.path.isdir(folder) and os.path.isdir(os.path.join(world.mail, "voice-tools"))
    assert err.endswith("; whether douglassquirrel/voice-tools was renamed is not known: look at https://github.com/douglassquirrel/cast-tools. Nothing on "
                        "this Mac was changed. If it was renamed, run this again without --github, then set the origin as it says; if not, run it "
                        "again as it was\n")
    assert "nothing was changed" not in err


# --- refusals ---

@pytest.mark.parametrize("make, code, words", [
    ("on duty", 3, "is on duty for voice-tools"),
    ("alive", 3, "a session is alive in its folder"),
    ("folder taken", 3, "is there already"),
    ("mailbox taken", 3, "a mailbox cast-tools is there already"),
    ("another on duty", 3, "is on duty for film, whose lobster.conf would change"),
    ("listing unread", 4, "whether a session is alive in its folder is not known"),
])
def test_a_rename_that_cannot_be_made_safely_is_refused_and_nothing_changes(world, make, code, words):
    folder = voice(world, duty="fresh" if make == "on duty" else None)
    if make == "alive":
        world.live([{"pid": 1, "cwd": folder, "kind": "interactive", "startedAt": 1, "sessionId": "s", "name": "v",
                     "status": "idle"}])
    if make == "folder taken":
        os.makedirs(os.path.join(world.code, "cast-tools"))
    if make == "mailbox taken":
        mailbox(world, "cast-tools", ("new/y.md",))
    if make == "another on duty":
        others(world)
        world.listing([entry("voice-tools", None), entry("film", "fresh"), entry("speaker", None)])
    if make == "listing unread":
        world.fail("claude:agents")
    before = tree(world.home)
    found = world.rename("voice-tools", "cast-tools")
    assert found[0] == code and words in found[2] and found[2].endswith("nothing was changed\n")
    assert tree(world.home) == before


@pytest.mark.parametrize("old, new, code, words", [
    ("voice-tools", "Cast", 2, "use only lower-case letters"),
    ("voice-tools", "voice-tools", 2, "is its name already"),
    ("nobody-tools", "cast-tools", 3, "no project nobody-tools"),
    ("bernstein", "maestro", 3, "is a conductor"),
    ("recipes", "dishes", 3, "is one half of a pair"),
    ("recipes-tools", "dishes-tools", 3, "is one half of a pair"),
    ("agents", "envoys", 3, "is a feeler"),
    ("orphan-tools", "lost-tools", 3, "has no mailbox"),
    ("chef", "cook-tools", 2, "must not end in -tools"),
])
def test_names_and_kinds_it_will_not_rename_are_refused(world, old, new, code, words):
    voice(world)
    world.conductor("bernstein")
    world.project("recipes", "non-code")
    world.project("recipes-tools", "code")
    feeler(world)
    world.project("orphan-tools", "code", sister="")
    world.project("soups-tools", "code", sister="chef")
    world.project("chef", "non-code", sister="soups-tools")
    for name in ("recipes", "recipes-tools", "agents", "chef", "soups-tools"):
        mailbox(world, name)
    before = tree(world.home)
    found = world.rename(old, new)
    assert found[0] == code and words in found[2], found
    assert tree(world.home) == before


# --- part way ---

def test_a_failure_part_way_says_what_was_done_and_what_is_left(world):
    voice(world)
    os.chmod(world.mail, 0o555)                 # the mailbox cannot be moved
    try:
        code, _, err = world.rename("voice-tools", "cast-tools")
    finally:
        os.chmod(world.mail, 0o755)
    assert code == 4
    assert err.startswith(f"rename-lobster: the mailbox {world.mail}/voice-tools could not be moved to "
                          f"{world.mail}/cast-tools (")
    assert f"Done: the folder renamed to {world.code}/cast-tools." in err
    assert "Left: the mailbox, SELF in its lobster.conf, the lines in other projects, and what its own session does." in err


# --- the command ---

def test_the_command_file_runs_as_a_program_and_help_names_its_form(tmp_path):
    done = subprocess.run([sys.executable, os.path.join(HERE, "rename-lobster"), "--help"], capture_output=True, text=True,
                          check=False, env={"HOME": str(tmp_path), "PATH": "/usr/bin:/bin"})
    assert done.returncode == 0, done.stderr
    assert "rename-lobster OLD NEW [--github] [--facts-to FILE] [--dry-run]" in done.stdout


# --- the failure paths ---

@pytest.mark.parametrize("argv, words", [(("voice-tools",), "the following arguments are required: NEW"),
                                         (("voice-tools", "cast-tools", "--facts-to", "/no/such/folder/f.json"),
                                          "the folder /no/such/folder is not there")])
def test_bad_arguments_are_exit_2(world, argv, words):
    voice(world)
    code, _, err = world.rename(*argv)
    assert code == 2 and words in err


def test_settings_that_cannot_be_used_are_exit_2(world):
    world.write_conf("NOT_A_SETTING=1\n")
    code, _, err = world.rename("voice-tools", "cast-tools")
    assert code == 2 and err.startswith(f"rename-lobster: {world.conf}: ")


def test_a_duty_listing_that_cannot_be_read_is_exit_5(world):
    voice(world)
    world.fail("lobster-mail:duty")
    code, _, err = world.rename("voice-tools", "cast-tools")
    assert code == 5 and "lobster-mail duty status --all failed" in err and err.endswith("nothing was changed\n")


@pytest.mark.parametrize("answers, code, words", [
    ({"user": (401, {"message": "Bad credentials"})}, 2, "GitHub refused GITHUB_TOKEN (401: Bad credentials)"),
    ({"user": (200, {"login": "someone-else"})}, 2, "GITHUB_TOKEN is not douglassquirrel's"),
    ({"repos/douglassquirrel/voice-tools": (404, {"message": "Not Found"})}, 3, "douglassquirrel/voice-tools is not on GitHub"),
    ({"repos/douglassquirrel/cast-tools": (500, {"message": "oops"})}, 5, "GitHub would not say whether"),
])
def test_with_github_what_github_says_first_can_refuse_the_rename(world, answers, code, words):
    voice(world)
    hub(world)
    for path, (status, body) in answers.items():
        world.github("GET", path, status, body)
    found = world.rename("voice-tools", "cast-tools", "--github", token=TOKEN)
    assert found[0] == code and words in found[2]
    assert os.path.isdir(os.path.join(world.code, "voice-tools"))


def test_with_github_curl_failing_is_exit_5_and_nothing_moves(world):
    voice(world)
    world.fail("curl")
    code, _, err = world.rename("voice-tools", "cast-tools", "--github", token=TOKEN)
    assert code == 5 and "curl could not reach GitHub" in err
    assert os.path.isdir(os.path.join(world.code, "voice-tools"))


def test_with_github_the_dry_run_says_the_rename_and_the_remote(world):
    voice(world)
    hub(world)
    code, out, _ = world.rename("voice-tools", "cast-tools", "--github", "--dry-run", token=TOKEN)
    assert code == 0 and "Would rename on GitHub: douglassquirrel/voice-tools -> douglassquirrel/cast-tools\n" in out
    assert f"Would set origin in {world.code}/cast-tools to git@github.com:douglassquirrel/cast-tools.git\n" in out
    assert not [c for c in curls(world) if "PATCH" in c["args"]]


def test_with_github_git_failing_at_the_end_says_all_the_rest_is_done(world):
    voice(world)
    hub(world)
    world.fail("git:remote")
    code, _, err = world.rename("voice-tools", "cast-tools", "--github", token=TOKEN)
    assert code == 5 and "git remote set-url failed (exit 1)" in err
    assert "Done: the repository renamed to douglassquirrel/cast-tools on GitHub. the folder renamed" in err
    assert "Left: the origin remote, and what its own session does." in err


def test_a_folder_that_cannot_be_renamed_is_exit_4_with_nothing_done(world):
    voice(world)
    os.chmod(world.code, 0o555)
    try:
        code, _, err = world.rename("voice-tools", "cast-tools")
    finally:
        os.chmod(world.code, 0o755)
    assert code == 4 and "could not be renamed" in err and "Done: nothing. Left: the folder, the mailbox" in err


def public(world):
    """voice-tools as a public claw, whose checkout is inside its folder; that folder."""
    outer = world.project("voice-tools", "code", public=True, sister="")
    world.repo(os.path.join(outer, "voice-tools"))
    mailbox(world, "voice-tools")
    world.listing([entry("voice-tools", None)])
    return outer


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_where_the_outer_folder_cannot_be_renamed_the_checkout_gets_its_old_name_back(world):
    folder = public(world)
    before = tree(folder)
    os.chmod(world.code, 0o555)
    try:
        code, _, err = world.rename("voice-tools", "cast-tools")
    finally:
        os.chmod(world.code, 0o755)
    assert code == 4 and "could not be renamed" in err and "Done: nothing. Left: the folder, the mailbox" in err
    assert tree(folder) == before and os.path.isdir(os.path.join(folder, "voice-tools"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_checkout_that_cannot_get_its_old_name_back_is_said_under_done(world, monkeypatch):
    folder = public(world)
    real, made = os.rename, []

    def rename(source, target):
        made.append((source, target))
        if len(made) > 1:
            raise PermissionError(13, "Permission denied")
        real(source, target)
    monkeypatch.setattr(os, "rename", rename)
    code, _, err = world.rename("voice-tools", "cast-tools")
    assert code == 4 and (f"Done: the checkout inside renamed to {folder}/cast-tools, which could not be put back (Permission denied): rename it to "
                          f"{folder}/voice-tools by hand. Left: the folder, the mailbox") in err


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_shortened_flag_is_refused(world):
    voice(world)
    code, out, err = world.rename("voice-tools", "cast-tools", "--dry")
    assert (code, out) == (2, "") and "unrecognized arguments: --dry" in err


def test_another_project_s_file_that_cannot_be_kept_is_exit_4_saying_what_was_done(world):
    voice(world)
    film, _speaker = others(world)
    os.chmod(film, 0o555)
    try:
        code, _, err = world.rename("voice-tools", "cast-tools")
    finally:
        os.chmod(film, 0o755)
    assert code == 4 and "Done: the folder renamed" in err and "SELF set." in err
    assert "Left: the lines in other projects, and what its own session does." in err


def test_its_own_file_that_cannot_be_changed_is_exit_4(world):
    folder = voice(world)
    os.makedirs(os.path.join(folder, "_to_delete"))
    os.chmod(os.path.join(folder, "_to_delete"), 0o555)
    try:
        code, _, err = world.rename("voice-tools", "cast-tools")
    finally:
        os.chmod(os.path.join(world.code, "cast-tools", "_to_delete"), 0o755)
    assert code == 4 and "Left: SELF in its lobster.conf" in err


def test_a_kept_copy_already_there_is_never_written_over(world):
    voice(world)
    film, _speaker = others(world)
    write_tree(film, {f"_to_delete/before-rename-{STAMP}/lobster.conf": "an earlier copy\n"})
    assert world.rename("voice-tools", "cast-tools")[0] == 0
    assert conf(os.path.join(film, "_to_delete", f"before-rename-{STAMP}")) == "an earlier copy\n"
    assert "voice-tools" in conf(os.path.join(film, "_to_delete", f"before-rename-{STAMP}-2"))


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("extra", [(), ("--dry-run",)])
def test_another_project_s_conf_that_cannot_be_read_as_text_and_may_name_it_stops_it_before_anything(world, extra):
    folder = voice(world)
    odd = world.project("odd", "non-code", claws=("voice-tools",))
    with open(os.path.join(odd, "lobster.conf"), "ab") as f:
        f.write(b"\xff\xfe")
    world.listing([entry("voice-tools", None), entry("odd", None)])
    code, out, err = world.rename("voice-tools", "cast-tools", *extra)
    assert (code, out) == (4, "") and os.path.isdir(folder)
    assert err == (f"rename-lobster: {odd}/lobster.conf cannot be read (it is not UTF-8 text), so whether it names voice-tools is not known: put it right "
                   "first; nothing was changed\n")


@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.skipif(os.geteuid() == 0, reason="root reads anything")
def test_another_project_s_conf_that_cannot_be_opened_stops_it_before_anything(world):
    folder = voice(world)
    odd = os.path.join(world.project("odd", "non-code", claws=()), "lobster.conf")
    world.listing([entry("voice-tools", None), entry("odd", None)])
    os.chmod(odd, 0)
    try:
        code, _, err = world.rename("voice-tools", "cast-tools")
    finally:
        os.chmod(odd, 0o644)
    assert code == 4 and f"{odd} cannot be read (Permission denied), so whether it names voice-tools" in err and os.path.isdir(folder)


def test_another_project_s_conf_that_is_not_text_and_cannot_name_it_holds_nothing_back(world):
    voice(world)
    odd = world.project("odd", "non-code", claws=())
    with open(os.path.join(odd, "lobster.conf"), "ab") as f:
        f.write(b"\xff\xfe")
    world.listing([entry("voice-tools", None), entry("odd", None)])
    assert world.rename("voice-tools", "cast-tools")[0] == 0


# --- Claude Code's history for the folder moves with it (Settled 211) ---

def claude_history(world, folder, files=None):
    import re
    base = os.path.join(world.home, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", folder))
    write_tree(base, files or {"abc.jsonl": '{"invented": true}\n', "memory/MEMORY.md": "- a note\n"})
    return base


def test_claude_codes_history_for_the_folder_moves_with_it_and_is_never_copied(world):
    import re
    folder = voice(world)
    old = claude_history(world, folder)
    before = tree(old)
    code, out, err = world.rename("voice-tools", "cast-tools")
    assert (code, err) == (0, "")
    new = os.path.join(world.home, ".claude", "projects",
                       re.sub(r"[^A-Za-z0-9]", "-", os.path.join(world.code, "cast-tools")))
    assert not os.path.exists(old) and tree(new) == before
    assert f"Moved Claude Code's history: {old} -> {new}\n" in out


def test_a_dry_run_says_it_would_move_the_history_and_moves_nothing(world):
    folder = voice(world)
    old = claude_history(world, folder)
    before = tree(world.home)
    code, out, err = world.rename("--dry-run", "voice-tools", "cast-tools")
    assert (code, err) == (0, "") and f"Would move Claude Code's history: {old} -> " in out
    assert tree(world.home) == before


def test_a_history_already_there_for_the_new_name_is_refused_and_nothing_is_changed(world):
    folder = voice(world)
    claude_history(world, folder)
    claude_history(world, os.path.join(world.code, "cast-tools"))
    before = tree(world.home)
    code, out, err = world.rename("voice-tools", "cast-tools")
    assert (code, out) == (3, "") and "(Claude Code's history for a folder of that name)" in err
    assert err.endswith("nothing was changed\n") and tree(world.home) == before


def test_a_folder_with_no_claude_code_history_is_renamed_as_before_and_says_nothing_of_it(world):
    voice(world)
    code, out, _err = world.rename("voice-tools", "cast-tools")
    assert code == 0 and "history" not in out


@pytest.mark.skipif(os.geteuid() == 0, reason="root writes anywhere")
def test_claude_codes_history_that_cannot_be_moved_says_what_was_done_and_what_is_left(world):
    folder = voice(world)
    base = claude_history(world, folder)
    os.chmod(os.path.dirname(base), 0o500)
    try:
        code, _out, err = world.rename("voice-tools", "cast-tools")
    finally:
        os.chmod(os.path.dirname(base), 0o700)
    assert code == 4 and "could not be moved to" in err and "Claude Code's history" in err
    assert "Done: the folder renamed to" in err and "the mailbox moved to" in err and "Left: Claude Code's history, SELF in its lobster.conf" in err
