"""new-lobster --for-claw: a ganglion made for a lone claw that already exists, and the claw's SISTER set to it
(PLAN.md, "A ganglion for a claw that exists"; Settled 199). The claw and the ganglion are invented; git, lobster-mail
and curl are the stubs."""

import os

from conftest import tree, write_tree

CONF = "KIND=code\nSELF=soups-tools\nSISTER=\nMODEL=opus\nEFFORT=high\n"


def lone_claw(world, name="soups-tools", public=False):
    """A lone claw made earlier: (its folder, its checkout)."""
    folder = world.project(name, "code", public=public, sister="")
    checkout = os.path.join(folder, name) if public else folder
    write_tree(folder, {"CLAUDE.md": f"# {name}\n"})
    return folder, checkout


def kept(folder, stamp="2026-10-18-0000"):
    return os.path.join(folder, "_to_delete", f"before-conf-change-{stamp}", "lobster.conf")


def test_a_dry_run_says_what_it_would_make_and_the_claws_line_it_would_change(world):
    folder, checkout = lone_claw(world)
    before = tree(world.code)
    code, out, err = world.run("--for-claw", "soups-tools", "--dry-run", "soups")
    assert (code, err) == (0, "")
    assert out == (f"Make soups: {os.path.join(world.non_code, 'soups')}\n"
                   f"  its home claw would be soups-tools ({checkout})\n"
                   f"Then: git init -b main; lobster-mail init soups in {world.mail}; a first commit.\n"
                   f"soups-tools: {folder}/lobster.conf\n"
                   "  is:       SISTER=\n"
                   "  would be: SISTER=soups\n"
                   f"  the file as it is would be kept in {kept(folder)}\n"
                   "soups-tools's CLAUDE.md has every section conform asks of a claw with a sister.\n"
                   "Dry run: nothing was made.\n")
    assert tree(world.code) == before and os.listdir(world.non_code) == []
    assert [c["prog"] for c in world.calls()] == ["lobster-mail", "lobster-mail"]


def test_a_real_run_makes_the_ganglion_then_sets_the_claws_sister_keeping_the_old_file(world):
    folder, _checkout = lone_claw(world)
    before = tree(folder)
    code, out, err = world.run("--for-claw", "soups-tools", "soups")
    assert (code, err) == (0, "")
    nc = os.path.join(world.non_code, "soups")
    assert out == (f"Made soups: {nc}\n"
                   "  Its home claw is soups-tools\n"
                   f"Mailbox soups in {world.mail}\n"
                   f"soups-tools: {folder}/lobster.conf\n"
                   "  was: SISTER=\n"
                   "  now: SISTER=soups\n"
                   f"  the file as it was is kept in {kept(folder)}\n"
                   "Nothing was committed and nothing was sent: soups-tools is owed a notice by mail of this change.\n"
                   "soups-tools's CLAUDE.md has every section conform asks of a claw with a sister.\n"
                   "\nGitHub is left to you. Create one repository on github.com, empty:\n"
                   "  douglassquirrel/soups (private)\nthen push it:\n"
                   f"  git -C '{nc}' remote add origin git@github.com:douglassquirrel/soups.git\n"
                   f"  git -C '{nc}' push -u origin main\n"
                   "\nIts first session asks you for its purpose and brief.\n")
    with open(os.path.join(folder, "lobster.conf")) as f:
        assert f.read() == CONF.replace("SISTER=\n", "SISTER=soups\n")
    after = tree(folder)
    assert after.pop(os.path.relpath(kept(folder), folder)) == before["lobster.conf"]
    assert after.pop("lobster.conf") != before.pop("lobster.conf")
    assert after == before
    assert sorted(os.listdir(nc)) == [".gitignore", "CLAUDE.md", "START-HERE.txt", "_to_delete", "inbox",
                                      "lobster.conf", "reference"]
    with open(os.path.join(nc, "CLAUDE.md")) as f:
        assert "Rule for soups, sister soups-tools." in f.read()
    calls = [[c["prog"]] + c["args"] for c in world.calls()]
    assert ["lobster-mail", "init", "--root", world.mail, "soups"] in calls
    assert {c["cwd"] for c in world.calls() if c["prog"] == "git"} == {os.path.realpath(nc)}
    git = [c for c in calls if c[0] == "git"]
    assert git[-2][:2] == ["git", "add"] and git[-1][:2] == ["git", "commit"]
    assert calls[-1][:3] == ["lobster-mail", "duty", "status"]      # set-conf checks the duty again, last


