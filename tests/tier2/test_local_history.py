"""local-history against the stubs: what it prints, what it asks git to do, and everything it refuses."""

import os

import pytest
from conftest import tree, write_tree

from bernstein import localhistory

MESSAGE = "Start of this folder's local history (no remote)"
LOOK = ["--git-dir=.git", "rev-list", "--all", "--count"]


def git_calls(world):
    return [(c["args"], c["cwd"]) for c in world.calls() if c["prog"] == "git"]


def outside_git(folder):
    return {rel: data for rel, data in tree(folder).items() if not rel.startswith(".git" + os.sep)}


# --- a dry run

def test_a_dry_run_says_what_would_be_committed_and_left_out_and_makes_nothing(world):
    folder = world.outer("pat")
    world.duty({"pat": None})
    before = tree(folder)
    code, out, err = world.local_history("--dry-run", folder)
    assert (code, err) == (0, "")
    assert out == (
        f"Would start a local history in {folder}: 3 files, 79 bytes, no remote.\n"
        "  Largest: lobster.conf (50 bytes), DIARY.md (23 bytes), CLAUDE.md (6 bytes)\n"
        "  Left out: pat/ (a git repository), .venv/, _to_delete/, inbox/\n"
        "  Duty: nobody is on duty for pat.\n"
        "Dry run: nothing was made.\n")
    assert git_calls(world) == []
    assert tree(folder) == before


def test_a_dry_run_of_a_folder_with_no_lobster_conf_says_duty_was_not_checked_and_asks_nobody(world):
    folder = world.outer("solo", lobster=False)
    code, out, err = world.local_history("--dry-run", folder)
    assert (code, err) == (0, "")
    assert "  Duty: not checked (no lobster.conf here names a mailbox).\n" in out
    assert world.calls() == []


# --- the real thing

def test_makes_the_repository_writes_the_exclude_lines_adds_everything_and_commits_once(world):
    folder = world.outer("pat")
    world.duty({"pat": None})
    code, out, err = world.local_history(folder)
    assert (code, err) == (0, "")
    assert git_calls(world) == [
        (["init", "-b", "main"], folder),
        (["config", "user.name", "Claude"], folder),
        (["config", "user.email", "claude@douglassquirrel.com"], folder),
        (["add", "-A"], folder),
        (["commit", "-q", "-m", MESSAGE], folder),
    ]
    with open(os.path.join(folder, ".git", "info", "exclude"), encoding="utf-8") as f:
        assert f.read() == "\n".join(localhistory.exclude_lines(["pat"])) + "\n"
    assert out.startswith(f"Started a local history in {folder}: 3 files, 79 bytes, no remote.\n")
    assert "Dry run" not in out


def test_changes_no_file_that_was_in_the_folder(world):
    folder = world.outer("pat")
    world.duty({"pat": None})
    before = tree(folder)
    assert world.local_history(folder)[0] == 0
    assert outside_git(folder) == before


def test_never_adds_a_remote_and_never_pushes(world):
    one, two = world.outer("pat"), world.outer("solo", lobster=False)
    world.duty({"pat": None})
    assert world.local_history(one, two)[0] == 0
    verbs = {args[0] for args, _ in git_calls(world)}
    assert verbs == {"init", "config", "add", "commit"}


def test_several_folders_are_each_done_in_the_order_given(world):
    one, two = world.outer("pat"), world.outer("quinn")
    world.duty({"pat": None, "quinn": None})
    code, out, _ = world.local_history(two, one)
    assert code == 0
    assert [cwd for args, cwd in git_calls(world) if args[0] == "init"] == [two, one]
    assert out.index(two) < out.index(one)


def test_awkward_names_reach_git_and_the_exclude_file_as_data(world):
    name = "it's $HOME \"q\" café"
    folder = world.outer(name, lobster=False, files={"odd [x]*/.git/HEAD": "r\n", "odd [x]*/a.py": "a\n"})
    code, out, err = world.local_history(folder)
    assert (code, err) == (0, "")
    assert out.startswith(f"Started a local history in {folder}: ")
    assert all(cwd == folder for _, cwd in git_calls(world))
    with open(os.path.join(folder, ".git", "info", "exclude"), encoding="utf-8") as f:
        lines = f.read().split("\n")
    assert "/" + name + "/" in lines and "/odd \\[x]\\*/" in lines