def test_the_claws_line_is_changed_only_after_the_ganglion_is_made(world):
    folder, _checkout = lone_claw(world)
    world.fail("git:commit")
    code, _out, err = world.run("--for-claw", "soups-tools", "soups")
    assert code == 5
    assert "Already made, and left as it is: " in err
    with open(os.path.join(folder, "lobster.conf")) as f:
        assert f.read() == CONF
    assert not os.path.exists(os.path.join(folder, "_to_delete"))


def nothing_made(world, folder):
    with open(os.path.join(folder, "lobster.conf")) as f:
        assert f.read() == CONF if os.path.basename(folder) == "soups-tools" else True
    assert os.listdir(world.non_code) == []
    assert not os.path.exists(os.path.join(folder, "_to_delete"))
    assert [c for c in world.calls() if c["prog"] == "git" or c["args"][:1] == ["init"]] == []


def test_a_claw_that_already_has_a_sister_is_refused_with_exit_2(world):
    folder = world.project("soups-tools", "code", sister="broth")
    world.project("broth", "non-code", sister="soups-tools")
    code, _out, err = world.run("--for-claw", "soups-tools", "soups")
    assert code == 2
    assert err == ("new-lobster: soups-tools already has a sister, broth (SISTER= in its lobster.conf): --for-claw "
                   "takes a lone claw only. Nothing was made\n")
    assert os.listdir(world.non_code) == ["broth"] and world.calls() == []
    assert not os.path.exists(os.path.join(folder, "_to_delete"))


def test_what_is_not_a_claw_is_refused_with_exit_2(world):
    world.project("broth", "non-code", sister="broth-tools")
    world.project("broth-tools", "code")
    assert world.run("--for-claw", "broth", "soups")[0] == 2   # a claw name is checked like one: broth has no -tools
    write_tree(os.path.join(world.code, "trial-tools"), {"lobster.conf": "KIND=feeler\nSELF=trial-tools\nMODEL=opus\n"
                                                         "EFFORT=high\n", "START-HERE.txt": "Start.\n"})
    code, _out, err = world.run("--for-claw", "trial-tools", "soups")
    assert (code, err) == (2, ("new-lobster: trial-tools is a feeler project, not a claw: --for-claw takes a lone "
                              "claw. Nothing was made\n"))
    code, _out, err = world.run("--for-claw", "stews-tools", "soups")
    assert (code, err) == (2, (f"new-lobster: no project stews-tools in {world.code} or a folder directly inside it. "
                              "Nothing was made\n"))
    assert world.calls() == []


def test_a_claw_whose_lobster_conf_names_another_is_refused_with_exit_2(world):
    folder, _checkout = lone_claw(world)
    with open(os.path.join(folder, "lobster.conf"), "w") as f:
        f.write(CONF.replace("SELF=soups-tools", "SELF=stews-tools"))
    code, _out, err = world.run("--for-claw", "soups-tools", "soups")
    assert code == 2
    assert err == (f"new-lobster: {folder}/lobster.conf says SELF=stews-tools, not soups-tools: is it a project "
                   "new-lobster made? Nothing was made\n")


def test_a_name_whose_folder_or_mailbox_is_taken_is_refused_with_exit_3(world):
    folder, _checkout = lone_claw(world)
    world.mailboxes(["soups"])
    code, _out, err = world.run("--for-claw", "soups-tools", "soups")
    assert (code, err) == (3, f"new-lobster: the mailbox soups already exists in {world.mail}; nothing was made\n")
    nothing_made(world, folder)
    os.makedirs(os.path.join(world.non_code, "stews"))
    code, _out, err = world.run("--for-claw", "soups-tools", "stews")
    assert (code, err) == (3, (f"new-lobster: {os.path.join(world.non_code, 'stews')} already exists; nothing was "
                              "made\n"))


def test_a_claw_with_a_session_on_duty_is_refused_with_exit_3_before_anything_is_made(world):
    folder, _checkout = lone_claw(world)
    world.duty({"soups-tools": "fresh"})
    code, _out, err = world.run("--for-claw", "soups-tools", "soups")
    assert code == 3
    assert err.startswith("new-lobster: mac is on duty for soups-tools (last beat 2026-10-18T09:30:00Z): a project's "
                          "files are not changed under a session.")
    nothing_made(world, folder)


def test_the_flags_of_a_pair_or_a_claw_are_refused_with_for_claw(world):
    for flag in (["--public"], ["--claw"], ["--feeler"], ["--render-into", "/r"], ["--tools", "x-tools"],
                 ["--tools-path", "/t"], ["--non-code-path", "/n"], ["--github-only"]):
        code, _out, err = world.run("--for-claw", "soups-tools", *flag, "soups")
        assert code == 2
        assert err == (f"new-lobster: {flag[0]} cannot be used with --for-claw, which makes a ganglion, always "
                       "private, for a claw that exists (new-lobster --help shows the form)\n")
    assert world.run("--facts-to", "/f", "soups")[2] == ("new-lobster: --facts-to needs --for-claw (new-lobster --help "
                                                         "shows the form)\n")
    assert world.run("--for-claw", "Soups", "soups")[2].startswith("new-lobster: the claw name Soups cannot be used")
    assert world.run("--for-claw", "soups-tools", "soups-tools")[0] == 2      # a ganglion's name ends not in -tools
    assert world.calls() == []


def test_a_further_claw_that_is_not_there_is_refused_with_exit_2(world):
    lone_claw(world)
    code, _out, err = world.run("--for-claw", "soups-tools", "--claws", "ladle-tools", "soups")
    assert (code, err) == (2, (f"new-lobster: the claw ladle-tools is not in {world.code} or a folder directly inside "
                              "it. Nothing was made\n"))


def test_session_code_backlog_further_claws_and_facts_are_carried_through(world):
    _folder, _checkout = lone_claw(world)
    world.project("ladle-tools", "code", sister="")
    with open(os.path.join(world.template, "common", "lobster.conf"), "a") as f:
        f.write("SESSION={{SESSION}}\nCLAWS={{CLAWS}}\n")
    facts = os.path.join(world.home, "facts.json")
    code, out, err = world.run("--for-claw", "soups-tools", "--session", "code", "--backlog", "--claws", "ladle-tools",
                               "--facts-to", facts, "soups")
    assert (code, err) == (0, "")
    nc = os.path.join(world.non_code, "soups")
    assert out.startswith(f"Made soups: {nc}\n  Its session is a Claude Code one on the Mac (SESSION=code in its "
                          "lobster.conf).\n  Its home claw is soups-tools\n")
    assert f"The facts for a notice are in {facts}.\n" in out
    with open(os.path.join(nc, "lobster.conf")) as f:
        said = f.read()
    assert "SESSION=code\n" in said and "CLAWS=ladle-tools\n" in said
    with open(facts) as f:
        written = f.read()
    assert '"KEY": "SISTER"' in written and '"NOW": "SISTER=soups"' in written
    backlog = [c for c in world.calls() if c["prog"] == "backlog"]
    assert [(c["args"][:2], c["cwd"]) for c in backlog] == [(["init", "soups"], os.path.realpath(nc))]


def test_a_dry_run_with_facts_to_says_where_they_would_go_and_writes_nothing(world):
    lone_claw(world)
    facts = os.path.join(world.home, "facts.json")
    code, out, _err = world.run("--for-claw", "soups-tools", "--facts-to", facts, "--dry-run", "soups")
    assert code == 0
    assert f"The facts for a notice would be written to {facts}.\n" in out and not os.path.exists(facts)