def test_a_folder_given_with_a_trailing_slash_or_relative_is_the_same_folder(world, monkeypatch):
    folder = world.outer("solo", lobster=False)
    monkeypatch.chdir(os.path.dirname(folder))
    code, out, _ = world.local_history("--dry-run", "solo-code/")
    assert code == 0
    assert f"Would start a local history in {os.path.realpath(folder)}: " in out


# --- refusals: nothing is made anywhere

def refused(world, code, *argv):
    got, out, err = world.local_history(*argv)
    assert (got, out) == (code, "")
    assert git_calls(world) == []
    assert err.startswith("local-history: ") and err.endswith("\n") and "Traceback" not in err
    return err


def test_refuses_a_folder_that_is_not_there(world):
    missing = os.path.join(world.code, "nowhere-code")
    assert refused(world, 2, missing) == f"local-history: there is no folder {missing}\n"


def test_refuses_a_file_given_as_a_folder(world):
    folder = world.outer("solo", lobster=False)
    path = os.path.join(folder, "CLAUDE.md")
    assert refused(world, 2, path) == f"local-history: {path} is a file, not a folder\n"


def test_refuses_a_folder_that_already_has_a_git_folder_and_leaves_it_alone(world):
    folder = world.outer("solo", lobster=False, files={".git/HEAD": "mine\n", ".git/stub-rev-list": "3\n"})
    before = tree(folder)
    code, out, err = world.local_history(folder)
    assert (code, out) == (3, "")
    assert err == f"local-history: {folder} already has a .git: it has a history, or is itself a checkout. Nothing was made.\n"
    assert tree(folder) == before and git_calls(world) == [(LOOK, folder)]


# --- a history that was only begun: a .git with no commit (gardener's Request 130, point 2)

LOOK_REMOTE = ["--git-dir=.git", "remote"]
BEGUN = {".git/HEAD": "ref: refs/heads/main\n", ".git/stub-rev-list": "0\n"}


def looks(folder):
    return [(LOOK, folder), (LOOK_REMOTE, folder)]


def test_a_history_that_was_only_begun_is_gone_on_with(world):
    folder = world.outer("solo", lobster=False, files=dict(BEGUN, **{".git/info/exclude": "# git's own\n/inbox/\n"}))
    kept = outside_git(folder)
    code, out, err = world.local_history("--dry-run", folder)
    said = (f" the local history that was begun in {folder} (a .git with no commit): 2 files, 29 bytes, no remote.\n"
            "  Largest: DIARY.md (23 bytes), CLAUDE.md (6 bytes)\n"
            "  Left out: solo/ (a git repository), .venv/, _to_delete/, inbox/\n"
            "  Duty: not checked (no lobster.conf here names a mailbox).\n")
    assert (code, out, err) == (0, "Would go on with" + said + "Dry run: nothing was made.\n", "")
    assert git_calls(world) == looks(folder)
    code, out, err = world.local_history(folder)
    assert (code, out, err) == (0, "Went on with" + said, "")
    assert [args[0] for args, _cwd in git_calls(world)[4:]] == ["init", "read-tree", "config", "config", "add", "commit"]
    with open(os.path.join(folder, ".git", "info", "exclude"), encoding="utf-8") as f:
        lines = f.read().splitlines()
    assert lines[:2] == ["# git's own", "/inbox/"] and lines.count("/inbox/") == 1 and "/solo/" in lines
    assert outside_git(folder) == kept


def test_git_add_failing_once_then_the_same_line_again_makes_the_history(world):
    folder = world.outer("solo", lobster=False)
    world.fail("git:add")
    assert world.local_history(folder)[0] == 5
    write_tree(folder, BEGUN)                                # what the real git init has left by then
    world.fail("nothing")
    code, out, _err = world.local_history(folder)
    assert code == 0 and out.startswith(f"Went on with the local history that was begun in {folder} ")
    assert git_calls(world)[-1][0] == ["commit", "-q", "-m", MESSAGE]


@pytest.mark.parametrize("files", [
    dict(BEGUN, **{".git/stub-remote": "origin\n"}),                             # somebody's checkout, not fetched yet
    dict(BEGUN, **{".git/stub-rev-list": "", ".git/stub-rev-list-exit": "128\n"}),       # git cannot say
    {".git": "gitdir: /somewhere/else\n"},
])
def test_a_git_folder_that_may_be_somebody_elses_is_refused_as_ever(world, files):
    folder = world.outer("solo", lobster=False, files=files)
    before = tree(folder)
    code, out, err = world.local_history(folder)
    assert (code, out) == (3, "") and f"{folder} already has a .git: it has a history, or is itself a checkout. Nothing was made." in err
    assert tree(folder) == before and all(args[1] in ("rev-list", "remote") for args, _cwd in git_calls(world))


# --- whose folder it is

def test_a_lobster_conf_with_spaces_round_its_equals_sign_is_read_and_the_duty_asked(world):
    folder = world.outer("pat", files={"lobster.conf": "KIND = code\nSELF = pat\n"})
    world.duty({"pat": "fresh"})
    code, _out, err = world.local_history(folder)
    assert code == 3 and "a session is on duty for pat (mac)" in err and git_calls(world) == []


def test_a_lobster_conf_that_is_no_text_is_refused_in_words(world):
    folder = world.outer("pat")
    with open(os.path.join(folder, "lobster.conf"), "wb") as f:
        f.write(b"SELF=caf\xe9\n")
    assert refused(world, 3, folder) == (f"local-history: {folder}/lobster.conf is not plain UTF-8 text: save it again as UTF-8, so that it is known whether "
                                         "a session is at work there. Nothing was made.\n")


def test_refuses_a_folder_inside_a_git_repository(world):
    write_tree(world.code, {".git/HEAD": "above\n"})
    folder = world.outer("solo", lobster=False)
    err = refused(world, 3, folder)
    assert err == (f"local-history: {folder} is inside the git repository at {world.code}: "
                   "it is already in a history. Nothing was made.\n")


def test_refuses_a_folder_with_no_checkout_inside(world):
    folder = os.path.join(world.code, "plain")
    write_tree(folder, {"notes.md": "n\n"})
    err = refused(world, 3, folder)
    assert err == (f"local-history: nothing inside {folder} is a git repository, so it is not the folder around "
                   "a checkout. Nothing was made.\n")


def test_refuses_a_checkout_name_with_a_line_break(world):
    folder = world.outer("solo", lobster=False, files={"two\nlines/.git/HEAD": "r\n"})
    err = refused(world, 3, folder)
    assert "a folder inside it has a line break in its name" in err and "Nothing was made." in err


@pytest.mark.parametrize("state", ["fresh", "stale"])
def test_refuses_while_a_session_is_on_duty_for_the_folders_project(world, state):
    folder = world.outer("pat")
    world.duty({"pat": state})
    err = refused(world, 3, folder)
    assert err == (f"local-history: a session is on duty for pat (mac): its folder {folder} is not changed while "
                   "it works. Ask it to hand over first (conduct stop pat). Nothing was made.\n")


def test_a_project_with_no_mailbox_listed_has_nobody_on_duty(world):
    folder = world.outer("pat")
    world.duty({"other": "fresh"})
    code, out, _ = world.local_history("--dry-run", folder)
    assert code == 0 and "  Duty: nobody is on duty for pat.\n" in out


def test_one_refusal_among_several_folders_means_none_is_made(world):
    good, busy = world.outer("pat"), world.outer("quinn")
    world.duty({"pat": None, "quinn": "fresh"})
    before = tree(good)
    refused(world, 3, good, busy)
    assert tree(good) == before