def test_a_public_claw_is_named_at_its_checkout_and_keeps_its_old_file_in_its_outer_folder(world):
    folder, _checkout = lone_claw(world, public=True)
    code, out, err = world.run("--for-claw", "soups-tools", "soups")
    assert (code, err) == (0, "")
    assert f"the file as it was is kept in {kept(folder)}\n" in out
    with open(os.path.join(folder, "lobster.conf")) as f:
        assert "SISTER=soups\n" in f.read()


def test_the_claws_claude_md_is_said_to_lack_what_the_template_asks_of_a_claw_with_a_sister(world):
    lone_claw(world)
    with open(os.path.join(world.template, "code", "CLAUDE.md"), "a") as f:
        f.write("\n## Serving {{NAME}}\n")
    code, out, _err = world.run("--for-claw", "soups-tools", "--dry-run", "soups")
    assert code == 0
    assert ("Once its SISTER is soups, soups-tools's CLAUDE.md lacks, for its own session to add (say so in the "
            'notice):\n  the section "## Serving soups" in CLAUDE.md\n') in out


def test_github_makes_the_ganglions_private_repository_only(world):
    from test_new_lobster_github import SHA, account, created, run
    _folder, _checkout = lone_claw(world)
    account(world)
    created(world, "soups")
    world.git_answers(rev_parse=SHA + "\n", ls_remote=f"{SHA}\trefs/heads/main\n")
    code, out, err = run(world, "--for-claw", "soups-tools", "--github", "soups")
    assert (code, err) == (0, "")
    nc = os.path.join(world.non_code, "soups")
    assert out.endswith("Made douglassquirrel/soups on GitHub, private\n"
                        f"  {nc}: origin is git@github.com:douglassquirrel/soups.git; main pushed, level with GitHub "
                        "at 0123456\n\nIts first session asks you for its purpose and brief.\n")
    urls = [c["args"][-3] for c in world.calls() if c["prog"] == "curl"]
    assert urls == ["https://api.github.com/user", "https://api.github.com/repos/douglassquirrel/soups",
                    "https://api.github.com/user/repos"]
    assert {c["cwd"] for c in world.calls() if c["prog"] == "git"} == {os.path.realpath(nc)}


def test_github_with_the_name_taken_makes_nothing_and_leaves_the_claw_alone(world):
    from test_new_lobster_github import account, run
    folder, _checkout = lone_claw(world)
    account(world)
    world.github("GET", "repos/douglassquirrel/soups", 200, {})
    code, out, err = run(world, "--for-claw", "soups-tools", "--github", "soups")
    assert (code, out) == (3, "")
    assert "douglassquirrel/soups is on GitHub already" in err
    nothing_made(world, folder)


def test_github_without_a_token_runs_nothing(world):
    from test_new_lobster_github import run
    _folder, _checkout = lone_claw(world)
    code, _out, err = run(world, "--for-claw", "soups-tools", "--github", "soups", token=None)
    assert code == 2 and err.startswith("new-lobster: GITHUB_TOKEN is not set")
    assert world.calls() == []


def test_the_command_file_runs_a_for_claw_dry_run_as_a_program(world):
    import subprocess
    import sys
    lone_claw(world)
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    _ = world.template                       # laid down for a command started without the World's own help
    done = subprocess.run([sys.executable, os.path.join(here, "new-lobster"), "--for-claw", "soups-tools", "--dry-run",
                           "soups"], capture_output=True, text=True, check=False,
                          env={"HOME": world.home, "PATH": world.bin + os.pathsep + "/usr/bin:/bin",
                               "BERNSTEIN_CONF": world.conf})
    assert (done.returncode, done.stderr) == (0, "")
    assert "  would be: SISTER=soups\n" in done.stdout and done.stdout.endswith("Dry run: nothing was made.\n")
    assert os.listdir(world.non_code) == []