def test_refuses_the_same_folder_named_twice(world):
    folder = world.outer("solo", lobster=False)
    assert refused(world, 2, folder, folder + "/") == f"local-history: {folder} is named twice\n"


def test_refuses_no_folder_at_all_and_an_unknown_flag(world):
    assert "local-history --help shows the form" in refused(world, 2)
    assert "local-history --help shows the form" in refused(world, 2, "--force", world.outer("solo", lobster=False))


def test_refuses_settings_it_cannot_read(world):
    world.write_conf("EFFORT=enormous\n")
    err = refused(world, 2, "--dry-run", world.outer("pat"))
    assert world.conf in err


def test_help_shows_the_form_and_exits_0(world):
    code, out, err = world.local_history("--help")
    assert (code, err) == (0, "")
    assert "usage: local-history [-h] [--dry-run] FOLDER [FOLDER ...]" in out and "no remote" in out


# --- a program that fails

def test_git_failing_at_the_start_stops_with_its_words_and_exit_5(world):
    folder = world.outer("solo", lobster=False)
    world.fail("git:init")
    code, out, err = world.local_history(folder)
    assert (code, out) == (5, "")
    assert err == f"local-history: git init failed (exit 1) in {folder}\n  git: stub failure\n"


def test_git_failing_later_says_which_git_folders_were_already_made(world):
    one, two = world.outer("solo", lobster=False), world.outer("duo", lobster=False)
    world.fail("git:commit")
    code, _, err = world.local_history(one, two)
    assert code == 5
    assert err == (f"local-history: git commit failed (exit 1) in {one}\n  git: stub failure\n"
                   f"Already made, and left as it is: {one}/.git\nNot attempted: {two}\n")
    assert [cwd for args, cwd in git_calls(world) if args[0] == "init"] == [one]


def test_git_missing_is_a_plain_error(world):
    folder = world.outer("solo", lobster=False)
    os.remove(os.path.join(world.bin, "git"))
    code, out, err = world.local_history(folder, path=world.bin)      # the stubs alone: no real git to fall back on
    assert (code, out) == (5, "")
    assert err.startswith(f"local-history: git init could not be run in {folder} (") and "Traceback" not in err


def test_lobster_mail_failing_stops_before_anything_is_made(world):
    folder = world.outer("pat")
    world.fail("lobster-mail")
    err = refused(world, 5, folder)
    assert err == "local-history: lobster-mail duty status --all failed (exit 1)\n  lobster-mail: stub failure\n"


def test_a_duty_listing_that_is_not_the_expected_json_stops_before_anything_is_made(world):
    folder = world.outer("pat")
    with open(os.path.join(world.bin, "duty.json"), "w") as f:
        f.write("not json")
    err = refused(world, 5, folder)
    assert err == "local-history: lobster-mail duty status --all --json did not print the expected JSON\n"


def test_refuses_a_folder_with_nothing_of_its_own_to_keep(world):
    folder = os.path.join(world.code, "bare-code")
    write_tree(folder, {"bare/.git/HEAD": "r\n", "bare/a.py": "a\n", "_to_delete/old.md": "o\n"})
    err = refused(world, 3, folder)
    assert err == (f"local-history: {folder} holds nothing of its own to keep: everything in it is a checkout or "
                   "is left out. Nothing was made.\n")


def test_a_lobster_conf_that_names_no_project_is_not_checked_for_duty(world):
    folder = world.outer("solo", lobster=False, files={"lobster.conf": "# a comment\nKIND=code\nSELF=\n"})
    code, out, err = world.local_history("--dry-run", folder)
    assert (code, err) == (0, "")
    assert "  Duty: not checked (no lobster.conf here names a mailbox).\n" in out
    assert world.calls() == []


def test_lobster_mail_that_cannot_be_run_is_a_plain_error(world):
    folder = world.outer("pat")
    os.remove(os.path.join(world.bin, "lobster-mail"))
    err = refused(world, 5, folder)
    assert err.startswith("local-history: lobster-mail duty status --all could not be run (") and "Traceback" not in err


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads any file")
def test_a_lobster_conf_that_cannot_be_read_is_refused_in_words(world):
    folder = world.outer("pat")
    path = os.path.join(folder, "lobster.conf")
    os.chmod(path, 0)
    try:
        err = refused(world, 3, folder)
    finally:
        os.chmod(path, 0o644)
    assert err == (f"local-history: {path} cannot be read (Permission denied): check its permissions, so that it is known whether a session is at work "
                   "there. Nothing was made.\n")


def test_with_no_git_to_ask_a_git_folder_is_refused_as_ever(world):
    folder = world.outer("solo", lobster=False, files=BEGUN)
    os.remove(os.path.join(world.bin, "git"))
    code, out, err = world.local_history(folder, path=world.bin)
    assert (code, out) == (3, "") and "already has a .git" in err


# --- a duty that cannot be told (gardener's Request 111, point 4) ---

def test_a_duty_that_is_changing_is_looked_at_again_and_never_taken_for_nobody(world, monkeypatch):
    folder, waits = world.outer("pat"), []
    world.duty({"pat": "changing"})
    monkeypatch.setattr(localhistory.time, "sleep", waits.append)
    before = tree(folder)
    code, out, err = world.local_history(folder)
    assert (code, out) == (5, "") and waits and tree(folder) == before
    assert err == "local-history: the duty of pat kept changing while it was read; run this again. Nothing was made.\n"


def test_a_duty_that_settles_is_gone_by(world, monkeypatch):
    folder = world.outer("pat")
    world.duty({"pat": "changing"})
    monkeypatch.setattr(localhistory.time, "sleep", lambda _seconds: world.duty({"pat": None}))
    assert world.local_history(folder)[0] == 0


def test_a_mailbox_that_lobster_mail_cannot_read_is_not_taken_for_nobody(world):
    folder = world.outer("pat")
    world.listing([], skipped=["pat"])
    before = tree(folder)
    code, out, err = world.local_history(folder)
    assert (code, out) == (5, "") and tree(folder) == before
    assert err == ("local-history: lobster-mail passed over the mailbox pat, which it cannot read, so whether a session is on duty there is not known. Nothing "
                   "was made.\n")
    assert world.local_history("--dry-run", world.outer("quinn"))[0] == 0                      # another's trouble is not this one's


# --- a real history that has lost its branch (gardener's M1, 30 December: seen with the real git, which then counts no commit and ends with 0) ---

@pytest.mark.xfail(strict=True, reason="waiting for the code")
@pytest.mark.parametrize("trace", [{".git/logs/HEAD": "0000 1111 Claude <c> 1 +0000\tcommit (initial): Start\n"}, {".git/packed-refs": "1111 refs/heads/main\n"},
                                   {".git/refs/heads/main": ""}, {".git/refs/heads/sub/main": "1111\n"}])
def test_a_history_that_has_lost_its_branch_is_never_begun_again(world, trace):
    folder = world.outer("solo", lobster=False, files=dict(BEGUN, **trace))
    before = tree(folder)
    code, out, err = world.local_history(folder)
    assert (code, out) == (3, "") and tree(folder) == before
    assert err == (f"local-history: {folder} already has a .git: it has a history, or is itself a checkout. Nothing was made.\n")


def test_what_git_init_and_git_pack_refs_leave_in_an_empty_one_is_no_trace_of_a_history(world):
    folder = world.outer("solo", lobster=False, files=dict(BEGUN, **{".git/packed-refs": "# pack-refs with: peeled fully-peeled sorted \n"}))
    os.makedirs(os.path.join(folder, ".git", "refs", "heads"))
    assert world.local_history("--dry-run", folder)[0] == 0


@pytest.mark.xfail(strict=True, reason="waiting for the code")
def test_a_begun_git_folder_is_not_said_to_have_been_made_by_this_run(world):
    folder = world.outer("solo", lobster=False, files=BEGUN)
    world.fail("git:commit")
    code, _out, err = world.local_history(folder)
    assert code == 5 and err == f"local-history: git commit failed (exit 1) in {folder}\n  git: stub failure\n"