def test_the_command_file_names_the_kept_copy_for_the_time_of_the_run_in_utc(world):
    import datetime
    import re
    import subprocess
    import sys
    lone_claw(world)
    here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    utc = datetime.timezone.utc
    stamps = {f"{datetime.datetime.now(utc):%Y-%m-%d-%H%M}"}
    _ = world.template                       # laid down for a command started without the World's own help
    done = subprocess.run([sys.executable, os.path.join(here, "new-lobster"), "--for-claw", "soups-tools", "--dry-run",
                           "soups"], capture_output=True, text=True, check=False,
                          env={"HOME": world.home, "PATH": world.bin + os.pathsep + "/usr/bin:/bin",
                               "BERNSTEIN_CONF": world.conf})
    stamps.add(f"{datetime.datetime.now(utc):%Y-%m-%d-%H%M}")
    assert re.search(r"before-conf-change-(\d{4}-\d\d-\d\d-\d{4})/lobster.conf", done.stdout).group(1) in stamps


def test_conform_finds_the_new_pairs_settings_in_line_and_the_ganglion_as_a_pair_made_whole_is(world):
    lone_claw(world)
    assert world.run("--for-claw", "soups-tools", "soups")[0] == 0
    assert world.run("broth")[0] == 0
    _code, said, _err = world.conform("soups", "soups-tools")
    _code, whole, _err = world.conform("broth", "broth-tools")
    ganglion, claw = said.split("\nsoups-tools (code)")
    assert ganglion.replace("soups", "broth") == whole.split("\nbroth-tools (code)")[0]
    assert "SISTER" not in claw and "KIND" not in claw and "SELF" not in claw, claw


def test_a_dry_run_for_a_mac_ganglion_says_so(world):
    lone_claw(world)
    with open(os.path.join(world.template, "common", "lobster.conf"), "a") as f:
        f.write("SESSION={{SESSION}}\n")
    code, out, _err = world.run("--for-claw", "soups-tools", "--session", "code", "--dry-run", "soups")
    assert code == 0
    assert out.startswith(f"Make soups: {os.path.join(world.non_code, 'soups')}\n  Its session would be a Claude Code "
                          "one on the Mac (SESSION=code in its lobster.conf).\n  its home claw would be soups-tools")


def test_a_template_that_cannot_be_used_is_exit_4_before_anything_is_made(world):
    folder, _checkout = lone_claw(world)
    with open(os.path.join(world.template, "non-code", "START-HERE.txt"), "w") as f:
        f.write("{{WHO}}\n")
    code, _out, err = world.run("--for-claw", "soups-tools", "soups")
    assert code == 4 and err.startswith("new-lobster: the template cannot be used:")
    nothing_made(world, folder)
    with open(os.path.join(world.template, "non-code", "START-HERE.txt"), "w") as f:
        f.write("Start {{NAME}}.\n")
    os.remove(os.path.join(world.template, "code", "CLAUDE.md"))
    code, _out, err = world.run("--for-claw", "soups-tools", "--dry-run", "soups")
    assert code == 4 and err.startswith("new-lobster: the template cannot be used:")


def test_a_template_with_no_claude_md_for_a_claw_stops_a_real_run_before_anything_is_made(world):
    folder, _checkout = lone_claw(world)
    os.remove(os.path.join(world.template, "code", "CLAUDE.md"))
    code, _out, err = world.run("--for-claw", "soups-tools", "soups")
    assert code == 4 and err.startswith("new-lobster: the template cannot be used:")
    nothing_made(world, folder)


def test_a_ganglion_whose_name_is_not_the_claws_less_tools_still_names_the_claw_as_its_home(world):
    lone_claw(world)
    code, _out, err = world.run("--for-claw", "soups-tools", "broth")
    assert (code, err) == (0, "")
    with open(os.path.join(world.non_code, "broth", "CLAUDE.md")) as f:
        assert "Rule for broth, sister soups-tools." in f.read()
    with open(os.path.join(world.code, "soups-tools", "lobster.conf")) as f:
        assert "SISTER=broth\n" in f.read()
